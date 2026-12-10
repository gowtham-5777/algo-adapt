from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.common import decision_record, latest_decision, owned, public_question, record
from app.core.security import get_current_user
from app.db.session import get_db
from app.models import Assessment, Attempt, Concept, Question, Topic
from app.services.assessment_flow import choose_next, scoped_questions

router = APIRouter(prefix="/assessments")


class AssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["adaptive", "control_static"] = "adaptive"
    scope_type: Literal["diagnostic", "topic", "concept"]
    target_topic_id: str | None = None
    target_concept_id: str | None = None

    @model_validator(mode="after")
    def scope_valid(self):
        if self.scope_type == "diagnostic" and (self.target_topic_id or self.target_concept_id):
            raise ValueError("Diagnostic scope must not specify a target")
        if self.scope_type == "topic" and (not self.target_topic_id or self.target_concept_id):
            raise ValueError("Topic scope requires only target_topic_id")
        if self.scope_type == "concept" and not self.target_concept_id:
            raise ValueError("Concept scope requires target_concept_id")
        return self


@router.post("", status_code=201)
def create(body: AssessmentRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if body.target_topic_id and db.get(Topic, body.target_topic_id) is None:
        raise HTTPException(404, "Topic not found")
    if body.target_concept_id:
        concept = db.get(Concept, body.target_concept_id)
        if concept is None:
            raise HTTPException(404, "Concept not found")
        if body.target_topic_id and concept.topic_id != body.target_topic_id:
            raise HTTPException(422, "Concept does not belong to topic")
    assessment = Assessment(user_id=user.id, **body.model_dump())
    if not scoped_questions(db, assessment):
        raise HTTPException(404, {"code": "NO_QUESTIONS_AVAILABLE",
                                  "message": "No approved active questions are available in this scope"})
    db.add(assessment)
    db.flush()
    decision = choose_next(db, assessment)
    db.commit()
    return {"assessment": record(assessment), "current_question": public_question(db,
        db.get(Question, decision.selected_question_id)), "decision": decision_record(decision)}


@router.get("/{assessment_id}")
def detail(assessment_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    assessment = owned(db, Assessment, assessment_id, user)
    decision = latest_decision(db, assessment_id)
    return {"assessment": record(assessment), "attempt_count": db.scalar(select(func.count())
        .select_from(Attempt).where(Attempt.assessment_id == assessment_id)),
        "current_question": public_question(db, db.get(Question, decision.selected_question_id))
            if decision and decision.selected_question_id else None,
        "decision": decision_record(decision)}
