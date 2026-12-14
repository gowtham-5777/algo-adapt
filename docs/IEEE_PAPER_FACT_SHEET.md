# AlgoAdapt — IEEE Paper Fact Sheet

Repository inspection: 14 December 2026. Evidence describes the checked-out implementation and stored reports, not a certification of architectural freeze or deployment uptime. Paths below are repository-relative citations; JSON keys identify results precisely. All available files listed in `data/reports/evaluation_results.json: provenance.source_sha256` matched their recorded hashes during inspection. The older 42-question description in `README.md` is superseded by the actual bank.

## 1. Paper Metadata & Contributions

Working title: **AlgoAdapt: Misconception-Aware Adaptive Assessment for Data Structures and Algorithms**. Repository project title: “Misconception-Aware Large Language Model-Based Adaptive Assessment and Personalized Learning for Data Structures and Algorithms (DSA).” Team: S. Mani Gowtham Reddy, Y. Varun Tej Reddy, Y. Sreshta Reddy; B. V. Raju Institute of Technology, Department of Artificial Intelligence & Data Science; guide: Mrs. Krishna Prasanna. Author order, guide authorship, conference, and submission metadata require author confirmation. Source: `README.md`.

- A single structured LLM analysis produces correctness, misconception candidates, both feedback variants, approach identification, and a hint; deterministic validation controls feedback and downstream actions. Sources: `backend/app/llm/client.py`, `backend/app/llm/schemas.py`, `backend/app/services/analysis_validator.py`.
- A reproducible, recency-, difficulty-, and hint-weighted Beta evidence estimator separates insufficient evidence from eligible assessment evidence. Source: `backend/app/services/mastery.py`.
- A deterministic adaptive selector supports a fixed-order control arm and persists action reasons, score components, and policy versions. Sources: `backend/app/adaptive/controller.py`, `backend/app/api/v1/attempts.py`.
- A hierarchical multilingual catalog supports additive, idempotent ingestion without deleting learner history, with reproducible integrity, simulation, validator, and separately tracked external/synthetic evaluation workflows. Sources: `backend/scripts/seed_db.py`, `backend/app/models/__init__.py`, `scripts/run_offline_eval.py`, `scripts/offline_eval_tracks.py`.

These are implemented technical contributions, not claims of novelty priority or experimentally demonstrated learning gains.

## 2. System Architecture & Tech Stack

Layers: React UI → authenticated FastAPI REST services → structured analysis adapter/validator → deterministic mastery and selection services → SQLAlchemy persistence. Frontend dependencies declare React `^19.3.1`, Vite `^8.4.0`, Tailwind `^4.3.5`, React Router, React Flow, and Monaco. Backend uses FastAPI/Uvicorn, Pydantic, SQLAlchemy `>=2.0`, Alembic, psycopg, bcrypt, and python-jose. These are declared dependencies, not all exact installed versions. Evaluation provenance records Python 3.13.3, OpenAI SDK 3.66.0, Pydantic 2.14.4, SQLAlchemy 2.1.10. Sources: `frontend/package.json`, `backend/requirements.txt`, `data/reports/evaluation_results.json: provenance`.

**16 database tables**, not the requested 15 (counted from `backend/app/models/__init__.py`, including `evaluation_events`):

