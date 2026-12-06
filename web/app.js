import { showComparison, showResult } from "./verdict.js";

/** @typedef {"discover" | "validate"} RunKind */
/** @typedef {"approve" | "decline"} ApprovalDecision */
/** @typedef {{user_id: string, email: string}} User */
/** @typedef {{access_token: string, user: User}} Session */
/** @typedef {{run_id: string}} StartedRun */
/** @typedef {{kind: string, message: string, agent?: string | null, tool?: string | null, sequence?: number}} RunEvent */
/** @typedef {"queued" | "running" | "waiting_for_answer" | "waiting_for_approval" | "completed" | "failed" | "cancelled"} RunStatus */
/** @typedef {{status: RunStatus, spent_usd?: number, pending_cost_usd?: number, clarification_question?: string | null}} RunState */
/** @typedef {import("./verdict.js").Verdict} Verdict */
/** @typedef {import("./verdict.js").RunResult} RunResult */
/** @typedef {StartedRun & RunState & {kind: RunKind, events: RunEvent[], verdict?: Verdict | null, result?: RunResult | null, challenge_reviews?: import("./verdict.js").ClaimReview[]}} RunSnapshot */
/** @typedef {{skills: string[], hours_per_week: number, weeks_available: number, team_size: number, compute: string, goal: string, interests: string[]}} ProfileFields */
/** @typedef {Omit<RequestInit, "headers"> & {headers?: Record<string, string>}} ApiOptions */

/**
 * @template {HTMLElement} T
 * @param {string} id
 * @param {new () => T} elementType
 * @returns {T}
 */
function requiredElement(id, elementType) {
  const element = document.getElementById(id);
  if (!(element instanceof elementType)) throw new Error(`Missing or invalid element #${id}`);
  return element;
}

const form = requiredElement("run-form", window.HTMLFormElement);
const status = requiredElement("status", window.HTMLElement);
const spend = requiredElement("run-spend", window.HTMLElement);
const events = requiredElement("events", window.HTMLElement);
const result = requiredElement("result", window.HTMLElement);
const historyStatus = requiredElement("history-status", window.HTMLElement);
const historyList = requiredElement("history-list", window.HTMLOListElement);
const compareLeft = requiredElement("compare-left", window.HTMLSelectElement);
const compareRight = requiredElement("compare-right", window.HTMLSelectElement);
const comparison = requiredElement("comparison", window.HTMLElement);
const refreshHistory = requiredElement("refresh-history", window.HTMLButtonElement);
const compareIdeas = requiredElement("compare-ideas", window.HTMLButtonElement);
const authStatus = requiredElement("auth-status", window.HTMLElement);
const approvalControls = requiredElement("approval-controls", window.HTMLElement);
const approvalCost = requiredElement("approval-cost", window.HTMLElement);
const clarificationForm = requiredElement("clarification-form", window.HTMLFormElement);
const clarificationQuestion = requiredElement("clarification-question", window.HTMLElement);
const answerAudience = requiredElement("answer-audience", window.HTMLInputElement);
const answerProblem = requiredElement("answer-problem", window.HTMLInputElement);
const userId = requiredElement("user-id", window.HTMLInputElement);
const skills = requiredElement("skills", window.HTMLInputElement);
const hours = requiredElement("hours", window.HTMLInputElement);
const weeks = requiredElement("weeks", window.HTMLInputElement);
const teamSize = requiredElement("team-size", window.HTMLInputElement);
const compute = requiredElement("compute", window.HTMLSelectElement);
const goal = requiredElement("goal", window.HTMLSelectElement);
const interests = requiredElement("interests", window.HTMLInputElement);
let accessToken = "";
/** @type {string | null} */
let activeRunId = null;
let runGeneration = 0;
/** @type {EventSource | null} */
let stream = null;

/**
 * @param {string} path
 * @param {ApiOptions} [options]
 * @param {{allowMissing?: boolean}} [responseOptions]
 * @returns {Promise<unknown>}
 */
async function request(path, options = {}, { allowMissing = false } = {}) {
  const headers = { ...(options.headers || {}) };
  if (accessToken) headers.authorization = `Bearer ${accessToken}`;
  const response = await fetch(path, { ...options, headers });
  if (allowMissing && response.status === 404) return null;
  /** @type {unknown} */
  const body = await response.json();
  if (!response.ok) {
    const detail = body && typeof body === "object" && "detail" in body && body.detail;
    throw new Error(detail ? JSON.stringify(detail) : "Request rejected");
  }
  return body;
}

