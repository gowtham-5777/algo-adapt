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
- `/assess/:assessmentId`: split-screen assessment studio with Monaco, type-aware responses, progressive guidance, reference approaches, analysis recovery, and deterministic mastery/controller feedback.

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
- Studio contract and browser checks: `node frontend/tests/studio.mjs` (Vite must be running).

## Assessment studio contracts

- Requests use the existing `/api/v1/attempts`, attempt detail/retry, assessment detail, and question solutions routes. No backend changes are required.
- A question slot freezes its UUID and exact request payload before submission. Network recovery replays that payload; advancing creates a new slot. Drafts, reveal state, and pending payloads are stored in tab-scoped session storage under the authenticated user's ID. Pending server attempts are recovered through existing history/detail routes after a reload. Browser storage being disabled prevents local draft recovery, but server-persisted attempts remain recoverable.
- Only `analysis_failed` attempts use the retry endpoint. A `received` attempt offers a status refresh. The submission workflow indicator is descriptive, not fabricated server progress.
- Public question responses withhold hints. The two pre-submission prompts are explicitly general guidance derived from the concept path. Analysis `next_hint` appears only in adaptive mode.
- The API exposes validated misconception IDs and evidence, but no misconception labels. The studio displays the ID and explains that limitation. Nullable latency and token fields are shown as not reported; control mode's withheld diagnosis is never inferred.
- Solution reveal before submission contributes zero evidence weight. The existing backend still includes that eligible attempt in its rolling window and may recalculate older evidence. The UI displays actual immutable before/after values rather than promising an unchanged score.
- Monaco uses `@monaco-editor/react` with the installed editor assets served locally by Vite and copied into production output. No CDN access is needed. No learner code is executed.
- The studio suite exercises all five question types, exact network replay, failed-attempt reload/retry, pending-status refresh, hints, solution reveal, all feedback branches, theme switching, completion, and mobile layout. It uses contract fixtures, not live Groq or learner records.

Browser checks use Playwright from the repository's existing dev dependencies and API-contract fixtures derived from the curriculum/question bank. They exercise theme persistence, demo auth, assessment payloads, search, map/list inspection, no-question states, remediation, history details, mobile width, and stale-session cleanup. Google Fonts requests are stubbed for offline tests. Screenshots go to ignored `frontend/test-results/`.

These fixture checks do not substitute for a live FastAPI integration run. In this workspace the Python virtual environment could not start because its base interpreter was inaccessible; no live learner data was changed.