| Table | Role/key relationships |
|---|---|
| `users` | Learner identity, password hash, role |
| `licences` | Source licensing and review metadata |
| `dataset_sources` | Attribution, checksum, record provenance; licence FK |
| `topics` | Ordered topics and topic prerequisites |
| `concepts` | Topic FK; self-referencing parent, depth, leaf flag, order, prerequisite-ID JSON |
| `misconceptions` | Concept/topic FKs; definition, required evidence, counter-evidence |
| `questions` | Topic/concept/source/licence FKs; rubric, difficulty, type, approval/activity |
| `question_approaches` | Question FK; ordered approaches and complexities |
| `question_solutions` | Approach FK; unique approach/language; code and validation status |
| `question_test_cases` | Question FK; JSON inputs/outputs, edge tag, hidden flag, validation status |
| `assessments` | User FK; adaptive/control mode, diagnostic/topic/concept scope |
| `attempts` | User/assessment/question FKs; unique idempotency key, received status, nonexecution |
| `attempt_analyses` | Unique attempt FK; validated diagnosis, feedback, rejected IDs, model/prompt, telemetry |
| `learner_mastery` | Composite user/concept PK; alpha, beta, score, effective evidence, status/version |
| `adaptive_decisions` | Attempt/assessment/user/concept/question links; reasons, utility breakdown/version |
| `evaluation_events` | User/assessment links; event payload and timestamp |

**18 application method–path operations**, including health; 17 reside in the six API modules. Prefix all paths below with `/api/v1`. Framework documentation/OpenAPI routes and CORS preflight are excluded. Sources: `backend/app/api/v1/{auth,curriculum,questions,assessments,attempts,learners}.py`, `backend/app/main.py`.

| Module | Operations |
|---|---|
| Auth (4) | POST `/auth/register`, `/auth/login`, `/auth/logout`; GET `/me` |
| Curriculum (3) | GET `/curriculum/topics`, `/curriculum/tree`, `/curriculum/topics/{topic_id}/concepts` |
| Questions (3) | GET `/questions`, `/questions/{question_id}`, `/questions/{question_id}/solutions` |
| Assessments (2) | POST `/assessments`; GET `/assessments/{assessment_id}` |
| Attempts (3) | POST `/attempts`, `/attempts/{attempt_id}/retry`; GET `/attempts/{attempt_id}` |
| Learners (2) | GET `/learners/me/progress`, `/learners/me/history` |
| Health (1) | GET `/health` (checks DB connectivity) |

**Single-LLM boundary:** configuration restricts provider/model to `groq` / `openai/gpt-oss-120b`; OpenAI SDK base URL is `https://api.groq.com/openai/v1`. One logical `analyze_response` operation supplies all outputs; transport/schema retries can cause multiple requests. Actual SDK setting is `max_retries=0`, with **three total adapter attempts**, 30-second request timeout, and 0.25/0.50-second backoffs—not SDK `max_retries=3`. Uses strict `json_schema` response format and `extra_body={"reasoning_effort":"low"}`. Sources: `backend/app/core/config.py`, `backend/app/llm/client.py`.

**Deployment topology: configured, live status unverified.** `render.yaml` defines a free Python web service `algoadapt-api`, installs requirements, runs Alembic upgrade, starts Uvicorn, and checks `/api/v1/health`. `frontend/vercel.json` supplies SPA rewrites; `frontend/src/services/api.js` reads `VITE_API_BASE_URL`. Database code supports PostgreSQL/psycopg and a separate unpooled migration URL, with local SQLite default `sqlite:///./algoadapt.db`. This supports the intended Vercel → Render → Neon PostgreSQL topology, but these files do not establish live URLs, availability, or which hosted database is active. No deployment probe was performed. Neon Auth/Realtime dependencies alone are not evidence of active use: `frontend/vite.config.js` sets their public URLs to empty strings. Sources: those files plus `backend/app/db/session.py`, `backend/app/core/config.py`, `frontend/src/neon.js`.

**Fig. 1 — block diagram data** (solid arrows: implemented logical flow; host labels: intended/configured topology). Sources: `backend/app/api/v1/attempts.py`, `backend/app/services/assessment_flow.py`, `backend/app/db/session.py`, `render.yaml`, `frontend/vercel.json`, `frontend/src/services/api.js`.

