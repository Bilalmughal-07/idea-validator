import { showComparison, showResult } from "./verdict.js";
import { friendlyError, RequestError } from "./errors.js";

const runtimeConfig = /** @type {{ideaValidatorConfig?: {apiPrefix?: string}}} */ (window);
const configuredPrefix = runtimeConfig.ideaValidatorConfig?.apiPrefix ?? "";
const apiPrefix = /^(?:\/[A-Za-z0-9_-]+)+$/.test(configuredPrefix) ? configuredPrefix : "";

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
const discoverForm = requiredElement("discover-form", window.HTMLFormElement);
const validateForm = requiredElement("validate-form", window.HTMLFormElement);
const settingsForm = requiredElement("settings-form", window.HTMLFormElement);
const status = requiredElement("status", window.HTMLElement);
const spend = requiredElement("run-spend", window.HTMLElement);
const events = requiredElement("events", window.HTMLElement);
const result = requiredElement("result", window.HTMLElement);
const historyStatus = requiredElement("history-status", window.HTMLElement);
const historyList = requiredElement("history-list", window.HTMLOListElement);
const ideasStatus = requiredElement("ideas-status", window.HTMLElement);
const ideasList = requiredElement("ideas-list", window.HTMLOListElement);
const compareStatus = requiredElement("compare-status", window.HTMLElement);
const compareLeft = requiredElement("compare-left", window.HTMLSelectElement);
const compareRight = requiredElement("compare-right", window.HTMLSelectElement);
const comparison = requiredElement("comparison", window.HTMLElement);
const compareIdeas = requiredElement("compare-ideas", window.HTMLButtonElement);
const authStatus = requiredElement("auth-status", window.HTMLElement);
const authPanel = requiredElement("auth-panel", window.HTMLElement);
const workspace = requiredElement("workspace", window.HTMLElement);
const toastRegion = requiredElement("toast-region", window.HTMLElement);
const signedInUser = requiredElement("signed-in-user", window.HTMLElement);
const authForm = requiredElement("auth-form", window.HTMLFormElement);
const emailInput = requiredElement("email", window.HTMLInputElement);
const passwordInput = requiredElement("password", window.HTMLInputElement);
const profileStatus = requiredElement("profile-status", window.HTMLElement);
const workspaceSubtitle = requiredElement("workspace-subtitle", window.HTMLElement);
const opsStatus = requiredElement("ops-status", window.HTMLElement);
const opsMetrics = requiredElement("ops-metrics", window.HTMLDListElement);
const ideaInput = requiredElement("idea", window.HTMLTextAreaElement);
const descriptionInput = requiredElement("idea-description", window.HTMLTextAreaElement);
const buildHoursInput = requiredElement("estimated-build-hours", window.HTMLInputElement);
const riskBlockerInput = requiredElement("risk-blocker", window.HTMLInputElement);
const duplicateProductInput = requiredElement("duplicate-product", window.HTMLInputElement);
const nicheInput = requiredElement("niche", window.HTMLInputElement);
const discoverDeepSearch = requiredElement("deep-search", window.HTMLInputElement);
const validateDeepSearch = requiredElement("validate-deep-search", window.HTMLInputElement);
const defaultNiche = requiredElement("default-niche", window.HTMLInputElement);
const defaultDeepSearch = requiredElement("default-deep-search", window.HTMLInputElement);
const settingsStatus = requiredElement("settings-status", window.HTMLElement);
const dashboardProfile = requiredElement("dashboard-profile", window.HTMLElement);
const dashboardRuns = requiredElement("dashboard-runs", window.HTMLElement);
const dashboardIdeas = requiredElement("dashboard-ideas", window.HTMLElement);
const accountEmail = requiredElement("account-email", window.HTMLElement);
const menuToggle = requiredElement("menu-toggle", window.HTMLButtonElement);
const sidebar = requiredElement("workspace-sidebar", window.HTMLElement);
const sidebarBackdrop = requiredElement("sidebar-backdrop", window.HTMLElement);
const liveRun = requiredElement("live-run", window.HTMLElement);
const currentAgent = requiredElement("current-agent", window.HTMLElement);
const tracePanel = requiredElement("run-trace", window.HTMLDetailsElement);
const traceStatus = requiredElement("trace-status", window.HTMLElement);
const traceSteps = requiredElement("trace-steps", window.HTMLOListElement);
const loadTrace = requiredElement("load-trace", window.HTMLButtonElement);
const panels = Array.from(workspace.querySelectorAll("section")).filter((section) => section.hasAttribute("data-panel"));
const navLinks = Array.from(workspace.querySelectorAll("a[data-view]"));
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
/** @type {RunKind | null} */
let activeRunKind = null;
let currentView = "dashboard";
/** @type {RunStatus | "idle" | "starting" | "error"} */
let displayedRunStatus = "idle";
/** @type {RunEvent[]} */
let activityEvents = [];
let runGeneration = 0;
/** @type {EventSource | null} */
let stream = null;
let sessionRequests = new AbortController();
let profileSaved = false;

