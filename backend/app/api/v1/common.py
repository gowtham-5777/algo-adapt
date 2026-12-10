from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select

from app.models import (AdaptiveDecision, Concept, LearnerMastery, Question,
                        QuestionApproach, QuestionSolution, QuestionTestCase)


def record(row, exclude=()):
    if row is None:
        return None
    values = {c.name: getattr(row, c.name) for c in row.__table__.columns if c.name not in exclude}
    # SQLite drops timezone information; use the same UTC wire format on first response and replay.
    return {key: (value.replace(tzinfo=timezone.utc) if isinstance(value, datetime) and value.tzinfo is None
                  else value) for key, value in values.items()}


def owned(db, model, key, user):
    row = db.get(model, key)
    if row is None or row.user_id != user.id:
        raise HTTPException(404, "Resource not found")
    return row


def approved_questions():
    return select(Question).where(Question.active.is_(True), Question.review_status == "approved")


def get_question(db, question_id):
    q = db.scalar(approved_questions().where(Question.question_id == question_id))
    if q is None:
        raise HTTPException(404, "Question not found")
    return q


def concept_ids(db, root):
    concepts = db.scalars(select(Concept)).all()
    found = {root}
    while True:
        children = {c.concept_id for c in concepts if c.parent_concept_id in found}
        if children <= found:
            return found
        found |= children


def public_question(db, q):
    if q is None:
        return None
    result = {key: getattr(q, key) for key in (
        "question_id", "topic_id", "concept_id", "concept_path", "question_type",
        "difficulty", "title", "statement")}
    result["options"] = q.options_json
    result["test_cases"] = [record(t, ("question_id",)) for t in db.scalars(
        select(QuestionTestCase).where(QuestionTestCase.question_id == q.question_id,
                                    QuestionTestCase.is_hidden.is_(False)).order_by(QuestionTestCase.id))]
    languages = set(db.scalars(select(QuestionSolution.language).join(
        QuestionApproach, QuestionApproach.id == QuestionSolution.approach_id).where(
        QuestionApproach.question_id == q.question_id)))
    result["available_languages"] = [l for l in ("python", "java", "cpp") if l in languages]
    return result


def latest_decision(db, assessment_id):
    return db.scalar(select(AdaptiveDecision).where(AdaptiveDecision.assessment_id == assessment_id)
                     .order_by(AdaptiveDecision.created_at.desc(), AdaptiveDecision.decision_id.desc()))


def decision_record(row):
    return record(row) | {"reason_code": row.selected_action} if row else None


def mastery_record(db, user_id, concept_id):
    row = db.get(LearnerMastery, (user_id, concept_id))
    return record(row) if row else {"concept_id": concept_id, "mastery_score": .5,
        "status": "not_assessed", "eligible_attempts": 0, "effective_evidence": 0.0}
