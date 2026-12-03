import { showResult } from "./verdict.js";

/** @typedef {"discover" | "validate"} RunKind */
/** @typedef {"approve" | "decline"} ApprovalDecision */
/** @typedef {{user_id: string, email: string}} User */
/** @typedef {{access_token: string, user: User}} Session */
/** @typedef {{run_id: string}} StartedRun */
/** @typedef {{kind: string, message: string, agent?: string | null}} RunEvent */
/** @typedef {"queued" | "running" | "waiting_for_approval" | "completed" | "failed" | "cancelled"} RunStatus */
/** @typedef {import("./verdict.js").Verdict} Verdict */
/** @typedef {import("./verdict.js").RunResult} RunResult */
/** @typedef {StartedRun & {kind: RunKind, status: RunStatus, events: RunEvent[], pending_cost_usd: number, verdict?: Verdict | null, result?: RunResult | null}} RunSnapshot */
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
const events = requiredElement("events", window.HTMLElement);
const result = requiredElement("result", window.HTMLElement);
const authStatus = requiredElement("auth-status", window.HTMLElement);
const approvalControls = requiredElement("approval-controls", window.HTMLElement);
const approvalCost = requiredElement("approval-cost", window.HTMLElement);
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
  };
  if (kind === "discover") {
    const niche = requiredElement("niche", window.HTMLInputElement).value.trim();
    return { ...body, niche: niche || null };
  }
  return { ...body, idea: requiredElement("idea", window.HTMLTextAreaElement).value.trim() };
}

/** @param {RunSnapshot} run */
function showRun(run) {
  status.textContent = run.status;
  events.replaceChildren(...run.events.map((event) => {
    const item = document.createElement("li");
    item.textContent = `${event.kind}: ${event.message}${event.agent ? ` (${event.agent})` : ""}`;
    return item;
  }));
  showResult(result, run);
  activeRunId = run.run_id;
  const waiting = run.status === "waiting_for_approval";
  approvalControls.hidden = !waiting;
  approvalCost.textContent = waiting ? `Estimated cost: $${Number(run.pending_cost_usd).toFixed(2)}` : "";
}

/** @param {ApprovalDecision} decision */
async function decideApproval(decision) {
  if (!activeRunId) return;
  const run = /** @type {RunSnapshot} */ (await request(`/runs/${activeRunId}/approve`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ decision }),
  }));
  showRun(run);
}

/** @param {RunKind} kind */
async function start(kind) {
  status.textContent = "Starting";
  approvalControls.hidden = true;
  activeRunId = null;
  result.textContent = "Submitting request…";
  try {
    const body = /** @type {StartedRun} */ (await request(`/${kind}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload(kind)),
    }));
    await poll(body.run_id);
  } catch (error) {
    status.textContent = "Error";
    result.textContent = error instanceof Error ? error.message : String(error);
  }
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
  for (let attempt = 0; attempt < 20; attempt += 1) {
    const run = /** @type {RunSnapshot} */ (await request(`/runs/${runId}`));
    showRun(run);
    if (["waiting_for_approval", "completed", "failed", "cancelled"].includes(run.status)) return;
    await new Promise((resolve) => setTimeout(resolve, 300));
  }
  status.textContent = "Timeout";
}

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
