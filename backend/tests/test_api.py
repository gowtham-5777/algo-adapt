"""Phase 2 integration acceptance tests. Never contact a live model."""
import copy
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from pydantic import SecretStr
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.llm.client import get_llm_client
from app.llm.schemas import AnalysisResult, AnalysisTelemetry
from app.main import app
from app.models import Attempt, AttemptAnalysis, Concept, EvaluationEvent, LearnerMastery, Misconception, Question
from scripts.seed_db import seed_db


def output(**changes):
    return dict(correctness="correct", correctness_score=1.0, detected_approach="Two Pointers O(n)",
        reasoning_summary="Reasoning follows the invariant.", evidence=[{
            "kind": "reasoning", "reference": "step 1", "observation": "Maintains invariant"}],
        misconception_candidates=[], insufficient_evidence=False,
        targeted_misconception_feedback="Check the boundary invariant.",
        neutral_corrective_feedback="Review the invariant at each step.", next_hint="Consider an empty input.") | changes


class FakeLLM:
    calls = 0

    def __init__(self, engine):
        self.engine = engine
        self.result = output()
        self.error = None
        self.last_payload = None

    def analyze_response(self, **payload):
        self.calls += 1
        self.last_payload = payload
        # A separate connection must see the saved submission before the call starts.
        with Session(self.engine) as db:
            assert db.scalar(select(Attempt).where(Attempt.status == "received")) is not None
        if self.error:
            raise self.error
        return copy.deepcopy(self.result)


@pytest.fixture
def api(db, monkeypatch):
    seed_db(db, approve_mvp=True)
    db.commit()
    monkeypatch.setattr(settings, "jwt_secret", SecretStr("test-only-signing-key-with-enough-entropy"))
    fake = FakeLLM(db.bind)
    def session():
        with Session(db.bind, expire_on_commit=False) as request_db:
            yield request_db
    app.dependency_overrides[get_db] = session
    app.dependency_overrides[get_llm_client] = lambda: fake
    with TestClient(app) as client:
        yield client, fake
    app.dependency_overrides.clear()


def register(client, email="alice@example.test"):
    response = client.post("/api/v1/auth/register", json={"email": email, "full_name": "Alice",
                                                         "password": "StrongPass123!"})
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def start(client, headers, **changes):
    response = client.post("/api/v1/assessments", headers=headers,
                           json={"scope_type": "diagnostic", "mode": "adaptive"} | changes)
    assert response.status_code == 201, response.text
    return response.json()


def submit(client, headers, session, **changes):
    return client.post("/api/v1/attempts", headers=headers, json={
        "assessment_id": session["assessment"]["assessment_id"],
        "question_id": session["current_question"]["question_id"],
        "response_type": "code", "submitted_answer": "print('never execute')",
        "selected_language": "python", "reasoning_text": "Maintain the invariant",
        "idempotency_key": "submission-1"} | changes)


def candidate(mid, confidence=.9, supporting=None):
    return {"misconception_id": mid, "confidence": confidence,
            "supporting_evidence": ["Boundary omitted"] if supporting is None else supporting,
            "counter_evidence": []}


