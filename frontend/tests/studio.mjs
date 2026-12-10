import assert from "node:assert/strict";
import { readFile, mkdir } from "node:fs/promises";
import { chromium } from "playwright";

// Wire contracts mirror backend/app/api/v1/{assessments,attempts,questions}.py.
// No live model calls, learner records, or secrets are used by this suite.
const base = process.env.FRONTEND_TEST_URL || "http://127.0.0.1:5173";
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ viewport: { width: 1600, height: 1100 }, reducedMotion: "reduce" });
await context.addInitScript(() => localStorage.setItem("algoadapt_token", "studio-test-token"));
await context.route("https://fonts.googleapis.com/**", (route) => route.fulfill({ contentType: "text/css", body: "" }));
// Serve the real installed Monaco assets locally for deterministic offline checks.
await context.route("https://cdn.jsdelivr.net/npm/monaco-editor@*/min/vs/**", async (route) => {
  const relative = new URL(route.request().url()).pathname.split("/min/vs/")[1];
  const body = await readFile(new URL(`../node_modules/monaco-editor/min/vs/${relative}`, import.meta.url));
  await route.fulfill({ body, contentType: relative.endsWith(".css") ? "text/css" : relative.endsWith(".ttf") ? "font/ttf" : "application/javascript" });
});
const page = await context.newPage();
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
const q = (id, type) => ({ question_id: id, concept_id: "leaf", concept_path: ["Array", "Sliding Window", "Variable Size"], title: `Question ${id}`, question_type: type, difficulty: "medium", statement: "Explain the invariant.\n\n```python\nfor i in range(3):\n    print(i)\n```", options: ["A) Linear", "B) Quadratic", "C) Constant", "D) Logarithmic"], available_languages: ["python", "java", "cpp"], test_cases: [{ id: "visible", input_data: [1, 2], expected_output: 3, edge_case_tag: "basic", is_hidden: false }] });
const questions = [q("one", "mcq"), q("two", "short_answer"), q("three", "coding")];
let mode = "adaptive", current = 0, count = 0, last, loseResponse = true, solutionReads = 0;
const submissions = [];
const decision = (reason_code = "PRACTICE_CONCEPT") => ({ reason_code, policy_version: "adaptive-v1", score_breakdown_json: { concept_need: .5, difficulty_fit: 1, pattern_diversity: 1, recency_novelty: 1, total: .775 } });
function analyzed(attempt, confidence = .85) {
  return { attempt: { ...attempt, status: "complete" }, analysis: mode === "control_static" ? { correctness: "correct", correctness_score: 1 } : { correctness: "partially_correct", correctness_score: .6, detected_approach: "Sliding window", candidate_misconceptions_json: confidence ? [{ misconception_id: "M-BOUNDARY", confidence, supporting_evidence: ["I skip the final element."] }] : [], insufficient_evidence: confidence === 0, selected_feedback: "Check the final boundary.", neutral_feedback: "Explain the stopping condition.", next_hint: "Trace the final iteration.", model_id: "openai/gpt-oss-120b", evidence_json: [{ reference: "I skip the final element.", observation: "Boundary omitted." }], rejected_misconception_ids_json: ["UNKNOWN-ID"], latency_ms: null, prompt_tokens: null, completion_tokens: null }, feedback_displayed: mode === "control_static" ? "Correct." : "Check the final boundary.", mastery_update: { before: { mastery_score: .5, alpha: 2, beta: 2, effective_evidence: 0, status: "not_assessed" }, after: { mastery_score: .5, alpha: 2, beta: 2, effective_evidence: 0, status: "not_assessed", eligible_attempts: 0 } }, next_question: questions[current + 1] || null, next_decision: decision(mode === "control_static" ? "CONTROL_FIXED_NEXT" : "CLARIFY_REASONING") };
}
await page.route("**/api/v1/**", async (route) => {
  const path = new URL(route.request().url()).pathname.replace("/api/v1", "");
  let data;
  if (path === "/me") data = { id: "studio-user", full_name: "Studio Learner" };
  else if (path === "/health") data = { status: "ok" };
  else if (path === "/assessments/test") data = { assessment: { assessment_id: "test", mode, status: last && last.attempt.status !== "complete" ? "awaiting_analysis" : "in_progress" }, current_question: questions[current], attempt_count: count, decision: decision() };
  else if (path === "/learners/me/history") data = { items: last ? [last.attempt] : [], total: last ? 1 : 0, page: 1, page_size: 100 };
  else if (path.endsWith("/solutions")) { solutionReads++; data = { approaches: [{ id: "approach1", approach_order: 1, approach_name: "Baseline", intuition: "Inspect each element.", time_complexity: "O(n)", space_complexity: "O(1)", solutions: ["python", "java", "cpp"].map((language) => ({ language, code: language === "python" ? "return sum(values)" : "return total;", validation_status: "not_run" })) }], test_cases: [...questions[current].test_cases, { id: "hidden", input_data: [], expected_output: 0, edge_case_tag: "empty", is_hidden: true }] }; }
  else if (path === "/attempts" && route.request().method() === "POST") {
    const body = route.request().postDataJSON(); submissions.push(body);
    assert.deepEqual(Object.keys(body).sort(), ["assessment_id", "question_id", "response_type", "submitted_answer", "reasoning_text", "selected_language", "hint_level", "solution_revealed", "elapsed_seconds", "idempotency_key"].sort());
    if (loseResponse) { loseResponse = false; await route.abort("failed"); return; }
    const attempt = { ...body, attempt_id: `attempt-${current}`, attempt_number: ++count, status: "analysis_failed", execution_status: "not_run" };
    data = current === 0 && mode === "adaptive" ? { attempt, analysis: null, retryable: true } : analyzed(attempt, current === 1 ? 0 : .65);
    last = data;
  } else if (path.endsWith("/retry")) { data = analyzed(last.attempt); last = data; }
  else if (path.startsWith("/attempts/")) data = last;
  else throw new Error(`Unexpected endpoint: ${path}`);
  await route.fulfill({ json: data });
});
const visible = (locator) => locator.waitFor({ state: "visible", timeout: 20000 });
try {
  await mkdir(new URL("../test-results/", import.meta.url), { recursive: true });
  await page.goto(base + "/assess/test");
  await visible(page.getByRole("heading", { name: "Question one", exact: true }));
  assert.equal(solutionReads, 0);
  await page.keyboard.press("2");
  assert.equal(await page.getByRole("radio", { name: /B/ }).isChecked(), true);
  await page.getByRole("tab", { name: "Hints (0/2)" }).click();
  await page.getByRole("button", { name: "Reveal hint 1", exact: true }).click();
  await page.getByLabel(/Explain your reasoning/).fill("I skip the final element.");
  await page.getByRole("button", { name: "Submit Response", exact: true }).click();
  await visible(page.getByRole("button", { name: "Retry Submission", exact: true }));
  await page.getByRole("button", { name: "Retry Submission", exact: true }).click();
  await visible(page.getByRole("button", { name: "Retry AI Analysis", exact: true }));
  assert.deepEqual(submissions[0], submissions[1]);
  assert.equal(submissions[1].hint_level, 1);
  assert.equal(submissions[1].response_type, "mcq");
  await page.reload();
  await visible(page.getByRole("button", { name: "Retry AI Analysis", exact: true }));
  await page.getByRole("button", { name: "Retry AI Analysis", exact: true }).click();
  await visible(page.getByRole("heading", { name: "High-Confidence Misconception Candidate", exact: true }));
  await page.getByRole("button", { name: "View All Approaches (Py / Java / C++)", exact: true }).click();
  await visible(page.getByText("Hidden · unlocked", { exact: true }));
  await page.getByRole("button", { name: "Java", exact: true }).click();
  await visible(page.getByText("return total;", { exact: true }));
  await page.screenshot({ path: "frontend/test-results/studio-feedback-light.png", fullPage: true });
  current = 1;
  await page.getByRole("button", { name: "Continue to Next Question →", exact: true }).click();
  await visible(page.getByRole("heading", { name: "Question two", exact: true }));
  assert.equal(await page.getByLabel("Your answer", { exact: true }).inputValue(), "");
  await page.getByRole("tab", { name: "Solutions & Approaches", exact: true }).click();
  await page.getByRole("button", { name: "Reveal Reference Solutions", exact: true }).click();
  await page.getByRole("button", { name: "Confirm Reveal Solutions", exact: true }).click();
  await visible(page.getByText("Hidden · unlocked", { exact: true }));
  await page.getByLabel("Your answer", { exact: true }).fill("The invariant holds.");
  await page.getByRole("button", { name: "Submit Response", exact: true }).click();
  await visible(page.getByRole("heading", { name: "Insufficient Evidence — Responsible Abstention", exact: true }));
  assert.equal(submissions.at(-1).solution_revealed, true);
  assert.equal(submissions.at(-1).hint_level, 0);
  assert.notEqual(submissions.at(-1).idempotency_key, submissions[0].idempotency_key);
  current = 2;
  await page.getByRole("button", { name: "Continue to Next Question →", exact: true }).click();
  await visible(page.locator(".monaco-editor"));
  await page.getByLabel("Code language", { exact: true }).selectOption("cpp");
  await page.locator(".monaco-editor .view-lines").click();
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.type("return 42;", { delay: 30 });
  await page.getByRole("button", { name: "Switch to Roasted Espresso" }).last().click();
  await page.screenshot({ path: "frontend/test-results/studio-editor-dark.png", fullPage: true });
  await page.getByRole("button", { name: "Submit Response", exact: true }).click();
  await visible(page.getByRole("heading", { name: "Possible Misconception — Clarifying Follow-Up", exact: true }));
  assert.equal(submissions.at(-1).selected_language, "cpp");
  assert.equal(submissions.at(-1).response_type, "code");
  await visible(page.getByRole("heading", { name: "Good work. Let it settle.", exact: true }));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth);
  await page.screenshot({ path: "frontend/test-results/studio-mobile.png", fullPage: true });
  await page.evaluate(() => sessionStorage.clear());
  mode = "control_static"; current = 0; count = 0; last = null;
  await page.reload();
  await visible(page.getByRole("heading", { name: "Question one", exact: true }));
  await page.getByRole("radio", { name: /A/ }).check();
  await page.getByRole("button", { name: "Submit Response", exact: true }).click();
  await visible(page.getByRole("heading", { name: "Control Baseline (Correctness-Only)", exact: true }));
  assert.equal(await page.getByText("M-BOUNDARY", { exact: true }).count(), 0);
  for (const type of ["code_tracing", "bug_identification"]) {
    await page.evaluate(() => sessionStorage.clear());
    questions[0] = q("one", type); current = 0; count = 0; last = null;
    await page.reload();
    await visible(page.getByRole("heading", { name: "Question one", exact: true }));
    if (type === "code_tracing") await page.getByLabel("Trace the code and give its output", { exact: true }).fill("0, 1, 2");
    else {
      await visible(page.locator(".monaco-editor"));
      await page.locator(".monaco-editor .view-lines").click();
      await page.keyboard.press("ControlOrMeta+A");
      await page.keyboard.type("return values[-1]");
    }
    await page.getByRole("button", { name: "Submit Response", exact: true }).click();
    await visible(page.getByRole("heading", { name: "Control Baseline (Correctness-Only)", exact: true }));
    assert.equal(submissions.at(-1).response_type, type === "code_tracing" ? "text" : "code");
  }
  await page.evaluate(() => sessionStorage.clear());
  last = { attempt: { ...submissions.at(-1), attempt_id: "pending", attempt_number: 1, status: "received", execution_status: "not_run" }, analysis: null, retryable: false };
  await page.reload();
  await visible(page.getByRole("button", { name: "Check Analysis Status", exact: true }));
  assert.equal(await page.getByRole("button", { name: "Retry AI Analysis", exact: true }).count(), 0);
  last = analyzed(last.attempt);
  await page.getByRole("button", { name: "Check Analysis Status", exact: true }).click();
  await visible(page.getByRole("heading", { name: "Control Baseline (Correctness-Only)", exact: true }));
  assert.deepEqual(errors, []);
  console.log("PASS: all input families, real Monaco, hints, reveal penalty, exact idempotent replay, failed-attempt reload/retry, high/medium/abstention/control feedback, next-slot reset, completion, dark theme, mobile width; no browser exceptions.");
} finally { await browser.close(); }
