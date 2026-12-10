import argparse
import json
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from openai import APIError, OpenAI, RateLimitError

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
    "short_answer",
    "bug_identification",
    "coding",
    "mcq",
    "code_tracing",
]

DIFF_CYCLE = [
    "easy",
    "easy",
    "medium",
    "easy",
    "medium",
    "medium",
    "hard",
    "medium",
    "easy",
    "hard",
]


class DailyQuotaExhausted(Exception):
    pass


def slug(text: str, max_len: int = 26) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_")[:max_len] or "GEN"


def normalize_title(title: str) -> str:
    return re.sub(r"\s+", " ", title.strip().lower())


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
                "version": "2.1",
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


def save_bank_atomic(bank: dict):
    bank["updated_at"] = datetime.now(timezone.utc).isoformat()
    tmp = BANK_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(bank, indent=2), encoding="utf-8")
    os.replace(tmp, BANK_FILE)


def next_question_seq(existing_qids: set[str], topic_short: str) -> int:
    pattern = re.compile(rf"^ALG-{re.escape(topic_short)}-(\d+)$")
    max_num = 0
    for qid in existing_qids:
        m = pattern.match(qid)
        if m:
            max_num = max(max_num, int(m.group(1)))
    return max_num + 1


def generate_one_question(
    client: OpenAI,
    model: str,
    topic_name: str,
    concept_path: str,
    qtype: str,
    difficulty: str,
    existing_titles_in_topic: list[str],
    all_normalized_titles: set[str],
) -> dict:
    avoid_list = "; ".join(existing_titles_in_topic[-30:]) if existing_titles_in_topic else "None"
    extra_warning = ""

    for attempt in range(1, 5):
        prompt = f"""Design ONE high-quality, completely distinct undergraduate DSA assessment item for AlgoAdapt.

Target Hierarchy: {concept_path}
Primary Topic (STRICT — do NOT drift to another data structure): {topic_name}
Question Type: {qtype}
Difficulty: {difficulty}
Existing titles you MUST NOT repeat or paraphrase: {avoid_list}
{extra_warning}

Strict Requirements:
1. Topic & Concept Fidelity:
   - The problem MUST directly practice `{concept_path}` using `{topic_name}`.
   - Never substitute a different primary data structure (for example, do not write a Linked List problem under Array or a Generic Array problem under Stack).
   - Title must be unique, concise, and specific to the scenario.
2. Statement:
   - 'coding': clear problem statement with input/output format, constraints, and 1 sample example.
   - 'bug_identification': embed a short buggy code snippet (Python, Java, or C++) with ONE clear conceptual bug tied to `{concept_path}` and ask the learner to diagnose and fix it.
   - 'code_tracing': embed a short snippet with concrete input and ask what it outputs and why.
   - 'mcq': conceptual/algorithmic question with 4 options labeled 'A) ...', 'B) ...', 'C) ...', 'D) ...' where distractors reflect real student misconceptions; set correct_option to 'A', 'B', 'C', or 'D'.
   - 'short_answer': focused reasoning, invariant, or complexity question.
   - For non-mcq types, set options=[] and correct_option="".
3. Approaches (2 distinct valid approaches, e.g., Brute Force/Baseline AND Optimal Pattern):
   - For EACH approach, provide clean, concise, bug-free reference implementations in ALL THREE languages: python, java, and cpp.
   - Provide accurate Big-O time_complexity and space_complexity.
4. Test Cases:
   - Provide 3 concrete test cases (1 standard + 2 edge cases such as empty/single/duplicates/negatives/boundaries). Mark 1 as is_hidden=true.
5. Misconceptions:
   - Provide 2 specific conceptual misconceptions learners commonly make on `{concept_path}` (not typos).
   - code_suffix must be short UPPER_SNAKE_CASE (e.g., MONOTONIC_POP_CONDITION_FLIP).
   - Include concrete evidence_required and counter_evidence.
"""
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
                temperature=0.45,
                max_completion_tokens=6144,
                extra_body={"reasoning_effort": "low"},
            )
            data = json.loads(resp.choices[0].message.content)
            norm_title = normalize_title(data["title"])
            if norm_title in all_normalized_titles:
                print(f"    [duplicate title rejected] '{data['title']}' -> retrying with new angle...")
                extra_warning = f"\nPREVIOUS ATTEMPT REJECTED: Title '{data['title']}' already exists. Invent a completely different problem scenario and title."
                time.sleep(2.0)
                continue
            return data
        except RateLimitError as e:
            msg = str(e).lower()
            if "per day" in msg or "tpd" in msg or "rpd" in msg:
                raise DailyQuotaExhausted(str(e))
            wait = 12 * attempt
            print(f"    [429 minute rate limit] sleeping {wait}s before retry {attempt}/4...")
            time.sleep(wait)
        except (APIError, json.JSONDecodeError, Exception) as e:
            wait = 5 * attempt
            print(f"    [error attempt {attempt}/4] {e} -> retrying in {wait}s...")
            time.sleep(wait)

    raise RuntimeError(f"Failed to generate unique question for {concept_path} after 4 attempts.")


