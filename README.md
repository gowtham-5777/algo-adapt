# AlgoAdapt

**Misconception-Aware Large Language Model-Based Adaptive Assessment and Personalized Learning for Data Structures and Algorithms (DSA)**

B. V. Raju Institute of Technology (BVRIT) — Department of Artificial Intelligence & Data Science  
**Team:** S. Mani Gowtham Reddy, Y. Varun Tej Reddy, Y. Sreshta Reddy  
**Guide:** Mrs. Krishna Prasanna, Assistant Professor (AI & DS)

---

## Project Status
Active development toward the December 15, 2026 frozen-architecture milestone. Dataset governance audit, 16-topic hierarchical curriculum tree, and initial multi-language seed bank are complete; backend services and frontend UI are next.

## Core Architecture (AI Reasons, Python Decides)
* **Single LLM Layer:** One configured LLM (`Groq` / `openai/gpt-oss-120b` via provider-neutral OpenAI-compatible adapter) using Strict Structured Outputs for response analysis, evidence-grounded misconception candidate detection, and feedback/hint generation.
* **Deterministic Mastery Engine:** Beta-Bernoulli evidence aggregation (`alpha_0 = 2.0`, `beta_0 = 2.0`) weighted by difficulty, hint usage, and recency (`0.90^(k-i)`), with explicit abstention when evidence is insufficient.
* **Deterministic Adaptive Controller:** Pure Python rule-based next-action selector supporting both `adaptive` and `control_static` (baseline evaluation) modes with logged reason codes.
* **Safety Boundary:** Untrusted learner code is never executed inside the FastAPI process (`execution_status = "not_run"`).

## Audited Data Assets
* **Curriculum Tree (`data/processed/algo_adapt/curriculum_tree.json`):** 16 DSA topics, 163 hierarchical concept nodes, 126 leaf sub-categories.
* **Initial Question Bank (`data/processed/algo_adapt/question_bank.json`):** 42 multi-approach questions across `Array`, `String`, and `Hash map` (252 Python/Java/C++ solutions, 126 test cases, 84 misconception definitions), scaling daily via idempotent DB upsert.
* **Local Raw Archive Audit (`data/reports/source_manifest.json`, `zenodo_stats.json`):**
  * **Zenodo CodeStream:** 46 unique problems, 5,482 submissions (Java: 2,086, C: 2,112, C++: 1,284), 202 users, 1,656 Wrong Answer records.
  * **IBM Project CodeNet:** 7.77 GB archive verified via streaming inspection (20 sample problem descriptions + README extracted).
  * **Google DeepMind CodeContests:** Verified as GitHub tooling repository only (excluded from problem ingestion).

## Tech Stack
* **Backend:** Python 3.13, FastAPI, SQLAlchemy 2.0, Alembic, SQLite (local) / PostgreSQL (deployment)
* **Frontend:** React, Vite, Tailwind CSS v4, `@xyflow/react` (interactive 16-topic DSA mind map)
* **Testing:** Pytest + offline evaluation on held-out Zenodo submissions