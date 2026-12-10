"""Validate taxonomy membership and choose feedback without model discretion."""
import logging
from dataclasses import dataclass

from app.llm.schemas import AttemptAnalysisOutput

logger = logging.getLogger(__name__)
CLARIFY = "Please explain the key step in your reasoning so we can check this possible misconception."


@dataclass
class ValidatedAnalysis:
    output: AttemptAnalysisOutput
    candidates: list[dict]
    rejected_ids: list[str]
    confidence: float
    feedback: str


def validate_analysis(raw, allowed_ids):
    output = (AttemptAnalysisOutput.model_validate_json(raw) if isinstance(raw, str)
              else AttemptAnalysisOutput.model_validate(raw))
    rejected = sorted({c.misconception_id for c in output.misconception_candidates
                       if c.misconception_id not in allowed_ids})
    if rejected:
        # IDs themselves are untrusted text; persist them but never log model text or PII.
        logger.warning("Rejected %d unknown misconception IDs", len(rejected))
    candidates = sorted([c.model_dump() for c in output.misconception_candidates
                         if c.misconception_id in allowed_ids and c.confidence >= .55
                         and (c.confidence < .8 or any(s.strip() for s in c.supporting_evidence))],
                        key=lambda c: (-c["confidence"], c["misconception_id"]))
    unique = {}
    for c in candidates:
        c["status"] = "high_confidence_candidate" if c["confidence"] >= .8 else "possible_misconception"
        unique.setdefault(c["misconception_id"], c)
    candidates = list(unique.values())
    if output.insufficient_evidence:
        candidates = []
    confidence = candidates[0]["confidence"] if candidates else 0.0
    feedback = output.neutral_corrective_feedback
    if confidence >= .80:
        feedback = output.targeted_misconception_feedback
    elif confidence >= .55:
        feedback += "\n\n" + CLARIFY
    return ValidatedAnalysis(output, candidates, rejected, confidence, feedback)
