from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models import Assessment, Attempt, AttemptAnalysis, Question, User
from app.services.mastery import (
    MasteryAttempt, attempt_weight, compute_concept_mastery, mastery_band,
    recompute_and_save_mastery,
)
from scripts.seed_db import seed_db


def evidence(**kw):
    return dict(correctness_score=1., difficulty="medium", question_type="coding") | kw


def test_cold_start():
    result = compute_concept_mastery([])
    assert (result.alpha, result.beta, result.mastery_score, result.effective_evidence, result.status) == (2, 2, .5, 0, "not_assessed")


def test_exact_math():
    result = compute_concept_mastery([evidence(difficulty="easy", correctness_score=.25),
                                     evidence(difficulty="hard", correctness_score=.75)])
    assert result.alpha == pytest.approx(2 + .8 * .9 * .25 + 1.2 * .75)
    assert result.beta == pytest.approx(2 + .8 * .9 * .75 + 1.2 * .25)
    assert result.effective_evidence == pytest.approx(.8 * .9 + 1.2)
    assert result.mastery_score == pytest.approx(result.alpha / (result.alpha + result.beta))


@pytest.mark.parametrize("hints,factor", [(0, 1), (1, .85), (2, .7), (5, .7)])
def test_hint_penalty(hints, factor):
    result = compute_concept_mastery([evidence(hint_level=hints)])
    assert result.alpha == pytest.approx(2 + factor)
    assert result.effective_evidence == factor


def test_solution_revealed():
    result = compute_concept_mastery([evidence(solution_revealed=True)])
    assert result.effective_evidence == 0
    assert result.mastery_score == .5
    assert result.eligible_attempts == 1


def test_exclusion_before_window_and_decay():
    result = compute_concept_mastery([evidence()] + [evidence(insufficient_evidence=True)] * 12 +
                                     [dict(validation_status="invalid", correctness_score=None)] * 12)
    assert result == compute_concept_mastery([evidence()])
    assert compute_concept_mastery([evidence(insufficient_evidence=True)]).status == "not_assessed"
    assert compute_concept_mastery([evidence(correctness_score=0)] * 5 + [evidence()] * 10) == compute_concept_mastery([evidence()] * 10)


def test_weight_cap(monkeypatch):
    assert attempt_weight("hard", 0, False, 0) == 1.2
    monkeypatch.setitem(__import__("app.services.mastery", fromlist=["DIFFICULTY_WEIGHTS"]).DIFFICULTY_WEIGHTS, "hard", 5.)
    assert attempt_weight("hard", 0, False, 0) == 1.2


@pytest.mark.parametrize("score,expected", [(.3999,"needs_support"),(.4,"developing"),(.6999,"developing"),(.7,"proficient"),(.8499,"proficient"),(.85,"mastery_candidate")])
def test_band_boundaries(score, expected):
    assert mastery_band(score, 4, [MasteryAttempt(**evidence())] * 5) == expected


def test_candidate_vs_mastered_and_gates():
    attempts = [MasteryAttempt(**evidence())] * 5
    assert mastery_band(.85, 4, attempts) == "mastery_candidate"
    diverse = attempts[:-1] + [MasteryAttempt(**evidence(question_type="mcq"))]
    assert mastery_band(.85, 4, diverse) == "mastered"
    assert mastery_band(.85, 3.99, diverse) == "proficient"
    assert mastery_band(.85, 4, diverse[:4]) == "proficient"
    diverse[-1] = MasteryAttempt(**evidence(question_type="mcq", correctness_score=.79))
    assert mastery_band(.85, 4, diverse) == "mastery_candidate"


def test_upper_bound_is_below_mastery_threshold():
    result = compute_concept_mastery([evidence(difficulty="hard")] * 10)
    maximum_evidence = 1.2 * (1 - .9 ** 10) / (1 - .9)
    assert result.mastery_score == pytest.approx((2 + maximum_evidence) / (4 + maximum_evidence))
    assert result.mastery_score < .85
    assert result.status == "proficient"


def test_db_recompute_filters_orders_and_upserts(db):
    seed_db(db)
    user = db.scalar(select(User))
    question = db.scalar(select(Question).order_by(Question.question_id))
    assessment = Assessment(user_id=user.id, scope_type="diagnostic")
    db.add(assessment)
    db.flush()
    pure = []
    for i in range(14):
        attempt = Attempt(user_id=user.id, assessment_id=assessment.assessment_id,
            question_id=question.question_id, idempotency_key=str(i), attempt_number=i+1,
            response_type="code", submitted_answer="pass", hint_level=i % 3,
            submitted_at=datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i))
        db.add(attempt)
        db.flush()
        score = float(i % 2)
        insufficient = i == 12
        valid = "invalid" if i == 13 else "valid"
        db.add(AttemptAnalysis(attempt_id=attempt.attempt_id, model_id="openai/gpt-oss-120b",
            prompt_version="v1", correctness="correct" if score else "incorrect",
            correctness_score=score, confidence=.9, insufficient_evidence=insufficient,
            validation_status=valid))
        pure.append(evidence(difficulty=question.difficulty, question_type=question.question_type,
            correctness_score=score, hint_level=i % 3, insufficient_evidence=insufficient,
            validation_status=valid))
    db.flush()
    expected = compute_concept_mastery(pure)
    saved = recompute_and_save_mastery(db, user.id, question.concept_id)
    assert saved.alpha == pytest.approx(expected.alpha)
    assert saved.beta == pytest.approx(expected.beta)
    assert saved.eligible_attempts == 10
    assert saved is recompute_and_save_mastery(db, user.id, question.concept_id)