function resetTrace() {
  tracePanel.hidden = true;
  tracePanel.open = false;
  traceSteps.replaceChildren();
  traceStatus.textContent = "";
}

function positionRun() {
  const view = currentView === activeRunKind ? currentView : "run-activity";
  workspace.querySelector(`[data-run-slot="${view}"]`)?.append(liveRun);
}

/** @param {boolean} open */
function setSidebarOpen(open) {
  workspace.toggleAttribute("data-sidebar-open", open);
  menuToggle.setAttribute("aria-expanded", String(open));
  menuToggle.setAttribute("aria-label", open ? "Close sidebar" : "Open sidebar");
  sidebar.toggleAttribute("inert", !open);
  for (const panel of panels) panel.toggleAttribute("inert", open);
}

function dismissSidebar() {
  menuToggle.focus({ preventScroll: true });
  setSidebarOpen(false);
}

/** @param {string} id @param {boolean} [focus] */
function showView(id, focus = true) {
  const selected = panels.find((panel) => panel.id === id) ?? panels[0];
  currentView = selected.id;
  for (const panel of panels) panel.hidden = panel !== selected;
  for (const link of navLinks) {
    if (link.getAttribute("data-view") === currentView) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  setSidebarOpen(false);
  positionRun();
  if (focus) selected.querySelector("h1")?.focus();
}

/** @param {string} id */
function navigate(id) {
  if (window.location.hash !== `#${id}`) window.history.pushState(null, "", `#${id}`);
  showView(id);
}

workspace.addEventListener("click", (event) => {
  if (!(event.target instanceof window.Element)) return;
  const link = event.target.closest('a[href^="#"]');
  const id = link?.getAttribute("href")?.slice(1);
  if (!id || !panels.some((panel) => panel.id === id)) return;
  event.preventDefault();
  navigate(id);
});
window.addEventListener("hashchange", () => {
  if (!workspace.hidden && window.location.hash !== "#workspace-content") {
    showView(window.location.hash.slice(1));
  }
});
menuToggle.addEventListener("click", () => {
  if (workspace.hasAttribute("data-sidebar-open")) {
    dismissSidebar();
    return;
  }
  setSidebarOpen(true);
  const activeLink = /** @type {HTMLAnchorElement | null} */ (sidebar.querySelector("a[aria-current='page']"));
  activeLink?.focus({ preventScroll: true });
});
sidebarBackdrop.addEventListener("click", dismissSidebar);
workspace.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && workspace.hasAttribute("data-sidebar-open")) {
    event.preventDefault();
    dismissSidebar();
  }
});

/** @param {string} message @param {"info" | "success" | "error"} [kind] */
function showNotice(message, kind = "info") {
  toastRegion.replaceChildren();
  if (!message) return;
  const notice = document.createElement("div");
  notice.className = `toast toast-${kind}`;
  const text = document.createElement("span");
  text.setAttribute("role", kind === "error" ? "alert" : "status");
  text.textContent = message;
  const dismiss = document.createElement("button");
  dismiss.type = "button";
  dismiss.className = "toast-dismiss";
  dismiss.setAttribute("aria-label", "Dismiss message");
  dismiss.textContent = "×";
  dismiss.addEventListener("click", () => { notice.remove(); });
  notice.append(text, dismiss);
  toastRegion.append(notice);
}

/** @param {unknown} error @param {string} action @param {HTMLElement} [target] */
function reportError(error, action, target) {
  if (error instanceof Error && error.name === "AbortError") return;
  const message = friendlyError(error, action);
  if (target) target.textContent = message;
  showNotice(message, "error");
}

/** @param {boolean} signedIn @param {string} [email] */
function setAuthenticatedUI(signedIn, email = "") {
  authPanel.hidden = signedIn;
  workspace.hidden = !signedIn;
  signedInUser.textContent = signedIn ? email : "";
  accountEmail.textContent = signedIn ? email : "";
}

