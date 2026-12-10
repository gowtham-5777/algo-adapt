from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.common import approved_questions, record
from app.core.security import get_current_user
from app.db.session import get_db
from app.models import AdaptiveDecision, Assessment, Attempt, AttemptAnalysis, Concept, LearnerMastery, Question, Topic

router = APIRouter(prefix="/learners/me")


@router.get("/progress")
def progress(db: Session = Depends(get_db), user=Depends(get_current_user)):
    mastery = db.scalars(select(LearnerMastery).where(LearnerMastery.user_id == user.id)
                        .order_by(LearnerMastery.concept_id)).all()
    concepts = {c.concept_id: c for c in db.scalars(select(Concept))}
    analyses = db.execute(select(AttemptAnalysis, Question, Assessment.mode).join(
        Attempt, Attempt.attempt_id == AttemptAnalysis.attempt_id).join(
        Question, Question.question_id == Attempt.question_id).join(
        Assessment, Assessment.assessment_id == Attempt.assessment_id).where(Attempt.user_id == user.id)).all()
    eligible = [(a, q) for a, q, mode in analyses if not a.insufficient_evidence and a.validation_status == "valid"]
    recurring = {}
    for a, q, mode in analyses:
        if mode == "control_static":
            continue
        for c in a.candidate_misconceptions_json:
            entry = recurring.setdefault(c["misconception_id"], {"misconception_id": c["misconception_id"], "count": 0, "evidence": []})
            entry["count"] += 1
            entry["evidence"].extend(c["supporting_evidence"])
    topic_rollups = []
    for t in db.scalars(select(Topic).order_by(Topic.display_order, Topic.topic_id)):
        rows = [m for m in mastery if concepts[m.concept_id].topic_id == t.topic_id and m.eligible_attempts]
        scores = [a.correctness_score for a, q in eligible if q.topic_id == t.topic_id]
        topic_rollups.append({"topic_id": t.topic_id, "name": t.name,
            "concepts_assessed": len(rows), "concepts_mastered": sum(m.status == "mastered" for m in rows),
            "mastery_score": sum(m.mastery_score for m in rows) / len(rows) if rows else None,
            "accuracy": sum(scores) / len(scores) if scores else None})
    scores = {m.concept_id: m.mastery_score for m in mastery}
    available = {q.concept_id for q in db.scalars(approved_questions())}
    recommended = min(available, key=lambda cid: (scores.get(cid, .5), cid)) if available else None
    return {"summary": {"total_attempts": db.scalar(select(func.count()).select_from(Attempt).where(Attempt.user_id == user.id)),
        "accuracy": sum(a.correctness_score for a, q in eligible) / len(eligible) if eligible else None,
        "concepts_assessed": sum(m.eligible_attempts > 0 for m in mastery),
        "concepts_mastered": sum(m.status == "mastered" for m in mastery)},
        "topics": topic_rollups, "concepts": [record(m) for m in mastery],
        "recurring_candidate_misconceptions": sorted(recurring.values(), key=lambda c: (-c["count"], c["misconception_id"])),
        "recommendation": {"concept_id": recommended, "topic_id": concepts[recommended].topic_id} if recommended else None}


@router.get("/history")
def history(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
            db: Session = Depends(get_db), user=Depends(get_current_user)):
    query = select(Attempt).where(Attempt.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = []
    for attempt in db.scalars(query.order_by(Attempt.submitted_at.desc(), Attempt.attempt_id.desc())
                              .offset((page - 1) * page_size).limit(page_size)):
        q = db.get(Question, attempt.question_id)
        a = db.scalar(select(AttemptAnalysis).where(AttemptAnalysis.attempt_id == attempt.attempt_id))
        d = db.scalar(select(AdaptiveDecision).where(AdaptiveDecision.attempt_id == attempt.attempt_id))
        m = db.get(LearnerMastery, (user.id, q.concept_id))
        control = db.get(Assessment, attempt.assessment_id).mode == "control_static"
        items.append(record(attempt, ("idempotency_key",)) | {"question_title": q.title,
            "concept_path": q.concept_path, "correctness": a.correctness if a else None,
            "candidate_misconceptions": a.candidate_misconceptions_json if a and not control else [],
            "mastery_status": m.status if m else "not_assessed", "reason_codes": d.reason_codes_json if d else []})
    return {"items": items, "total": total, "page": page, "page_size": page_size}
