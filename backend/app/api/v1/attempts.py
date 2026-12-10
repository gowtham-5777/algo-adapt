import hashlib
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.v1.common import (decision_record, get_question, latest_decision, mastery_record,
                               owned, public_question, record)
from app.core.config import settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.llm.client import PROMPT_VERSION, get_llm_client
from app.llm.schemas import AnalysisResult, AnalysisTelemetry
from app.models import (AdaptiveDecision, Assessment, Attempt, AttemptAnalysis, EvaluationEvent,
                        Misconception, Question, QuestionApproach)
from app.services.analysis_validator import validate_analysis
from app.services.assessment_flow import choose_next
from app.services.mastery import recompute_and_save_mastery

router = APIRouter(prefix="/attempts")


class AttemptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    assessment_id: str
    question_id: str
    response_type: Literal["code", "coding", "mcq", "text", "short_answer", "explanation"]
    submitted_answer: str = Field(max_length=100000)
    reasoning_text: str | None = Field(None, max_length=20000)
    selected_language: Literal["python", "java", "cpp"] | None = None
    hint_level: int = Field(0, ge=0, le=100)
    solution_revealed: bool = False
    elapsed_seconds: float = Field(0, ge=0)
    idempotency_key: str = Field(min_length=1, max_length=200)


def stored_result(db, attempt):
    analysis = db.scalar(select(AttemptAnalysis).where(AttemptAnalysis.attempt_id == attempt.attempt_id))
    decision = db.scalar(select(AdaptiveDecision).where(AdaptiveDecision.attempt_id == attempt.attempt_id))
    assessment = db.get(Assessment, attempt.assessment_id)
    output = record(analysis, ("raw_response_json",))
    if analysis:
        output["reasoning_summary"] = analysis.raw_response_json.get("reasoning_summary", "")
        ids = [c["misconception_id"] for c in analysis.candidate_misconceptions_json]
        labels = dict(db.execute(select(Misconception.misconception_id, Misconception.label)
                                 .where(Misconception.misconception_id.in_(ids))).all())
        output["candidate_misconceptions_json"] = [
            c | {"label": labels.get(c["misconception_id"])}
            for c in analysis.candidate_misconceptions_json]
        output["candidate_misconceptions"] = output["candidate_misconceptions_json"]
    if analysis and assessment.mode == "control_static":
        output = {key: output[key] for key in (
            "correctness", "correctness_score", "latency_ms", "prompt_tokens", "completion_tokens")}
    result = {"attempt": record(attempt, ("idempotency_key",)), "analysis": output,
              "feedback_displayed": analysis.selected_feedback if analysis else None,
              "next_decision": decision_record(decision), "next_question": public_question(db,
                  db.get(Question, decision.selected_question_id)) if decision and decision.selected_question_id else None}
    if attempt.status != "complete":
        result.update(retryable=attempt.status == "analysis_failed",
                      fallback_message="Your submission is saved. Analysis is unavailable; please retry."
                      if attempt.status == "analysis_failed" else "Your submission is saved and awaiting analysis.")
    # Find this attempt's immutable delta, even after later attempts update mastery.
    for event in db.scalars(select(EvaluationEvent).where(EvaluationEvent.assessment_id == attempt.assessment_id,
                                                        EvaluationEvent.event_type == "attempt_completed")):
        if event.payload_json.get("attempt_id") == attempt.attempt_id:
            result["mastery_update"] = event.payload_json["mastery_update"]
            break
    return result