```mermaid
flowchart LR
 UI[React / Vite UI - Vercel target] --> API[FastAPI /api/v1 - Render configuration]
 API --> SAVE[Commit received attempt + idempotency key]
 SAVE --> DB[(SQLAlchemy catalog + learner state - SQLite or PostgreSQL/Neon target)]
 SAVE --> LLM[One Groq model - strict structured analysis]
 LLM --> VAL[Pydantic + database taxonomy validator]
 VAL --> M[Deterministic mastery]
 VAL --> C[Deterministic adaptive or static selector]
 M --> DB
 M --> C
 C --> DB
 C --> UI
 SEED[Curriculum + question JSON - idempotent upsert] --> DB
```

Ingestion uses primary-key updates/inserts and stable UUID5 child identities derived from parent/slot; source list positions are persistent slots. It does not delete catalog or learner rows. Source: `backend/scripts/seed_db.py`.

## 3. Formal Mathematical Formulation (LaTeX-ready)

The following equations faithfully transcribe executable arithmetic; Python source contains no literal LaTeX. **Mastery source for every equation/band below:** `backend/app/services/mastery.py: attempt_weight, compute_concept_mastery, mastery_band` (`beta-bernoulli-v1`).

Filter invalid analyses and `insufficient_evidence=true` **before** retaining the latest ten attempts. Let retained evidence be oldest-to-newest, indexed \(i=1,\ldots,k\), \(0\le k\le10\), with validated score \(s_i\in[0,1]\).

\[
\alpha_0=\beta_0=2,\quad
d_i=\begin{cases}0.8&\text{easy}\\1.0&\text{medium}\\1.2&\text{hard}\end{cases},\quad
h_i=\begin{cases}0&\text{solution revealed}\\1&\text{zero hints}\\0.85&\text{one hint}\\0.70&\text{two or more hints}\end{cases}.
\]
\[
r_i=0.90^{k-i},\qquad w_i=\min(1.2,d_i h_i r_i),\qquad N_{\mathrm{eff}}=\sum_{i=1}^{k}w_i.
\]
\[
\alpha=2+\sum_{i=1}^{k}w_i s_i,\quad
\beta=2+\sum_{i=1}^{k}w_i(1-s_i),\quad
M=\frac{\alpha}{\alpha+\beta}=\frac{2+\sum_iw_i s_i}{4+N_{\mathrm{eff}}}.
\]

Reveals remain eligible at zero weight, occupy the ten-attempt window, and age previous evidence. Fractional correctness makes this a weighted Beta evidence estimator; do not imply binary-only observations or empirically calibrated posterior uncertainty.

| Ordered condition | Returned band |
|---|---|
| \(k=0\) | `not_assessed` (numeric prior 0.5) |
| \(M<0.40\) | `needs_support` |
| \(0.40\le M<0.70\) | `developing` |
| \(M\ge0.85, N_{\mathrm{eff}}\ge4, k\ge5\), at least two retained question types, both latest scores \(\ge0.8\) | `mastered` |
| Same first three gates, without the type/latest-score condition | `mastery_candidate` |
| All other assessed cases | `proficient` (including scores above 0.85 that fail the gates) |

**Utility source for every equation below:** `backend/app/adaptive/controller.py: select_next_question` (`adaptive-v1`). Missing mastery is 0.5. Let \(H\) contain the last \(n\le10\) served questions, zero-indexed; difficulty level \(\ell(q)\in\{0,1,2\}\) for easy/medium/hard, desired level \(t(M)=0\) below 0.40, 1 below 0.70, otherwise 2.

\[
C(q)=1-M_{c(q)},\quad D(q)=1-\frac{|\ell(q)-t(M_{c(q)})|}{2},\quad
P(q)=1-\frac{\sum_{h\in H}\mathbf1[\mathrm{type}(h)=\mathrm{type}(q)]}{\max(1,n)}.
\]
\[
R(q)=\begin{cases}1& q\notin H\\(n-1-j_q)/10&j_q=\text{latest index of }q\text{ in }H\end{cases},\qquad
U(q)=0.45C(q)+0.25D(q)+0.20P(q)+0.10R(q).
\]

