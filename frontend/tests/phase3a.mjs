import assert from "node:assert/strict";
import { readFile, mkdir } from "node:fs/promises";
import { chromium } from "playwright";

// Browser contract checks use the actual bank, shaped exactly like api/v1 responses.
// Run against Vite: node frontend/tests/phase3a.mjs
const base = process.env.FRONTEND_TEST_URL || "http://127.0.0.1:5173";
const curriculum = JSON.parse(
  await readFile(
    new URL(
      "../../data/processed/algo_adapt/curriculum_tree.json",
      import.meta.url,
    ),
  ),
);
const bank = JSON.parse(
  await readFile(
    new URL(
      "../../data/processed/algo_adapt/question_bank.json",
      import.meta.url,
    ),
  ),
);
const questions = bank.questions
  .filter((q) => q.active !== false)
  .map((q) => ({
    ...Object.fromEntries(
      [
        "question_id",
        "topic_id",
        "concept_id",
        "concept_path",
        "question_type",
        "difficulty",
        "title",
        "statement",
        "options",
      ].map((k) => [k, q[k]]),
    ),
    available_languages: ["python", "java", "cpp"],
    test_cases: (q.test_cases || []).filter((t) => !t.is_hidden),
  }));
assert.ok(questions.length);
const q = questions[0];
function nodes(parent, topic) {
  return curriculum.concepts
    .filter(
      (c) => c.parent_concept_id === parent && c.topic_id === topic.topic_id,
    )
    .map((c) => {
      const children = nodes(c.concept_id, topic);
      return {
        ...c,
        prerequisite_ids_json: c.prerequisite_ids,
        color_hex: topic.color_hex,
        concepts: children,
        question_count:
          questions.filter((q) => q.concept_id === c.concept_id).length +
          children.reduce((n, c) => n + c.question_count, 0),
        mastery_score: 0.5,
        mastery_status: "not_assessed",
        eligible_attempts: 0,
      };
    });
}
const tree = curriculum.topics.map((t) => ({ ...t, concepts: nodes(null, t) }));
const mastery = {
  concept_id: q.concept_id,
  alpha: 3,
  beta: 4,
  mastery_score: 3 / 7,
  effective_evidence: 3,
  eligible_attempts: 3,
  status: "developing",
};
const candidate = {
  misconception_id: "TEST-CANDIDATE",
  confidence: 0.85,
  supporting_evidence: ["Skipped the final comparison."],
};
const attempt = {
  attempt_id: "attempt-test",
  assessment_id: "assessment-test",
  question_id: q.question_id,
  response_type: "coding",
  submitted_answer: "return True",
  reasoning_text: "Compare both ends.",
  selected_language: "python",
  hint_level: 0,
  solution_revealed: false,
  elapsed_seconds: 12,
  status: "complete",
  execution_status: "not_run",
  submitted_at: "2026-12-10T09:00:00Z",
};
const history = {
  ...attempt,
  question_title: q.title,
  concept_path: q.concept_path,
  correctness: "incorrect",
  candidate_misconceptions: [candidate],
  reason_codes: ["REMEDIATE_MISCONCEPTION"],
};
const decision = {
  reason_code: "REMEDIATE_MISCONCEPTION",
  policy_version: "test-policy",
};
const progress = {
  summary: {
    total_attempts: 1,
    accuracy: 0,
    concepts_assessed: 1,
    concepts_mastered: 0,
  },
  concepts: [mastery],
  topics: tree.map((t) => ({
    topic_id: t.topic_id,
    name: t.name,
    concepts_assessed: t.topic_id === q.topic_id ? 1 : 0,
    concepts_mastered: 0,
    mastery_score: t.topic_id === q.topic_id ? 3 / 7 : null,
  })),
  recurring_candidate_misconceptions: [
    {
      misconception_id: candidate.misconception_id,
      count: 1,
      evidence: candidate.supporting_evidence,
    },
  ],
  recommendation: { concept_id: q.concept_id, topic_id: q.topic_id },
};
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({
  viewport: { width: 1440, height: 1000 },
  reducedMotion: "reduce",
});
// Keep these offline contract checks independent of Google Fonts availability.
await page.route("https://fonts.googleapis.com/**", (route) =>
  route.fulfill({ contentType: "text/css", body: "" }),
);
const errors = [],
  launches = [],
  unexpected = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (msg) => {
  if (msg.type() === "error" && !msg.text().includes("401"))
    errors.push(msg.text());
});
let unauthorized = false;
await page.route("**/api/v1/**", async (route) => {
  const request = route.request(),
    url = new URL(request.url()),
    path = url.pathname.replace("/api/v1", "");
  let data,
    status = 200;
  if (path === "/health")
    data = { status: "ok", llm_model: "openai/gpt-oss-120b" };
  else if (path === "/auth/login" || path === "/auth/register") {
    const body = request.postDataJSON();
    assert.ok(body.email && body.password);
    if (path === "/auth/register") assert.ok(body.full_name);
    data = {
      access_token: "test-token",
      user: { id: "test-user", full_name: "Demo Learner", email: body.email },
    };
  } else if (unauthorized) {
    status = 401;
    data = {
      code: "HTTP_401",
      message: "Session expired",
      request_id: "test-request",
      field_errors: [],
    };
  } else if (path === "/me")
    data = {
      id: "test-user",
      full_name: "Demo Learner",
      email: "demo@algoadapt.dev",
    };
  else if (path === "/curriculum/tree") data = tree;
  else if (path === "/curriculum/topics") data = curriculum.topics;
  else if (path === "/learners/me/progress") data = progress;
  else if (path === "/learners/me/history")
    data = { items: [history], total: 1, page: 1, page_size: 100 };
  else if (path === "/questions") {
    const p = Number(url.searchParams.get("page") || 1),
      s = Number(url.searchParams.get("page_size") || 20);
    data = {
      items: questions.slice((p - 1) * s, p * s),
      total: questions.length,
      page: p,
      page_size: s,
    };
  } else if (path.startsWith("/questions/"))
    data = questions.find(
      (q) => q.question_id === decodeURIComponent(path.split("/")[2]),
    );
  else if (path === "/assessments" && request.method() === "POST") {
    const body = request.postDataJSON();
    launches.push(body);
    assert.ok(["adaptive", "control_static"].includes(body.mode));
    assert.deepEqual(
      Object.keys(body).sort(),
      (body.scope_type === "concept"
        ? ["mode", "scope_type", "target_concept_id"]
        : body.scope_type === "topic"
          ? ["mode", "scope_type", "target_topic_id"]
          : ["mode", "scope_type"]
      ).sort(),
    );
    data = {
      assessment: {
        assessment_id: "assessment-test",
        ...body,
        status: "in_progress",
      },
      current_question: q,
      decision,
    };
  } else if (path === "/assessments/assessment-test")
    data = {
      assessment: {
        assessment_id: "assessment-test",
        ...(launches.at(-1) || { mode: "adaptive", scope_type: "concept" }),
        status: "in_progress",
      },
      current_question: q,
      attempt_count: 0,
      decision,
    };
  else if (path === "/attempts/attempt-test")
    data = {
      attempt,
      analysis: {
        correctness: "incorrect",
        evidence_json: [
          {
            kind: "code",
            reference: "return True",
            observation: "No element comparison.",
          },
        ],
      },
      feedback_displayed: "Compare the elements at both pointers.",
      next_decision: decision,
    };
  else {
    unexpected.push(path);
    status = 404;
    data = { message: "Unexpected test endpoint" };
  }
  await route.fulfill({
    status,
    json: data,
    headers: { "access-control-allow-origin": "*" },
  });
});
const heading = (name) => page.getByRole("heading", { name, exact: true });
const check = async (locator) => {
  await locator.waitFor({ state: "visible", timeout: 15000 });
};
try {
  await mkdir(new URL("../test-results/", import.meta.url), {
    recursive: true,
  });
  await page.goto(base);
  await check(heading("Every attempt tells a story."));
  await page.screenshot({
    path: "frontend/test-results/landing-light.png",
    fullPage: true,
  });
  await page
    .getByRole("button", { name: "Switch to Roasted Espresso" })
    .click();
  assert.equal(await page.locator("html").getAttribute("data-theme"), "dark");
  await page.reload();
  assert.equal(await page.locator("html").getAttribute("data-theme"), "dark");
  await page.getByRole("button", { name: "Try Demo Learner" }).click();
  await check(heading("Welcome back, Demo."));
  await page.screenshot({
    path: "frontend/test-results/dashboard-dark.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Switch to Warm Paper" }).click();
  await page.screenshot({
    path: "frontend/test-results/dashboard-light.png",
    fullPage: true,
  });
  await page
    .getByRole("button", { name: "Adaptive Diagnostic", exact: true })
    .click();
  await check(heading(q.title));
  assert.equal(launches.at(-1).scope_type, "diagnostic");
  await page.getByRole("link", { name: "Dashboard", exact: true }).click();
  await page
    .getByRole("button", { name: "Adaptive Topic Practice", exact: true })
    .click();
  await check(heading(q.title));
  assert.equal(launches.at(-1).scope_type, "topic");
  await page.getByRole("link", { name: "Dashboard", exact: true }).click();
  await page
    .getByRole("button", { name: "Control Static Baseline", exact: true })
    .click();
  await check(heading(q.title));
  assert.equal(launches.at(-1).mode, "control_static");
  await page.getByRole("link", { name: "Problem Bank", exact: true }).click();
  await page
    .getByRole("textbox", { name: "Search questions" })
    .fill(q.question_id);
  await check(page.getByText(q.title, { exact: true }));
  await page.getByRole("button", { name: "Practice", exact: true }).click();
  await check(heading(q.title));
  assert.equal(launches.at(-1).target_concept_id, q.concept_id);
  await page.goto(base + "/roadmap?concept=" + q.concept_id);
  await check(page.getByRole("dialog"));
  await check(
    page
      .getByText("0.43", { exact: true })
      .or(page.getByText("43%", { exact: true })),
  );
  await page.getByRole("button", { name: "Close inspector" }).click();
  await page.getByRole("dialog").waitFor({ state: "detached" });
  await page.screenshot({
    path: "frontend/test-results/roadmap-light.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Tree list" }).click();
  await page
    .getByRole("textbox", { name: "Search concepts" })
    .fill("Opposite ends");
  await check(page.getByRole("button", { name: /Opposite ends/ }));
  const empty = curriculum.concepts.find(
    (c) => c.is_leaf && !questions.some((q) => q.concept_id === c.concept_id),
  );
  if (empty) {
    await page.goto(base + "/roadmap?concept=" + empty.concept_id);
    await check(page.getByText("Queued for upcoming daily data batch"));
    assert.equal(
      await page
        .getByRole("button", { name: "Start Adaptive Practice" })
        .isDisabled(),
      true,
    );
    await page.getByRole("button", { name: "Close inspector" }).click();
  }
  await page
    .getByRole("link", { name: "Progress & Gaps", exact: true })
    .click();
  await check(heading("Recurring candidate misconceptions"));
  await page.getByRole("button", { name: "Remediate Concept" }).click();
  await check(heading(q.title));
  await page
    .getByRole("link", { name: "Attempt History", exact: true })
    .click();
  await check(page.getByRole("columnheader", { name: "Next Step", exact: true }));
  assert.equal(await page.getByRole("columnheader").count(), 5);
  await check(page.getByRole("cell", { name: "Review Concept Gap", exact: true }));
  await page.getByRole("button", { name: q.title, exact: true }).click();
  await check(page.getByRole("dialog"));
  await check(page.getByText("No element comparison.", { exact: true }));
  await page.getByRole("button", { name: "Close inspector" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("link", { name: "Dashboard", exact: true }).click();
  await check(heading("Welcome back, Demo."));
  await page.screenshot({
    path: "frontend/test-results/dashboard-mobile.png",
    fullPage: true,
  });
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    "Mobile page overflows horizontally",
  );
  unauthorized = true;
  await page.goto(base + "/dashboard");
  await check(heading("Sign in to AlgoAdapt"));
  assert.equal(
    await page.evaluate(() => localStorage.getItem("algoadapt_token")),
    null,
  );
  unauthorized = false;
  await page.goto(base + "/register");
  await page.getByLabel("Full name", { exact: true }).fill("New Learner");
  await page.getByLabel("Email address", { exact: true }).fill("new@example.com");
  await page.getByLabel("Password", { exact: true }).fill("TestPass123!");
  await page.getByRole("button", { name: "Show password" }).click();
  assert.equal(await page.getByLabel("Password", { exact: true }).getAttribute("type"), "text");
  await page.getByRole("button", { name: "Create account", exact: true }).click();
  await check(heading("Welcome back, Demo."));
  await page.getByRole("button", { name: "Log out", exact: true }).click();
  await check(heading("Sign in to AlgoAdapt"));
  await page.getByLabel("Email address", { exact: true }).fill("demo@algoadapt.dev");
  await page.getByLabel("Password", { exact: true }).fill("DemoPass123!");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await check(heading("Welcome back, Demo."));
  assert.deepEqual(unexpected, []);
  assert.deepEqual(errors, []);
  console.log(
    "PASS: public routes, persisted themes, demo auth, four assessment scopes, bank search, map/list/empty branches, progress remediation, attempt drawer, mobile width, stale-session clearing; zero browser errors.",
  );
} finally {
  await browser.close();
}
