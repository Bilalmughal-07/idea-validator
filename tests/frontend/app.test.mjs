import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

import { JSDOM } from "jsdom";
import { friendlyError, RequestError } from "../../web/errors.js";

const indexHtml = await readFile(new URL("../../web/index.html", import.meta.url), "utf8");
const appUrl = new URL("../../web/app.js", import.meta.url);

const testAccount = { user_id: "student_42", email: "student@example.com" };
const testProfile = {
  user_id: testAccount.user_id, skills: ["Python"], hours_per_week: 10,
  weeks_available: 12, team_size: 1, compute: "laptop", goal: "portfolio", interests: ["education"],
};

async function signIn() {
  document.querySelector("#email").value = testAccount.email;
  document.querySelector("#password").value = "test-password-2026";
  document.querySelector('[data-auth="login"]').click();
  await new Promise((resolve) => setTimeout(resolve, 0));
}

async function loadApplication(fetchImpl, configure = () => {}, { signedIn = false } = {}) {
  const dom = new JSDOM(indexHtml, { url: "http://localhost/" });
  configure(dom.window);
  const previous = {
    document: globalThis.document,
    window: globalThis.window,
    Event: globalThis.Event,
    fetch: globalThis.fetch,
  };
  Object.assign(globalThis, {
    document: dom.window.document,
    window: dom.window,
    Event: dom.window.Event,
    fetch: signedIn ? (path, options) => {
      if (path === "/auth/login") return response({ access_token: "test-token", user: testAccount });
      if (path === "/profile") return response(testProfile);
      if (path === "/history") return response([]);
      return fetchImpl(path, options);
    } : fetchImpl,
  });
  await import(`${appUrl.href}?test=${crypto.randomUUID()}`);
  if (signedIn) await signIn();
  return {
    dom,
    restore() {
      dom.window.close();
      Object.assign(globalThis, previous);
    },
  };
}

function response(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    async json() {
      return body;
    },
  };
}