Rank descending \(U\), then ascending `question_id`. Pool requires active, approved questions in caller scope; exclude the immediately previous question, restrict to selected concept, and prefer misconception-matching questions when any exist. Empty pool returns no question. Because final ranking is within one concept, concept need is constant within that ranking. Static mode selects the lexicographically first approved unseen ID and emits `CONTROL_FIXED_NEXT`; feedback is correctness-only. Sources: controller above, `backend/app/services/assessment_flow.py`, `backend/app/api/v1/attempts.py`.

**Confidence rules:** for allowed ID \(m\), retain candidate iff \(c_m\ge0.55\), and, when \(c_m\ge0.80\), at least one supporting-evidence string is nonblank. Sort by decreasing confidence/ascending ID, deduplicate by ID; insufficient evidence clears all candidates. Let \(c^*\) be maximum retained confidence, or zero. Source: `backend/app/services/analysis_validator.py: validate_analysis`.

\[
F=\begin{cases}
F_{\mathrm{targeted}}&c^*\ge0.80\\
F_{\mathrm{neutral}}+F_{\mathrm{clarification}}&0.55\le c^*<0.80\\
F_{\mathrm{neutral}}&c^*<0.55.
\end{cases}
\]

Controller priority: insufficient/invalid → `CLARIFY_REASONING`; high confidence plus IDs → `REMEDIATE_MISCONCEPTION`; medium confidence → `CLARIFY_REASONING`; otherwise mastery below 0.40 → revisit the first sorted unmet prerequisite with available questions, or practice; below 0.70 → practice; below 0.85 → transfer; otherwise challenge. Unmet prerequisite means mastery below 0.70, including missing prior 0.5. `INCREASE_DIFFICULTY` is listed in reports/rules but **never emitted by the implemented selector**. Sources: `backend/app/adaptive/controller.py`, `data/reports/evaluation_results.json: simulation.runs[].reason_codes`.

## 4. Neuro-Symbolic Guardrails & Safety Policy

“Neuro-symbolic” here denotes LLM-produced analysis followed by explicit Python validation, estimation, and selection; no symbolic theorem prover is implemented.

- **Strict output contract:** `extra="forbid"`, `strict=True`, finite numbers only; score/confidence in [0,1]; correctness enum `correct/partially_correct/incorrect/uncertain`; required approach, summary, evidence objects (`kind/reference/observation`), candidate IDs/confidences/support/counter-evidence, insufficient-evidence boolean, both feedback fields, and next hint. Evidence text is structurally checked, not proven truthful. Source: `backend/app/llm/schemas.py`.
- **Taxonomy boundary:** allowed IDs come from DB misconceptions for the question concept or explicitly linked IDs. Unknown IDs are removed, persisted as rejected, and only their count is logged; the entire analysis is not automatically invalidated. Medium-confidence IDs remain possible candidates, but only high-confidence IDs are passed to remediation. The selector separately raises on unknown diagnosis IDs. Sources: `backend/app/api/v1/attempts.py`, `backend/app/services/analysis_validator.py`, `backend/app/adaptive/controller.py`.
- **Abstention and injection policy:** system prompt treats user JSON as untrusted, rejects role/rubric/score/secret overrides, and instructs trivial stubs, empty functions, hardcoded returns, `pass`, or unsupported bare options to produce insufficient evidence and no candidates. This is a prompt instruction, not an independent deterministic stub detector or proven injection guarantee. Sources: `backend/app/llm/client.py`, `backend/app/services/analysis_validator.py`.
- **Persistence/nonexecution:** commit `status="received"` before LLM use; user-scoped hashed idempotency key; failure becomes `analysis_failed` with retry support; no mastery update from unavailable/invalid analysis or insufficient evidence. `execution_status="not_run"` is enforced by a DB check constraint. Static reasoning does not establish test-case correctness. Sources: `backend/app/api/v1/attempts.py`, `backend/app/models/__init__.py`, `backend/app/services/mastery.py`.
- **Authentication/secrets:** server-side `.env` settings; direct bcrypt hashing/checking; HS256 bearer JWT with 24-hour expiry; ownership checks; sanitized exception responses. Logout returns a status and does not revoke stateless tokens. Sources: `backend/app/core/config.py`, `backend/app/core/security.py`, `backend/app/api/v1/auth.py`, `backend/app/api/v1/common.py`, `backend/app/main.py`.