def analyze_attempt(db, attempt, llm):
    question = db.get(Question, attempt.question_id)
    assessment = db.get(Assessment, attempt.assessment_id)
    allowed = db.scalars(select(Misconception).where(
        (Misconception.concept_id == question.concept_id) |
        Misconception.misconception_id.in_(question.misconception_ids_json))).all()
    approaches = [record(a, ("id", "question_id")) for a in db.scalars(select(QuestionApproach)
        .where(QuestionApproach.question_id == question.question_id).order_by(QuestionApproach.approach_order))]
    try:
        raw = llm.analyze_response(
            question={"title": question.title, "statement": question.statement, "options": question.options_json,
                      "question_type": question.question_type},
            rubric=question.rubric_json | {"correct_option": question.correct_option}, approaches=approaches,
            learner_response={"response_type": attempt.response_type, "answer": attempt.submitted_answer,
                              "language": attempt.selected_language}, reasoning_text=attempt.reasoning_text,
            allowed_misconceptions=[{key: getattr(m, key) for key in (
                "misconception_id", "label", "definition", "evidence_required", "counter_evidence")} for m in allowed])
        validated = validate_analysis(raw, {m.misconception_id for m in allowed})
        telemetry = raw.telemetry if isinstance(raw, AnalysisResult) else AnalysisTelemetry()
    except Exception:
        # Provider and validation exceptions may contain learner text/secrets; never echo or log them.
        db.rollback()
        attempt = db.get(Attempt, attempt.attempt_id)
        attempt.status = "analysis_failed"
        db.commit()
        return stored_result(db, attempt)
    output = validated.output
    feedback = output.correctness.replace("_", " ").capitalize() + "." if assessment.mode == "control_static" else validated.feedback
    analysis = AttemptAnalysis(attempt_id=attempt.attempt_id, model_id=settings.llm_model,
        prompt_version=PROMPT_VERSION, correctness=output.correctness, correctness_score=output.correctness_score,
        detected_approach=output.detected_approach, evidence_json=[e.model_dump() for e in output.evidence],
        candidate_misconceptions_json=validated.candidates, rejected_misconception_ids_json=validated.rejected_ids,
        confidence=validated.confidence, insufficient_evidence=output.insufficient_evidence,
        targeted_feedback=output.targeted_misconception_feedback, neutral_feedback=output.neutral_corrective_feedback,
        selected_feedback=feedback, next_hint=output.next_hint, raw_response_json=output.model_dump(),
        validation_status="valid", **telemetry.model_dump())
    before = mastery_record(db, attempt.user_id, question.concept_id)
    db.add(analysis)
    db.flush()
    if not output.insufficient_evidence:
        recompute_and_save_mastery(db, attempt.user_id, question.concept_id)
    after = mastery_record(db, attempt.user_id, question.concept_id)
    decision = choose_next(db, assessment, attempt, diagnosis={"confidence": validated.confidence,
        "insufficient_evidence": output.insufficient_evidence,
        "misconception_ids": [c["misconception_id"] for c in validated.candidates if c["confidence"] >= .8]})
    attempt.status = "complete"
    db.add(EvaluationEvent(user_id=attempt.user_id, assessment_id=attempt.assessment_id,
        event_type="attempt_completed", payload_json=jsonable_encoder({"attempt_id": attempt.attempt_id,
            "mastery_update": {"before": before, "after": after}, "mode": assessment.mode,
            "reason_code": decision.selected_action, "policy_version": decision.policy_version})))
    db.commit()
    return stored_result(db, attempt)


@router.post("")
def submit(body: AttemptRequest, db: Session = Depends(get_db), user=Depends(get_current_user),
           llm=Depends(get_llm_client)):
    assessment = owned(db, Assessment, body.assessment_id, user)
    # Fixed-size user namespace respects the existing global unique constraint.
    key = hashlib.sha256((user.id + "\0" + body.idempotency_key).encode()).hexdigest()
    existing = db.scalar(select(Attempt).where(Attempt.user_id == user.id, Attempt.idempotency_key == key))
    if existing:
        if existing.assessment_id != body.assessment_id or existing.question_id != body.question_id:
            raise HTTPException(409, "Idempotency key is already used for another submission")
        return stored_result(db, existing)
    get_question(db, body.question_id)
    # Serialize session submissions on databases supporting row locks.
    db.execute(select(Assessment).where(Assessment.assessment_id == assessment.assessment_id).with_for_update())
    if db.scalar(select(Attempt).where(Attempt.assessment_id == assessment.assessment_id,
                                     Attempt.status != "complete")):
        raise HTTPException(409, "Finish or retry the pending attempt first")
    decision = latest_decision(db, assessment.assessment_id)
    if assessment.status != "in_progress" or not decision or decision.selected_question_id != body.question_id:
        raise HTTPException(409, "Submit the current assessment question")
    claimed = db.execute(update(Assessment).where(Assessment.assessment_id == assessment.assessment_id,
        Assessment.status == "in_progress").values(status="awaiting_analysis"))
    if claimed.rowcount != 1:
        db.rollback()
        existing = db.scalar(select(Attempt).where(Attempt.user_id == user.id, Attempt.idempotency_key == key))
        if existing:
            return stored_result(db, existing)
        raise HTTPException(409, "An assessment submission is already pending")
    number = db.scalar(select(func.count()).select_from(Attempt).where(Attempt.assessment_id == assessment.assessment_id)) + 1
    attempt = Attempt(**body.model_dump(exclude={"idempotency_key"}), user_id=user.id,
                      idempotency_key=key, attempt_number=number, status="received", execution_status="not_run")
    db.add(attempt)
    try:
        db.commit()  # Durable before any external LLM operation.
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(Attempt).where(Attempt.user_id == user.id, Attempt.idempotency_key == key))
        if existing:
            return stored_result(db, existing)
        raise HTTPException(409, "Submission conflict; retry the request") from None
    return analyze_attempt(db, attempt, llm)


@router.get("/{attempt_id}")
def detail(attempt_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return stored_result(db, owned(db, Attempt, attempt_id, user))


@router.post("/{attempt_id}/retry")
def retry(attempt_id: str, db: Session = Depends(get_db), user=Depends(get_current_user),
          llm=Depends(get_llm_client)):
    attempt = owned(db, Attempt, attempt_id, user)
    if attempt.status == "complete":
        return stored_result(db, attempt)
    claimed = db.execute(update(Attempt).where(Attempt.attempt_id == attempt_id,
        Attempt.status == "analysis_failed").values(status="received"))
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Only failed analyses can be retried")
    db.commit()
    return analyze_attempt(db, attempt, llm)
