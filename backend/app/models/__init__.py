"""Permanent, portable relational schema. JSON stores structured source fields."""
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, Float, ForeignKey, Integer,
    JSON, String, Text, UniqueConstraint,
)

from app.db.session import Base


def new_id():
    return str(uuid4())


def utcnow():
    return datetime.now(timezone.utc)


def pk():
    return Column(String(200), primary_key=True, default=new_id)


def timestamp():
    return Column(DateTime(timezone=True), nullable=False, default=utcnow)


class User(Base):
    __tablename__ = "users"
    id = pk()
    email = Column(String(320), unique=True, nullable=False)
    full_name = Column(String(200), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="learner")
    created_at = timestamp()


class Licence(Base):
    __tablename__ = "licences"
    licence_id = pk()
    spdx_or_name = Column(String(200), nullable=False)
    version = Column(String(100), nullable=False)
    source_url = Column(Text, nullable=False)
    redistribution_allowed = Column(Boolean, nullable=False)
    conditions = Column(Text, nullable=False)
    review_status = Column(String(40), nullable=False)


class DatasetSource(Base):
    __tablename__ = "dataset_sources"
    source_id = pk()
    dataset_name = Column(Text, nullable=False)
    source_url = Column(Text, nullable=False)
    version = Column(String(100), nullable=False)
    source_record_id = Column(Text, nullable=False)
    licence_id = Column(ForeignKey("licences.licence_id"), nullable=False)
    attribution_text = Column(Text, nullable=False)
    checksum = Column(String(200), nullable=False)
    import_date = Column(DateTime(timezone=True), nullable=False)


class Topic(Base):
    __tablename__ = "topics"
    topic_id = pk()
    name = Column(String(200), nullable=False)
    color_hex = Column(String(7), nullable=False)
    display_order = Column(Integer, nullable=False)
    prerequisite_topic_ids_json = Column(JSON, nullable=False, default=list)
    status = Column(String(40), nullable=False)


class Concept(Base):
    __tablename__ = "concepts"
    concept_id = pk()
    topic_id = Column(ForeignKey("topics.topic_id"), nullable=False, index=True)
    parent_concept_id = Column(ForeignKey("concepts.concept_id"), index=True)
    name = Column(String(200), nullable=False)
    depth = Column(Integer, nullable=False)
    display_order = Column(Integer, nullable=False)
    is_leaf = Column(Boolean, nullable=False)
    prerequisite_ids_json = Column(JSON, nullable=False, default=list)
    status = Column(String(40), nullable=False)
    __table_args__ = (CheckConstraint("depth >= 0", name="nonnegative_depth"),)


class Misconception(Base):
    __tablename__ = "misconceptions"
    misconception_id = pk()
    concept_id = Column(ForeignKey("concepts.concept_id"), nullable=False, index=True)
    topic_id = Column(ForeignKey("topics.topic_id"), nullable=False)
    label = Column(String(200), nullable=False)
    definition = Column(Text, nullable=False)
    evidence_required = Column(Text, nullable=False)
    counter_evidence = Column(Text, nullable=False)
    status = Column(String(40), nullable=False)


class Question(Base):
    __tablename__ = "questions"
    question_id = pk()
    topic_id = Column(ForeignKey("topics.topic_id"), nullable=False, index=True)
    concept_id = Column(ForeignKey("concepts.concept_id"), nullable=False, index=True)
    concept_path = Column(Text, nullable=False)
    question_type = Column(String(40), nullable=False)
    difficulty = Column(String(10), nullable=False)
    title = Column(Text, nullable=False)
    statement = Column(Text, nullable=False)
    options_json = Column(JSON, nullable=False, default=list)
    correct_option = Column(String(100))
    rubric_json = Column(JSON, nullable=False, default=dict)
    misconception_ids_json = Column(JSON, nullable=False, default=list)
    source_id = Column(ForeignKey("dataset_sources.source_id"), nullable=False)
    source_record_id = Column(Text, nullable=False)
    licence_id = Column(ForeignKey("licences.licence_id"), nullable=False)
    review_status = Column(String(40), nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    created_at = timestamp()
    __table_args__ = (CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name="difficulty"),)


class QuestionApproach(Base):
    __tablename__ = "question_approaches"
    id = pk()
    question_id = Column(ForeignKey("questions.question_id"), nullable=False, index=True)
    approach_order = Column(Integer, nullable=False)
    approach_name = Column(Text, nullable=False)
    intuition = Column(Text, nullable=False)
    time_complexity = Column(Text, nullable=False)
    space_complexity = Column(Text, nullable=False)
    __table_args__ = (UniqueConstraint("question_id", "approach_order"),)


class QuestionSolution(Base):
    __tablename__ = "question_solutions"
    id = pk()
    approach_id = Column(ForeignKey("question_approaches.id"), nullable=False, index=True)
    language = Column(String(10), nullable=False)
    code = Column(Text, nullable=False)
    validation_status = Column(String(40), nullable=False)
    __table_args__ = (UniqueConstraint("approach_id", "language"),
                      CheckConstraint("language IN ('python', 'java', 'cpp')", name="language"))


class QuestionTestCase(Base):
    __tablename__ = "question_test_cases"
    id = pk()
    question_id = Column(ForeignKey("questions.question_id"), nullable=False, index=True)
    input_data = Column(JSON, nullable=False)
    expected_output = Column(JSON, nullable=False)
    edge_case_tag = Column(String(100), nullable=False)
    is_hidden = Column(Boolean, nullable=False)
    validation_status = Column(String(40), nullable=False)