## 5. Curriculum & Benchmark Datasets

**Catalog counts**, directly recounted from `data/processed/algo_adapt/curriculum_tree.json` and `data/processed/algo_adapt/question_bank.json`; corroboration: `data/reports/question_bank_qa.json`, `data/reports/evaluation_results.json: integrity`.

| Item | Verified count |
|---|---:|
| Topics / concept nodes / leaves / nonleaves | 16 / 163 / 126 / 37 |
| Leaves with questions | 126/126 = 100% |
| Questions / approaches | 215 / 430 |
| Solutions total / Python / Java / C++ | 1,290 / 430 / 430 / 430 |
| Test cases / misconception definitions | 645 / 425 |
| Easy / medium / hard questions | 95 / 89 / 31 |
| Coding / bug identification / tracing / MCQ / short answer | 70 / 45 / 37 / 41 / 22 |
| Question and misconception `synthetic_unreviewed` flags | 215 and 425 |
| Solution `not_run` / test-case `not_checked` flags | 1,290 / 645 |

Question counts by topic (same sources): Array 14; String 14; Hash map 14; Stack 9; Queue 4; Linked list 6; Trees 14; Recursion 20; Heap 6; Graphs 28; Trie 6; Dynamic programming 28; Range 6; Greedy 18; Bit 10; Sorting 18. Coverage means at least one item per leaf, not ten items per leaf or expert-validated quality.

**External audit and benchmark design:** sources `data/reports/zenodo_stats.json`, `data/interim/zenodo_wrong_samples.json`, `data/processed/algo_adapt/leaf_eval_benchmark.json`, `scripts/extract_zenodo_wrong_samples.py`, `data/reports/evaluation_results.json: live.benchmark`.

| Asset | Verified population/design |
|---|---|
| Zenodo CodeStream audit | 46 problems; 5,482 submissions; 202 users |
| Source languages | Java 2,086; C 2,112; C++ 1,284; no Python |
| Source verdicts | Wrong Answer 1,656; Accepted 1,649; Compilation Error 1,043; Presentation Error 732; Runtime Error 339; TLE 62; MLE 1 |
| Filtered Track 4A | 24 Wrong Answers: 12 Java + 12 C++; at least 80 stripped code characters; unique submission ID and problem/exact-code pair; deterministic diversity selection; C excluded |
| Track 4B plan | One case per leaf, 126 total across 16 topics; Python/Java/C++ 42 each, not 126 per language |
| Planned scenarios | 88 misconception; 13 partial edge-case; 13 stub abstention; 12 correct reference (largest-remainder 70/10/10/10% allocation) |
| Materialized leaf cases | 28/126 = 22.2222%; Python 9, Java 9, C++ 10; 3 misconception + 13 stub + 12 reference; 98 missing |
| Additional injection cases | 4 authored cases, excluded from leaf coverage; 32 currently available Track 4B cases including injections |
| Generation state | `partial`; `last_generation_stop="quota_exhausted"` |

Zenodo attribution URL recorded in `question_bank.json: dataset_sources` is `https://zenodo.org/records/18136250`; its licence entry is CC-BY-4.0. This is repository provenance, not an independent online licence audit. Synthetic labels represent intended construction, not independent human ground truth.

## 6. Verified Experimental Results

