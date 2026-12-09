import argparse
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI, RateLimitError, APIError

load_dotenv(override=True)

TREE_FILE = Path("data/processed/algo_adapt/curriculum_tree.json")
BANK_FILE = Path("data/processed/algo_adapt/question_bank.json")

QUESTION_JSON_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "title",
        "statement",
        "options",
        "correct_option",
        "rubric_summary",
        "expected_reasoning_points",
        "approaches",
        "test_cases",
        "misconceptions",
    ],
    "properties": {
        "title": {"type": "string"},
        "statement": {"type": "string"},
        "options": {"type": "array", "items": {"type": "string"}},
        "correct_option": {"type": "string"},
        "rubric_summary": {"type": "string"},
        "expected_reasoning_points": {"type": "array", "items": {"type": "string"}},
        "approaches": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "approach_name",
                    "intuition",
                    "time_complexity",
                    "space_complexity",
                    "solutions",
                ],
                "properties": {
                    "approach_name": {"type": "string"},
                    "intuition": {"type": "string"},
                    "time_complexity": {"type": "string"},
                    "space_complexity": {"type": "string"},
                    "solutions": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["python", "java", "cpp"],
                        "properties": {
                            "python": {"type": "string"},
                            "java": {"type": "string"},
                            "cpp": {"type": "string"},
                        },
                    },
                },
            },
        },
        "test_cases": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["input_data", "expected_output", "edge_case_tag", "is_hidden"],
                "properties": {
                    "input_data": {"type": "string"},
                    "expected_output": {"type": "string"},
                    "edge_case_tag": {"type": "string"},
                    "is_hidden": {"type": "boolean"},
                },
            },
        },
        "misconceptions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "code_suffix",
                    "label",
                    "definition",
                    "evidence_required",
                    "counter_evidence",
                ],
                "properties": {
                    "code_suffix": {"type": "string"},
                    "label": {"type": "string"},
                    "definition": {"type": "string"},
                    "evidence_required": {"type": "string"},
                    "counter_evidence": {"type": "string"},
                },
            },
        },
    },
}

QTYPE_CYCLE = [
    "coding",
    "bug_identification",
    "code_tracing",
    "mcq",
    "coding",
    "bug_identification",
    "short_answer",
    "coding",
    "mcq",
    "coding",
]

DIFF_CYCLE = [
    "easy",
    "easy",
    "easy",
    "medium",
    "medium",
    "medium",
    "medium",
    "hard",
    "easy",
    "hard",
]


def slug(text: str, max_len: int = 24) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_")[:max_len] or "GEN"


def build_concept_path(concept: dict, by_id: dict, topic_name: str) -> str:
    parts = [concept["name"]]
    curr = concept
    while curr.get("parent_concept_id"):
        curr = by_id[curr["parent_concept_id"]]
        parts.append(curr["name"])
    parts.append(topic_name)
    return " > ".join(reversed(parts))


def init_bank_if_missing() -> dict:
    if BANK_FILE.exists():
        return json.loads(BANK_FILE.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc).isoformat()
    return {
        "schema_version": "2.0",
        "updated_at": now,
        "licences": [
            {
                "licence_id": "LIC-ALGOADAPT-ORIG",
                "spdx_or_name": "AlgoAdapt-Original",
                "version": "1.0",
                "source_url": "internal://algo-adapt",
                "redistribution_allowed": True,
                "conditions": "Project-authored/generated educational items for AlgoAdapt.",
                "review_status": "approved",
            },
            {
                "licence_id": "LIC-CC-BY-4.0",
                "spdx_or_name": "CC-BY-4.0",
                "version": "4.0",
                "source_url": "https://creativecommons.org/licenses/by/4.0/",
                "redistribution_allowed": True,
                "conditions": "Attribution required for Zenodo CodeStream evaluation references.",
                "review_status": "reviewed",
            },
        ],
        "dataset_sources": [
            {
                "source_id": "SRC-ALGOADAPT-LLM-GEN",
                "dataset_name": f"AlgoAdapt Structured Generator ({os.environ.get('LLM_MODEL', 'openai/gpt-oss-120b')})",
                "source_url": "internal://algo-adapt/scripts/generate_topic_questions.py",
                "version": "2.0",
                "source_record_id": "generated-batch",
                "licence_id": "LIC-ALGOADAPT-ORIG",
                "attribution_text": "Structured multi-approach DSA question bank generated under schema constraints; requires review before production.",
                "checksum": "dynamic",
                "import_date": now,
            },
            {
                "source_id": "SRC-ZENODO-DSA",
                "dataset_name": "CodeStream (Zenodo DSA Iterative Submissions)",
                "source_url": "https://zenodo.org/records/18136250",
                "version": "local-archive-audited-2026-12",
                "source_record_id": "46-problems-5482-submissions",
                "licence_id": "LIC-CC-BY-4.0",
                "attribution_text": "Audited local archive used for real learner error analysis and evaluation.",
                "checksum": "see-data/reports/dataset_audit.csv",
                "import_date": now,
            },
        ],
        "misconceptions": [],
        "questions": [],
    }