const refreshOps = document.getElementById("refresh-ops");
refreshOps?.addEventListener("click", async () => {
  const summary = requiredElement("ops-status", window.HTMLElement);
  const list = requiredElement("ops-metrics", window.HTMLDListElement);
  summary.textContent = "Loading metrics…";
  list.replaceChildren();
  try {
    const response = await request("/ops/overview");
    if (!response || typeof response !== "object") throw new Error("Missing metrics");
    const data = /** @type {Record<string, unknown>} */ (response);
    const drift = /** @type {Record<string, unknown> | null} */ (data.ingestion_drift);
    /** @type {[string, unknown][]} */
    const rows = [
      ["Recent runs sampled", data.sample_runs],
      ["Cost per verdict (USD)", data.cost_per_verdict_usd],
      ["Trace cache hit rate", data.trace_cache_hit_rate],
      ["Model fallbacks", data.model_fallbacks],
      ["Runs requiring approval", data.runs_requiring_approval],
      ["Blocked injections since guardrail start", data.blocked_injections],
    ];
    if (data.mean_latency_ms && typeof data.mean_latency_ms === "object") {
      for (const [agent, value] of Object.entries(data.mean_latency_ms)) {
        rows.push([`${agent} mean latency (ms)`, value]);
      }
    }
    if (drift) {
      rows.push(
        ["Corpus freshness (hours)", drift.freshness_hours],
        ["Covered niches", drift.covered_niches],
        ["Verdict distribution shift", drift.distribution_shift],
        ["Verdict distribution", JSON.stringify(drift.verdict_distribution)],
      );
    }
    for (const [label, value] of rows) {
      const term = document.createElement("dt");
      const count = document.createElement("dd");
      term.textContent = label;
      count.textContent = value == null ? "Unavailable" : String(value);
      list.append(term, count);
    }
    summary.textContent = drift ? "Latest run metrics and ingestion report." :
      "Latest run metrics. The ingestion report is unavailable.";
  } catch {
    summary.textContent = "Metrics are temporarily unavailable.";
  }
});

/** @returns {ProfileFields} */
function profileFields() {
  return {
    skills: skills.value.split(",").map((item) => item.trim()).filter(Boolean),
    hours_per_week: Number(hours.value),
    weeks_available: Number(weeks.value),
    team_size: Number(teamSize.value),
    compute: compute.value,
    goal: goal.value,
    interests: interests.value.split(",").map((item) => item.trim()).filter(Boolean),
  };
}

/** @param {RunKind} kind */
function payload(kind) {
  const body = {
    profile: { user_id: userId.value.trim(), ...profileFields() },
    deep_search: requiredElement("deep-search", window.HTMLInputElement).checked,
    live_events: typeof window.EventSource === "function",
  };
  if (kind === "discover") {
    const niche = requiredElement("niche", window.HTMLInputElement).value.trim();
    return { ...body, niche: niche || null };
  }
  return { ...body, idea: requiredElement("idea", window.HTMLTextAreaElement).value.trim() };
}

/** @param {RunEvent} event */
function activityItem(event) {
  const item = document.createElement("li");
  const subject = [event.agent, event.tool].filter(Boolean).join(" / ");
  item.textContent = subject ? `${subject} · ${event.message}` : event.message;
  return item;
}

/** @param {RunState} state */
function showState(state) {
  status.textContent = state.status;
  spend.hidden = false;
  spend.textContent = `Spent $${Number(state.spent_usd ?? 0).toLocaleString("en-US", {
    minimumFractionDigits: 2, maximumFractionDigits: 4,
  })}`;
  const waiting = state.status === "waiting_for_approval";
  approvalControls.hidden = !waiting;
  approvalCost.textContent = waiting ? `Estimated cost: $${Number(state.pending_cost_usd ?? 0).toFixed(2)}` : "";
  const question = state.status === "waiting_for_answer" ? state.clarification_question : null;
  clarificationForm.hidden = !question;
  clarificationQuestion.textContent = question ?? "";
}