class Assessment(Base):
    __tablename__ = "assessments"
    assessment_id = pk()
    user_id = Column(ForeignKey("users.id"), nullable=False, index=True)
    mode = Column(String(30), nullable=False, default="adaptive")
    scope_type = Column(String(30), nullable=False)
    target_topic_id = Column(ForeignKey("topics.topic_id"))
    target_concept_id = Column(ForeignKey("concepts.concept_id"))
    status = Column(String(40), nullable=False, default="in_progress")
    started_at = timestamp()
    completed_at = Column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("mode IN ('adaptive', 'control_static')", name="mode"),
        CheckConstraint("scope_type IN ('diagnostic', 'topic', 'concept')", name="scope_type"),
    )


class Attempt(Base):
    __tablename__ = "attempts"
    attempt_id = pk()
    assessment_id = Column(ForeignKey("assessments.assessment_id"), nullable=False, index=True)
    user_id = Column(ForeignKey("users.id"), nullable=False, index=True)
    question_id = Column(ForeignKey("questions.question_id"), nullable=False, index=True)
    idempotency_key = Column(String(200), nullable=False, unique=True)
    attempt_number = Column(Integer, nullable=False)
    response_type = Column(String(40), nullable=False)
    submitted_answer = Column(Text, nullable=False)
    reasoning_text = Column(Text)
    selected_language = Column(String(10))
    hint_level = Column(Integer, nullable=False, default=0)
    solution_revealed = Column(Boolean, nullable=False, default=False)
    elapsed_seconds = Column(Float)
    execution_status = Column(String(30), nullable=False, default="not_run")
    status = Column(String(40), nullable=False, default="received")
    submitted_at = timestamp()
    __table_args__ = (
        CheckConstraint("execution_status = 'not_run'", name="never_execute"),
        CheckConstraint("hint_level >= 0", name="hint_level"),
        CheckConstraint("attempt_number >= 1", name="attempt_number"),
        CheckConstraint("elapsed_seconds >= 0", name="elapsed_seconds"),
        CheckConstraint("selected_language IN ('python', 'java', 'cpp')", name="language"),
    )


class AttemptAnalysis(Base):
    __tablename__ = "attempt_analyses"
    analysis_id = pk()
    attempt_id = Column(ForeignKey("attempts.attempt_id"), nullable=False, unique=True)
    model_id = Column(String(100), nullable=False)
    prompt_version = Column(String(100), nullable=False)
    correctness = Column(String(40), nullable=False)
    correctness_score = Column(Float, nullable=False)
    detected_approach = Column(Text)
    evidence_json = Column(JSON, nullable=False, default=list)
    candidate_misconceptions_json = Column(JSON, nullable=False, default=list)
    rejected_misconception_ids_json = Column(JSON, nullable=False, default=list)
    confidence = Column(Float, nullable=False)
    insufficient_evidence = Column(Boolean, nullable=False)
    targeted_feedback = Column(Text)
    neutral_feedback = Column(Text)
    selected_feedback = Column(Text)
    next_hint = Column(Text)
    raw_response_json = Column(JSON, nullable=False, default=dict)
    validation_status = Column(String(40), nullable=False)
    latency_ms = Column(Integer)
    prompt_tokens = Column(Integer)
    completion_tokens = Column(Integer)
    created_at = timestamp()
    __table_args__ = (
        CheckConstraint("correctness_score BETWEEN 0 AND 1", name="score"),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence"),
    )


class LearnerMastery(Base):
    __tablename__ = "learner_mastery"
    user_id = Column(ForeignKey("users.id"), primary_key=True)
    concept_id = Column(ForeignKey("concepts.concept_id"), primary_key=True)
    alpha = Column(Float, nullable=False, default=2.0)
    beta = Column(Float, nullable=False, default=2.0)
    mastery_score = Column(Float, nullable=False, default=0.5)
    effective_evidence = Column(Float, nullable=False, default=0.0)
    eligible_attempts = Column(Integer, nullable=False, default=0)
    status = Column(String(40), nullable=False, default="not_assessed")
    algorithm_version = Column(String(100), nullable=False)
    updated_at = timestamp()
    __table_args__ = (CheckConstraint("alpha > 0 AND beta > 0", name="positive_parameters"),
                      CheckConstraint("mastery_score BETWEEN 0 AND 1", name="score"))


class AdaptiveDecision(Base):
    __tablename__ = "adaptive_decisions"
    decision_id = pk()
    attempt_id = Column(ForeignKey("attempts.attempt_id"))
    assessment_id = Column(ForeignKey("assessments.assessment_id"), nullable=False, index=True)
    user_id = Column(ForeignKey("users.id"), nullable=False)
    target_concept_id = Column(ForeignKey("concepts.concept_id"))
    selected_action = Column(String(40), nullable=False)
    selected_question_id = Column(ForeignKey("questions.question_id"))
    reason_codes_json = Column(JSON, nullable=False)
    score_breakdown_json = Column(JSON, nullable=False, default=dict)
    policy_version = Column(String(100), nullable=False)
    created_at = timestamp()


class EvaluationEvent(Base):
    __tablename__ = "evaluation_events"
    event_id = pk()
    user_id = Column(ForeignKey("users.id"), nullable=False, index=True)
    assessment_id = Column(ForeignKey("assessments.assessment_id"))
    event_type = Column(String(100), nullable=False)
    payload_json = Column(JSON, nullable=False, default=dict)
    created_at = timestamp()