function signOut() {
  sessionRequests.abort();
  sessionRequests = new AbortController();
  stream?.close();
  stream = null;
  accessToken = "";
  activeRunId = null;
  activeRunKind = null;
  activityEvents = [];
  resetTrace();
  displayedRunStatus = "idle";
  profileSaved = false;
  ++runGeneration;
  form.reset();
  discoverForm.reset();
  validateForm.reset();
  settingsForm.reset();
  authForm.reset();
  clarificationForm.reset();
  setAuthenticatedUI(false);
  authStatus.textContent = "Signed out";
  userId.value = "";
  profileStatus.textContent = "";
  workspaceSubtitle.textContent = "Save your profile to start discovering and validating ideas.";
  historyList.replaceChildren();
  ideasList.replaceChildren();
  historyStatus.textContent = "Loading your saved runs…";
  ideasStatus.textContent = "Loading your ideas…";
  compareStatus.textContent = "Completed Discover and Validate results appear in these lists.";
  settingsStatus.textContent = "";
  dashboardProfile.textContent = "Needs setup";
  dashboardRuns.textContent = "—";
  dashboardIdeas.textContent = "—";
  compareLeft.replaceChildren();
  compareRight.replaceChildren();
  comparison.replaceChildren();
  comparison.hidden = true;
  opsMetrics.replaceChildren();
  opsStatus.textContent = "Load metrics from your latest runs.";
  requiredElement("operations", window.HTMLDetailsElement).open = false;
  events.replaceChildren();
  const emptyEvent = document.createElement("li");
  emptyEvent.textContent = "Start a workflow to see live progress here.";
  events.append(emptyEvent);
  clarificationForm.hidden = true;
  approvalControls.hidden = true;
  spend.hidden = true;
  currentAgent.textContent = "";
  result.textContent = "Your result will appear here with evidence, gates, and citations.";
  status.textContent = "Idle";
  status.dataset.status = "idle";
  window.history.replaceState(null, "", window.location.pathname + window.location.search);
  showView("dashboard", false);
  emailInput.focus();
  showNotice("You’re signed out.", "success");
}

/**
 * @param {string} path
 * @param {ApiOptions} [options]
 * @param {{allowMissing?: boolean}} [responseOptions]
 * @returns {Promise<unknown>}
 */
async function request(path, options = {}, { allowMissing = false } = {}) {
  const headers = { ...(options.headers || {}) };
  if (accessToken) headers.authorization = `Bearer ${accessToken}`;
  const { signal } = sessionRequests;
  let response;
  try {
    response = await fetch(apiPrefix + path, { ...options, headers, signal });
  } catch {
    signal.throwIfAborted();
    throw new RequestError("network");
  }
  signal.throwIfAborted();
  if (allowMissing && response.status === 404) return null;
  /** @type {unknown} */
  let body = null;
  try { body = await response.json(); } catch { /* use the status fallback below */ }
  signal.throwIfAborted();
  if (!response.ok) {
    const detail = body && typeof body === "object" && "detail" in body && body.detail;
    throw new RequestError(response.status, detail);
  }
  if (body === null || typeof body !== "object") throw new RequestError("invalid-response");
  return body;
}

const refreshOps = document.getElementById("refresh-ops");
refreshOps?.addEventListener("click", async () => {
  const summary = opsStatus;
  const list = opsMetrics;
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
  } catch (error) {
    reportError(error, "load operations metrics", summary);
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
    deep_search: (kind === "discover" ? discoverDeepSearch : validateDeepSearch).checked,
    live_events: typeof window.EventSource === "function",
  };
  if (kind === "discover") {
    const niche = nicheInput.value.trim();
    return { ...body, niche: niche || null };
  }
  const idea = [ideaInput.value.trim(), descriptionInput.value.trim()].filter(Boolean).join("\n\n");
  return {
    ...body, idea,
    estimated_build_hours: buildHoursInput.value ? buildHoursInput.valueAsNumber : undefined,
    risk_blocker: riskBlockerInput.value.trim() || undefined,
    duplicate_product: duplicateProductInput.value.trim() || undefined,
  };
}

const activityNames = new Map([
  ["orchestrator", "Workflow coordinator"], ["accept_request", "Request check"],
  ["run_pipeline", "Research pipeline"], ["retrieval", "Evidence researcher"],
  ["agents", "Idea review agents"], ["scoring", "Rubric scorer"], ["verdict", "Verdict engine"],
]);
const toolActions = new Map([
  ["search_kb", "Search knowledge base"], ["debate", "Review candidate idea"],
  ["score", "Score six dimensions"], ["verdict", "Apply gates and compute verdict"],
]);

/** @param {string | null | undefined} key */
function agentName(key) {
  return key ? activityNames.get(key) ?? key.replaceAll("_", " ") : "Workflow coordinator";
}

