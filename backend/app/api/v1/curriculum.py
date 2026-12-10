from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.common import approved_questions, record
from app.core.security import get_optional_user
from app.db.session import get_db
from app.models import Concept, LearnerMastery, Topic

router = APIRouter(prefix="/curriculum")


@router.get("/topics")
def topics(db: Session = Depends(get_db)):
    return [record(t) for t in db.scalars(select(Topic).order_by(Topic.display_order, Topic.topic_id))]


@router.get("/tree")
def tree(db: Session = Depends(get_db), user=Depends(get_optional_user)):
    concepts = db.scalars(select(Concept).order_by(Concept.display_order, Concept.concept_id)).all()
    counts = {}
    for q in db.scalars(approved_questions()):
        counts[q.concept_id] = counts.get(q.concept_id, 0) + 1
    mastery = {m.concept_id: m for m in db.scalars(select(LearnerMastery).where(
        LearnerMastery.user_id == user.id))} if user else {}
    children = {}
    for c in concepts:
        children.setdefault(c.parent_concept_id, []).append(c)

    def node(c, color):
        nested = [node(child, color) for child in children.get(c.concept_id, [])]
        result = record(c) | {"color_hex": color, "concepts": nested,
            "question_count": counts.get(c.concept_id, 0) + sum(n["question_count"] for n in nested)}
        if user:
            m = mastery.get(c.concept_id)
            result.update(mastery_score=m.mastery_score if m else .5,
                          mastery_status=m.status if m else "not_assessed",
                          eligible_attempts=m.eligible_attempts if m else 0)
        return result

    return [record(t) | {"concepts": [node(c, t.color_hex) for c in children.get(None, [])
                                    if c.topic_id == t.topic_id]}
            for t in db.scalars(select(Topic).order_by(Topic.display_order, Topic.topic_id))]


@router.get("/topics/{topic_id}/concepts")
def topic_concepts(topic_id: str, db: Session = Depends(get_db), user=Depends(get_optional_user)):
    topic = next((t for t in tree(db, user) if t["topic_id"] == topic_id), None)
    if topic is None:
        raise HTTPException(404, "Topic not found")
    return topic["concepts"]
