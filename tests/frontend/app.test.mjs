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
