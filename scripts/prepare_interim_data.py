import csv
import json
import re
import sys
import tarfile
import zipfile
from collections import Counter
from pathlib import Path

# Allow large source_code cells inside CSVs
csv.field_size_limit(min(sys.maxsize, 10_000_000))

ZENODO_ZIP = Path("data/raw/zenodo_dsa/zenodo_dsa.zip")
CODENET_GZ = Path("data/raw/project_codenet/project_codenet.gz")
ZENODO_OUT = Path("data/interim/zenodo_dsa")
CODENET_OUT = Path("data/interim/codenet_sample")
REPORT_DIR = Path("data/reports")

ZENODO_OUT.mkdir(parents=True, exist_ok=True)
CODENET_OUT.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# 1. Extract Zenodo (~6 MB total) into data/interim/zenodo_dsa
with zipfile.ZipFile(ZENODO_ZIP, "r") as zf:
    zf.extractall(ZENODO_OUT)

problem_csv = next(ZENODO_OUT.rglob("Problem Data.csv"))
submission_csv = next(ZENODO_OUT.rglob("Submission Data.csv"))
details_md = next(ZENODO_OUT.rglob("details.md"), None)

details_preview = ""
if details_md:
    details_preview = details_md.read_text(encoding="utf-8", errors="ignore")[:1200]

# 2. Load problems and auto-tag rough MVP topic candidates
TOPIC_KEYWORDS = {
    "arrays": [r"\barray\b", r"\bsubarray\b", r"\bmatrix\b", r"\bsort", r"\bindex\b", r"\belements?\b"],
    "strings": [r"\bstring\b", r"\bcharacter", r"\bpalindrome\b", r"\bcipher\b", r"\bsubstring\b", r"\banagram\b", r"\bvowel"],
    "hashing": [r"\bhash", r"\bfrequency\b", r"\bduplicate", r"\bunique\b", r"\bmap\b", r"\bcount of each\b", r"\bpair.*sum\b"],
}

problems = {}
with problem_csv.open("r", encoding="utf-8", errors="ignore", newline="") as f:
    for row in csv.DictReader(f):
        pid = row["problem_id"].strip()
        desc = " ".join(row.get("problem_description", "").split())
        low = desc.lower()
        matched_topics = [
            topic for topic, pats in TOPIC_KEYWORDS.items()
            if any(re.search(p, low) for p in pats)
        ]
        problems[pid] = {
            "problem_id": pid,
            "description_preview": desc[:160],
            "matched_topics": matched_topics,
            "has_test_cases": bool(row.get("evaluation_test_cases", "").strip()),
        }

# 3. Scan submissions for exact stats & collect 25 wrong-answer samples for evaluation
verdicts = Counter()
languages = Counter()
users = set()
wrong_per_problem = Counter()
wrong_samples = []
total_submissions = 0

with submission_csv.open("r", encoding="utf-8", errors="ignore", newline="") as f:
    for row in csv.DictReader(f):
        total_submissions += 1
        pid = row.get("problem_id", "").strip()
        verdict = row.get("final_verdict", "").strip()
        lang = row.get("programming_language", "").strip()
        users.add(row.get("user_id", "").strip())
        verdicts[verdict] += 1
        languages[lang] += 1

        is_wrong = verdict.lower() not in {"accepted", "ac", "pass", "passed", "correct", ""}
        if is_wrong:
            wrong_per_problem[pid] += 1
            code = row.get("source_code", "")
            if (
                len(wrong_samples) < 25
                and pid in problems
                and problems[pid]["matched_topics"]
                and 80 <= len(code) <= 2500
            ):
                wrong_samples.append({
                    "submission_id": row.get("submission_id", "").strip(),
                    "problem_id": pid,
                    "matched_topics": problems[pid]["matched_topics"],
                    "attempt_number": row.get("attempt_number", ""),
                    "language": lang,
                    "final_verdict": verdict,
                    "source_code": code,
                })

# 4. Stream-extract only README.md + first 20 problem HTMLs from 8 GB CodeNet archive
codenet_extracted = []
with tarfile.open(CODENET_GZ, "r|gz") as tf:
    html_count = 0
    for member in tf:
        if not member.isfile():
            continue
        name = member.name
        if name.endswith("README.md") or ("problem_descriptions/" in name and name.endswith(".html")):
            target = CODENET_OUT / Path(name).name
            f = tf.extractfile(member)
            if f:
                target.write_bytes(f.read())
                codenet_extracted.append(target.name)
            if name.endswith(".html"):
                html_count += 1
            if html_count >= 20:
                break

# 5. Save reports
mvp_candidates = [
    {**p, "wrong_submissions": wrong_per_problem[pid]}
    for pid, p in problems.items()
    if p["matched_topics"]
]
mvp_candidates.sort(key=lambda x: x["wrong_submissions"], reverse=True)

stats = {
    "zenodo_dsa": {
        "unique_problems": len(problems),
        "total_submissions": total_submissions,
        "unique_users": len(users),
        "languages": dict(languages),
        "verdicts": dict(verdicts.most_common(10)),
        "mvp_topic_candidates_count": len(mvp_candidates),
        "top_15_mvp_candidates": mvp_candidates[:15],
    },
    "code_contests": {
        "status": "tooling_repo_only_no_dataset_files",
        "action": "Excluded from MVP ingestion; documented in audit manifest.",
    },
    "project_codenet": {
        "archive_size_gb": round(CODENET_GZ.stat().st_size / (1024**3), 2),
        "sampled_files_extracted": len(codenet_extracted),
        "sample_files": codenet_extracted[:10],
    },
}

(REPORT_DIR / "zenodo_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
(Path("data/interim/zenodo_wrong_samples.json")).write_text(
    json.dumps(wrong_samples, indent=2), encoding="utf-8"
)

print("=== DETAILS.MD PREVIEW ===")
print(details_preview)
print("\n=== DATASET STATS SUMMARY ===")
print(json.dumps(stats, indent=2))
print(f"\nSaved {len(wrong_samples)} real wrong submissions to data/interim/zenodo_wrong_samples.json")