def save_bank(bank: dict):
    bank["updated_at"] = datetime.now(timezone.utc).isoformat()
    BANK_FILE.write_text(json.dumps(bank, indent=2), encoding="utf-8")


def generate_one_question(
    client: OpenAI,
    model: str,
    topic_name: str,
    concept_path: str,
    qtype: str,
    difficulty: str,
    existing_titles: list[str],
) -> dict:
    avoid_list = ", ".join(existing_titles[-15:]) if existing_titles else "None"
    prompt = f"""Design ONE high-quality undergraduate DSA assessment item for AlgoAdapt.

Target Hierarchy: {concept_path}
Topic: {topic_name}
Question Type: {qtype}
Difficulty: {difficulty}
Avoid repeating these existing titles: {avoid_list}

Strict Requirements:
1. Statement:
   - If question_type is 'coding': give a clear DSA problem statement with input/output format, constraints, and 1 sample example.
   - If question_type is 'bug_identification': embed a short buggy code snippet (Python or C++/Java) and ask the learner to identify the exact logical/conceptual bug and fix it.
   - If question_type is 'code_tracing': embed a short snippet with concrete input and ask what it outputs and why.
   - If question_type is 'mcq': write a conceptual/algorithmic question with 4 options labeled 'A) ...', 'B) ...', 'C) ...', 'D) ...' where distractors reflect real student misconceptions, and set correct_option to 'A', 'B', 'C', or 'D'.
   - If question_type is 'short_answer': ask a focused reasoning/complexity/invariant question.
   - For non-mcq types, set options=[] and correct_option="".
2. Approaches (provide 2 distinct valid approaches, e.g., Brute Force/Baseline AND Optimal Pattern):
   - For EACH approach, provide clean, concise, bug-free reference implementations in ALL THREE languages: python, java, and cpp (just the core function/class method, no boilerplate I/O unless needed).
   - Provide accurate Big-O time_complexity and space_complexity.
3. Test Cases:
   - Provide 3 concrete test cases (at least 1 standard and 2 edge cases like empty/single/duplicates/negatives/boundaries). Mark 1 as is_hidden=true.
4. Misconceptions:
   - Provide 2 specific conceptual misconceptions learners commonly make on THIS pattern (not generic typos).
   - code_suffix must be a short UPPER_SNAKE_CASE slug (e.g., WINDOW_SHRINK_IF_VS_WHILE).
   - Include concrete evidence_required and counter_evidence so an evaluator knows when to diagnose vs abstain.
"""

    for attempt in range(1, 5):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a senior DSA professor creating structured, misconception-aware assessment items. Output strict JSON matching the schema only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "algoadapt_question",
                        "strict": True,
                        "schema": QUESTION_JSON_SCHEMA,
                    },
                },
                temperature=0.4,
                max_completion_tokens=4096,
                extra_body={"reasoning_effort": "low"},
            )
            raw = resp.choices[0].message.content
            return json.loads(raw)
        except RateLimitError as e:
            wait = 8 * attempt
            print(f"    [429 rate limit] sleeping {wait}s before retry {attempt}/4...")
            time.sleep(wait)
        except (APIError, json.JSONDecodeError, Exception) as e:
            wait = 4 * attempt
            print(f"    [error attempt {attempt}/4] {e} -> retrying in {wait}s...")
            time.sleep(wait)
    raise RuntimeError(f"Failed to generate question for {concept_path} after 4 attempts.")


