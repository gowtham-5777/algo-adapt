import json
from collections import Counter
from pathlib import Path

TREE_FILE = Path("data/processed/algo_adapt/curriculum_tree.json")
BANK_FILE = Path("data/processed/algo_adapt/question_bank.json")
OUT_REPORT = Path("data/reports/question_bank_qa.json")

tree = json.loads(TREE_FILE.read_text(encoding="utf-8"))
bank = json.loads(BANK_FILE.read_text(encoding="utf-8"))

valid_topics = {t["topic_id"] for t in tree["topics"]}
valid_concepts = {c["concept_id"] for c in tree["concepts"]}
valid_mcs = {m["misconception_id"] for m in bank["misconceptions"]}

titles = Counter(q["title"].strip().lower() for q in bank["questions"])
duplicate_titles = [t for t, c in titles.items() if c > 1]

issues = []
by_topic = Counter()
by_type = Counter()
by_diff = Counter()
solution_count = 0
test_case_count = 0

for q in bank["questions"]:
    qid = q["question_id"]
    by_topic[q["topic_id"]] += 1
    by_type[q["question_type"]] += 1
    by_diff[q["difficulty"]] += 1
    test_case_count += len(q.get("test_cases", []))

    if q["topic_id"] not in valid_topics:
        issues.append(f"{qid}: invalid topic_id {q['topic_id']}")
    if q["concept_id"] not in valid_concepts:
        issues.append(f"{qid}: invalid concept_id {q['concept_id']}")
    for mc in q.get("misconception_candidates", []):
        if mc not in valid_mcs:
            issues.append(f"{qid}: unknown misconception {mc}")

    # Flag obvious cross-topic drift (e.g. Linked List problem placed in Array)
    if q["topic_id"] == "TOP-ARRAY" and "linked list" in q["title"].lower():
        issues.append(f"{qid}: topic drift ('linked list' title inside TOP-ARRAY)")

    for ap in q.get("approaches", []):
        langs = {s["language"] for s in ap.get("solutions", [])}
        solution_count += len(ap.get("solutions", []))
        if langs != {"python", "java", "cpp"}:
            issues.append(f"{qid}: approach '{ap['approach_name']}' missing languages ({langs})")

report = {
    "total_topics_in_tree": len(valid_topics),
    "total_concepts_in_tree": len(valid_concepts),
    "total_questions": len(bank["questions"]),
    "total_misconceptions": len(bank["misconceptions"]),
    "total_code_solutions": solution_count,
    "total_test_cases": test_case_count,
    "questions_by_topic": dict(by_topic),
    "questions_by_type": dict(by_type),
    "questions_by_difficulty": dict(by_diff),
    "duplicate_titles": duplicate_titles,
    "flagged_issues": issues,
}

OUT_REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
print(f"\nSaved QA report to {OUT_REPORT}")