test("signup opens the workspace and sign-out clears the previous account and late history", async () => {
  let finishHistory;
  const pendingHistory = new Promise((resolve) => { finishHistory = resolve; });
  const calls = [];
  const app = await loadApplication(async (path) => {
    calls.push(path);
    if (path === "/auth/register") return response({ access_token: "test-token", user: testAccount }, 201);
    if (path === "/history") return pendingHistory;
    throw new Error(`unexpected request: ${path}`);
  });
  try {
    assert.equal(document.querySelector("#workspace").hidden, true);
    document.querySelector('[data-kind="discover"]').click();
    assert.deepEqual(calls, []);
    document.querySelector("#email").value = testAccount.email;
    document.querySelector("#password").value = "test-password-2026";
    document.querySelector('[data-auth="register"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(document.querySelector("#auth-panel").hidden, true);
    assert.equal(document.querySelector("#workspace").hidden, false);
    assert.equal(document.querySelector("#password").value, "");
    assert.match(document.querySelector("#toast-region").textContent, /Account created/);
    document.querySelector('[data-kind="discover"]').click();
    assert.match(document.querySelector("#toast-region").textContent, /Save your student profile/);
    document.querySelector("#skills").value = "Previous account skill";
    document.querySelector('[data-auth="logout"]').click();
    finishHistory(response([{ run_id: "old", kind: "validate", status: "completed" }]));
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(document.querySelector("#auth-panel").hidden, false);
    assert.equal(document.querySelector("#workspace").hidden, true);
    assert.equal(document.querySelector("#signed-in-user").textContent, "");
    assert.equal(document.querySelector("#history-list").childElementCount, 0);
    assert.equal(document.querySelector("#skills").value, "python, research");
    assert.match(document.querySelector("#toast-region").textContent, /signed out/);
  } finally {
    app.restore();
  }
});

test("sign-in reports friendly errors and leaves the workspace hidden", async () => {
  const app = await loadApplication(async (path) => {
    assert.equal(path, "/auth/login");
    return response({ detail: "profile service rejected the request" }, 401);
  });
  try {
    await signIn();
    assert.equal(document.querySelector("#workspace").hidden, true);
    assert.equal(document.querySelector("#auth-status").textContent, "Signed out");
    assert.equal(document.querySelector("#toast-region [role=alert]").textContent,
      "That email or password is incorrect. Check both and try again.");
  } finally {
    app.restore();
  }
});

test("errors explain rejected fields, stale workflow actions, and connection problems", () => {
  const invalidProfile = new RequestError(422, [{
    loc: ["body", "hours_per_week"], type: "less_than_equal", ctx: { le: 168 },
    input: "private payload", msg: "raw server validation message",
  }]);
  assert.equal(friendlyError(invalidProfile, "save your profile"), "Hours per week must be no more than 168.");
  assert.match(friendlyError(new RequestError(409, "profile service rejected the request"), "create your account"),
    /email already has an account.*Sign in/);
  assert.match(friendlyError(new RequestError(409, "run is not waiting for approval"), "approve deep search"),
    /no longer waiting.*History/);
  assert.match(friendlyError(new RequestError(503, "run service is unavailable"), "start Discover"),
    /start Discover.*workflow service.*HTTP 503/);
  assert.match(friendlyError(new RequestError("network"), "load the run result"),
    /load the run result.*couldn’t reach.*local app is running/);
  assert.equal(friendlyError(new RequestError(418, "private server details"), "open the saved run"),
    "Couldn’t open the saved run. The server rejected the request (HTTP 418). Reload the page and try again.");
});

test("sidebar navigation keeps forms separate and applies the saved research defaults", async () => {
  const app = await loadApplication(async (path) => {
    throw new Error(`unexpected request: ${path}`);
  }, undefined, { signedIn: true });
  try {
    const toggle = document.querySelector("#menu-toggle");
    assert.equal(document.querySelector('[aria-current="page"]').textContent, "Dashboard");
    assert.equal(document.querySelectorAll("[data-panel]:not([hidden])").length, 1);
    toggle.click();
    document.querySelector('[data-view="settings"]').click();
    assert.equal(document.querySelector('[aria-current="page"]').textContent, "Settings");
    document.querySelector("#default-niche").value = "climate";
    document.querySelector("#default-deep-search").checked = true;
    document.querySelector("#settings-form button").click();
    assert.match(document.querySelector("#settings-status").textContent, /Settings saved/);
    toggle.click();
    document.querySelector('[data-view="discover"]').click();
    assert.equal(document.querySelector("#discover").hidden, false);
    assert.equal(document.querySelector("#validate").hidden, true);
    assert.equal(document.querySelector("#niche").value, "climate");
    assert.equal(document.querySelector("#deep-search").checked, true);
    toggle.click();
    document.querySelector('[data-view="validate"]').click();
    assert.equal(document.querySelector("#discover").hidden, true);
    assert.equal(document.querySelector("#validate").hidden, false);
    assert.equal(document.querySelector("#validate-deep-search").checked, true);
  } finally {
    app.restore();
  }
});

test("the top-right sidebar button opens and closes the drawer with accessible focus", async () => {
  const app = await loadApplication(async (path) => {
    throw new Error(`unexpected request: ${path}`);
  }, undefined, { signedIn: true });
  try {
    const workspace = document.querySelector("#workspace");
    const toggle = document.querySelector(".topbar #menu-toggle");
    const sidebar = document.querySelector("#workspace-sidebar");
    const dashboard = document.querySelector("#dashboard");
    const activeLink = sidebar.querySelector('[aria-current="page"]');
    const assertClosed = () => {
      assert.equal(workspace.hasAttribute("data-sidebar-open"), false);
      assert.equal(sidebar.hasAttribute("inert"), true);
      assert.equal(dashboard.hasAttribute("inert"), false);
      assert.equal(toggle.getAttribute("aria-expanded"), "false");
    };
    assertClosed();
    toggle.click();
    assert.equal(workspace.hasAttribute("data-sidebar-open"), true);
    assert.equal(toggle.getAttribute("aria-expanded"), "true");
    assert.equal(document.activeElement, activeLink);
    assert.equal(sidebar.hasAttribute("inert"), false);
    assert.equal(dashboard.hasAttribute("inert"), true);
    toggle.click();
    assertClosed();
    assert.equal(document.activeElement, toggle);

    toggle.click();
    activeLink.dispatchEvent(new window.KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    assertClosed();
    assert.equal(document.activeElement, toggle);

    toggle.click();
    document.querySelector("#sidebar-backdrop").click();
    assertClosed();

    toggle.click();
    sidebar.querySelector('[data-view="discover"]').click();
    assertClosed();
    assert.equal(document.activeElement, document.querySelector("#discover h1"));
  } finally {
    app.restore();
  }
});

test("deep search shows the approval state and decline does not start a pipeline", async () => {
  const calls = [];
  const app = await loadApplication(async (path, options = {}) => {
    calls.push({ path, options });
    if (path === "/discover") return response({ run_id: "run_ui", status: "waiting_for_approval" }, 202);
    if (path === "/runs/run_ui") {
      return response({
        run_id: "run_ui",
        status: "waiting_for_approval",
        pending_cost_usd: 0.05,
        events: [],
      });
    }
    if (path === "/runs/run_ui/approve") {
      return response({
        run_id: "run_ui",
        status: "cancelled",
        pending_cost_usd: 0,
        events: [{ kind: "run_cancelled", message: "approval declined" }],
      });
    }
    throw new Error(`unexpected request: ${path}`);
  }, undefined, { signedIn: true });

  try {
    document.querySelector("#deep-search").checked = true;
    document.querySelector('[data-kind="discover"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    await new Promise((resolve) => setTimeout(resolve, 0));

    assert.equal(document.querySelector("#approval-controls").hidden, false);
    assert.match(document.querySelector("#approval-cost").textContent, /\$0\.05/);
    const discover = calls.find((call) => call.path === "/discover");
    assert.equal(JSON.parse(discover.options.body).deep_search, true);
    assert.equal(JSON.parse(discover.options.body).niche, null);

    document.querySelector('[data-approval="decline"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    const approval = calls.find((call) => call.path === "/runs/run_ui/approve");
    assert.equal(JSON.parse(approval.options.body).decision, "decline");
    assert.equal(document.querySelector("#approval-controls").hidden, true);
  } finally {
    app.restore();
  }
});

test("login loads the saved profile and saving sends only editable fields", async () => {
  const account = { user_id: "student_42", email: "student@example.com" };
  const saved = {
    user_id: account.user_id,
    skills: ["Python", "Research"],
    hours_per_week: 14,
    weeks_available: 8,
    team_size: 3,
    compute: "laptop",
    goal: "portfolio",
    interests: ["education"],
  };
  const updates = [];
  const app = await loadApplication(async (path, options = {}) => {
    if (path === "/auth/login") return response({ access_token: "test-token", user: account });
    if (path === "/history") return response([]);
    if (path === "/profile" && options.headers.authorization === "Bearer test-token") {
      if (options.method === "PUT") updates.push(JSON.parse(options.body));
      return response(saved);
    }
    throw new Error(`unexpected request: ${path}`);
  });

  try {
    document.querySelector("#email").value = account.email;
    document.querySelector("#password").value = "test-password-2026";
    document.querySelector('[data-auth="login"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(document.querySelector("#user-id").value, account.user_id);
    assert.equal(document.querySelector("#user-id").readOnly, true);
    assert.equal(document.querySelector("#skills").value, "Python, Research");
    assert.equal(document.querySelector("#hours").value, "14");

    document.querySelector("#hours").value = "16";
    document.querySelector('[data-auth="save-profile"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    const { user_id: accountId, ...editable } = saved;
    assert.equal(accountId, account.user_id);
    assert.deepEqual(updates, [{ ...editable, hours_per_week: 16 }]);
    assert.equal(document.querySelector("#profile-status").textContent, "Profile saved.");
  } finally {
    app.restore();
  }
});

test("validation renders the M11 verdict, all gates and six evidence-linked scores", async () => {
  const weights = {
    demand_pain: 30, competition: 15, differentiation: 20, feasibility: 15, risk: 10, learning: 10,
  };
  const verdict = {
    idea_id: "idea_1",
    verdict: "INSUFFICIENT_EVIDENCE",
    score: 76,
    confidence: 0.72,
    stability: "BORDERLINE",
    weakest_dimension: "differentiation",
    gates: { evidence: "fail", feasibility: "pass", risk: "pass", duplicate: "pass" },
    gate_explanations: { evidence: "Found 2 independent sources across 1 platform." },
    weights,
    scores: Object.keys(weights).map((dimension) => ({
      dimension, score: 3.5, reason: "A <strong>quoted phrase</strong> informed the score.",
      evidence_ids: ["ev_valid", "ev_valid", "ev_invalid", "ev_missing"],
    })),
  };
  const reason = "Need at least 3 independent sources across at least 2 platforms.";
  const evidence = [
    { evidence_id: "ev_valid", source: "Public discussion", url: "https://example.com/thread", quote: "<img src=x>" },
    { evidence_id: "ev_invalid", source: "Untrusted", url: "javascript:void(0)", quote: "Plain text" },
  ];
  const app = await loadApplication(async (path, options) => {
    if (path === "/validate") {
      assert.equal(JSON.parse(options.body).idea, "Study planner for students\n\nA checklist around changing work shifts.");
      return response({ run_id: "run_verdict" }, 202);
    }
    if (path === "/runs/run_verdict") {
      return response({
        run_id: "run_verdict", kind: "validate", status: "completed", events: [], verdict,
        result: { outcome: "completed", candidates: [], evidence, verdict, reason },
      });
    }
    throw new Error(`unexpected request: ${path}`);
  }, undefined, { signedIn: true });

  try {
    document.querySelector("#idea").value = "Study planner for students";
    document.querySelector("#idea-description").value = "A checklist around changing work shifts.";
    document.querySelector('[data-kind="validate"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    const result = document.querySelector("#result");
    assert.equal(result.querySelector("h3").textContent, "Insufficient evidence");
    assert.deepEqual([...result.querySelectorAll("dd")].map((item) => item.textContent), [
      "76 / 100", new Intl.NumberFormat(undefined, { style: "percent" }).format(0.72), "Borderline", "Differentiation",
    ]);
    assert.ok(result.textContent.includes(reason));
    assert.match(result.querySelector(".gate-fail").closest("li").textContent, /Found 2 independent sources/);
    assert.equal(result.querySelectorAll('[aria-label="Verdict gates"] > li').length, 4);
    const scores = [...result.querySelectorAll('[aria-label="Dimension scores"] > li')];
    assert.equal(scores.length, 6);
    assert.match(scores[0].textContent, /30% weight/);
    for (const score of scores) {
      assert.equal(score.querySelector("p").textContent, verdict.scores[0].reason);
      assert.deepEqual([...score.querySelectorAll("a")].map((link) => link.href), ["https://example.com/thread"]);
      assert.match(score.textContent, /ev_invalid \(source unavailable\)/);
      assert.match(score.textContent, /ev_missing \(source unavailable\)/);
    }
    assert.equal(result.querySelector("blockquote").textContent, "<img src=x>");
    assert.equal(result.querySelector("img"), null);
    assert.equal(result.querySelector('a[href^="javascript:"]'), null);
  } finally {
    app.restore();
  }
});

test("discovery keeps the API candidates and explains abstention without a verdict", async () => {
  const reason = "The scorer abstained for every candidate.";
  const app = await loadApplication(async (path) => {
    if (path === "/discover") return response({ run_id: "run_abstained" }, 202);
    if (path === "/runs/run_abstained") {
      return response({
        run_id: "run_abstained", kind: "discover", status: "completed", events: [], verdict: null,
        result: {
          outcome: "insufficient_evidence", verdict: null, reason,
          candidates: [{
            idea_id: "idea_1", title: "Study group planner", summary: "Coordinate group schedules.",
            rank: 1, score: null, verdict: null, reason: "Scoring abstained.", evidence_ids: ["ev_1"],
          }],
          evidence: [{ evidence_id: "ev_1", source: "Public discussion", url: "https://example.com/schedule", quote: "Our schedules conflict." }],
        },
      });
    }
    throw new Error(`unexpected request: ${path}`);
  }, undefined, { signedIn: true });

  try {
    document.querySelector('[data-kind="discover"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    const result = document.querySelector("#result");
    assert.equal(result.querySelector("h3").textContent, "Insufficient evidence");
    assert.ok(result.textContent.includes(reason));
    assert.equal(result.querySelector('[aria-label="Verdict details"]'), null);
    const candidate = result.querySelector('[aria-label="Discovered ideas"] ol li');
    assert.match(candidate.textContent, /1\. Study group planner/);
    assert.equal(candidate.querySelector("a").href, "https://example.com/schedule");
  } finally {
    app.restore();
  }
});

test("each ranked Discover candidate opens its own verdict and source links", async () => {
  const evidence = [
    { evidence_id: "ev_a", source: "Public study", url: "https://example.com/a", quote: "Study A" },
    { evidence_id: "ev_b", source: "Public study", url: "https://example.com/b", quote: "Study B" },
  ];
  const ideas = ["Study planner", "Peer notes"].map((title, index) => {
    const item = evidence[index];
    const ideaId = `idea_${index}`;
    const verdict = index === 0 ? "GO" : "PIVOT";
    const score = index === 0 ? 80 : 63;
    return {
      idea_id: ideaId, title, summary: title, rank: index + 1, score, verdict,
      reason: "Coverage according to M11", evidence_ids: [item.evidence_id],
      verdict_details: {
        idea_id: ideaId, verdict, score, confidence: 0.8, stability: "STABLE",
        gates: { evidence: "pass", feasibility: "pass", risk: "pass", duplicate: "pass" },
        gate_explanations: {}, weights: { demand_pain: 15 },
        scores: [{ dimension: "demand_pain", score: 4, reason: "Evidence from the study", evidence_ids: [item.evidence_id] }],
      },
    };
  });
  const app = await loadApplication(async (path) => {
    if (path === "/discover") return response({ run_id: "run_ranked" }, 202);
    if (path === "/runs/run_ranked") {
      return response({
        run_id: "run_ranked", kind: "discover", status: "completed", events: [],
        result: { outcome: "completed", verdict: ideas[0].verdict_details, candidates: ideas, evidence, reason: null },
      });
    }
    throw new Error(`unexpected request: ${path}`);
  }, undefined, { signedIn: true });

  try {
    document.querySelector('[data-kind="discover"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    const ranked = [...document.querySelectorAll('[aria-label="Discovered ideas"] > ol > li')];
    assert.deepEqual(ranked.map((item) => item.querySelector("strong").textContent), ["1. Study planner", "2. Peer notes"]);
    const first = ranked[0].querySelector("details");
    const second = ranked[1].querySelector("details");
    assert.equal(first.open, true);
    assert.equal(second.open, false);
    second.querySelector("summary").click();
    assert.equal(second.open, true);
    assert.equal(second.querySelector("h3").textContent, "Pivot");
    assert.equal(second.querySelector("a").href, "https://example.com/b");
    assert.equal(document.querySelectorAll('[aria-label="Verdict details"]').length, 2);
  } finally {
    app.restore();
  }
});

test("live events show tools and spend before the final run is fetched", async () => {
  const calls = [];
  let stream;
  const app = await loadApplication(async (path, options = {}) => {
    calls.push(path);
    if (path === "/discover") {
      assert.equal(JSON.parse(options.body).live_events, true);
      return response({ run_id: "run_live", status: "queued" }, 202);
    }
    if (path === "/runs/run_live") {
      return response({
        run_id: "run_live", kind: "discover", status: "completed", spent_usd: 0.003,
        events: [], result: {
          outcome: "insufficient_evidence", reason: "No citable results", verdict: null,
          candidates: [], evidence: [],
        },
      });
    }
    throw new Error(`unexpected request: ${path}`);
  }, (window) => {
    window.EventSource = class extends window.EventTarget {
      static CLOSED = 2;
      readyState = 1;

      constructor(url) {
        super();
        assert.equal(url, "/runs/run_live/events?follow=1");
        stream = this;
      }

      send(type, value) {
        this.dispatchEvent(new window.MessageEvent(type, { data: JSON.stringify(value) }));
      }

      close() {
        this.readyState = 2;
      }
    };
  }, { signedIn: true });

  try {
    document.querySelector('[data-kind="discover"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    stream.send("run_state", { status: "running", spent_usd: 0.003 });
    const event = { sequence: 4, kind: "tool_call", message: "tool started", agent: "retrieval", tool: "search_kb" };
    stream.send("run_event", event);
    stream.send("run_event", event);
    assert.deepEqual(calls, ["/discover"]);
    assert.equal(document.querySelector("#status").textContent, "In progress");
    assert.equal(document.querySelector("#run-spend").textContent, "Spent $0.003");
    assert.equal(document.querySelectorAll("#events li").length, 1);
    assert.match(document.querySelector("#events li").textContent, /Evidence researcher · Calling: Search knowledge base/);
    assert.match(document.querySelector("#current-agent").textContent, /Running now: Evidence researcher/);
    stream.send("run_event", { ...event, sequence: 5, agent: "scoring", tool: "score" });
    assert.match(document.querySelector("#events li").textContent, /Completed: Search knowledge base/);
    document.querySelector('[data-view="run-activity"]').click();
    assert.ok(document.querySelector("#run-activity #live-run"));
    assert.match(document.querySelector("#current-agent").textContent, /Rubric scorer/);

    stream.send("run_state", { status: "waiting_for_approval", pending_cost_usd: 0.05 });
    assert.equal(document.querySelector("#approval-controls").hidden, false);
    assert.match(document.querySelector("#approval-cost").textContent, /\$0\.05/);

    stream.send("end", {});
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(stream.readyState, 2);
    assert.deepEqual(calls, ["/discover", "/runs/run_live"]);
    assert.equal(document.querySelector("#status").textContent, "Completed");
    assert.equal(document.querySelector("#result h3").textContent, "Insufficient evidence");
  } finally {
    app.restore();
  }
});

test("a validation question submits the audience and problem on the same run", async () => {
  const question = "Who would use this, and what problem are they trying to solve?";
  const run = { run_id: "run_question", kind: "validate", events: [] };
  let submitted;
  const app = await loadApplication(async (path, options = {}) => {
    if (path === "/validate") return response({ ...run, status: "waiting_for_answer" }, 202);
    if (path === "/runs/run_question") {
      return response({ ...run, status: "waiting_for_answer", clarification_question: question });
    }
    if (path === "/runs/run_question/answer") {
      submitted = JSON.parse(options.body);
      return response({
        ...run, status: "completed",
        result: { outcome: "insufficient_evidence", reason: "No matched evidence", candidates: [], evidence: [], verdict: null },
      });
    }
    throw new Error(`unexpected request: ${path}`);
  }, undefined, { signedIn: true });

  try {
    document.querySelector("#idea").value = "An app";
    document.querySelector('[data-kind="validate"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    const form = document.querySelector("#clarification-form");
    assert.equal(form.hidden, false);
    assert.equal(form.querySelector("h3").textContent, question);
    document.querySelector("#answer-audience").value = "Part-time students";
    document.querySelector("#answer-problem").value = "Plan study around work shifts";
    form.querySelector("button").click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.deepEqual(submitted, { audience: "Part-time students", problem: "Plan study around work shifts" });
    assert.equal(form.hidden, true);
    assert.equal(document.querySelector("#result h3").textContent, "Insufficient evidence");
  } finally {
    app.restore();
  }
});

test("a proposed revision shows version 2 and preserves the first version", async () => {
  const account = { user_id: "student_42", email: "student@example.com" };
  const profile = {
    ...account, skills: ["Python"], hours_per_week: 10, weeks_available: 12,
    team_size: 1, compute: "laptop", goal: "portfolio", interests: ["education"],
  };
  const weights = {
    demand_pain: 30, competition: 15, differentiation: 20,
    feasibility: 15, risk: 10, learning: 10,
  };
  const verdict = (version) => ({
    idea_id: "idea_one", version, verdict: "INSUFFICIENT_EVIDENCE", score: 54,
    confidence: 0.6, stability: "STABLE", weights,
    gates: { evidence: "fail", feasibility: "pass", risk: "pass", duplicate: "pass" },
    gate_explanations: {},
    scores: Object.keys(weights).map((dimension) => ({
      dimension, score: 3, reason: "A cited source", evidence_ids: ["ev_1"],
    })),
    what_would_make_go: version === 1
      ? [{ change: "Add independent sources.", new_score: 62, new_verdict: "PIVOT" }]
      : [],
  });
  const snapshot = (version) => ({
    run_id: `run_${version}`, kind: "validate", status: "completed", events: [],
    verdict: verdict(version),
    result: {
      outcome: "completed", verdict: verdict(version), reason: null,
      evidence: [{ evidence_id: "ev_1", source: "Public", url: "https://example.com", quote: "A cited source" }],
      candidates: [{
        idea_id: "idea_one", title: "Study planner", summary: "Study planner for students",
        evidence_ids: ["ev_1"], rank: 1, score: 54,
        verdict: "INSUFFICIENT_EVIDENCE", reason: "More evidence needed",
      }],
    },
  });
  let application;
  const app = await loadApplication(async (path, options = {}) => {
    if (path === "/auth/login") return response({ access_token: "test-token", user: account });
    if (path === "/profile") return response(profile);
    if (path === "/history") return response([snapshot(1), snapshot(2)]);
    if (path === "/validate") return response({ run_id: "run_1" }, 202);
    if (path === "/runs/run_1/what-if") {
      application = JSON.parse(options.body);
      return response({ run_id: "run_2" }, 202);
    }
    if (path === "/runs/run_1/versions" || path === "/runs/run_2/versions") {
      return response([snapshot(1), snapshot(2)]);
    }
    if (path === "/runs/run_1") return response(snapshot(1));
    if (path === "/runs/run_2") return response(snapshot(2));
    throw new Error(`unexpected request: ${path}`);
  });

  try {
    document.querySelector("#email").value = account.email;
    document.querySelector("#password").value = "test-password-2026";
    document.querySelector('[data-auth="login"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    document.querySelector("#idea").value = "Study planner for students";
    document.querySelector('[data-kind="validate"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    const revised = document.querySelector("#revised-idea");
    revised.value = "Study planner with peer accountability sessions";
    document.querySelector("[data-proposal-index]").click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.deepEqual(application, {
      proposal_index: 0, revised_idea: "Study planner with peer accountability sessions",
    });
    assert.match(document.querySelector("#result h3").textContent, /Version 2/);
    document.querySelector('[data-history="versions"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(document.querySelectorAll("[data-version-run-id]").length, 2);
    document.querySelector('[data-version-run-id="run_1"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(document.querySelector("#result h3").textContent, "Insufficient evidence");
  } finally {
    app.restore();
  }
});

test("saved history compares two scored ideas with all six cited dimensions", async () => {
  const weights = {
    demand_pain: 30, competition: 15, differentiation: 20,
    feasibility: 15, risk: 10, learning: 10,
  };
  const snapshot = (ideaId, runId) => {
    const verdict = {
      idea_id: ideaId, version: 1, verdict: "INSUFFICIENT_EVIDENCE", score: 55,
      confidence: 0.5, stability: "BORDERLINE", weights,
      gates: { evidence: "fail", feasibility: "pass", risk: "pass", duplicate: "pass" },
      gate_explanations: {},
      scores: Object.keys(weights).map((dimension) => ({
        dimension, score: 3, reason: "A public source supports this score", evidence_ids: ["ev_1"],
      })),
    };
    return {
      run_id: runId, kind: "validate", status: "completed", events: [], verdict,
      result: {
        outcome: "completed", query: `Idea ${ideaId}`, verdict, reason: null,
        evidence: [{ evidence_id: "ev_1", source: "Public", url: "https://example.com", quote: "Evidence" }],
        candidates: [{ idea_id: ideaId, summary: `Idea ${ideaId}` }],
      },
    };
  };
  const left = snapshot("idea_1", "run_1");
  const revision = snapshot("idea_1", "run_revision");
  revision.verdict.version = 2;
  const right = snapshot("idea_2", "run_2");
  const calls = [];
  const app = await loadApplication(async (path, options = {}) => {
    calls.push({ path, options });
    if (path === "/auth/login") {
      return response({ access_token: "test-token", user: { user_id: "student_42", email: "student@example.com" } });
    }
    if (path === "/profile") return response(null, 404);
    if (path === "/history") return response([left, revision, right]);
    if (path === "/compare?left=run_1&right=run_2") return response({ left, right });
    throw new Error(`unexpected request: ${path}`);
  });
  try {
    await signIn();
    assert.equal(document.querySelectorAll("#history-list li").length, 3);
    assert.equal(document.querySelectorAll("#ideas-list li").length, 2);
    assert.match(document.querySelector("#ideas-list li").textContent, /Version 2/);
    assert.equal(document.querySelector("#compare-right").value, "run_2");
    document.querySelector("#compare-right").value = "run_revision";
    document.querySelector("#compare-ideas").click();
    assert.match(document.querySelector("#compare-status").textContent, /Two versions of the same idea/);
    assert.ok(!calls.some(({ path }) => path.startsWith("/compare?")));
    document.querySelector("#compare-left").value = "run_1";
    document.querySelector("#compare-right").value = "run_2";
    document.querySelector("#compare-ideas").click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(document.querySelectorAll("#comparison .comparison-grid > section").length, 2);
    assert.equal(document.querySelectorAll('#comparison [aria-label="Dimension scores"] > li').length, 12);
    assert.equal(document.querySelectorAll("#comparison a").length, 12);
    assert.ok(calls.some(({ path, options }) => path.startsWith("/compare?")
      && options.headers.authorization === "Bearer test-token"));
  } finally {
    app.restore();
  }
});

test("supported objection creates and displays a new M11 verdict version", async () => {
  const weights = {
    demand_pain: 30, competition: 15, differentiation: 20,
    feasibility: 15, risk: 10, learning: 10,
  };
  const verdict = {
    idea_id: "idea_1", version: 1, verdict: "INSUFFICIENT_EVIDENCE", score: 55,
    confidence: 0.5, stability: "BORDERLINE", weights,
    gates: { evidence: "fail", feasibility: "pass", risk: "pass", duplicate: "pass" },
    gate_explanations: {},
    scores: Object.keys(weights).map((dimension) => ({
      dimension, score: 3, reason: "A cited source", evidence_ids: ["ev_1"],
    })),
  };
  const run = {
    run_id: "run_challenge", kind: "validate", status: "completed", events: [], verdict,
    challenge_reviews: [],
    result: {
      outcome: "completed", query: "Study planner", candidates: [], verdict, reason: null,
      evidence: [{ evidence_id: "ev_1", source: "Public", url: "https://example.com", quote: "Customers report a painful problem" }],
    },
  };
  const revisedVerdict = {
    ...verdict, version: 2, run_id: "run_challenged_2",
    scores: verdict.scores.map((score, index) => index === 0 ? { ...score, score: 2.5, confidence: 0.4 } : score),
  };
  const revisedRun = {
    ...run, run_id: "run_challenged_2", parent_run_id: "run_challenge",
    verdict: revisedVerdict,
    result: { ...run.result, verdict: revisedVerdict },
    challenge_reviews: [{
      idea_id: "idea_1", dimension: "demand_pain", claim: "A cited source",
      action: "remove", reason: "objection terms are present in cited evidence",
      evidence_ids: ["ev_1"],
    }],
  };
  const calls = [];
  const app = await loadApplication(async (path, options = {}) => {
    calls.push({ path, options });
    if (path === "/auth/login") {
      return response({ access_token: "test-token", user: { user_id: "student_42", email: "student@example.com" } });
    }
    if (path === "/profile") return response(testProfile);
    if (path === "/history") return response([run, revisedRun]);
    if (path === "/validate") return response({ run_id: "run_challenge" }, 202);
    if (path === "/runs/run_challenge") return response(run);
    if (path === "/runs/run_challenged_2") return response(revisedRun);
    if (path === "/runs/run_challenge/challenge") {
      return response({
        claim: "Customers report a painful problem", accepted: true, action: "remove",
        reason: "objection terms are present in cited evidence",
        evidence_ids: ["ev_1"], missing_terms: [], revised_run_id: "run_challenged_2",
      });
    }
    throw new Error(`unexpected request: ${path}`);
  });
  try {
    await signIn();
    document.querySelector("#idea").value = "Study planner for students";
    document.querySelector('[data-kind="validate"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    document.querySelector(".challenge-objection").value = "Customers report a painful problem";
    document.querySelector('[data-challenge-dimension="demand_pain"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.match(document.querySelector("#result h3").textContent, /Version 2/);
    assert.match(document.querySelector(".challenge-feedback").textContent, /Claim removed/);
    assert.match(document.querySelector(".challenge-feedback").textContent, /M11 recomputed/);
    assert.match(document.querySelector(".challenge-feedback").textContent, /ev_1/);
    assert.match(document.querySelector('[aria-label="Dimension scores"] li p').textContent, /Claim removed/);
    assert.match(document.querySelector('[aria-label="Dimension scores"] li strong').textContent, /2.5/);
    const posted = calls.find(({ path }) => path === "/runs/run_challenge/challenge");
    assert.deepEqual(JSON.parse(posted.options.body), {
      idea_id: "idea_1", dimension: "demand_pain", objection: "Customers report a painful problem",
    });
    assert.equal(posted.options.headers.authorization, "Bearer test-token");
  } finally {
    app.restore();
  }
});
