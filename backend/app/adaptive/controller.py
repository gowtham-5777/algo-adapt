"""Deterministic selection over a caller-supplied, scope-eligible catalog."""
import logging
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.models import AdaptiveDecision, Assessment, Attempt, Question, Misconception

POLICY_VERSION = "adaptive-v1"
logger = logging.getLogger(__name__)


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class QuestionCandidate(InputModel):
    question_id: str
    concept_id: str
    difficulty: Literal["easy", "medium", "hard"]
    question_type: str
    review_status: str = "approved"
    active: bool = True
    misconception_ids: list[str] = Field(default_factory=list)


class Diagnosis(InputModel):
    confidence: float = Field(default=0, ge=0, le=1)
    insufficient_evidence: bool = False
    validation_status: str = "valid"
    misconception_ids: list[str] = Field(default_factory=list)


class HistoryItem(InputModel):
    question_id: str
    question_type: str


@dataclass(frozen=True)
class Selection:
    selected_question_id: str | None
    target_concept_id: str | None
    reason_code: str
    score_breakdown: dict = field(default_factory=dict)
    misconception_ids: tuple[str, ...] = ()
    policy_version: str = POLICY_VERSION


def select_next_question(questions, *, target_concept_id, mastery_scores=None,
                         prerequisites=None, history=(), diagnosis=None,
                         known_misconception_ids=(), mode="adaptive"):
    """History is oldest first. Missing mastery uses the unassessed prior 0.5.

    Difficulty target: easy below .40, medium below .70, hard otherwise.
    Fit is 1 / .5 / 0 for a distance of 0 / 1 / 2 difficulty levels.
    Diversity is 1 minus type frequency in the last ten questions. Novelty is
    1 for unseen questions; otherwise distance since last appearance / 10.
    Prerequisites below .70 (including unassessed) are unmet.
    An empty or duplicate-only pool returns no question, never an immediate repeat.
    """
    if mode not in ("adaptive", "control_static"):
        raise ValueError("Unknown assessment mode")
    questions = [q if isinstance(q, QuestionCandidate) else QuestionCandidate.model_validate(q) for q in questions]
    history = [h if isinstance(h, HistoryItem) else HistoryItem.model_validate(h) for h in history]
    if len({q.question_id for q in questions}) != len(questions):
        raise ValueError("Duplicate question IDs")
    mastery_scores = dict(mastery_scores or {})
    for score in mastery_scores.values():
        if not 0 <= score <= 1:
            raise ValueError("Invalid mastery score")
    prerequisites = prerequisites or {}
    pool = [q for q in questions if q.active and q.review_status == "approved"]
    if mode == "control_static":
        seen = {h.question_id for h in history}
        pool = sorted((q for q in pool if q.question_id not in seen), key=lambda q: q.question_id)
        q = pool[0] if pool else None
        return Selection(q.question_id if q else None, q.concept_id if q else target_concept_id, "CONTROL_FIXED_NEXT")

    diagnosis = diagnosis if isinstance(diagnosis, Diagnosis) else Diagnosis.model_validate(diagnosis or {})
    unknown = set(diagnosis.misconception_ids) - set(known_misconception_ids)
    if unknown:
        logger.warning("Rejected %d unknown misconception IDs", len(unknown))
        raise ValueError("Unknown misconception IDs")
    if history:
        pool = [q for q in pool if q.question_id != history[-1].question_id]
    score = mastery_scores.get(target_concept_id, 0.5)
    assigned = ()
    target = target_concept_id
    if diagnosis.insufficient_evidence or diagnosis.validation_status != "valid":
        reason = "CLARIFY_REASONING"
    elif diagnosis.confidence >= 0.80 and diagnosis.misconception_ids:
        reason = "REMEDIATE_MISCONCEPTION"
        assigned = tuple(sorted(set(diagnosis.misconception_ids)))
    elif 0.55 <= diagnosis.confidence < 0.80:
        reason = "CLARIFY_REASONING"
    elif score < 0.40:
        unmet = sorted(p for p in prerequisites.get(target, []) if mastery_scores.get(p, 0.5) < 0.70)
        available = {q.concept_id for q in pool}
        revisit = next((p for p in unmet if p in available), None)
        if revisit:
            target, reason = revisit, "REVISIT_PREREQUISITE"
        else:
            reason = "PRACTICE_CONCEPT"
    elif score < 0.70:
        reason = "PRACTICE_CONCEPT"
    elif score < 0.85:
        reason = "TRANSFER_PRACTICE"
    else:
        reason = "CHALLENGE_REVIEW"
    pool = [q for q in pool if q.concept_id == target]
    if assigned:
        matched = [q for q in pool if set(q.misconception_ids) & set(assigned)]
        if matched:
            pool = matched
    recent = history[-10:]
    levels = {"easy": 0, "medium": 1, "hard": 2}
    ranked = []
    for q in pool:
        mastery = mastery_scores.get(q.concept_id, 0.5)
        desired = 0 if mastery < 0.40 else 1 if mastery < 0.70 else 2
        positions = [i for i, h in enumerate(recent) if h.question_id == q.question_id]
        breakdown = {
            "concept_need": 1 - mastery,
            "difficulty_fit": 1 - abs(levels[q.difficulty] - desired) / 2,
            "pattern_diversity": 1 - sum(h.question_type == q.question_type for h in recent) / max(1, len(recent)),
            "recency_novelty": (len(recent) - 1 - positions[-1]) / 10 if positions else 1.0,
        }
        breakdown["total"] = sum(breakdown[key] * weight for key, weight in
                                 [("concept_need", .45), ("difficulty_fit", .25), ("pattern_diversity", .20), ("recency_novelty", .10)])
        ranked.append((q, breakdown))
    ranked.sort(key=lambda pair: (-pair[1]["total"], pair[0].question_id))
    if not ranked:
        return Selection(None, target, reason, misconception_ids=assigned)
    chosen, breakdown = ranked[0]
    return Selection(chosen.question_id, target, reason, breakdown, assigned)


