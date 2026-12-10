"""Transactional upserts; never deletes catalog or learner history rows.

Children without source IDs use stable UUID5 identities based on parent/slot.
List positions are persistent slots; append new children or edit existing slots.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import bcrypt
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import ROOT_DIR
from app.db.session import SessionLocal
from app.models import (
    Concept, DatasetSource, Licence, Misconception, Question, QuestionApproach,
    QuestionSolution, QuestionTestCase, Topic, User,
)


class Bank(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str
    updated_at: datetime
    licences: list[dict]
    dataset_sources: list[dict]
    misconceptions: list[dict]
    questions: list[dict]


class Curriculum(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str
    generated_at: datetime
    topics: list[dict]
    concepts: list[dict]


def stable_id(*parts):
    return str(uuid5(NAMESPACE_URL, json.dumps(parts)))


def upsert(db, model, values):
    """Update source-owned columns only; created_at and learner data survive."""
    key = next(iter(model.__table__.primary_key.columns)).name
    row = db.get(model, values[key])
    if row is None:
        row = model(**values)
        db.add(row)
    else:
        for name, value in values.items():
            setattr(row, name, value)
    db.flush()
    return row


def unique_ids(rows, key):
    ids = [row[key] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate {key} in source")
    return set(ids)


def seed_db(db, approve_mvp=False, data_dir=None, create_demo=True):
    """Caller owns transaction/commit. Invalid source rolls back atomically."""
    data_dir = Path(data_dir or ROOT_DIR / "data/processed/algo_adapt")
    tree = Curriculum.model_validate_json((data_dir / "curriculum_tree.json").read_text(encoding="utf-8"))
    bank = Bank.model_validate_json((data_dir / "question_bank.json").read_text(encoding="utf-8"))
    for rows, key in [(tree.topics, "topic_id"), (tree.concepts, "concept_id"),
                      (bank.licences, "licence_id"), (bank.dataset_sources, "source_id"),
                      (bank.misconceptions, "misconception_id"), (bank.questions, "question_id")]:
        unique_ids(rows, key)
    concepts = {c["concept_id"]: c for c in tree.concepts}
    topics = {t["topic_id"] for t in tree.topics}
    misconceptions = {m["misconception_id"] for m in bank.misconceptions}
    for topic in tree.topics:
        if not set(topic["prerequisite_topic_ids"]) <= topics:
            raise ValueError("Unknown prerequisite topic")
    for concept in tree.concepts:
        parent = concept["parent_concept_id"]
        if not set(concept["prerequisite_ids"]) <= concepts.keys():
            raise ValueError("Unknown prerequisite concept")
        if parent and (parent not in concepts or concepts[parent]["depth"] >= concept["depth"]
                       or concepts[parent]["topic_id"] != concept["topic_id"]):
            raise ValueError("Invalid concept parent/depth")
    for question in bank.questions:
        if not set(question["misconception_candidates"]) <= misconceptions:
            raise ValueError("Unknown misconception ID in question bank")
        if question["concept_id"] not in concepts or concepts[question["concept_id"]]["topic_id"] != question["topic_id"]:
            raise ValueError("Question concept/topic mismatch")

    def approval(values):
        for key in ("review_status", "status"):
            if approve_mvp and values.get(key) == "synthetic_unreviewed":
                values[key] = "approved"
        return values

    for row in bank.licences:
        upsert(db, Licence, approval(dict(row)))
    for row in bank.dataset_sources:
        upsert(db, DatasetSource, {**row, "import_date": datetime.fromisoformat(row["import_date"])})
    for row in tree.topics:
        values = dict(row)
        values["prerequisite_topic_ids_json"] = values.pop("prerequisite_topic_ids")
        upsert(db, Topic, values)
    for row in sorted(tree.concepts, key=lambda c: (c["depth"], c["concept_id"])):
        values = dict(row)
        values["prerequisite_ids_json"] = values.pop("prerequisite_ids")
        upsert(db, Concept, values)
    for row in bank.misconceptions:
        upsert(db, Misconception, approval(dict(row)))
    for row in bank.questions:
        values = dict(row)
        approaches = values.pop("approaches")
        cases = values.pop("test_cases")
        values["options_json"] = values.pop("options")
        values["misconception_ids_json"] = values.pop("misconception_candidates")
        upsert(db, Question, approval(values))
        qid = row["question_id"]
        for order, approach in enumerate(approaches, 1):
            values = dict(approach)
            solutions = values.pop("solutions")
            aid = stable_id("approach", qid, order)
            upsert(db, QuestionApproach, dict(values, id=aid, question_id=qid, approach_order=order))
            unique_ids(solutions, "language")
            for solution in solutions:
                upsert(db, QuestionSolution, dict(solution, id=stable_id("solution", aid, solution["language"]), approach_id=aid))
        for order, case in enumerate(cases, 1):
            upsert(db, QuestionTestCase, dict(case, id=stable_id("test", qid, order), question_id=qid))
    if create_demo and db.scalar(select(User).where(User.email == "demo@algoadapt.dev")) is None:
        db.add(User(email="demo@algoadapt.dev", full_name="Demo Learner",
                    password_hash=bcrypt.hashpw(b"DemoPass123!", bcrypt.gensalt()).decode()))
    db.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approve-mvp", action="store_true")
    parser.add_argument("--no-demo", action="store_true", help="Skip the local demo login on hosted databases")
    args = parser.parse_args()
    with SessionLocal.begin() as db:
        seed_db(db, approve_mvp=args.approve_mvp, create_demo=not args.no_demo)
    print("Catalog synchronized successfully; learner history preserved.")


if __name__ == "__main__":
    main()
