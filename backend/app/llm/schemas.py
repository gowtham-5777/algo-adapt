from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class AnalysisTelemetry(StrictModel):
    latency_ms: int | None = Field(None, ge=0)
    prompt_tokens: int | None = Field(None, ge=0)
    completion_tokens: int | None = Field(None, ge=0)


class AnalysisResult(dict):
    """Keep provider telemetry separate from the model-authored JSON contract."""

    def __init__(self, output: dict, telemetry: AnalysisTelemetry):
        super().__init__(output)
        self.telemetry = telemetry


class Evidence(StrictModel):
    kind: str
    reference: str
    observation: str


class MisconceptionCandidate(StrictModel):
    misconception_id: str
    confidence: float = Field(ge=0, le=1)
    supporting_evidence: list[str]
    counter_evidence: list[str]


class AttemptAnalysisOutput(StrictModel):
    correctness: Literal["correct", "partially_correct", "incorrect", "uncertain"]
    correctness_score: float = Field(ge=0, le=1)
    detected_approach: str
    reasoning_summary: str
    evidence: list[Evidence]
    misconception_candidates: list[MisconceptionCandidate]
    insufficient_evidence: bool
    targeted_misconception_feedback: str
    neutral_corrective_feedback: str
    next_hint: str
