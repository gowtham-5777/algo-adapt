# AlgoAdapt — Engineering Rules for Coding Agents (v2 Final Architecture)

## Core Design Goal
The Database Schema, FastAPI Backend, and React Frontend must be finalized and frozen by Dec 15. Future daily batches of generated questions (scaling toward 10 questions per leaf across 126 leaves) MUST load into the existing database via an idempotent upsert script (`backend/scripts/seed_db.py`) without altering schema or wiping learner data.

## Non-Negotiable Architecture Rules
1. **Single LLM Only:** Use exactly ONE configured LLM (`LLM_PROVIDER=groq`, `LLM_MODEL=openai/gpt-oss-120b`) inside a single provider-neutral adapter (`backend/app/llm/client.py`) using the `openai` Python SDK with `base_url="https://api.groq.com/openai/v1"`. Never add a second model, embeddings, RAG, or multi-agent framework.
2. **Structured Outputs & Secrets:** Load `GROQ_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL`, `DATABASE_URL`, and `JWT_SECRET` from `.env` server-side only. Use `response_format={"type": "json_schema", "json_schema": {"name": "...", "strict": True, "schema": ...}}` and `extra_body={"reasoning_effort": "low"}`. Apply timeouts and bounded retries (`max_retries=3`). Never expose keys to frontend or logs.
3. **LLM Reasons, Python Decides:** The LLM NEVER directly writes `learner_mastery`, invents database IDs, or selects the next question. Pydantic validates every field; unknown misconception IDs MUST be rejected and logged.
4. **Single LLM Call per Attempt:** `ANALYZE_RESPONSE` returns structured diagnosis + `targeted_misconception_feedback` + `neutral_corrective_feedback` + `next_hint` + `detected_approach` in ONE call. Python selects which feedback to display using validated confidence thresholds (`>= 0.80` high-confidence candidate; `0.55–0.79` possible misconception / diagnostic follow-up; `< 0.55` or `insufficient_evidence=true` abstains with NO misconception ID assigned).
5. **Hierarchical Curriculum & Multi-Language Question Bank:**
   - Source files: `data/processed/algo_adapt/curriculum_tree.json` (16 topics, 163 hierarchical concepts, 126 leaves) and `data/processed/algo_adapt/question_bank.json` (multi-approach questions with Python/Java/C++ solutions, test cases, and misconceptions).
   - `concepts` table is self-referencing (`parent_concept_id`, `depth`, `is_leaf`, `display_order`, `prerequisite_ids_json`).
   - Each question has linked `question_approaches` -> `question_solutions` (`python`, `java`, `cpp`, `validation_status`) and `question_test_cases` (`input_data`, `expected_output`, `edge_case_tag`, `is_hidden`).
   - `backend/scripts/seed_db.py` MUST be idempotent (upsert by primary key) and NEVER delete existing `users`, `assessments`, `attempts`, or `learner_mastery`.
6. **Deterministic Beta-Bernoulli Mastery (`backend/app/services/mastery.py`):**
   - Prior: `alpha_0 = 2.0`, `beta_0 = 2.0`.
   - Difficulty weight `d_i`: easy=0.8, medium=1.0, hard=1.2.
   - Hint factor `h_i`: 0 hints=1.0, 1 hint=0.85, 2+ hints=0.70, solution_revealed=0.0.
   - Recency weight `r_i`: `0.90 ** (k - i)` over latest 10 eligible attempts per concept.
   - Weight `w_i = min(1.2, d_i * h_i * r_i)`.
   - `alpha = 2.0 + sum(w_i * s_i)`, `beta = 2.0 + sum(w_i * (1 - s_i))`, `mastery_score = alpha / (alpha + beta)`, `N_eff = sum(w_i)`.
   - Exclude attempts with `insufficient_evidence=true` or invalid LLM output from mastery updates.
   - Bands: `<0.40` needs_support; `0.40–0.69` developing; `0.70–0.84` proficient; `>=0.85` AND `N_eff >= 4.0` AND `>=5` eligible attempts = `mastery_candidate` (`mastered` only if `>=2` question types and last 2 eligible scores `>=0.8`). Unassessed concepts remain `not_assessed`.
7. **Deterministic Adaptive Controller (`backend/app/adaptive/controller.py`):**
   - Rank eligible approved questions using `0.45*concept_need + 0.25*difficulty_fit + 0.20*pattern_diversity + 0.10*recency_novelty`, deterministic tie-break by `question_id`.
   - Support `assessment.mode` = `"adaptive"` OR `"control_static"` (fixed-order questions, correctness-only feedback) for baseline evaluation.
   - Always persist `reason_code` (`REMEDIATE_MISCONCEPTION`, `CLARIFY_REASONING`, `REVISIT_PREREQUISITE`, `PRACTICE_CONCEPT`, `TRANSFER_PRACTICE`, `INCREASE_DIFFICULTY`, `CHALLENGE_REVIEW`, `CONTROL_FIXED_NEXT`) and `policy_version`.
8. **Safety, Auth & Persistence:**
   - NEVER execute learner-submitted code on the server. Mark `execution_status = "not_run"`.
   - Persist every attempt (`status="received"`) with `idempotency_key` BEFORE calling the LLM.
   - Hash passwords with `bcrypt` directly (`bcrypt.hashpw` / `bcrypt.checkpw`), NOT `passlib`.
   - All REST endpoints live under `/api/v1/...`.
   - Use SQLAlchemy 2.0 + Alembic; SQLite (`sqlite:///./algoadapt.db`) locally, PostgreSQL-compatible column types for deployment.