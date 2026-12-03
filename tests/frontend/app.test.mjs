import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

import { JSDOM } from "jsdom";

const indexHtml = await readFile(new URL("../../web/index.html", import.meta.url), "utf8");
const appUrl = new URL("../../web/app.js", import.meta.url);

async function loadApplication(fetchImpl) {
  const dom = new JSDOM(indexHtml, { url: "http://localhost/" });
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
    fetch: fetchImpl,
  });
  await import(`${appUrl.href}?test=${crypto.randomUUID()}`);
  return {
    dom,
    restore() {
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
  });

  try {
    document.querySelector("#deep-search").checked = true;
    document.querySelector('[data-kind="discover"]').click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    await new Promise((resolve) => setTimeout(resolve, 0));

    assert.equal(document.querySelector("#approval-controls").hidden, false);
    assert.match(document.querySelector("#approval-cost").textContent, /\$0\.05/);
    const discover = calls.find((call) => call.path === "/discover");
    assert.equal(JSON.parse(discover.options.body).deep_search, true);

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
    assert.equal(document.querySelector("#auth-status").textContent, "Profile saved");
  } finally {
    app.restore();
  }
});
