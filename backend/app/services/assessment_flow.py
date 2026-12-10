"""Database context for the frozen deterministic controller."""
from sqlalchemy import select

from app.adaptive.controller import QuestionCandidate, select_and_save_decision
from app.api.v1.common import approved_questions, concept_ids
from app.models import Attempt, Concept, LearnerMastery, Question, utcnow


def scoped_questions(db, assessment):
    query = approved_questions()
    if assessment.scope_type == "topic":
        query = query.where(Question.topic_id == assessment.target_topic_id)
    elif assessment.scope_type == "concept":
        query = query.where(Question.concept_id.in_(concept_ids(db, assessment.target_concept_id)))
    return db.scalars(query.order_by(Question.question_id)).all()


def choose_next(db, assessment, attempt=None, diagnosis=None):
    pool = scoped_questions(db, assessment)
    history = [{"question_id": q.question_id, "question_type": q.question_type}
               for q in db.scalars(select(Question).join(Attempt, Attempt.question_id == Question.question_id)
                   .where(Attempt.assessment_id == assessment.assessment_id)
                   .order_by(Attempt.attempt_number, Attempt.attempt_id))]
    scores = {m.concept_id: m.mastery_score for m in db.scalars(select(LearnerMastery)
              .where(LearnerMastery.user_id == assessment.user_id))}
    available = {q.concept_id for q in pool if not history or q.question_id != history[-1]["question_id"]}
    target = db.get(Question, attempt.question_id).concept_id if attempt else assessment.target_concept_id
    if target not in available:
        target = min(available, key=lambda cid: (scores.get(cid, .5), cid)) if available else target
    decision = select_and_save_decision(db, assessment.assessment_id, target_concept_id=target,
        questions=[QuestionCandidate(question_id=q.question_id, concept_id=q.concept_id,
            difficulty=q.difficulty, question_type=q.question_type) for q in pool],
        mastery_scores=scores, prerequisites={c.concept_id: c.prerequisite_ids_json
            for c in db.scalars(select(Concept))}, history=history, diagnosis=diagnosis,
        attempt_id=attempt.attempt_id if attempt else None)
    if decision.selected_question_id is None:
        assessment.status = "complete"
        assessment.completed_at = utcnow()
    else:
        assessment.status = "in_progress"
    return decision
