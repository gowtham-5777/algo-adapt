from typing import Literal
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.common import approved_questions, concept_ids, get_question, public_question, record
from app.db.session import get_db
from app.models import Question, QuestionApproach, QuestionSolution, QuestionTestCase

router = APIRouter(prefix="/questions")


@router.get("")
def questions(topic_id: str | None = None, concept_id: str | None = None,
              difficulty: Literal["easy", "medium", "hard"] | None = None,
              question_type: str | None = None, page: int = Query(1, ge=1),
              page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    query = approved_questions()
    if topic_id:
        query = query.where(Question.topic_id == topic_id)
    if concept_id:
        query = query.where(Question.concept_id.in_(concept_ids(db, concept_id)))
    if difficulty:
        query = query.where(Question.difficulty == difficulty)
    if question_type:
        query = query.where(Question.question_type == question_type)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Question.question_id).offset((page - 1) * page_size).limit(page_size))
    return {"items": [public_question(db, q) for q in rows], "total": total,
            "page": page, "page_size": page_size}


@router.get("/{question_id}")
def detail(question_id: str, db: Session = Depends(get_db)):
    return public_question(db, get_question(db, question_id))


@router.get("/{question_id}/solutions")
def solutions(question_id: str, db: Session = Depends(get_db)):
    # Explicitly requesting this endpoint is the reveal-solution action.
    get_question(db, question_id)
    approaches = []
    for a in db.scalars(select(QuestionApproach).where(QuestionApproach.question_id == question_id)
                        .order_by(QuestionApproach.approach_order)):
        approaches.append(record(a) | {"solutions": [record(s) for s in db.scalars(
            select(QuestionSolution).where(QuestionSolution.approach_id == a.id).order_by(QuestionSolution.language))]})
    return {"question_id": question_id, "approaches": approaches, "test_cases": [record(t)
        for t in db.scalars(select(QuestionTestCase).where(QuestionTestCase.question_id == question_id)
                            .order_by(QuestionTestCase.id))]}
