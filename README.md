# AlgoAdapt

**Misconception-aware adaptive DSA learning platform combining single-LLM schema-constrained diagnosis, weighted Beta mastery modeling, and deterministic next-item routing across Python, Java, and C++.**

[![Live App](https://img.shields.io/badge/Live_App-algoadapt.vercel.app-000000?style=flat&logo=vercel&logoColor=white)](https://algoadapt.vercel.app/)
[![API Health](https://img.shields.io/badge/API-algoadapt--api.onrender.com-46E3B7?style=flat&logo=render&logoColor=black)](https://algoadapt-api.onrender.com/api/v1/health)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React_19-Vite_+_Tailwind_v4-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev/)
[![Tests](https://img.shields.io/badge/Pytest-100%2F100_Passing-2EA44F?style=flat)](./backend/tests)

---

## Overview

Traditional online judges reduce student submissions to binary pass/fail verdicts and walk learners through static problem lists. **AlgoAdapt** is a hybrid **neuro-symbolic Intelligent Tutoring System (ITS)** for undergraduate DSA that diagnoses *how* a learner thinks—not just whether their output matches a test case.

Instead of giving an unconstrained language model control over grading or curriculum flow, AlgoAdapt enforces a strict separation of concerns:
* **Neural Reasoning (Bounded):** One strictly typed Groq LLM call (`openai/gpt-oss-120b`) statically analyzes student code and written reasoning against concept rubrics and allowed misconception definitions.
* **Deterministic Control (Auditable):** Python services handle strict Pydantic + relational taxonomy validation, unknown-ID rejection, responsible abstention on weak evidence, weighted Beta proficiency estimation, and multi-objective next-question selection.
* **Zero Untrusted Code Execution:** Learner code is never executed on application servers (`execution_status="not_run"` enforced via a database check constraint).

### Live Deployment
* **Frontend (Vercel):** https://algoadapt.vercel.app/
* **Backend API Health (Render):** https://algoadapt-api.onrender.com/api/v1/health

> **Note:** The backend runs on Render's free tier and spins down after 15 minutes of inactivity. If the first request after an idle period takes ~30–45 seconds, hit the `/api/v1/health` link once to wake the service before signing in.

---

## Key Capabilities

* **Interactive 16-Topic DSA Mind Map:** Visual prerequisite graph built with `@xyflow/react` spanning **16 topics, 163 concept nodes, and 126 leaf sub-concepts** (100% leaf coverage).
* **Split-Screen Assessment Studio:** Multi-language **Monaco Editor** (Python, Java, C++) with *Warm Paper* (light) and *Roasted Espresso* (dark) themes, reasoning capture, progressive hints, pre-submission solution reveal warnings, and multi-approach editorial solutions across all five question types (`coding`, `bug_identification`, `code_tracing`, `mcq`, `short_answer`).
* **Neuro-Symbolic Diagnostic Guardrails:**
  * Rejects and logs any out-of-taxonomy misconception IDs (`rejected_misconception_ids`).
  * Applies confidence gates (`< 0.55` discard, `0.55–0.79` clarifying follow-up, `>= 0.80` with nonblank evidence for targeted remediation).
  * Enforces responsible abstention (`insufficient_evidence`) on trivial stubs or unsupported bare answers without corrupting learner mastery.
* **Weighted Beta Mastery Engine (`beta-bernoulli-v1`):** Computes concept mastery over the latest 10 eligible attempts with symmetric prior ($\alpha_0 = \beta_0 = 2.0$), difficulty weights (`0.8 / 1.0 / 1.2`), hint/reveal multipliers (`1.0 / 0.85 / 0.70 / 0.0`), and exponential recency decay ($0.90^{k-i}$).
* **Deterministic Adaptive Policy (`adaptive-v1`) + Control Arm:** Ranks items using a four-term utility function ($0.45\,\text{Need} + 0.25\,\text{Difficulty Match} + 0.20\,\text{Modality Diversity} + 0.10\,\text{Novelty}$) with persisted decision rationales, plus a `control_static` baseline mode for reproducible A/B evaluation.
* **Idempotent Catalog Scaling:** Additive UUID5 upserts allow expanding the question bank from 215 toward 1,260+ items directly into PostgreSQL without touching learner accounts, attempts, or mastery history.

---

## System Architecture

```mermaid
flowchart LR
    UI[React 19 / Vite / Monaco UI] --> API[FastAPI /api/v1 + JWT Auth]
    API --> SAVE[Commit 'received' Attempt + Idempotency Key]
    SAVE --> DB[(SQLAlchemy 2.0 — SQLite / Neon PostgreSQL)]
    SAVE --> LLM[Single Groq Call — openai/gpt-oss-120b Strict JSON Schema]
    LLM --> VAL[Pydantic + DB Taxonomy Validator]
    VAL --> M[Weighted Beta Mastery Estimator]
    VAL --> C[Deterministic Adaptive / Control Selector]
    M --> DB
    M --> C
    C --> DB
    C --> UI
    SEED[Idempotent Catalog Seed Pipeline] --> DB
```

### Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, Vite, Tailwind CSS v4, React Router, `@xyflow/react`, Monaco Editor |
| **Backend** | Python 3.13, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, Alembic, `psycopg`, `bcrypt`, `python-jose` (HS256 JWT) |
| **Database** | SQLite (local default) / Neon PostgreSQL (hosted pooled `DATABASE_URL` + unpooled `DATABASE_URL_UNPOOLED`), 16 normalized tables |
| **LLM Inference** | Groq OpenAI-compatible API (`openai/gpt-oss-120b`), `max_retries=0` SDK setting with 3 bounded adapter retries, 30s timeout, strict `json_schema` |
| **Hosting** | Vercel (SPA frontend), Render (FastAPI backend), Neon (serverless PostgreSQL) |

---

## Curriculum, Datasets & Verification Snapshot

| Component | Verified Metric |
| :--- | :--- |
| **Curriculum Graph** | 16 topics · 163 nodes (37 nonleaf, 126 leaves) · **126/126 (100%)** leaf coverage |
| **Question Bank** | 215 questions · 430 approaches · **1,290 solutions** (430 Python, 430 Java, 430 C++) · 645 test cases · 425 misconceptions |
| **Backend API & Schema** | 16 relational tables · 18 `/api/v1` endpoints |
| **Automated Test Suite** | **100 / 100** `pytest` tests passing (including 26 evaluation-harness regression tests) |
| **Validator Stress Suite** | **17 / 17** adversarial & boundary tests passing (**100%** unknown-ID rejection) |
| **External Student Corpus** | [Zenodo CodeStream](https://zenodo.org/records/18136250) (CC-BY-4.0): 5,482 submissions audited → 24 deduplicated Java/C++ Wrong Answers (Track 4A) |
| **Multi-Language Benchmark** | 126-leaf stratified plan (42 Python, 42 Java, 42 C++) + 4 prompt-injection probes (Track 4B) |
| **Live Groq Sweep (Initial)** | 16/16 (**100%**) strict JSON schema validity across completed Track 4A (11) & Track 4B (5) calls; ~1.9–2.0s median latency |

---

## Repository Structure

```text
algo-adapt/
├── backend/
│   ├── alembic/                 # Database migrations
│   ├── app/
│   │   ├── adaptive/            # Deterministic controller & utility scoring
│   │   ├── api/v1/              # 18 REST endpoints (auth, curriculum, questions, assessments, attempts, learners)
│   │   ├── core/                # Settings (.env) & JWT/bcrypt security
│   │   ├── db/                  # SQLAlchemy session & pooled/unpooled URL handling
│   │   ├── llm/                 # Single Groq adapter & strict Pydantic output schemas
│   │   ├── models/              # 16 SQLAlchemy ORM tables
│   │   └── services/            # Taxonomy validator, Beta mastery engine, assessment flow
│   ├── scripts/
│   │   └── seed_db.py           # Idempotent catalog & curriculum upsert script
│   ├── tests/                   # 100 pytest unit, API, seed, Neon, and eval tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/studio/   # Split-screen Monaco studio, hints, solutions, feedback drawer
│   │   ├── pages/               # Landing, Auth, Dashboard, Mind Map, Problem Bank, Progress, History, Studio
│   │   ├── services/            # API client (VITE_API_BASE_URL / Vite /api/v1 proxy)
│   │   └── styles/              # Warm Paper & Roasted Espresso themes + Monaco palettes
│   ├── tests/                   # Frontend UI verification scripts
│   ├── vercel.json              # Vercel SPA rewrite rules
│   └── package.json
├── data/
│   ├── interim/                 # Filtered Zenodo Java/C++ Wrong Answer benchmark (24 records)
│   ├── processed/algo_adapt/    # curriculum_tree.json, question_bank.json, leaf_eval_benchmark.json
│   └── reports/                 # question_bank_qa.json, evaluation_results.json, evaluation_summary.md
├── docs/
│   └── IEEE_PAPER_FACT_SHEET.md # Repository-audited fact sheet for research documentation
├── scripts/
│   ├── generate_topic_questions.py    # Resumable multi-approach question generator
│   ├── validate_question_bank.py      # Automated schema, parity & QA audit
│   ├── extract_zenodo_wrong_samples.py# Stream filter for Zenodo Java/C++ Wrong Answers
│   ├── build_leaf_eval_benchmark.py   # Resumable 126-leaf Python/Java/C++ benchmark builder
│   └── run_offline_eval.py            # 4-pillar deterministic + live Groq evaluation suite
└── render.yaml                        # Render FastAPI deployment blueprint
```

---

## Local Setup & Running the Project

### Prerequisites
* **Python 3.13** (3.11+ compatible; project verified on `3.13.3`)
* **Node.js 20+** and **npm**
* **Git**
* A **Groq API key** from [console.groq.com](https://console.groq.com/) (required for live AI analysis; offline tests and deterministic evaluation run without an API key)

### 1. Clone the Repository
```bash
git clone [https://github.com/gowtham-5777/algo-adapt.git](https://github.com/gowtham-5777/algo-adapt.git)
cd algo-adapt
```

### 2. Set Up the Python Virtual Environment & Backend Dependencies

**Windows (CMD / PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r backend/requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

### 3. Configure Environment Variables
Create a `.env` file in the **repository root** (`algo-adapt/.env`):

```env
# Database — defaults to local SQLite; replace with Neon PostgreSQL URLs for hosted DB
DATABASE_URL=sqlite:///./algoadapt.db
DATABASE_URL_UNPOOLED=

# LLM Provider (locked to Groq openai/gpt-oss-120b)
LLM_PROVIDER=groq
LLM_MODEL=openai/gpt-oss-120b
GROQ_API_KEY=gsk_your_groq_api_key_here

# Authentication — use any strong 32+ character random string
JWT_SECRET=replace-with-a-strong-random-32-char-secret

# CORS — comma-separated allowed frontend origins
FRONTEND_ORIGINS=http://localhost:5173,[http://127.0.0.1:5173](http://127.0.0.1:5173)
```

> **Using Neon PostgreSQL instead of SQLite?** Set `DATABASE_URL` to your pooled `postgresql+psycopg://...` connection string and `DATABASE_URL_UNPOOLED` to your direct/unpooled `postgresql+psycopg://...` string (used automatically by Alembic migrations).

### 4. Run Database Migrations & Seed the Curriculum Catalog
From the repository root (with `.venv` activated):

```bash
cd backend
python -m alembic upgrade head
cd ..
python backend/scripts/seed_db.py --approve-mvp
```

This creates all 16 tables and idempotently loads all 16 topics, 163 concepts, 215 questions, 1,290 solutions, 645 test cases, and 425 misconceptions.

### 5. Start the Backend Server (Terminal 1)
From the repository root:

```bash
uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Verify the API is running:
* Health check: http://127.0.0.1:8000/api/v1/health
* Interactive OpenAPI docs: http://127.0.0.1:8000/docs

### 6. Install & Start the Frontend (Terminal 2)
```bash
cd frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173** in your browser. Vite automatically proxies `/api/v1` requests to `http://127.0.0.1:8000`. Register a new account to explore the Dashboard, 16-topic Mind Map, Problem Bank, Assessment Studio, Progress view, and Attempt History.

---

## Testing, Evaluation & Catalog Scaling

All commands below run from the repository root with `.venv` activated.

### Run Backend Test Suite (100 Tests, 0 LLM Tokens)
```bash
python -m pytest backend/tests -v
```

### Run Offline Evaluation Suite
* **Deterministic Pillars 1–3 only (0 Groq tokens):**
  ```bash
  python scripts/run_offline_eval.py --skip-live
  ```
* **Full 4-Pillar Evaluation (Resumable live Groq Track 4A + Track 4B):**
  ```bash
  python scripts/run_offline_eval.py --zenodo-samples 12 --leaf-samples 24 --delay 35.0 --resume
  ```
  Outputs are written to `data/reports/evaluation_results.json` and `data/reports/evaluation_summary.md`.

### Expand the Question Bank & Sync Live
```bash
# 1. Generate additional questions toward target per leaf (resumable)
python scripts/generate_topic_questions.py --topics TOP-ARRAY TOP-STRING TOP-HASHMAP --target-per-leaf 2 --max-new 20 --delay 4.0

# 2. Run automated QA & language-parity audit
python scripts/validate_question_bank.py

# 3. Upsert safely into local SQLite or hosted Neon PostgreSQL
python backend/scripts/seed_db.py --approve-mvp
```

---

## Production Deployment

1. **Database (Neon PostgreSQL):** Provision a Neon project and copy both the pooled and direct connection strings (`postgresql+psycopg://...`).
2. **Backend (Render):** Import this repository as a Render Blueprint using [`render.yaml`](./render.yaml). Set `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `GROQ_API_KEY`, `JWT_SECRET`, and `FRONTEND_ORIGINS` (your Vercel URL). Render automatically installs dependencies, runs `alembic upgrade head`, and starts Uvicorn.
3. **Frontend (Vercel):** Import this repository with **Root Directory** set to `frontend` (Vite preset auto-detected; [`frontend/vercel.json`](./frontend/vercel.json) handles SPA routing). Set `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1` and deploy.
4. **Seed Hosted Catalog:** Point your local `.env` to Neon and run `python backend/scripts/seed_db.py --approve-mvp`. Future catalog expansions sync immediately to production without redeploying code.

---

## Known Findings, Limitations & AI Disclosure

* **Asymptotic Mastery Ceiling:** Under the frozen `beta-bernoulli-v1` parameters ($\alpha_0=\beta_0=2.0$, 10-attempt window, $0.90$ decay, max weight $1.2$), theoretical maximum mastery is $M_{\max} \approx 0.8307 < 0.85$, making `mastery_candidate`, `mastered`, and `CHALLENGE_REVIEW` unreachable until prior weights or thresholds are recalibrated.
* **Prerequisite Granularity:** The 37 declared prerequisite targets reference nonleaf parent nodes while questions attach to the 126 leaves, leaving descendant-leaf prerequisite resolution as planned next-iteration work.
* **Static Evaluation Scope:** Learner code is analyzed statically (`execution_status="not_run"`). Sandboxed execution is intentionally excluded from v1.0 for host safety.
* **AI-Assistance Transparency:** Groq-hosted `openai/gpt-oss-120b` powers runtime structured diagnostic feedback and assisted in generating the schema-constrained question bank (`synthetic_unreviewed`) and synthetic Track 4B benchmark items. External student robustness is evaluated separately on real submissions from the public [Zenodo CodeStream dataset](https://zenodo.org/records/18136250) (CC-BY-4.0).