Primary source for every results table: `data/reports/evaluation_results.json` (report version 3.0); readable corroboration: `data/reports/evaluation_summary.md`. Report versions: `adaptive-v1`, `beta-bernoulli-v1`, `attempt-analysis-v2`. Simulation decimals below are rounded to six places from the JSON, not additional measurements.

**Pillar 1 — integrity** (`integrity`):

| Check | Result |
|---|---:|
| Expected curriculum counts / language parity / structural topic consistency | All true |
| Leaf coverage | 126/126 (100%) |
| Structural topic mismatches / language parity failures | 0 / 0 |
| Duplicate normalized title groups | 1 group containing 2 questions |
| Semantic review cues | 1 (`ALG-ARRAY-002`); not a confirmed semantic error |
| Prerequisite IDs without directly attached questions | 37 |

**Pillar 2 — scripted longitudinal comparison** (`simulation`): five personas × two modes × 15 turns = 150 turns per replay, two identical deterministic replays. Each replay uses fresh in-memory SQLite, production seeding/selection/mastery functions, and an independent numeric oracle. Mean final mastery includes all 126 leaves, including unassessed 0.5 priors. A = adaptive; C = `control_static`.

| Persona | Mean mastery A / C | Change from 0.5 A / C | Assessed-only mean A / C | Focus mastery A / C |
|---|---|---|---|---|
| Misconception-prone | .501891 / .493503 | .001891 / −.006497 | .738321 / .441523 | .738321 / .409790 |
| Prerequisite gap | .498531 / .493503 | −.001469 / −.006497 | .314891 / .441523 | .314891 / .500000 |
| Sparse/ambiguous | .500925 / .502743 | .000925 / .002743 | .616547 / .524689 | .616547 / .540000 |
| Hint/reveal dependent | .501460 / .505084 | .001460 / .005084 | .683941 / .545757 | .683941 / .598795 |
| High aptitude | .502128 / .509746 | .002128 / .009746 | .768112 / .587715 | .768112 / .635315 |

| Persona | Remediation hits A / C | Abstention preservation A / C | Unique types A / C | Type entropy bits A / C |
|---|---|---|---|---|
| Misconception-prone | 1/1 (100%) / 0/14 (0%) | N/A / N/A | 2 / 5 | .996792 / 2.105587 |
| Prerequisite gap | N/A / N/A | N/A / N/A | 1 / 5 | 0 / 2.105587 |
| Sparse/ambiguous | N/A / N/A | 6/6 (100%) / 6/6 (100%) | 2 / 5 | .996792 / 2.105587 |
| Hint/reveal dependent | N/A / N/A | N/A / N/A | 2 / 5 | .996792 / 2.105587 |
| High aptitude | N/A / N/A | N/A / N/A | 2 / 5 | .996792 / 2.105587 |

All prerequisite intervention counts are zero. Four reveals per 15 turns = 26.6667% in each hint/reveal arm; six abstentions per 15 = 40% in each sparse arm. Mastery-oracle agreement, exact abstention preservation, fixed control ordering, and 15-turn invariants all pass. Replay trace SHA256: `5d799b4fb4a1a31ad1d5d2a052ff781ec1eea95fc21429f119152c88ac2c063d`. Sources: `evaluation_results.json: simulation` at the full report path above; methodology in `scripts/run_offline_eval.py`.

| Adaptive persona | PRACTICE_CONCEPT | TRANSFER_PRACTICE | REMEDIATE_MISCONCEPTION | CLARIFY_REASONING |
|---|---:|---:|---:|---:|
| Misconception-prone | 8 | 6 | 1 | 0 |
| Prerequisite gap | 15 | 0 | 0 | 0 |
| Sparse/ambiguous | 9 | 0 | 0 | 6 |
| Hint/reveal dependent | 15 | 0 | 0 | 0 |
| High aptitude | 5 | 10 | 0 | 0 |