function renderActivity() {
  currentAgent.textContent = "";
  const recentTool = activityEvents.map((event) => event.kind).lastIndexOf("tool_call");
  const working = displayedRunStatus === "running" || displayedRunStatus === "starting";
  const toolRunning = working && activityEvents.length > 0 && recentTool === activityEvents.length - 1;
  if (toolRunning) {
    const event = activityEvents[recentTool];
    currentAgent.textContent = `Running now: ${agentName(event.agent)} · ${toolActions.get(event.tool ?? "") ?? event.tool ?? "Researching"}`;
  } else if (working) {
    const last = activityEvents.at(-1);
    currentAgent.textContent = `Running now: ${agentName(last?.agent)}`;
  }
  events.replaceChildren(...activityEvents.map((event, index) => {
    const item = document.createElement("li");
    const agent = agentName(event.agent);
    if (event.kind === "tool_call") {
      const tool = toolActions.get(event.tool ?? "") ?? event.tool ?? "Research tool";
      const completed = index < recentTool || displayedRunStatus === "completed";
      item.dataset.phase = completed ? "completed" : toolRunning ? "running" :
        displayedRunStatus === "failed" ? "failed" : "paused";
      const phase = completed ? "Completed" : toolRunning ? "Calling" :
        displayedRunStatus === "failed" ? "Interrupted" : "Called";
      item.textContent = `${agent} · ${phase}: ${tool}`;
    } else {
      const message = event.kind === "run_failed" ? "The run stopped before it could return a result." : event.message;
      if (event.kind === "run_failed") item.dataset.phase = "failed";
      item.textContent = `${agent} · ${message}`;
    }
    return item;
  }));
}

/** @param {RunState} state */
function showState(state) {
  displayedRunStatus = state.status;
  status.dataset.status = state.status;
  status.textContent = {
    queued: "Queued", running: "In progress", waiting_for_answer: "Answer needed",
    waiting_for_approval: "Approval needed", completed: "Completed", failed: "Run failed",
    cancelled: "Cancelled",
  }[state.status];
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
  renderActivity();
}

/** @param {RunSnapshot} run */
function showRun(run) {
  activeRunKind = run.kind;
  positionRun();
  activityEvents = run.events;
  showState(run);
  tracePanel.hidden = run.status !== "completed" && run.status !== "failed";
  showResult(result, run);
  if (run.status === "failed") {
    const recentEvents = [...run.events].reverse();
    const failure = recentEvents.find((event) => event.kind === "run_failed")?.message.toLowerCase() ?? "";
    const lastTool = recentEvents.find((event) => event.kind === "tool_call")?.agent;
    const reason = /timed out|worker stopped/.test(failure)
      ? "The workflow took too long and stopped before it could return a result."
      : lastTool === "scoring" || failure.includes("scorer")
        ? "The scoring service didn’t return usable scores."
        : lastTool === "retrieval"
          ? "The app couldn’t load evidence from the knowledge base."
          : "The workflow stopped before it could return a verdict.";
    result.textContent = `${reason} Retry the run. If it keeps failing, share run ID ${run.run_id} with the project team.`;
  }
  if (accessToken && run.kind === "validate" && run.status === "completed") {
    const history = document.createElement("button");
    history.type = "button";
    history.dataset.history = "versions";
    history.textContent = "View versions";
    result.append(history);
  }
}

loadTrace.addEventListener("click", async () => {
  const runId = activeRunId;
  if (!runId) return;
  traceStatus.textContent = "Loading stored trace…";
  loadTrace.disabled = true;
  try {
    const records = /** @type {{step_id: number, agent: string, tool: string | null, tokens_in: number,
      tokens_out: number, cost_usd: number, latency_ms: number, cache_hit: boolean,
      model: string | null, output?: {rubric_versions?: Record<string, string>,
        prompt_version?: string, action?: string, evidence_ids?: string[], coverage_gaps?: string[]}}[]} */ (
      await request(`/runs/${encodeURIComponent(runId)}/trace`)
    );
    if (activeRunId !== runId) return;
    traceSteps.replaceChildren();
    for (const record of records) {
      const step = document.createElement("li");
      const heading = document.createElement("strong");
      heading.textContent = `${record.step_id}. ${agentName(record.agent)}${record.tool ? ` · ${toolActions.get(record.tool) ?? record.tool}` : ""}`;
      const metrics = document.createElement("p");
      const rubrics = Object.entries(record.output?.rubric_versions ?? [])
        .map(([rubric, version]) => `${rubric} ${version}`).join(", ");
      metrics.textContent = [
        record.cache_hit ? "Cache hit" : null,
        `${record.latency_ms} ms`, `$${Number(record.cost_usd).toFixed(4)} recorded cost`,
        record.tokens_in || record.tokens_out ? `${record.tokens_in} input / ${record.tokens_out} output tokens` : "No tokens recorded",
        record.model, record.output?.prompt_version, rubrics || null,
      ].filter(Boolean).join(" · ");
      step.append(heading, metrics);
      if (record.output?.action === "removed_untrusted_instruction") {
        const note = document.createElement("p");
        const ids = record.output.evidence_ids?.join(", ") ?? "";
        note.textContent = `Untrusted instructions removed from evidence: ${ids}`;
        step.append(note);
      }
      if (record.output?.coverage_gaps?.length) {
        const note = document.createElement("p");
        note.textContent = `Recent corpus coverage gaps: ${record.output.coverage_gaps.join(", ")}`;
        step.append(note);
      }
      traceSteps.append(step);
    }
    traceStatus.textContent = records.length ? `${records.length} recorded steps` : "This run has no stored trace steps.";
  } catch (error) {
    if (activeRunId === runId) reportError(error, "load the stored trace", traceStatus);
  } finally {
    loadTrace.disabled = false;
  }
});