def main():
    parser = argparse.ArgumentParser(description="Generate balanced multi-language DSA questions per leaf/topic.")
    parser.add_argument(
        "--topics",
        nargs="+",
        required=True,
        help="Topic IDs from curriculum_tree.json (e.g. TOP-STACK TOP-QUEUE TOP-LINKEDLIST)",
    )
    parser.add_argument(
        "--target-per-leaf",
        type=int,
        default=1,
        help="Minimum questions to ensure on EVERY leaf sub-category in selected topics (scale 1 -> 10 over days)",
    )
    parser.add_argument(
        "--min-per-topic",
        type=int,
        default=0,
        help="Optional floor per topic (e.g. 10 ensures small topics like Queue still get 10 questions)",
    )
    parser.add_argument(
        "--max-new",
        type=int,
        default=30,
        help="Safety cap on total new questions generated in this single run",
    )
    parser.add_argument("--delay", type=float, default=4.0, help="Seconds between API calls (4.0 avoids 429s)")
    parser.add_argument(
        "--review-status",
        default="synthetic_unreviewed",
        choices=["synthetic_unreviewed", "needs_review", "reviewed", "approved"],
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
    all_normalized_titles = {normalize_title(q["title"]) for q in bank["questions"]}

    generated_this_run = 0

    try:
        for tid in args.topics:
            if generated_this_run >= args.max_new:
                print(f"\nReached --max-new={args.max_new} cap for this batch. Stopping cleanly.")
                break
            if tid not in topics_by_id:
                print(f"SKIP unknown topic_id: {tid}")
                continue

            topic = topics_by_id[tid]
            topic_short = tid.replace("TOP-", "")
            leaves = [c for c in tree["concepts"] if c["topic_id"] == tid and c["is_leaf"]]
            if not leaves:
                leaves = [c for c in tree["concepts"] if c["topic_id"] == tid]

            topic_questions = [q for q in bank["questions"] if q["topic_id"] == tid]
            leaf_counts = Counter(q["concept_id"] for q in topic_questions)
            existing_titles_in_topic = [q["title"] for q in topic_questions]

            target_total = max(args.min_per_topic, len(leaves) * args.target_per_leaf)
            print(
                f"\n=== {topic['name']} ({tid}) | Leaves: {len(leaves)} | "
                f"Existing: {len(topic_questions)} / Target: {target_total} ==="
            )

            while len(topic_questions) < target_total and generated_this_run < args.max_new:
                # Pick the least-covered leaf (tie-break by curriculum order)
                leaf = min(leaves, key=lambda c: leaf_counts[c["concept_id"]])
                seq = next_question_seq(existing_qids, topic_short)
                qid = f"ALG-{topic_short}-{seq:03d}"

                slot = len(topic_questions)
                qtype = QTYPE_CYCLE[slot % len(QTYPE_CYCLE)]
                diff = DIFF_CYCLE[slot % len(DIFF_CYCLE)]
                cpath = build_concept_path(leaf, concepts_by_id, topic["name"])

                print(
                    f"  [batch {generated_this_run + 1}/{args.max_new}] Generating {qid} | "
                    f"{qtype} | {diff} | {cpath} ..."
                )
                gen = generate_one_question(
                    client,
                    model,
                    topic["name"],
                    cpath,
                    qtype,
                    diff,
                    existing_titles_in_topic,
                    all_normalized_titles,
                )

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

                approaches_formatted = [
                    {
                        "approach_name": ap["approach_name"],
                        "intuition": ap["intuition"],
                        "time_complexity": ap["time_complexity"],
                        "space_complexity": ap["space_complexity"],
                        "solutions": [
                            {"language": lang, "code": ap["solutions"][lang], "validation_status": "not_run"}
                            for lang in ("python", "java", "cpp")
                        ],
                    }
                    for ap in gen["approaches"]
                ]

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
                    "test_cases": [{**tc, "validation_status": "not_checked"} for tc in gen["test_cases"]],
                    "misconception_candidates": linked_mc_ids,
                    "source_id": "SRC-ALGOADAPT-LLM-GEN",
                    "source_record_id": f"{model}:{qid}",
                    "licence_id": "LIC-ALGOADAPT-ORIG",
                    "review_status": args.review_status,
                    "active": True,
                }

                bank["questions"].append(q_record)
                topic_questions.append(q_record)
                existing_qids.add(qid)
                existing_titles_in_topic.append(gen["title"])
                all_normalized_titles.add(normalize_title(gen["title"]))
                leaf_counts[leaf["concept_id"]] += 1
                generated_this_run += 1

                save_bank_atomic(bank)
                print(f"    -> Saved {qid}: {gen['title']} ({len(approaches_formatted)} approaches x 3 langs)")

                if args.delay > 0 and generated_this_run < args.max_new:
                    time.sleep(args.delay)

    except DailyQuotaExhausted as e:
        print(f"\n[STOPPED CLEANLY] Groq daily quota reached: {e}")
        print("All previously printed questions are safely saved to question_bank.json.")

    print(f"\nRUN SUMMARY -> Added this run: {generated_this_run}")
    print(f"BANK TOTALS -> Questions: {len(bank['questions'])} | Misconceptions: {len(bank['misconceptions'])}")


if __name__ == "__main__":
    main()