/** @param {RunSnapshot} run */
function showRun(run) {
  showState(run);
  events.replaceChildren(...run.events.map(activityItem));
  showResult(result, run);
  if (accessToken && run.kind === "validate" && run.status === "completed") {
    const history = document.createElement("button");
    history.type = "button";
    history.dataset.history = "versions";
    history.textContent = "View versions";
    result.append(history);
  }
}

async function loadHistory() {
  if (!accessToken) {
    historyStatus.textContent = "Log in to view your saved runs.";
    return;
  }
  const snapshots = /** @type {RunSnapshot[]} */ (await request("/history"));
  historyList.replaceChildren();
  compareLeft.replaceChildren();
  compareRight.replaceChildren();
  historyStatus.textContent = snapshots.length ? `${snapshots.length} saved runs` : "No saved runs yet.";
  for (const snapshot of snapshots) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.savedRunId = snapshot.run_id;
    const title = snapshot.result?.candidates.find((candidate) => candidate.idea_id === snapshot.verdict?.idea_id)?.summary
      ?? snapshot.result?.query ?? snapshot.kind;
    const label = `${title} · ${snapshot.kind} · version ${snapshot.verdict?.version ?? 1} · ${snapshot.verdict?.verdict ?? snapshot.status}`;
    button.textContent = label;
    item.append(button);
    historyList.append(item);
    if (snapshot.status === "completed" && snapshot.verdict) {
      for (const select of [compareLeft, compareRight]) {
        const option = document.createElement("option");
        option.value = snapshot.run_id;
        option.textContent = label;
        select.append(option);
      }
    }
  }
  if (compareRight.options.length > 1) compareRight.selectedIndex = 1;
}

refreshHistory.addEventListener("click", async () => {
  try { await loadHistory(); }
  catch (error) { historyStatus.textContent = error instanceof Error ? error.message : String(error); }
});

historyList.addEventListener("click", async (event) => {
  const target = event.target;
  if (!(target instanceof window.HTMLButtonElement) || !target.dataset.savedRunId) return;
  try {
    const snapshot = /** @type {RunSnapshot} */ (await request(`/runs/${encodeURIComponent(target.dataset.savedRunId)}`));
    activeRunId = snapshot.run_id;
    showRun(snapshot);
  } catch (error) { historyStatus.textContent = error instanceof Error ? error.message : String(error); }
});

compareIdeas.addEventListener("click", async () => {
  if (!compareLeft.value || !compareRight.value) {
    historyStatus.textContent = "Select two completed ideas to compare.";
    return;
  }
  try {
    const pair = /** @type {{left: RunSnapshot & {verdict: Verdict, result: RunResult}, right: RunSnapshot & {verdict: Verdict, result: RunResult}}} */ (
      await request(`/compare?left=${encodeURIComponent(compareLeft.value)}&right=${encodeURIComponent(compareRight.value)}`)
    );
    showComparison(comparison, pair);
  } catch (error) { historyStatus.textContent = error instanceof Error ? error.message : String(error); }
});

/** @param {ApprovalDecision} decision */
async function decideApproval(decision) {
  const runId = activeRunId;
  if (!runId) return;
  const run = /** @type {RunSnapshot} */ (await request(`/runs/${runId}/approve`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ decision }),
  }));
  if (activeRunId === runId && !stream) showRun(run);
}


