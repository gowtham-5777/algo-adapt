import pytest
from sqlalchemy import select

from app.adaptive.controller import POLICY_VERSION, select_and_save_decision, select_next_question
from app.models import Assessment, Question, User
from scripts.seed_db import seed_db


def question(qid="q1", **kw):
    return dict(question_id=qid, concept_id="c1", difficulty="medium", question_type="coding") | kw


def choose(questions=None, **kw):
    return select_next_question(questions or [question()], target_concept_id="c1", **kw)


@pytest.mark.parametrize("score,reason", [(.2,"PRACTICE_CONCEPT"),(.4,"PRACTICE_CONCEPT"),(.6999,"PRACTICE_CONCEPT"),(.7,"TRANSFER_PRACTICE"),(.8499,"TRANSFER_PRACTICE"),(.85,"CHALLENGE_REVIEW")])
def test_mastery_bands(score, reason):
    assert choose(mastery_scores={"c1": score}).reason_code == reason


def test_remediation_selects_matching_question():
    result = choose([question("a"), question("b", misconception_ids=["m1"])],
        diagnosis={"confidence": .8, "misconception_ids": ["m1"]}, known_misconception_ids=["m1"])
    assert result.reason_code == "REMEDIATE_MISCONCEPTION"
    assert result.selected_question_id == "b"
    assert result.misconception_ids == ("m1",)


@pytest.mark.parametrize("confidence", [.55, .79, .7999])
def test_medium_confidence(confidence):
    result = choose(diagnosis={"confidence": confidence, "misconception_ids": ["m"]}, known_misconception_ids=["m"])
    assert result.reason_code == "CLARIFY_REASONING" and not result.misconception_ids


@pytest.mark.parametrize("diagnosis,reason", [
    ({"confidence": .54, "misconception_ids": ["m"]}, "PRACTICE_CONCEPT"),
    ({"confidence": .99, "misconception_ids": ["m"], "insufficient_evidence": True}, "CLARIFY_REASONING"),
    ({"confidence": .99, "misconception_ids": ["m"], "validation_status": "invalid"}, "CLARIFY_REASONING"),
])
def test_abstention(diagnosis, reason):
    result = choose(diagnosis=diagnosis, known_misconception_ids=["m"])
    assert result.reason_code == reason and result.misconception_ids == ()


def test_unknown_misconception_rejected_and_logged(caplog):
    with pytest.raises(ValueError, match="Unknown misconception"):
        choose(diagnosis={"confidence": .9, "misconception_ids": ["invented"]})
    assert "Rejected 1 unknown misconception IDs" in caplog.text


def test_prerequisite_revisit():
    result = choose([question(), question("prereq", concept_id="c0")],
        mastery_scores={"c1": .2}, prerequisites={"c1": ["c0"]})
    assert (result.reason_code, result.selected_question_id, result.target_concept_id) == ("REVISIT_PREREQUISITE", "prereq", "c0")
    assert choose(mastery_scores={"c1": .2}, prerequisites={"c1": ["unavailable"]}).reason_code == "PRACTICE_CONCEPT"


def test_duplicate_avoidance_and_exhaustion():
    history = [{"question_id": "q1", "question_type": "coding"}]
    assert choose([question(), question("q2")], history=history).selected_question_id == "q2"
    assert choose(history=history).selected_question_id is None


def test_deterministic_ties_and_approval():
    pool = [question("z"), question("a"), question("0", review_status="synthetic_unreviewed"), question("1", active=False)]
    assert choose(pool).selected_question_id == "a"
    assert choose(list(reversed(pool))).selected_question_id == "a"


def test_exact_ranking_and_diversity():
    result = choose([question("a"), question("b", question_type="mcq")], history=[{"question_id":"old", "question_type":"coding"}])
    assert result.selected_question_id == "b"
    assert result.score_breakdown == {"concept_need": .5, "difficulty_fit": 1., "pattern_diversity": 1., "recency_novelty": 1., "total": pytest.approx(.775)}
    assert result.policy_version == POLICY_VERSION


def test_control_static_order_and_exhaustion():
    pool = [question("b"), question("a")]
    result = choose(pool, mode="control_static", diagnosis={"confidence": .99, "misconception_ids": ["ignored"]})
    assert result.selected_question_id == "a" and result.reason_code == "CONTROL_FIXED_NEXT"
    history = [{"question_id":"a", "question_type":"coding"}]
    assert choose(pool, mode="control_static", history=history).selected_question_id == "b"
    history.append({"question_id":"b", "question_type":"coding"})
    assert choose(pool, mode="control_static", history=history).selected_question_id is None


def test_decision_persistence(db):
    seed_db(db, approve_mvp=True)
    user = db.scalar(select(User))
    q = db.scalar(select(Question).order_by(Question.question_id))
    assessment = Assessment(user_id=user.id, scope_type="diagnostic", mode="control_static")
    db.add(assessment)
    db.flush()
    row = select_and_save_decision(db, assessment.assessment_id, target_concept_id=q.concept_id,
        questions=[question(q.question_id, concept_id=q.concept_id)])
    assert row.selected_question_id == q.question_id
    assert row.reason_codes_json == ["CONTROL_FIXED_NEXT"]
    assert row.policy_version == POLICY_VERSION
    assert row.user_id == user.id
