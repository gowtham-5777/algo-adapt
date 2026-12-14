"""Read-only ZIP streaming, exact Wrong Answer filtering, Java/C++ only."""
import argparse
import csv
import io
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data/raw/zenodo_dsa/zenodo_dsa.zip"


def atomic_json(path, value):
    path = Path(path)
    if (ROOT / "data/raw").resolve() in path.resolve().parents:
        raise ValueError("data/raw is read-only")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+"\n", encoding="utf-8")
    temporary.replace(path)


def archive_rows(archive, suffix):
    csv.field_size_limit(min(sys.maxsize, 10_000_000))
    with zipfile.ZipFile(archive, "r") as zipped:
        members = sorted(n for n in zipped.namelist() if n.endswith(suffix))
        if len(members) != 1:
            raise ValueError(f"Expected one {suffix}")
        with zipped.open(members[0], "r") as binary:
            with io.TextIOWrapper(binary, encoding="utf-8-sig", newline="") as text:
                yield from csv.DictReader(text)


def normalize_language(value):
    return {"java": "java", "cpp": "cpp", "c++": "cpp"}.get(value.strip().lower())


def select_records(rows, problems, limit=24):
    pools = {"java": [], "cpp": []}
    for row in rows:
        lang = normalize_language(row.get("programming_language", row.get("language", "")))
        if (lang is None or row.get("final_verdict") != "Wrong Answer"
                or len(row.get("source_code", "").strip()) < 80
                or not row.get("submission_id") or row.get("problem_id") not in problems):
            continue
        pools[lang].append({**row, "language": lang})
    chosen, seen_code, seen_ids, users, counts = [], set(), set(), set(), Counter()
    # Round-robin language quotas; no filling one stratum's shortfall with the other.
    quotas = {"java": (limit+1)//2, "cpp": limit//2}
    while any(quotas.values()):
        progress = False
        for lang in ("java", "cpp"):
            if not quotas[lang]:
                continue
            candidates = [r for r in pools[lang] if (r["problem_id"], r["source_code"]) not in seen_code
                          and r["submission_id"] not in seen_ids]
            if not candidates:
                quotas[lang] = 0
                continue
            row = min(candidates, key=lambda r: (counts[r["problem_id"]], not bool(r.get("user_id")),
                      r.get("user_id") in users, r["problem_id"], r["submission_id"]))
            pid = row["problem_id"]
            desc = problems[pid]["problem_description"].lower()
            topics = [topic for topic, pattern in {"arrays": r"array|matrix|sort", "strings": r"string|character|palindrome",
                       "hashing": r"hash|frequen|unique", "graphs": r"graph|roads|edges", "linked_lists": r"linked list",
                       "dynamic_programming": r"subsequence|knapsack|backpack"}.items() if re.search(pattern, desc)]
            chosen.append(dict(submission_id=row["submission_id"], problem_id=pid, matched_topics=topics,
                               attempt_number=row.get("attempt_number", ""), language=lang,
                               final_verdict="Wrong Answer", source_code=row["source_code"]))
            seen_code.add((pid, row["source_code"]))
            seen_ids.add(row["submission_id"])
            users.add(row.get("user_id"))
            counts[pid] += 1
            quotas[lang] -= 1
            progress = True
        if not progress:
            break
    return chosen


def extract(archive=ARCHIVE, limit=24):
    problems = {r["problem_id"]: r for r in archive_rows(archive, "Problem Data.csv")}
    return select_records(archive_rows(archive, "Submission Data.csv"), problems, limit)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=24)
    parser.add_argument("--output", type=Path, default=ROOT / "data/interim/zenodo_wrong_samples.json")
    args = parser.parse_args(argv)
    if args.limit < 0:
        parser.error("--limit must be nonnegative")
    rows = extract(limit=args.limit)
    atomic_json(args.output, rows)
    print("Zenodo CodeStream has no Python submissions; C is explicitly excluded.")
    print(json.dumps(dict(total=len(rows), languages=dict(Counter(r["language"] for r in rows)),
                          distinct_problems=len({r["problem_id"] for r in rows}))))


if __name__ == "__main__":
    main()