async function loadHistory() {
  if (!accessToken) {
    historyStatus.textContent = "Log in to view your saved runs.";
    return;
  }
  const snapshots = /** @type {RunSnapshot[]} */ (await request("/history"));
  const previousLeft = compareLeft.value;
  const previousRight = compareRight.value;
  historyList.replaceChildren();
  ideasList.replaceChildren();
  compareLeft.replaceChildren();
  compareRight.replaceChildren();
  historyStatus.textContent = snapshots.length ? `${snapshots.length} saved runs` : "No saved runs yet.";
  /** @type {Map<string, RunSnapshot>} */
  const latestIdeas = new Map();
  /** @type {Set<string>} */
  const comparableIdeas = new Set();
  for (const snapshot of snapshots) {
    appendHistoryItem(historyList, snapshot);
    if (snapshot.kind === "validate" && snapshot.status === "completed") {
      const key = snapshot.verdict?.idea_id ?? snapshot.run_id;
      const latest = latestIdeas.get(key);
      if (!latest || (snapshot.verdict?.version ?? 1) > (latest.verdict?.version ?? 1)) latestIdeas.set(key, snapshot);
    }
    if (snapshot.status === "completed" && snapshot.verdict) {
      comparableIdeas.add(snapshot.verdict.idea_id);
      for (const select of [compareLeft, compareRight]) {
        const option = document.createElement("option");
        option.value = snapshot.run_id;
        option.textContent = `${historyTitle(snapshot)} · Version ${snapshot.verdict.version ?? 1}`;
        option.dataset.ideaId = snapshot.verdict.idea_id;
        select.append(option);
      }
    }
  }
  for (const snapshot of latestIdeas.values()) appendHistoryItem(ideasList, snapshot);
  ideasStatus.textContent = latestIdeas.size ? `${latestIdeas.size} validated ${latestIdeas.size === 1 ? "idea" : "ideas"}` :
    "No validated ideas yet. Use Validate Idea to start your first analysis.";
  dashboardRuns.textContent = String(snapshots.length);
  dashboardIdeas.textContent = String(latestIdeas.size);
  compareIdeas.disabled = comparableIdeas.size < 2;
  compareStatus.textContent = comparableIdeas.size < 2
    ? "Complete two different ideas with verdicts in Discover or Validate to compare them."
    : "Select a completed verdict for each idea.";
  if (Array.from(compareLeft.options).some((option) => option.value === previousLeft)) compareLeft.value = previousLeft;
  const previousOption = Array.from(compareRight.options).find((option) => option.value === previousRight);
  const firstIdea = compareLeft.selectedOptions[0]?.dataset.ideaId;
  const otherIdeaIndex = Array.from(compareRight.options).findIndex((option) => option.dataset.ideaId !== firstIdea);
  if (previousOption && previousOption.dataset.ideaId !== firstIdea) compareRight.value = previousRight;
  else if (otherIdeaIndex >= 0) compareRight.selectedIndex = otherIdeaIndex;
}

/** @param {RunSnapshot} snapshot */
function historyTitle(snapshot) {
  const candidate = snapshot.result?.candidates.find((idea) => idea.idea_id === snapshot.verdict?.idea_id);
  const title = candidate?.title || candidate?.summary || snapshot.result?.query;
  return title?.split(/\r?\n/, 1)[0] || (snapshot.kind === "discover" ? "Discover run" : "Validation run");
}

/** @param {HTMLOListElement} list @param {RunSnapshot} snapshot */
function appendHistoryItem(list, snapshot) {
  const item = document.createElement("li");
  const button = document.createElement("button");
  button.className = "secondary";
  button.type = "button";
  button.dataset.savedRunId = snapshot.run_id;
  button.textContent = historyTitle(snapshot);
  const summary = document.createElement("p");
  const type = snapshot.kind === "discover" ? "Discover" : "Validate";
  const outcome = snapshot.verdict?.verdict.replaceAll("_", " ") ?? snapshot.status.replaceAll("_", " ");
  summary.textContent = `${type} · Version ${snapshot.verdict?.version ?? 1} · ${outcome}`;
  item.append(button, summary);
  list.append(item);
}