result.addEventListener("click", async (event) => {
  const target = event.target;
  if (!(target instanceof window.HTMLButtonElement)) return;
  if (target.dataset.challengeIdeaId && target.dataset.challengeDimension) {
    const item = target.closest("li");
    const feedback = item?.querySelector(".challenge-feedback");
    const objection = item?.querySelector(".challenge-objection");
    if (!(feedback instanceof window.HTMLElement)) return;
    if (!(objection instanceof window.HTMLTextAreaElement)) return;
    if (!accessToken || !activeRunId) {
      feedback.textContent = "Log in to challenge a saved verdict.";
      return;
    }
    if (!objection.value.trim()) {
      feedback.textContent = "State a specific objection from the cited evidence.";
      return;
    }
    target.disabled = true;
    try {
      const outcome = /** @type {{action: "keep" | "remove", reason: string, evidence_ids: string[], revised_run_id: string | null}} */ (
        await request(`/runs/${encodeURIComponent(activeRunId)}/challenge`, {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({
            idea_id: target.dataset.challengeIdeaId,
            dimension: target.dataset.challengeDimension,
            objection: objection.value.trim(),
          }),
        })
      );
      const decision = outcome.action === "keep" ? "Claim defended" : "Evidence objection accepted";
      feedback.textContent = `${decision}. ${outcome.reason}. Evidence: ${outcome.evidence_ids.join(", ") || "none"}.`;
      if (outcome.revised_run_id) activeRunId = outcome.revised_run_id;
      const updated = /** @type {RunSnapshot} */ (await request(`/runs/${encodeURIComponent(activeRunId)}`));
      showRun(updated);
      if (outcome.revised_run_id) void loadHistory();
    } catch (error) {
      feedback.textContent = error instanceof Error ? error.message : String(error);
    } finally {
      target.disabled = false;
    }
    return;
  }
  if (target.dataset.history === "versions" && activeRunId) {
    try {
      const snapshots = /** @type {RunSnapshot[]} */ (await request(`/runs/${encodeURIComponent(activeRunId)}/versions`));
      const list = document.createElement("ol");
      for (const snapshot of snapshots) {
        const item = document.createElement("li");
        const button = document.createElement("button");
        button.type = "button";
        button.dataset.versionRunId = snapshot.run_id;
        button.textContent = `Version ${snapshot.verdict?.version ?? 1} · ${snapshot.verdict?.verdict ?? snapshot.status}`;
        item.append(button);
        list.append(item);
      }
      target.after(list);
      target.disabled = true;
    } catch (error) {
      status.textContent = error instanceof Error ? error.message : String(error);
    }
    return;
  }
  if (target.dataset.versionRunId) {
    try {
      const snapshot = /** @type {RunSnapshot} */ (await request(`/runs/${encodeURIComponent(target.dataset.versionRunId)}`));
      activeRunId = snapshot.run_id;
      showRun(snapshot);
    } catch (error) {
      status.textContent = error instanceof Error ? error.message : String(error);
    }
    return;
  }
  if (target.dataset.proposalIndex === undefined) return;
  if (!accessToken) {
    status.textContent = "Log in to save a new version";
    return;
  }
  const runId = activeRunId;
  const revised = result.querySelector("#revised-idea");
  if (!runId || !(revised instanceof window.HTMLTextAreaElement)) return;
  target.disabled = true;
  try {
    const next = /** @type {StartedRun} */ (await request(`/runs/${encodeURIComponent(runId)}/what-if`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ proposal_index: Number(target.dataset.proposalIndex), revised_idea: revised.value.trim() }),
    }));
    ++runGeneration;
    stream?.close();
    stream = null;
    activeRunId = next.run_id;
    events.replaceChildren();
    status.textContent = "Rechecking evidence";
    await poll(next.run_id);
  } catch (error) {
    status.textContent = error instanceof Error ? error.message : String(error);
    target.disabled = false;
  }
});