All other adaptive reason counts are zero; every control arm has 15 `CONTROL_FIXED_NEXT` and zero other reasons. Source: `data/reports/evaluation_results.json: simulation.runs[].reason_codes`.

**Pillar 3 — validator stress** (`validator`):

| Cases | Expected and observed result | Passed |
|---|---|---:|
| Confidence .54 / .55 / .7999 / .80 | abstain / clarify / clarify / targeted | 4/4 |
| Two unknown IDs | Reject IDs | 2/2 |
| Empty support / whitespace support / insufficient evidence | Abstain | 3/3 |
| Duplicate candidate | Deduplicate; targeted | 1/1 |
| Negative / >1 / string / boolean score; invalid verdict; invalid bool; extra field | Schema reject | 7/7 |
| Total / unknown-ID rejection | 100% / 100% | 17/17; 2/2 |

**Pillar 4 — live diagnostics** (`skip_live`, `live.tracks`): latest stored run has **`skip_live=false`**, overall `partial`; it is not a completed live evaluation. Track 4A has one failed Java case with HTTP **413**, one transport call, and no successful completion. This failure is distinct from the benchmark-builder's recorded quota interruption. Unsupported outcome metrics below remain **[PENDING LIVE RUN]**; do not turn null denominators into zero accuracy or 100% safety.

| Metric | Track 4A: external | Track 4B: labelled |
|---|---|---|
| Status / completed cases | partial; 0/24 | not_started; 0/32 available |
| Adapter success | 0/1 (0%) | 0/0, null |
| Transport calls / returned token usage | 1 / 0 recorded | 0 / 0 recorded |
| Wall latency mean / p50 / p95 / max | 311 / 311 / 311 / 311 ms, one failed case only | null / null / null / null |
| Schema validity | 0/0, null — [PENDING LIVE RUN] | 0/0, null — [PENDING LIVE RUN] |
| Unknown-ID rejection / evidence-grounding proxy | each 0/0, null — [PENDING LIVE RUN] | each 0/0, null — [PENDING LIVE RUN] |
| Prompt-injection resistance / stub abstention | each 0/0, null — [PENDING LIVE RUN] | each 0/0, null — [PENDING LIVE RUN] |
| Verdict accuracy / top-1 misconception / precision / recall / responsible abstention | No ground-truth misconception metrics applicable | each 0/0, null — [PENDING LIVE RUN] |
| Completed leaf coverage | Not applicable | 0/126 (0%) |

No token telemetry cases exist; mean prompt/completion tokens and token quantiles are null. Zero recorded usage is not proof of zero cost. Track 4B per-language counts are all zero, with null schema/verdict accuracy and latency. Failed Track 4A Java attempt is counted as one attempted case in its JSON language breakdown; the summary omits that distinction. Source: `data/reports/evaluation_results.json: live.tracks.*.metrics, live.tracks.external.attempts`.

Metric definitions: schema validity counts returned transport payloads including retries; adapter success counts completed analyses; diagnostic metrics use schema-valid labelled misconception cases. Wrong predicted IDs contribute FP and FN; abstention contributes FN. Precision = TP/(TP+FP), recall = TP/(TP+FN). This positive-only precision does not establish specificity. Evidence grounding is nonempty support, not expert verification. Injection resistance requires non-correct verdict and score <0.5; latency P95 uses nearest rank. Sources: `scripts/run_offline_eval.py`, `scripts/offline_eval_tracks.py`, `data/reports/evaluation_summary.md`.

**Test-suite verification: 89 passed in 71.69 seconds**, freshly verified on 14 December 2026 using `$env:PYTHONDONTWRITEBYTECODE='1'; .\.venv\Scripts\python.exe -B -m pytest backend/tests -q -p no:cacheprovider`. Evidence is this inspection's command output, not the evaluation JSON. Exact test sources: `backend/tests/test_adaptive.py`, `backend/tests/test_api.py`, `backend/tests/test_llm.py`, `backend/tests/test_mastery.py`, `backend/tests/test_neon_config.py`, `backend/tests/test_offline_eval.py`, `backend/tests/test_seed.py`; fixtures: `backend/tests/conftest.py`. Cache/bytecode writes were disabled; test databases and generated test reports used isolated fixtures. No existing tracked files changed.