def test_at01_auth_and_envelopes(api):
    client, fake = api
    headers = register(client)
    profile = client.get("/api/v1/me", headers=headers)
    assert profile.status_code == 200 and profile.json()["email"] == "alice@example.test"
    assert "password_hash" not in profile.text
    login = client.post("/api/v1/auth/login", json={"email": "ALICE@example.test", "password": "StrongPass123!"})
    assert login.status_code == 200 and login.json()["token_type"] == "bearer"
    assert client.post("/api/v1/auth/login", json={"email": "alice@example.test", "password": "bad"}).status_code == 401
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.post("/api/v1/auth/logout").json() == {"status": "logged_out"}
    bad = client.post("/api/v1/auth/register", json={"email": "bad", "password": "DO-NOT-ECHO"})
    assert set(bad.json()) == {"code", "message", "request_id", "field_errors"}
    assert "DO-NOT-ECHO" not in bad.text
    assert bad.headers["x-request-id"] == bad.json()["request_id"]
    expired = jwt.encode({"sub": profile.json()["id"], "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
                         settings.jwt_secret.get_secret_value(), algorithm="HS256")
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer " + expired}).status_code == 401
    assert fake.calls == 0


def test_at08_ownership_and_user_scoped_idempotency(api):
    client, fake = api
    alice, bob = register(client), register(client, "bob@example.test")
    session = start(client, alice)
    aid = session["assessment"]["assessment_id"]
    assert client.get(f"/api/v1/assessments/{aid}", headers=bob).status_code == 404
    assert submit(client, bob, session).status_code == 404
    result = submit(client, alice, session).json()
    tid = result["attempt"]["attempt_id"]
    assert client.get(f"/api/v1/attempts/{tid}", headers=bob).status_code == 404
    assert client.post(f"/api/v1/attempts/{tid}/retry", headers=bob).status_code == 404
    assert client.get("/api/v1/learners/me/history", headers=bob).json()["total"] == 0
    assert client.get("/api/v1/learners/me/progress", headers=bob).json()["summary"]["total_attempts"] == 0
    assert submit(client, bob, start(client, bob)).status_code == 200
    assert fake.calls == 2


def flatten(nodes):
    for node in nodes:
        yield node
        yield from flatten(node["concepts"])


def test_curriculum_questions_and_solutions(api, db, source_bank):
    client, fake = api
    topics = client.get("/api/v1/curriculum/tree").json()
    assert len(topics) == 16
    nodes = list(flatten([c for t in topics for c in t["concepts"]]))
    assert len(nodes) == 163
    assert sum(n["is_leaf"] for n in nodes) == 126
    question_count = len(source_bank["questions"])
    assert sum(n["question_count"] for n in nodes if n["parent_concept_id"] is None) == question_count
    assert all("mastery_score" not in n for n in nodes)
    headers = register(client)
    overlay = client.get("/api/v1/curriculum/tree", headers=headers).json()
    assert all(n["mastery_status"] == "not_assessed" for t in overlay for n in flatten(t["concepts"]))
    assert len(client.get("/api/v1/curriculum/topics").json()) == 16
    assert client.get(f'/api/v1/curriculum/topics/{topics[0]["topic_id"]}/concepts').status_code == 200
    page = client.get("/api/v1/questions?page_size=2").json()
    assert page["total"] == question_count and len(page["items"]) == 2
    question = page["items"][0]
    qid = question["question_id"]
    detail = client.get(f"/api/v1/questions/{qid}").json()
    assert "correct_option" not in detail and "solutions" not in detail and "rubric_json" not in detail
    assert all(not t["is_hidden"] for t in detail["test_cases"])
    assert detail["available_languages"] == ["python", "java", "cpp"]
    solutions = client.get(f"/api/v1/questions/{qid}/solutions").json()
    assert all({s["language"] for s in a["solutions"]} == {"python", "java", "cpp"} for a in solutions["approaches"])
    assert any(t["is_hidden"] for t in solutions["test_cases"])
    filtered = client.get("/api/v1/questions", params={"topic_id": question["topic_id"],
        "difficulty": question["difficulty"], "question_type": question["question_type"]}).json()
    assert all(q["topic_id"] == question["topic_id"] and q["difficulty"] == question["difficulty"] for q in filtered["items"])
    db.get(Question, qid).active = False
    db.commit()
    assert client.get(f"/api/v1/questions/{qid}").status_code == 404
    assert client.get(f"/api/v1/questions/{qid}/solutions").status_code == 404


def test_at03_at14_correct_loop_idempotency_history(api, db):
    client, fake = api
    headers = register(client)
    session = start(client, headers)
    response = submit(client, headers, session)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["attempt"]["status"] == "complete"
    assert result["attempt"]["execution_status"] == "not_run"
    assert result["mastery_update"]["after"]["mastery_score"] > .5
    assert result["mastery_update"]["before"]["status"] == "not_assessed"
    repeated = submit(client, headers, session)
    assert repeated.json() == result and fake.calls == 1
    assert db.scalar(select(func.count()).select_from(Attempt)) == 1
    assert db.scalar(select(func.count()).select_from(EvaluationEvent)) == 1
    assert client.get(f'/api/v1/attempts/{result["attempt"]["attempt_id"]}', headers=headers).json() == result
    assert "email" not in str(fake.last_payload) and "user_id" not in str(fake.last_payload)
    progress = client.get("/api/v1/learners/me/progress", headers=headers).json()
    assert progress["summary"] == {"total_attempts": 1, "accuracy": 1., "concepts_assessed": 1, "concepts_mastered": 0}
    history = client.get("/api/v1/learners/me/history", headers=headers).json()
    assert history["total"] == 1 and history["items"][0]["reason_codes"]
    tree = client.get("/api/v1/curriculum/tree", headers=headers).json()
    node = next(n for t in tree for n in flatten(t["concepts"]) if n["concept_id"] == session["current_question"]["concept_id"])
    assert node["eligible_attempts"] == 1 and node["mastery_score"] > .5
    current = client.get(f'/api/v1/assessments/{session["assessment"]["assessment_id"]}', headers=headers).json()
    assert current["attempt_count"] == 1 and current["current_question"] == result["next_question"]


@pytest.mark.parametrize("confidence,reason,targeted", [(.54,"PRACTICE_CONCEPT",False),
    (.55,"CLARIFY_REASONING",False), (.7999,"CLARIFY_REASONING",False), (.80,"REMEDIATE_MISCONCEPTION",True)])
def test_at04_confidence_thresholds(api, db, confidence, reason, targeted):
    client, fake = api
    headers = register(client)
    session = start(client, headers)
    q = db.get(Question, session["current_question"]["question_id"])
    fake.result = output(misconception_candidates=[candidate(q.misconception_ids_json[0], confidence)])
    result = submit(client, headers, session).json()
    assert result["next_decision"]["reason_code"] == reason
    assert (result["feedback_displayed"] == fake.result["targeted_misconception_feedback"]) == targeted
    if confidence < .55:
        assert result["analysis"]["candidate_misconceptions_json"] == []
    elif confidence < .8:
        assert "Please explain" in result["feedback_displayed"]


def test_at05_insufficient_preserves_existing_mastery(api, db):
    client, fake = api
    headers = register(client)
    first = start(client, headers)
    prior = submit(client, headers, first).json()["mastery_update"]["after"]
    session = start(client, headers, scope_type="concept", target_concept_id=first["current_question"]["concept_id"])
    q = db.get(Question, session["current_question"]["question_id"])
    fake.result = output(insufficient_evidence=True, misconception_candidates=[candidate(q.misconception_ids_json[0])])
    result = submit(client, headers, session, idempotency_key="insufficient").json()
    assert result["analysis"]["candidate_misconceptions_json"] == []
    assert result["mastery_update"]["before"] == result["mastery_update"]["after"] == prior
    assert result["next_decision"]["reason_code"] == "CLARIFY_REASONING"


def test_at06_unknown_and_unsupported_candidates(api, db, caplog):
    client, fake = api
    headers = register(client)
    session = start(client, headers)
    q = db.get(Question, session["current_question"]["question_id"])
    fake.result = output(misconception_candidates=[candidate("invented"), candidate(q.misconception_ids_json[0], supporting=[])])
    result = submit(client, headers, session).json()
    assert result["analysis"]["rejected_misconception_ids_json"] == ["invented"]
    assert result["analysis"]["candidate_misconceptions_json"] == []
    assert "Rejected 1 unknown misconception IDs" in caplog.text
    assert result["feedback_displayed"] == fake.result["neutral_corrective_feedback"]


@pytest.mark.parametrize("failure", ["timeout", "json", "schema"])
def test_at07_failure_retry_and_pending(api, db, failure):
    client, fake = api
    headers = register(client)
    session = start(client, headers)
    if failure == "timeout":
        fake.error = TimeoutError("secret-provider-details")
    else:
        fake.result = "{bad" if failure == "json" else output(correctness_score=2.)
    response = submit(client, headers, session)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["attempt"]["status"] == "analysis_failed" and result["retryable"]
    assert result["analysis"] is None and "secret-provider-details" not in response.text
    assert db.scalar(select(func.count()).select_from(LearnerMastery)) == 0
    assert db.scalar(select(func.count()).select_from(AttemptAnalysis)) == 0
    assert submit(client, headers, session).json() == result and fake.calls == 1
    assert submit(client, headers, session, idempotency_key="another").status_code == 409
    fake.error, fake.result = None, output()
    retried = client.post(f'/api/v1/attempts/{result["attempt"]["attempt_id"]}/retry', headers=headers)
    assert retried.status_code == 200 and retried.json()["attempt"]["status"] == "complete", retried.text
    assert db.scalar(select(func.count()).select_from(Attempt)) == 1 and fake.calls == 2
    client.post(f'/api/v1/attempts/{result["attempt"]["attempt_id"]}/retry', headers=headers)
    assert fake.calls == 2


def test_control_static_correctness_only(api, db):
    client, fake = api
    headers = register(client)
    session = start(client, headers, mode="control_static")
    q = db.get(Question, session["current_question"]["question_id"])
    fake.result = output(misconception_candidates=[candidate(q.misconception_ids_json[0])])
    result = submit(client, headers, session).json()
    assert result["next_decision"]["reason_code"] == "CONTROL_FIXED_NEXT"
    assert result["feedback_displayed"] == "Correct."
    assert result["analysis"] == {"correctness": "correct", "correctness_score": 1.,
                                  "latency_ms": None, "prompt_tokens": None, "completion_tokens": None}
    ids = list(db.scalars(select(Question.question_id).order_by(Question.question_id)))
    assert session["current_question"]["question_id"] == ids[0] and result["next_question"]["question_id"] == ids[1]
    assert client.get("/api/v1/learners/me/history", headers=headers).json()["items"][0]["candidate_misconceptions"] == []


def test_scope_validation_health_cors_and_empty_pool(api, db):
    client, fake = api
    headers = register(client)
    # Daily catalog batches may cover every leaf. Keep the empty-pool fixture
    # explicit rather than depending on a gap in the current source bank.
    template = db.scalar(select(Concept).where(Concept.is_leaf.is_(True)))
    empty = Concept(concept_id="CON-TEST-EMPTY", topic_id=template.topic_id,
                    name="Empty test concept", depth=1, display_order=999,
                    is_leaf=True, prerequisite_ids_json=[], status="active")
    db.add(empty)
    db.commit()
    response = client.post("/api/v1/assessments", headers=headers,
        json={"scope_type": "concept", "target_concept_id": empty.concept_id})
    assert response.status_code == 404 and response.json()["code"] == "NO_QUESTIONS_AVAILABLE"
    assert client.post("/api/v1/assessments", headers=headers, json={"scope_type": "topic"}).status_code == 422
    health = client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
    assert health.json() == {"status": "ok", "database": "connected", "llm_provider": "groq", "llm_model": "openai/gpt-oss-120b"}
    assert health.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert client.get("/api/v1/questions?page_size=101").status_code == 422


def test_revealed_solution_zero_weight_and_wrong_question(api, db):
    client, fake = api
    headers = register(client)
    session = start(client, headers)
    other = db.scalar(select(Question).where(Question.question_id != session["current_question"]["question_id"]))
    assert submit(client, headers, session, question_id=other.question_id).status_code == 409
    assert fake.calls == 0
    result = submit(client, headers, session, solution_revealed=True).json()
    assert result["mastery_update"]["after"]["effective_evidence"] == 0
    assert result["mastery_update"]["after"]["mastery_score"] == .5


@pytest.mark.parametrize("retry_failed", [False, True])
@pytest.mark.parametrize("mode", ["adaptive", "control_static"])
def test_attempt_telemetry_and_labels(api, db, retry_failed, mode):
    client, fake = api
    headers = register(client)
    session = start(client, headers, mode=mode)
    question = db.get(Question, session["current_question"]["question_id"])
    mid = question.misconception_ids_json[0]
    telemetry = AnalysisTelemetry(latency_ms=842, prompt_tokens=123, completion_tokens=45)
    fake.result = AnalysisResult(output(misconception_candidates=[candidate(mid)]), telemetry)
    if retry_failed:
        fake.error = TimeoutError()
        failed = submit(client, headers, session).json()
        assert failed["analysis"] is None
        fake.error = None
        response = client.post(f'/api/v1/attempts/{failed["attempt"]["attempt_id"]}/retry', headers=headers)
    else:
        response = submit(client, headers, session)
    assert response.status_code == 200
    result = response.json()
    tid = result["attempt"]["attempt_id"]
    stored = db.scalar(select(AttemptAnalysis).where(AttemptAnalysis.attempt_id == tid))
    for key, value in telemetry.model_dump().items():
        assert result["analysis"][key] == value == getattr(stored, key)
    if mode == "adaptive":
        candidates = result["analysis"]["candidate_misconceptions"]
        assert candidates == result["analysis"]["candidate_misconceptions_json"]
        assert candidates[0]["label"] == db.get(Misconception, mid).label
        assert candidates[0]["misconception_id"] == mid
    else:
        assert "candidate_misconceptions" not in result["analysis"]
        assert "next_hint" not in result["analysis"]
    assert client.get(f'/api/v1/attempts/{tid}', headers=headers).json() == result
    assert client.post(f'/api/v1/attempts/{tid}/retry', headers=headers).json() == result
    assert submit(client, headers, session).json() == result
    assert fake.calls == (2 if retry_failed else 1)