def select_and_save_decision(db, assessment_id, *, target_concept_id, questions,
                             mastery_scores=None, prerequisites=None, history=(),
                             diagnosis=None, attempt_id=None):
    """Persist every selection (including exhaustion) in the caller transaction.

    The caller supplies curriculum scope; approval and candidate identities are
    rechecked against the database. The pure selector never accepts LLM IDs as
    question choices.
    """
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise ValueError("Unknown assessment")
    if attempt_id:
        attempt = db.get(Attempt, attempt_id)
        if attempt is None or attempt.assessment_id != assessment_id or attempt.user_id != assessment.user_id:
            raise ValueError("Attempt does not belong to assessment")
    candidates = [q if isinstance(q, QuestionCandidate) else QuestionCandidate.model_validate(q) for q in questions]
    ids = [q.question_id for q in candidates]
    stored = db.scalars(select(Question).where(Question.question_id.in_(ids))).all()
    if len(stored) != len(set(ids)):
        raise ValueError("Unknown candidate question")
    candidates = [QuestionCandidate(question_id=q.question_id, concept_id=q.concept_id,
                    difficulty=q.difficulty, question_type=q.question_type,
                    review_status=q.review_status, active=q.active,
                    misconception_ids=q.misconception_ids_json) for q in stored]
    result = select_next_question(candidates, target_concept_id=target_concept_id,
        mastery_scores=mastery_scores, prerequisites=prerequisites, history=history,
        diagnosis=diagnosis, mode=assessment.mode,
        known_misconception_ids=db.scalars(select(Misconception.misconception_id)).all())
    row = AdaptiveDecision(attempt_id=attempt_id, assessment_id=assessment_id,
        user_id=assessment.user_id, target_concept_id=result.target_concept_id,
        selected_action=result.reason_code, selected_question_id=result.selected_question_id,
        reason_codes_json=[result.reason_code], score_breakdown_json=result.score_breakdown,
        policy_version=result.policy_version)
    db.add(row)
    db.flush()
    return row