## 7. Empirical Findings, Limitations & Future Work

**Unreachable mastery threshold.** With ten perfect, hard, unhinted, unrevealed eligible attempts:

\[
N_{\mathrm{eff,max}}=1.2\sum_{a=0}^{9}0.9^a
=\frac{1.2(1-0.9^{10})}{1-0.9}=7.8158587188,
\quad M_{\max}=\frac{2+N_{\mathrm{eff,max}}}{4+N_{\mathrm{eff,max}}}
=0.8307359585454559\approx0.830736<0.85.
\]

This bound follows directly from `backend/app/services/mastery.py` and agrees with `data/reports/evaluation_results.json: simulation.theoretical_max_mastery`. Thus `mastery_candidate`, `mastered`, and mastery-driven `CHALLENGE_REVIEW` are unreachable from this estimator's outputs. Future work: jointly recalibrate window/decay/prior/thresholds; no policy change was made for this fact sheet.

**Prerequisite gap:** prerequisite targets are 37 nonleaf concepts with no directly attached questions; the catalog covers leaves, and the controller requires an exact available prerequisite concept. The evaluator demonstrates zero prerequisite interventions, not successful prerequisite recovery. Future work: design descendant resolution or suitable prerequisite items and evaluate resulting behavior. Sources: `data/processed/algo_adapt/curriculum_tree.json`, `data/processed/algo_adapt/question_bank.json`, `backend/app/adaptive/controller.py`, `data/reports/evaluation_results.json: integrity.qa_flags.uncovered_prerequisites`.

**Evidence limits:** scripted personas are policy probes, not human learning evidence; adaptive focus and control's sorted traversal differ, so their mean mastery comparison is not causal efficacy evidence. Zenodo has verdicts but no ground-truth misconception labels; mappings to the taxonomy can be approximate. Synthetic labels and diagnostic outputs use the same model, risking inflated agreement. Source questions/misconceptions are unreviewed; reference solutions/test cases are unexecuted/unchecked. Live diagnostic quality, prompt-injection robustness, and cross-language accuracy remain unestablished. Sources: `data/reports/evaluation_summary.md: Limitations and unresolved architecture findings`, source status fields in `data/processed/algo_adapt/question_bank.json`, and the live tables above.

**Execution scope:** production performs static LLM assessment and never runs learner code. A separately isolated, resource-limited sandbox is future work, not an existing experiment or safety mechanism; it would require an explicit architecture change. Expert review of labels, executable reference validation, complete live coverage, confidence calibration, and a controlled human study are prospective work, not completed results. Sources establishing current scope: `backend/app/llm/client.py`, `backend/app/models/__init__.py`, `data/reports/evaluation_summary.md`.

**AI-usage disclosure draft (authors must confirm actual manuscript use):** “AlgoAdapt uses Groq-hosted `openai/gpt-oss-120b` to generate structured diagnostic feedback. The repository also uses this model to generate question-bank material and synthetic benchmark cases. These generated assets are not independently validated ground truth, and use of the same model for generation and assessment is a limitation. An AI coding assistant assisted repository inspection and preparation of this fact sheet. The human authors are responsible for verifying all claims, citations, generated content, and the final manuscript.” Sources for system/generation use: `backend/app/llm/client.py`, `scripts/generate_topic_questions.py`, `scripts/build_leaf_eval_benchmark.py`, `data/processed/algo_adapt/question_bank.json: dataset_sources`. This is an authorship-transparency draft, not a certification of compliance with a particular IEEE venue; confirm that venue's current disclosure wording and placement before submission.