/** @param {unknown} error */
function reportHistoryError(error) {
  const target = currentView === "my-ideas" ? ideasStatus : currentView === "compare" ? compareStatus : historyStatus;
  reportError(error, "load your saved runs", target);
}

workspace.querySelectorAll("[data-refresh-history]").forEach((button) => {
  button.addEventListener("click", () => { void loadHistory().catch(reportHistoryError); });
});

/** @param {Event} event */
async function openSavedRun(event) {
  const button = event.target;
  if (!(button instanceof window.HTMLButtonElement) || !button.dataset.savedRunId) return;
  try {
    const snapshot = /** @type {RunSnapshot} */ (await request(`/runs/${encodeURIComponent(button.dataset.savedRunId)}`));
    ++runGeneration;
    stream?.close();
    stream = null;
    activeRunId = snapshot.run_id;
    resetTrace();
    navigate("run-activity");
    showRun(snapshot);
    if (["queued", "running", "waiting_for_approval", "waiting_for_answer"].includes(snapshot.status)
        && typeof window.EventSource === "function") followEvents(snapshot.run_id, snapshot.events.at(-1)?.sequence ?? 0);
  } catch (error) {
    reportError(error, "open the saved run", button.closest("ol") === ideasList ? ideasStatus : historyStatus);
  }
}
historyList.addEventListener("click", openSavedRun);
ideasList.addEventListener("click", openSavedRun);

compareIdeas.addEventListener("click", async () => {
  comparison.hidden = true;
  if (!compareLeft.value || !compareRight.value) {
    compareStatus.textContent = "Finish Discover or Validate for two different ideas with verdicts, then refresh the list.";
    return;
  }
  if (compareLeft.selectedOptions[0]?.dataset.ideaId === compareRight.selectedOptions[0]?.dataset.ideaId) {
    compareStatus.textContent = friendlyError(new RequestError(409, "select two different scored ideas"), "compare ideas");
    return;
  }
  try {
    const pair = /** @type {{left: RunSnapshot & {verdict: Verdict, result: RunResult}, right: RunSnapshot & {verdict: Verdict, result: RunResult}}} */ (
      await request(`/compare?left=${encodeURIComponent(compareLeft.value)}&right=${encodeURIComponent(compareRight.value)}`)
    );
    showComparison(comparison, pair);
    compareStatus.textContent = "Comparison ready. Review the two verdicts below.";
  } catch (error) {
    reportError(error, "compare these ideas", compareStatus);
  }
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
  if (activeRunId !== runId) return;
  if (!stream) {
    showRun(run);
    void loadHistory().catch(reportHistoryError);
  }
  showNotice(decision === "decline" ? "Deep search declined." : "Deep search approved.", "success");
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
    if (objection.value.trim().length < 3) {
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
      if (outcome.revised_run_id) resetTrace();
      const updated = /** @type {RunSnapshot} */ (await request(`/runs/${encodeURIComponent(activeRunId)}`));
      showRun(updated);
      showNotice(decision + ".", "success");
      if (outcome.revised_run_id) void loadHistory().catch((error) => reportError(error, "refresh your saved runs", historyStatus));
    } catch (error) {
      reportError(error, "submit your objection", feedback);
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
      reportError(error, "load the version history");
    }
    return;
  }
  if (target.dataset.versionRunId) {
    try {
      const snapshot = /** @type {RunSnapshot} */ (await request(`/runs/${encodeURIComponent(target.dataset.versionRunId)}`));
      activeRunId = snapshot.run_id;
      resetTrace();
      showRun(snapshot);
    } catch (error) {
      reportError(error, "open that version");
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
  const hoursInput = result.querySelector("#revised-build-hours");
  const revisedHours = hoursInput instanceof window.HTMLInputElement && hoursInput.value
    ? hoursInput.valueAsNumber : undefined;
  if (hoursInput instanceof window.HTMLInputElement && !hoursInput.reportValidity()) return;
  if (revised.value.trim().length < 3 || (revised.value.trim() === revised.defaultValue.trim() && revisedHours === undefined)) {
    showNotice("Describe the revised idea or enter a different build estimate, then apply the proposal.", "error");
    revised.focus();
    return;
  }
  target.disabled = true;
  try {
    const next = /** @type {StartedRun} */ (await request(`/runs/${encodeURIComponent(runId)}/what-if`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        proposal_index: Number(target.dataset.proposalIndex), revised_idea: revised.value.trim(),
        estimated_build_hours: revisedHours,
      }),
    }));
    ++runGeneration;
    stream?.close();
    stream = null;
    activeRunId = next.run_id;
    resetTrace();
    activityEvents = [];
    displayedRunStatus = "starting";
    renderActivity();
    status.textContent = "Rechecking evidence";
    await poll(next.run_id);
  } catch (error) {
    reportError(error, "apply the what-if revision");
    target.disabled = false;
  }
});

