"""Deterministic Beta-Bernoulli v1; input is oldest-to-newest evidence."""
from dataclasses import asdict, dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.models import Attempt, AttemptAnalysis, LearnerMastery, Question, utcnow

ALGORITHM_VERSION = "beta-bernoulli-v1"
DIFFICULTY_WEIGHTS = {"easy": 0.8, "medium": 1.0, "hard": 1.2}


class MasteryAttempt(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    correctness_score: float = Field(ge=0, le=1)
    difficulty: Literal["easy", "medium", "hard"]
    question_type: str
    hint_level: int = Field(default=0, ge=0)
    solution_revealed: bool = False
    insufficient_evidence: bool = False
    validation_status: str = "valid"


@dataclass(frozen=True)
class MasteryResult:
    alpha: float
    beta: float
    mastery_score: float
    effective_evidence: float
    eligible_attempts: int
    status: str
    algorithm_version: str = ALGORITHM_VERSION


def mastery_band(score, effective_evidence, attempts):
    if not attempts:
        return "not_assessed"
    if score < 0.40:
        return "needs_support"
    if score < 0.70:
        return "developing"
    if score >= 0.85 and effective_evidence >= 4.0 and len(attempts) >= 5:
        if len({a.question_type for a in attempts}) >= 2 and all(a.correctness_score >= 0.8 for a in attempts[-2:]):
            return "mastered"
        return "mastery_candidate"
    return "proficient"


def attempt_weight(difficulty, hint_level, solution_revealed, age):
    hint_factor = 0.0 if solution_revealed else (1.0 if hint_level == 0 else 0.85 if hint_level == 1 else 0.70)
    return min(1.2, DIFFICULTY_WEIGHTS[difficulty] * hint_factor * 0.90 ** age)


def compute_concept_mastery(attempts):
    """Accept MasteryAttempt objects or dictionaries, ordered chronologically.

    Invalid/insufficient analyses are filtered before choosing the latest ten.
    Revealed solutions remain eligible with zero evidence weight.
    """
    eligible = []
    for attempt in attempts:
        if isinstance(attempt, dict):
            if attempt.get("insufficient_evidence") or attempt.get("validation_status", "valid") != "valid":
                continue
            attempt = MasteryAttempt.model_validate(attempt)
        if not attempt.insufficient_evidence and attempt.validation_status == "valid":
            eligible.append(attempt)
    eligible = eligible[-10:]
    alpha, beta, evidence = 2.0, 2.0, 0.0
    for i, attempt in enumerate(eligible):
        weight = attempt_weight(attempt.difficulty, attempt.hint_level, attempt.solution_revealed, len(eligible) - 1 - i)
        alpha += weight * attempt.correctness_score
        beta += weight * (1 - attempt.correctness_score)
        evidence += weight
    score = alpha / (alpha + beta)
    return MasteryResult(alpha, beta, score, evidence, len(eligible), mastery_band(score, evidence, eligible))


def recompute_and_save_mastery(db, user_id, concept_id):
    """Flush within the caller's transaction; do not commit unrelated changes."""
    rows = db.execute(
        select(Attempt, AttemptAnalysis, Question)
        .join(AttemptAnalysis, AttemptAnalysis.attempt_id == Attempt.attempt_id)
        .join(Question, Question.question_id == Attempt.question_id)
        .where(Attempt.user_id == user_id, Question.concept_id == concept_id,
               AttemptAnalysis.validation_status == "valid",
               AttemptAnalysis.insufficient_evidence.is_(False))
        .order_by(Attempt.submitted_at.desc(), Attempt.attempt_number.desc(), Attempt.attempt_id.desc())
        .limit(10)
    ).all()
    result = compute_concept_mastery([
        MasteryAttempt(correctness_score=analysis.correctness_score, difficulty=question.difficulty,
                       question_type=question.question_type, hint_level=attempt.hint_level,
                       solution_revealed=attempt.solution_revealed)
        for attempt, analysis, question in reversed(rows)
    ])
    row = db.get(LearnerMastery, (user_id, concept_id))
    if row is None:
        row = LearnerMastery(user_id=user_id, concept_id=concept_id)
        db.add(row)
    for key, value in asdict(result).items():
        setattr(row, key, value)
    row.updated_at = utcnow()
    db.flush()
    return row