/** @param {RunKind} kind */
async function start(kind) {
  const generation = ++runGeneration;
  stream?.close();
  stream = null;
  status.textContent = "Starting";
  spend.hidden = true;
  approvalControls.hidden = true;
  clarificationForm.hidden = true;
  clarificationForm.reset();
  activeRunId = null;
  events.replaceChildren();
  result.textContent = "Submitting request…";
  try {
    const body = /** @type {StartedRun} */ (await request(`/${kind}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload(kind)),
    }));
    if (generation !== runGeneration) return;
    activeRunId = body.run_id;
    if (typeof window.EventSource === "function") followEvents(body.run_id);
    else await poll(body.run_id);
  } catch (error) {
    if (generation !== runGeneration) return;
    status.textContent = "Error";
    result.textContent = error instanceof Error ? error.message : String(error);
  }
}

/** @param {string} runId */
function followEvents(runId) {
  const source = new window.EventSource(`/runs/${encodeURIComponent(runId)}/events?follow=1`);
  stream = source;
  let lastSequence = 0;
  source.addEventListener("run_event", (message) => {
    if (stream !== source) return;
    const data = /** @type {MessageEvent<string>} */ (message).data;
    const event = /** @type {RunEvent} */ (JSON.parse(data));
    if (event.sequence && event.sequence <= lastSequence) return;
    lastSequence = event.sequence ?? lastSequence;
    events.append(activityItem(event));
  });
  source.addEventListener("run_state", (message) => {
    if (stream !== source) return;
    const data = /** @type {MessageEvent<string>} */ (message).data;
    const state = /** @type {RunState} */ (JSON.parse(data));
    showState(state);
    if (state.status === "running") result.textContent = "The run is in progress.";
    if (state.status === "waiting_for_approval") {
      result.textContent = "The run is waiting for your decision on deep search.";
    }
    if (state.status === "waiting_for_answer") {
      result.textContent = "Add the missing context to continue validation.";
    }
  });
  const finish = async () => {
    if (stream !== source) return;
    source.close();
    stream = null;
    try {
      await poll(runId);
    } catch (error) {
      if (activeRunId !== runId) return;
      status.textContent = "Error";
      result.textContent = error instanceof Error ? error.message : String(error);
    }
  };
  source.addEventListener("end", finish);
  source.addEventListener("error", () => {
    if (source.readyState === window.EventSource.CLOSED) void finish();
  });
}

/** @param {"login" | "register"} kind */
async function authenticate(kind) {
  const body = /** @type {Session} */ (await request(`/auth/${kind}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      email: requiredElement("email", window.HTMLInputElement).value.trim(),
      password: requiredElement("password", window.HTMLInputElement).value,
    }),
  }));
  accessToken = body.access_token;
  userId.value = body.user.user_id;
  userId.readOnly = true;
  authStatus.textContent = `Signed in as ${body.user.email}`;
  if (kind === "login") {
    const saved = /** @type {ProfileFields | null} */ (
      await request("/profile", {}, { allowMissing: true })
    );
    if (saved) {
      skills.value = saved.skills.join(", ");
      hours.value = String(saved.hours_per_week);
      weeks.value = String(saved.weeks_available);
      teamSize.value = String(saved.team_size);
      compute.value = saved.compute;
      goal.value = saved.goal;
      interests.value = saved.interests.join(", ");
    }
  }
  await loadHistory();
}

async function saveProfile() {
  if (!accessToken) throw new Error("Log in before saving a profile");
  await request("/profile", {
    method: "PUT",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(profileFields()),
  });
  authStatus.textContent = "Profile saved";
}

/** @param {string} runId */
async function poll(runId) {
  for (let attempt = 0; attempt < 120 && activeRunId === runId; attempt += 1) {
    const run = /** @type {RunSnapshot} */ (await request(`/runs/${runId}`));
    if (activeRunId !== runId) return;
    showRun(run);
    if (["waiting_for_answer", "waiting_for_approval", "completed", "failed", "cancelled"].includes(run.status)) {
      if (accessToken) void loadHistory().catch((error) => {
        historyStatus.textContent = error instanceof Error ? error.message : String(error);
      });
      return;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  if (activeRunId === runId) status.textContent = "Timeout";
}

clarificationForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const runId = activeRunId;
  const button = clarificationForm.querySelector("button");
  if (!runId || !button || button.disabled) return;
  button.disabled = true;
  try {
    const run = /** @type {RunSnapshot} */ (await request(`/runs/${runId}/answer`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ audience: answerAudience.value.trim(), problem: answerProblem.value.trim() }),
    }));
    if (activeRunId === runId && !stream) showRun(run);
  } catch (error) {
    if (activeRunId === runId) result.textContent = error instanceof Error ? error.message : String(error);
  } finally {
    button.disabled = false;
  }
});

form.querySelectorAll("button").forEach((button) => {
  const { kind } = button.dataset;
  if (kind === "discover" || kind === "validate") button.addEventListener("click", () => start(kind));
});

document.querySelectorAll("button").forEach((button) => {
  const { auth } = button.dataset;
  if (auth !== "login" && auth !== "register" && auth !== "save-profile") return;
  button.addEventListener("click", async () => {
    try {
      if (auth === "save-profile") await saveProfile();
      else await authenticate(auth);
    } catch (error) {
      authStatus.textContent = error instanceof Error ? error.message : String(error);
    }
  });
});

document.querySelectorAll("button").forEach((button) => {
  const { approval } = button.dataset;
  if (approval !== "approve" && approval !== "decline") return;
  button.addEventListener("click", async () => {
    try {
      await decideApproval(approval);
    } catch (error) {
      result.textContent = error instanceof Error ? error.message : String(error);
    }
  });
});