/** @param {RunKind} kind */
async function start(kind) {
  if (!accessToken) return;
  if (!profileSaved) {
    showNotice("Save your student profile before starting a run.", "error");
    navigate("profile");
    skills.focus();
    return;
  }
  if (!validProfile()) return;
  if (kind === "validate" && ideaInput.value.trim().length < 3) {
    showNotice("Enter the idea you want to validate. Include who it would help if you can.", "error");
    ideaInput.focus();
    return;
  }
  const input = payload(kind);
  if ("idea" in input && input.idea && input.idea.length > 10000) {
    showNotice("The idea and description together must fit within 10,000 characters.", "error");
    descriptionInput.focus();
    return;
  }
  const generation = ++runGeneration;
  stream?.close();
  stream = null;
  activeRunKind = kind;
  resetTrace();
  displayedRunStatus = "starting";
  status.dataset.status = "starting";
  status.textContent = "Starting";
  spend.hidden = true;
  approvalControls.hidden = true;
  clarificationForm.hidden = true;
  clarificationForm.reset();
  activeRunId = null;
  activityEvents = [];
  renderActivity();
  result.textContent = "Submitting request…";
  toastRegion.replaceChildren();
  navigate(kind);
  liveRun.querySelector("h2")?.focus();
  try {
    const body = /** @type {StartedRun} */ (await request(`/${kind}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(input),
    }));
    if (generation !== runGeneration) return;
    activeRunId = body.run_id;
    if (typeof window.EventSource === "function") followEvents(body.run_id);
    else await poll(body.run_id);
  } catch (error) {
    if (generation !== runGeneration) return;
    status.textContent = "Error";
    status.dataset.status = "error";
    displayedRunStatus = "error";
    renderActivity();
    reportError(error, kind === "discover" ? "start Discover" : "start validation", result);
  }
}

/** @param {string} runId @param {number} [initialSequence] */
function followEvents(runId, initialSequence = 0) {
  const source = new window.EventSource(`${apiPrefix}/runs/${encodeURIComponent(runId)}/events?follow=1`);
  stream = source;
  let lastSequence = initialSequence;
  source.addEventListener("run_event", (message) => {
    if (stream !== source) return;
    const data = /** @type {MessageEvent<string>} */ (message).data;
    const event = /** @type {RunEvent} */ (JSON.parse(data));
    if (event.sequence && event.sequence <= lastSequence) return;
    lastSequence = event.sequence ?? lastSequence;
    activityEvents.push(event);
    renderActivity();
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
      status.dataset.status = "error";
      displayedRunStatus = "error";
      renderActivity();
      reportError(error, "load the run result", result);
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
      email: emailInput.value.trim(),
      password: passwordInput.value,
    }),
  }));
  accessToken = body.access_token;
  userId.value = body.user.user_id;
  userId.readOnly = true;
  authStatus.textContent = `Signed in as ${body.user.email}`;
  passwordInput.value = "";
  const session = sessionRequests;
  if (kind === "login") {
    try {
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
        profileSaved = true;
        profileStatus.textContent = "Saved profile loaded.";
      }
    } catch (error) {
      if (session !== sessionRequests) return;
      accessToken = "";
      userId.value = "";
      authStatus.textContent = "Signed out";
      reportError(error, "load your saved profile after sign-in");
      return;
    }
  }
  if (session !== sessionRequests) return;
  setAuthenticatedUI(true, body.user.email);
  showView(window.location.hash.slice(1));
  if (profileSaved) {
    dashboardProfile.textContent = "Saved";
    workspaceSubtitle.textContent = "Discover new ideas or validate one you already have.";
  }
  loadSettings();
  showNotice(kind === "register" ? "Account created. Save your profile to get started." : "You’re signed in.", "success");
  await loadHistory().catch(reportHistoryError);
}

function settingsKey() {
  return `idea-validator:settings:${userId.value}`;
}

function loadSettings() {
  try {
    const saved = JSON.parse(window.localStorage.getItem(settingsKey()) ?? "null");
    defaultNiche.value = typeof saved?.niche === "string" ? saved.niche.slice(0, 200) : "";
    defaultDeepSearch.checked = saved?.deepSearch === true;
    applyDefaults();
  } catch {
    settingsStatus.textContent = "The app couldn’t load saved settings. Check whether browser storage is enabled.";
  }
}

function applyDefaults() {
  nicheInput.value = defaultNiche.value.trim();
  discoverDeepSearch.checked = defaultDeepSearch.checked;
  validateDeepSearch.checked = defaultDeepSearch.checked;
}

settingsForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!accessToken) return;
  try {
    window.localStorage.setItem(settingsKey(), JSON.stringify({
      niche: defaultNiche.value.trim(), deepSearch: defaultDeepSearch.checked,
    }));
    applyDefaults();
    settingsStatus.textContent = "Settings saved for this browser.";
    showNotice("Settings saved.", "success");
  } catch {
    settingsStatus.textContent = "The app couldn’t save settings. Enable browser storage and try again.";
    showNotice(settingsStatus.textContent, "error");
  }
});

function validProfile() {
  for (const input of [skills, hours, weeks, teamSize]) {
    if (!input.checkValidity()) {
      if (currentView !== "profile") navigate("profile");
      input.reportValidity();
      const label = input.labels?.[0]?.textContent?.trim() ?? "Profile";
      showNotice(`${label}: ${input.validationMessage}`, "error");
      return false;
    }
  }
  if (!profileFields().skills.length) {
    if (currentView !== "profile") navigate("profile");
    showNotice("Add at least one skill to your profile.", "error");
    skills.focus();
    return false;
  }
  return true;
}

async function saveProfile() {
  if (!accessToken || !validProfile()) return;
  await request("/profile", {
    method: "PUT",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(profileFields()),
  });
  profileSaved = true;
  dashboardProfile.textContent = "Saved";
  profileStatus.textContent = "Profile saved.";
  workspaceSubtitle.textContent = "Discover new ideas or validate one you already have.";
  showNotice("Profile saved successfully.", "success");
}

/** @param {string} runId */
async function poll(runId) {
  for (let attempt = 0; attempt < 120 && activeRunId === runId; attempt += 1) {
    const run = /** @type {RunSnapshot} */ (await request(`/runs/${runId}`));
    if (activeRunId !== runId) return;
    showRun(run);
    if (["waiting_for_answer", "waiting_for_approval", "completed", "failed", "cancelled"].includes(run.status)) {
      if (accessToken) void loadHistory().catch(reportHistoryError);
      return;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  if (activeRunId === runId) {
    status.textContent = "Taking longer than expected";
    showNotice("This run is taking longer than expected. Check History before starting another run.", "info");
  }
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
    if (activeRunId === runId && !stream) {
      showRun(run);
      void loadHistory().catch(reportHistoryError);
    }
  } catch (error) {
    if (activeRunId === runId) reportError(error, "submit your clarification", result);
  } finally {
    button.disabled = false;
  }
});

discoverForm.addEventListener("submit", (event) => { event.preventDefault(); void start("discover"); });
validateForm.addEventListener("submit", (event) => { event.preventDefault(); void start("validate"); });

const authButtons = Array.from(authForm.querySelectorAll("button"));
authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (accessToken || authButtons.some((button) => button.disabled)) return;
  const kind = event.submitter?.getAttribute("data-auth") === "register" ? "register" : "login";
  if (kind === "register" && passwordInput.value.length < 12) {
    showNotice("Choose a password with at least 12 characters to create your account.", "error");
    passwordInput.focus();
    return;
  }
  authButtons.forEach((button) => { button.disabled = true; });
  authStatus.textContent = kind === "register" ? "Creating account…" : "Signing in…";
  try {
    await authenticate(kind);
  } catch (error) {
    authStatus.textContent = "Signed out";
    reportError(error, kind === "register" ? "create your account" : "sign in");
  } finally {
    authButtons.forEach((button) => { button.disabled = false; });
  }
});

document.querySelector('[data-auth="logout"]')?.addEventListener("click", signOut);
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector("button");
  if (!button || button.disabled) return;
  button.disabled = true;
  try { await saveProfile(); }
  catch (error) { reportError(error, "save your profile", profileStatus); }
  finally { button.disabled = false; }
});
const decisionButtons = approvalControls.querySelectorAll("button");
decisionButtons.forEach((button) => {
  const { approval } = button.dataset;
  if (approval !== "approve" && approval !== "decline") return;
  button.addEventListener("click", async () => {
    decisionButtons.forEach((control) => { control.disabled = true; });
    try {
      await decideApproval(approval);
    } catch (error) {
      reportError(error, approval === "approve" ? "approve deep search" : "decline deep search", result);
    } finally {
      decisionButtons.forEach((control) => { control.disabled = false; });
    }
  });
});
