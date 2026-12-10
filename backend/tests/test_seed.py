import json
from pathlib import Path

import bcrypt
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app.core.config import ROOT_DIR
from app.db.session import Base
from app.models import (
    Assessment, Attempt, Concept, DatasetSource, LearnerMastery, Licence,
    Misconception, Question, QuestionApproach, QuestionSolution, QuestionTestCase,
    Topic, User,
)
from scripts.seed_db import seed_db, stable_id


def counts(db):
    return {table.name: db.scalar(select(func.count()).select_from(table)) for table in Base.metadata.sorted_tables}


def test_double_seed_preserves_history_and_children(db, source_bank):
    seed_db(db, approve_mvp=True)
    db.commit()
    questions = source_bank["questions"]
    approaches = [a for q in questions for a in q["approaches"]]
    expected = {Topic: 16, Concept: 163, Question: len(questions),
                QuestionApproach: len(approaches),
                QuestionSolution: sum(len(a["solutions"]) for a in approaches),
                QuestionTestCase: sum(len(q["test_cases"]) for q in questions),
                Misconception: len(source_bank["misconceptions"]),
                Licence: len(source_bank["licences"]), DatasetSource: len(source_bank["dataset_sources"])}
    for model, count in expected.items():
        assert db.scalar(select(func.count()).select_from(model)) == count
    assert db.scalar(select(func.count()).select_from(Concept).where(Concept.is_leaf.is_(True))) == 126
    user = db.scalar(select(User))
    assert bcrypt.checkpw(b"DemoPass123!", user.password_hash.encode())
    old_hash = user.password_hash
    user.full_name = "Keep this learner edit"
    question = db.scalar(select(Question).order_by(Question.question_id))
    created_at = question.created_at
    assessment = Assessment(user_id=user.id, scope_type="diagnostic")
    db.add(assessment)
    db.flush()
    attempt = Attempt(user_id=user.id, assessment_id=assessment.assessment_id,
                      question_id=question.question_id, idempotency_key="keep", attempt_number=1,
                      response_type="code", submitted_answer="do not execute")
    db.add(attempt)
    mastery = LearnerMastery(user_id=user.id, concept_id=question.concept_id,
                            alpha=3, beta=2, mastery_score=.6, effective_evidence=1,
                            eligible_attempts=1, status="developing", algorithm_version="test")
    db.add(mastery)
    db.commit()
    before = counts(db)
    identities = {m: set(db.scalars(select(m.id))) for m in (QuestionApproach, QuestionSolution, QuestionTestCase)}
    seed_db(db, approve_mvp=True)
    db.commit()
    assert counts(db) == before
    for model, ids in identities.items():
        assert set(db.scalars(select(model.id))) == ids
    db.expire_all()
    assert user.full_name == "Keep this learner edit"
    assert user.password_hash == old_hash
    assert attempt.submitted_answer == "do not execute"
    assert attempt.status == "received" and attempt.execution_status == "not_run"
    assert mastery.alpha == 3 and mastery.algorithm_version == "test"
    assert question.created_at == created_at
    assert set(db.scalars(select(Question.review_status))) == {"approved"}


def test_default_preserves_source_review_and_updates_existing_slots(db, tmp_path):
    seed_db(db)
    assert set(db.scalars(select(Question.review_status))) == {"synthetic_unreviewed"}
    assert set(db.scalars(select(Misconception.status))) == {"synthetic_unreviewed"}
    source = ROOT_DIR / "data/processed/algo_adapt"
    bank = json.loads((source / "question_bank.json").read_text(encoding="utf-8"))
    bank["questions"][0]["title"] = "Corrected title"
    bank["questions"][0]["approaches"][0]["solutions"][0]["code"] = "corrected source"
    bank["questions"][0]["test_cases"][0]["expected_output"] = "corrected output"
    (tmp_path / "question_bank.json").write_text(json.dumps(bank), encoding="utf-8")
    (tmp_path / "curriculum_tree.json").write_text((source / "curriculum_tree.json").read_text(encoding="utf-8"), encoding="utf-8")
    before = counts(db)
    seed_db(db, data_dir=tmp_path)
    assert counts(db) == before
    assert db.get(Question, bank["questions"][0]["question_id"]).title == "Corrected title"
    assert db.scalar(select(QuestionSolution).where(QuestionSolution.code == "corrected source"))
    case = db.get(QuestionTestCase, stable_id("test", bank["questions"][0]["question_id"], 1))
    assert case.expected_output == "corrected output"


def test_migration_matches_metadata(db):
    assert set(inspect(db.bind).get_table_names()) == set(Base.metadata.tables) | {"alembic_version"}
    command.check(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")))


def test_foreign_keys_and_unique_child_constraint(db):
    db.add(QuestionSolution(id="bad", approach_id="missing", language="python", code="", validation_status="not_run"))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()
    seed_db(db)
    db.commit()
    solution = db.scalar(select(QuestionSolution))
    db.add(QuestionSolution(id="duplicate", approach_id=solution.approach_id,
                           language=solution.language, code="", validation_status="not_run"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_invalid_seed_rolls_back_every_change(db, tmp_path):
    source = ROOT_DIR / "data/processed/algo_adapt"
    bank = json.loads((source / "question_bank.json").read_text(encoding="utf-8"))
    bank["questions"][-1]["approaches"][0]["solutions"][0]["language"] = "unsupported"
    (tmp_path / "question_bank.json").write_text(json.dumps(bank), encoding="utf-8")
    (tmp_path / "curriculum_tree.json").write_text((source / "curriculum_tree.json").read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(IntegrityError):
        with db.begin():
            seed_db(db, data_dir=tmp_path)
    assert all(count == 0 for count in counts(db).values())
