# AlgoAdapt frontend — Phase 3A

React + Vite + Tailwind v4, backed by the existing FastAPI `/api/v1` contracts. Warm Paper is the default; Roasted Espresso persists through reloads without a theme flash.

## Run

From `frontend/`, run `npm install` and `npm run dev`. Copy `.env.example` to `.env.local` if the API URL differs from `http://127.0.0.1:8000/api/v1`. Only public frontend configuration belongs here. API credentials, database URLs, and JWT signing secrets stay server-side.

The FastAPI service and its seeded database must be available. Demo sign-in uses the existing `demo@algoadapt.dev` account; the frontend never creates or resets it. Existing Neon helper files are retained, but Phase 3A authentication and curriculum use FastAPI.

## Routes

- `/`: product overview and demo sign-in.
- `/login`, `/register`: FastAPI authentication.
- `/dashboard`: recommendations, evidence metrics, recent attempts.
- `/roadmap`: topic-focused React Flow map, full-curriculum overview, searchable tree, concept inspector.
- `/questions`: searchable question bank with difficulty, topic, and type filters.
- `/progress`: topic rollups, recurring candidates, mastery explanation.
- `/history`: searchable audit history and attempt inspector.
- `/assess/:assessmentId`: persisted session and current-question preview. Answer submission and Monaco editing are intentionally Phase 3B.

Deployment hosting must rewrite client routes to `index.html`.

## Existing contract limitations

No backend files or contracts were changed.

- Questions have server-side topic/difficulty/type filters and pagination, but no text search. Phase 3A fetches approved question pages and performs combined filtering/pagination locally so text search covers the entire bank.
- History supports pagination only. The frontend loads history pages for search and resolves unique question IDs to obtain question types. Archived/unavailable questions display `Unavailable` without hiding the attempt.
- Progress candidates include IDs, occurrence counts, and evidence, but no labels or concept IDs. Concept links and remediation targets are derived from recorded candidate-bearing attempts and their question details. Missing associations are shown explicitly.
- Curriculum nodes expose only part of mastery telemetry. The inspector joins progress records for alpha, beta, and effective evidence. Unassessed nodes display the prior explicitly, without presenting 50% as earned mastery.
- Assessment creation accepts diagnostic, topic, or concept scope, not a specific question ID. Problem-bank Practice starts concept practice; the backend controller selects the first question.
- The raw bank contains unreviewed generated questions. Visibility depends on the existing backend approval/seed workflow; the frontend does not promote content to approved.

At larger history volumes, server-side search and enriched history/candidate responses would avoid fetching all pages and question metadata.

## Verification

- `npm run build` — production build.
- `npm run lint` — Oxlint.
- With Vite running, from the repository root: `node frontend/tests/phase3a.mjs`.

Browser checks use Playwright from the repository's existing dev dependencies and API-contract fixtures derived from the curriculum/question bank. They exercise theme persistence, demo auth, assessment payloads, search, map/list inspection, no-question states, remediation, history details, mobile width, and stale-session cleanup. Google Fonts requests are stubbed for offline tests. Screenshots go to ignored `frontend/test-results/`.

These fixture checks do not substitute for a live FastAPI integration run. In this workspace the Python virtual environment could not start because its base interpreter was inaccessible; no live learner data was changed.
