# AlgoAdapt backend — Phase 1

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

This phase supplies persistence and deterministic services. HTTP endpoints,
LLM calls, and feedback rendering are not included. A future attempt handler
must commit `status=received` and its unique idempotency key before calling
the single LLM adapter, and the control-mode feedback renderer must show only
correctness. Learner code is never executed; the database constrains attempt
`execution_status` to `not_run`.
