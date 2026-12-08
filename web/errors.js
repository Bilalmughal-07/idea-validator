/** A failed API request. The response detail is read only through known messages and fields. */
export class RequestError extends Error {
  /** @param {number | "network" | "invalid-response"} status @param {unknown} [detail] */
  constructor(status, detail = null) {
    super("API request failed");
    this.status = status;
    this.detail = detail;
  }
}

const knownErrors = new Map([
  ["invalid email or password", "That email or password is incorrect. Check both and try again."],
  ["email is already registered", "This email already has an account. Choose Sign in or use a different email."],
  ["profile not found", "Save your student profile before starting a run."],
  ["profile does not belong to the user", "This profile belongs to another account. Sign out and sign back in to load your own profile."],
  ["run not found", "That run is no longer available. Refresh History or start a new run."],
  ["run does not belong to the user", "This run belongs to another account. Open one of your own runs from History."],
  ["ideas do not belong to the user", "One of these ideas belongs to another account. Refresh History and pick two ideas from your account."],
  ["select two different scored ideas", "Choose two different ideas with completed verdicts. Two versions of the same idea can be viewed under View versions."],
  ["run has no completed verdict to challenge", "This run does not have a completed verdict yet. Wait for the verdict before challenging a claim."],
  ["scored idea not found in run", "That claim is no longer available in this run. Reopen the result and choose a claim shown on its verdict."],
  ["claim changed before review", "The claim changed before your objection was saved. Reopen the latest version and check the claim before trying again."],
  ["run is not waiting for approval", "This run is no longer waiting for deep-search approval. Reopen it from History to see its current status."],
  ["run is not waiting for an answer", "This run is no longer waiting for an answer. Reopen it from History to see its current status."],
  ["version cannot be revised", "This version can’t be revised. Open the latest version and check for a what-if proposal, or start a fresh validation."],
  ["the text was blocked by the input guardrail", "The app blocked part of that text. Describe the idea or niche in plain language and remove any instructions directed at the system."],
]);

const fieldLabels = new Map([
  ["email", "Email address"], ["password", "Password"], ["skills", "Skills"],
  ["hours_per_week", "Hours per week"], ["weeks_available", "Weeks available"],
  ["team_size", "Team size"], ["compute", "Compute"], ["goal", "Goal"],
  ["interests", "Interests"], ["niche", "Niche"], ["idea", "Idea to validate"],
  ["audience", "Target users"], ["problem", "Problem to solve"], ["objection", "Objection"],
  ["revised_idea", "Revised idea"],
  ["estimated_build_hours", "Estimated build hours"], ["risk_blocker", "Legal or safety blocker"],
  ["duplicate_product", "Existing product"],
]);

const fieldBounds = new Map([
  ["string_too_short", ["min_length", "must have at least"]],
  ["string_too_long", ["max_length", "must have no more than"]],
  ["too_short", ["min_length", "must have at least"]],
  ["too_long", ["max_length", "must have no more than"]],
  ["greater_than_equal", ["ge", "must be at least"]],
  ["less_than_equal", ["le", "must be no more than"]],
]);

/** @param {unknown} detail */
function validationMessage(detail) {
  if (!Array.isArray(detail)) return "";
  const messages = new Set();
  for (const issue of detail) {
    if (!issue || typeof issue !== "object" || !Array.isArray(issue.loc)) continue;
    const location = /** @type {unknown[]} */ (issue.loc);
    const field = location.slice(1).reverse().find((key) => typeof key === "string" && fieldLabels.has(key));
    if (typeof field !== "string") continue;
    const label = fieldLabels.get(field);
    if (!label) continue;
    const limits = issue.ctx ?? {};
    const [bound, description] = fieldBounds.get(issue.type) ?? [];
    if (bound && Number.isFinite(limits[bound])) {
      const unit = bound.endsWith("length") ? (String(issue.type).startsWith("string") ? " characters" : " entries") : "";
      messages.add(`${label} ${description} ${limits[bound]}${unit}.`);
    } else if (field === "email") {
      messages.add("Enter an email address in the format name@example.com.");
    } else if (issue.type === "missing") {
      messages.add(`Enter a value for ${label.toLowerCase()}.`);
    } else if (issue.type === "int_parsing" || issue.type === "int_from_float") {
      messages.add(`Enter a whole number for ${label.toLowerCase()}.`);
    } else {
      messages.add(`Check the value in ${label}.`);
    }
  }
  return [...messages].join(" ");
}

/** @param {unknown} error @param {string} action */
export function friendlyError(error, action) {
  const failure = `Couldn’t ${action}.`;
  if (!(error instanceof RequestError)) return `${failure} The page couldn’t complete this action. Reload the page and try again.`;
  const { status, detail } = error;
  const known = typeof detail === "string" ? knownErrors.get(detail.trim().toLowerCase()) : undefined;
  if (known) return known;
  if (status === "network") return `${failure} The browser couldn’t reach Idea Validator. Check that the local app is running, then retry.`;
  if (status === "invalid-response") return `${failure} The server returned an unreadable response. Reload the page and try again.`;
  if (status === 401 && action === "sign in") return knownErrors.get("invalid email or password") ?? failure;
  if (status === 409 && action === "create your account") return knownErrors.get("email is already registered") ?? failure;
  if (status === 401) return `${failure} Your session is missing or expired. Sign out and sign in again.`;
  if (status === 403) return `${failure} Your account doesn’t have access to this item. Open it from your own History or sign in again.`;
  if (status === 404) return `${failure} The requested item is no longer available. Refresh the page or History and try again.`;
  if (status === 408 || status === 504) return `${failure} The server took too long to respond. Check Run activity or History before repeating the action.`;
  if (status === 409) return `${failure} This item changed while you were working. Reload it and check its current status.`;
  if (status === 400 || status === 422) return validationMessage(detail) || `${failure} The app rejected the submitted values. Check the fields for this action and try again.`;
  if (status === 429) return `${failure} The app received too many requests. Wait a moment before trying again.`;
  if (status >= 500) {
    const service = typeof detail === "string" && detail.startsWith("profile service") ? "account and profile service"
      : detail === "run service is unavailable" ? "workflow service" : "server";
    return `${failure} The ${service} is temporarily unavailable (HTTP ${status}). Wait a moment and retry.`;
  }
  return `${failure} The server rejected the request (HTTP ${status}). Reload the page and try again.`;
}
