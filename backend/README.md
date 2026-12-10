# AlgoAdapt backend — Phases 1 and 2

Run from the repository root on Windows with the existing Python 3.13 environment:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe backend/scripts/seed_db.py --approve-mvp
.\.venv\Scripts\python.exe backend/scripts/seed_db.py --approve-mvp
.\.venv\Scripts\python.exe -m pytest -c backend/pytest.ini backend/tests -q
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

Configuration comes from the repository root `.env`: `DATABASE_URL`,
`LLM_PROVIDER=groq`, `LLM_MODEL=openai/gpt-oss-120b`, `GROQ_API_KEY`, and
`JWT_SECRET`. Secrets are masked by the settings model. Relative SQLite paths
resolve against the repository root, even when commands run inside `backend/`.
For PostgreSQL with the installed psycopg 3 driver, use a
`postgresql+psycopg://...` database URL. The schema uses portable SQLAlchemy
types and migration operations. PostgreSQL runtime integration requires a
separate PostgreSQL instance.

The importer upserts source-owned fields in a single transaction. It never
deletes catalog or learner rows. Source records absent from a later batch
remain in the database; retire questions using `active=false` in the source.
Approach and test-case list positions are persistent slots. Solutions use
their parent approach and language as identity. Append new children or edit
existing slots; keep slot ordering stable between batches. UUID5 child IDs
and relational uniqueness constraints prevent duplicates across reimports.
Source `review_status` is preserved unless `--approve-mvp` is supplied, which
promotes only `synthetic_unreviewed` statuses. This demo approval does not
execute or validate reference solutions. Demo credentials are
`demo@algoadapt.dev` / `DemoPass123!`; existing learner records and password
hashes are preserved.

`compute_concept_mastery` accepts validated `MasteryAttempt` objects or
dictionaries in chronological order. Invalid analyses and insufficient
evidence are excluded before taking the latest ten attempts. Revealing a
solution gives zero weight but still counts as an eligible attempt.
`recompute_and_save_mastery` loads evidence in a deterministic order and
flushes its result; the caller owns the transaction.

**Specification limitation:** with the mandated prior, decay, and latest-ten
window, the maximum effective evidence is `1.2 * sum(0.9**i for i in range(10))`
(about 7.816). Even perfect answers yield a mastery score of about 0.831,
below the 0.85 candidate threshold. The formula is preserved exactly; higher
band classification is tested independently. Changing this requires a policy
decision, not a silent formula adjustment.

`select_next_question` accepts an explicitly scoped question pool, chronological
history, concept mastery scores, prerequisites, and a validated diagnosis.
Only active, approved questions are considered. Adaptive selection targets
the current concept or an available unmet prerequisite, then applies the
specified weighted ranking. Its docstring defines each normalized component.
No candidate or an immediate-repeat-only pool produces a null selection.
Static control visits each eligible question once in question-ID order.
Unknown misconception IDs are rejected and logged; low confidence or
insufficient evidence never assigns a misconception. `select_and_save_decision`
rechecks candidates against stored questions and persists the reason and
policy version, including when the pool is exhausted. The caller supplies
assessment scope and evidence; it owns the transaction.

## Phase 2 REST API

Start the API from the repository root after migration and seeding:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
.\.venv\Scripts\python.exe -m pytest backend/tests -v
```

Interactive API documentation is at `/api/v1/docs`, with the OpenAPI contract
at `/api/v1/openapi.json`. All routes, including health and documentation,
live under `/api/v1`. The application never creates or changes tables at startup.
Set a nonempty `JWT_SECRET` before registering or logging in. Tokens expire in
24 hours; logout is stateless and clients must discard their token.
`FRONTEND_ORIGINS` accepts comma-separated origins in addition to the two
local Vite origins (`http://localhost:5173` and `http://127.0.0.1:5173`).

The public curriculum tree is an ordered array of topics. Each topic and
concept nests descendants under `concepts`; question counts include approved,
active descendants. An optional bearer token adds personal mastery overlays.
Question listing and learner history use `page` (starting at 1) and `page_size`
(1–100), returning `{items, total, page, page_size}`. Public questions omit
answer keys, rubrics, solutions, and hidden tests. Calling the separate
`/questions/{question_id}/solutions` route is an explicit reveal action;
clients must submit `solution_revealed=true` after revealing a solution.

Register/login return `{access_token, token_type, user}`. Assessment creation
returns `{assessment, current_question, decision}`. Submit only the current
question; a session accepts one pending attempt at a time. Use a fresh
`idempotency_key` for each submission, reusing it when retrying the same HTTP
request. Keys are internally hashed with a user namespace to fit the existing
schema's global unique constraint. Repeated submissions return the stored
analysis, mastery delta, and next decision without another LLM operation.

Attempts commit `status=received` and `execution_status=not_run` before analysis.
The assessment is `awaiting_analysis` while a submission is pending. Provider
or validation failures return HTTP 200 with `analysis=null`, `retryable=true`,
and a safe fallback message, preserving the attempt as `analysis_failed`.
`POST /attempts/{attempt_id}/retry` claims that same row for reanalysis. Successful
completion atomically saves analysis, mastery, the next decision, and an
evaluation event. A null next question marks the assessment complete.

The single Groq adapter uses strict structured output and a 30-second timeout.
It makes at most three transport attempts (initial call plus two retries),
including malformed-output retries, with SDK retries disabled to prevent
multiplication. Its dependency can be overridden using `get_llm_client`.
Tests use a fake analysis dependency and an in-memory HTTP transport; no test
contacts a live LLM. Learner code is never executed.

Taxonomy validation discards and records unknown IDs. Feedback and adaptive
interventions use validated confidence and supporting evidence; insufficient
evidence leaves mastery unchanged. Control sessions expose correctness-only
analysis and feedback, use fixed question-ID order, and suppress misconception
details in learner history/progress. API errors consistently return
`{code, message, request_id, field_errors}` without validation inputs or traces.

Tests cover SQLite integration. Live Groq availability and PostgreSQL runtime
behavior require separate environment-specific verification.
