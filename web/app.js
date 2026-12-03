const form = document.querySelector("#run-form");
const status = document.querySelector("#status");
const events = document.querySelector("#events");
const result = document.querySelector("#result");
const authStatus = document.querySelector("#auth-status");
const approvalControls = document.querySelector("#approval-controls");
const approvalCost = document.querySelector("#approval-cost");
let accessToken = "";
let activeRunId = null;

async function request(path, options = {}, { allowMissing = false } = {}) {
  const headers = { ...(options.headers || {}) };
  if (accessToken) headers.authorization = `Bearer ${accessToken}`;
  const response = await fetch(path, { ...options, headers });
  if (allowMissing && response.status === 404) return null;
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail ? JSON.stringify(body.detail) : "Request rejected");
  return body;
}

function profileFields() {
  return {
    skills: document.querySelector("#skills").value.split(",").map((item) => item.trim()).filter(Boolean),
    hours_per_week: Number(document.querySelector("#hours").value),
    weeks_available: Number(document.querySelector("#weeks").value),
    team_size: Number(document.querySelector("#team-size").value),
    compute: document.querySelector("#compute").value,
    goal: document.querySelector("#goal").value,
    interests: document.querySelector("#interests").value.split(",").map((item) => item.trim()).filter(Boolean),
  };
}

function payload(kind) {
  const userId = document.querySelector("#user-id").value.trim();
  const body = {
    profile: { user_id: userId, ...profileFields() },
    deep_search: document.querySelector("#deep-search").checked,
  };
  if (kind === "discover") body.niche = document.querySelector("#niche").value.trim() || null;
  if (kind === "validate") body.idea = document.querySelector("#idea").value.trim();
  return body;
}

function showRun(run) {
  status.textContent = run.status;
  events.replaceChildren(...run.events.map((event) => {
    const item = document.createElement("li");
    item.textContent = `${event.kind}: ${event.message}${event.agent ? ` (${event.agent})` : ""}`;
    return item;
  }));
  result.textContent = JSON.stringify(run, null, 2);
  activeRunId = run.run_id;
  const waiting = run.status === "waiting_for_approval";
  approvalControls.hidden = !waiting;
  approvalCost.textContent = waiting ? `Estimated cost: $${Number(run.pending_cost_usd).toFixed(2)}` : "";
}

async function decideApproval(decision) {
  if (!activeRunId) return;
  const run = await request(`/runs/${activeRunId}/approve`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ decision }),
  });
  showRun(run);
}

async function start(kind) {
  status.textContent = "Starting";
  result.textContent = "Submitting request…";
  try {
    const body = await request(`/${kind}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(payload(kind)) });
    await poll(body.run_id);
  } catch (error) {
    status.textContent = "Error";
    result.textContent = error.message;
  }
}

async function authenticate(kind) {
  const body = await request(`/auth/${kind}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      email: document.querySelector("#email").value.trim(),
      password: document.querySelector("#password").value,
    }),
  });
  accessToken = body.access_token;
  const userId = document.querySelector("#user-id");
  userId.value = body.user.user_id;
  userId.readOnly = true;
  authStatus.textContent = `Signed in as ${body.user.email}`;
  if (kind === "login") {
    const saved = await request("/profile", {}, { allowMissing: true });
    if (saved) {
      document.querySelector("#skills").value = saved.skills.join(", ");
      document.querySelector("#hours").value = saved.hours_per_week;
      document.querySelector("#weeks").value = saved.weeks_available;
      document.querySelector("#team-size").value = saved.team_size;
      document.querySelector("#compute").value = saved.compute;
      document.querySelector("#goal").value = saved.goal;
      document.querySelector("#interests").value = saved.interests.join(", ");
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

async function poll(runId) {
  for (let attempt = 0; attempt < 20; attempt += 1) {
    const response = await fetch(`/runs/${runId}`);
    const run = await response.json();
    if (!response.ok) throw new Error(run.detail || "Run status unavailable");
    showRun(run);
    if (["waiting_for_approval", "completed", "failed", "cancelled"].includes(run.status)) return;
    await new Promise((resolve) => setTimeout(resolve, 300));
  }
  status.textContent = "Timeout";
}

form.querySelectorAll("button[data-kind]").forEach((button) => {
  button.addEventListener("click", () => start(button.dataset.kind));
});

document.querySelectorAll("button[data-auth]").forEach((button) => {
  button.addEventListener("click", async () => {
    try {
      if (button.dataset.auth === "save-profile") await saveProfile();
      else await authenticate(button.dataset.auth);
    } catch (error) {
      authStatus.textContent = error.message;
    }
  });
});

document.querySelectorAll("button[data-approval]").forEach((button) => {
  button.addEventListener("click", async () => {
    try {
      await decideApproval(button.dataset.approval);
    } catch (error) {
      result.textContent = error.message;
    }
  });
});