def main():
    parser = argparse.ArgumentParser(description="Generate multi-language DSA questions per topic.")
    parser.add_argument(
        "--topics",
        nargs="+",
        default=["TOP-ARRAY", "TOP-STRING", "TOP-HASHMAP"],
        help="Topic IDs from curriculum_tree.json (e.g. TOP-ARRAY TOP-STRING TOP-HASHMAP)",
    )
    parser.add_argument("--per-topic", type=int, default=10, help="Target total questions per topic")
    parser.add_argument("--delay", type=float, default=2.5, help="Seconds to pause between API calls")
    parser.add_argument(
        "--review-status",
        default="synthetic_unreviewed",
        choices=["synthetic_unreviewed", "needs_review", "reviewed", "approved"],
        help="Initial review status for generated questions",
    )
    args = parser.parse_args()

    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    model = os.environ.get("LLM_MODEL", "openai/gpt-oss-120b").strip()
    if not api_key:
        raise SystemExit("ERROR: GROQ_API_KEY missing in .env")

    client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")

    tree = json.loads(TREE_FILE.read_text(encoding="utf-8"))
    topics_by_id = {t["topic_id"]: t for t in tree["topics"]}
    concepts_by_id = {c["concept_id"]: c for c in tree["concepts"]}

    bank = init_bank_if_missing()
    mc_index = {m["misconception_id"]: m for m in bank["misconceptions"]}
    existing_qids = {q["question_id"] for q in bank["questions"]}

    for tid in args.topics:
        if tid not in topics_by_id:
            print(f"SKIP unknown topic_id: {tid}")
            continue

        topic = topics_by_id[tid]
        topic_short = tid.replace("TOP-", "")
        leaves = [c for c in tree["concepts"] if c["topic_id"] == tid and c["is_leaf"]]
        if not leaves:
            leaves = [c for c in tree["concepts"] if c["topic_id"] == tid]

        topic_existing = [q for q in bank["questions"] if q["topic_id"] == tid]
        existing_titles = [q["title"] for q in topic_existing]
        print(f"\n=== {topic['name']} ({tid}) | Leaves: {len(leaves)} | Existing: {len(topic_existing)} / Target: {args.per_topic} ===")

        for idx in range(1, args.per_topic + 1):
            qid = f"ALG-{topic_short}-{idx:03d}"
            if qid in existing_qids:
                print(f"  [skip] {qid} already exists")
                continue

            leaf = leaves[(idx - 1) % len(leaves)]
            qtype = QTYPE_CYCLE[(idx - 1) % len(QTYPE_CYCLE)]
            diff = DIFF_CYCLE[(idx - 1) % len(DIFF_CYCLE)]
            cpath = build_concept_path(leaf, concepts_by_id, topic["name"])

            print(f"  [{idx}/{args.per_topic}] Generating {qid} | {qtype} | {diff} | {cpath} ...")
            gen = generate_one_question(client, model, topic["name"], cpath, qtype, diff, existing_titles)

            # Register misconceptions into global taxonomy with stable IDs
            linked_mc_ids = []
            for mc in gen["misconceptions"]:
                mc_id = f"MC-{topic_short}-{slug(mc['code_suffix'], 26)}"
                if mc_id not in mc_index:
                    mc_obj = {
                        "misconception_id": mc_id,
                        "concept_id": leaf["concept_id"],
                        "topic_id": tid,
                        "label": mc["label"],
                        "definition": mc["definition"],
                        "evidence_required": mc["evidence_required"],
                        "counter_evidence": mc["counter_evidence"],
                        "status": args.review_status,
                    }
                    mc_index[mc_id] = mc_obj
                    bank["misconceptions"].append(mc_obj)
                linked_mc_ids.append(mc_id)

            # Attach per-language validation_status honestly ("not_run" until executed)
            approaches_formatted = []
            for ap in gen["approaches"]:
                approaches_formatted.append({
                    "approach_name": ap["approach_name"],
                    "intuition": ap["intuition"],
                    "time_complexity": ap["time_complexity"],
                    "space_complexity": ap["space_complexity"],
                    "solutions": [
                        {"language": lang, "code": ap["solutions"][lang], "validation_status": "not_run"}
                        for lang in ("python", "java", "cpp")
                    ],
                })

            q_record = {
                "question_id": qid,
                "topic_id": tid,
                "concept_id": leaf["concept_id"],
                "concept_path": cpath,
                "question_type": qtype,
                "difficulty": diff,
                "title": gen["title"],
                "statement": gen["statement"],
                "options": gen["options"] if qtype == "mcq" else [],
                "correct_option": gen["correct_option"] if qtype == "mcq" else None,
                "rubric_json": {
                    "summary": gen["rubric_summary"],
                    "expected_reasoning_points": gen["expected_reasoning_points"],
                    "accepted_approaches": [a["approach_name"] for a in approaches_formatted],
                },
                "approaches": approaches_formatted,
                "test_cases": [
                    {**tc, "validation_status": "not_checked"}
                    for tc in gen["test_cases"]
                ],
                "misconception_candidates": linked_mc_ids,
                "source_id": "SRC-ALGOADAPT-LLM-GEN",
                "source_record_id": f"{model}:{qid}",
                "licence_id": "LIC-ALGOADAPT-ORIG",
                "review_status": args.review_status,
                "active": True,
            }

            bank["questions"].append(q_record)
            existing_qids.add(qid)
            existing_titles.append(gen["title"])
            save_bank(bank)
            print(f"    -> Saved {qid}: {gen['title']} ({len(approaches_formatted)} approaches x 3 langs, {len(linked_mc_ids)} MCs)")

            if args.delay > 0:
                time.sleep(args.delay)

    print(f"\nDONE! Bank file: {BANK_FILE}")
    print(f"Total Questions: {len(bank['questions'])} | Total Misconceptions: {len(bank['misconceptions'])}")


if __name__ == "__main__":
    main()