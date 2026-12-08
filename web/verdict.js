const dimensionLabels = {
  demand_pain: "Demand and pain",
  competition: "Competition",
  differentiation: "Differentiation",
  feasibility: "Feasibility",
  risk: "Risk",
  learning: "Learning",
};

const gateLabels = /** @type {const} */ ([
  ["evidence", "Evidence"],
  ["feasibility", "Feasibility"],
  ["risk", "Risk"],
  ["duplicate", "Duplicate idea"],
]);

const verdictLabels = {
  GO: "Go",
  PIVOT: "Pivot",
  "NO-GO": "No-go",
  INSUFFICIENT_EVIDENCE: "Insufficient evidence",
};

const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });
const percent = new Intl.NumberFormat(undefined, { style: "percent", maximumFractionDigits: 1 });

/** @typedef {keyof typeof dimensionLabels} Dimension */
/** @typedef {typeof gateLabels[number][0]} Gate */
/** @typedef {keyof typeof verdictLabels} VerdictLabel */
/** @typedef {{evidence_id: string, source: string, url: string, quote: string}} Evidence */
/** @typedef {{dimension: Dimension, score: number, reason: string, evidence_ids: string[]}} Score */
/** @typedef {{idea_id: string, version: number, verdict: VerdictLabel, score: number, confidence: number, stability: "STABLE" | "BORDERLINE", gates: Record<Gate, "pass" | "fail">, gate_explanations: Partial<Record<Gate, string>>, weights: Record<Dimension, number>, scores: Score[], weakest_dimension?: Dimension | null, thresholds?: {t_go: number, t_no: number, floor: number, min_confidence: number}, sensitivity?: {runs: number, flipped: number, flips: string[]}, what_would_make_go?: {change: string, new_score: number, new_verdict: VerdictLabel}[]}} Verdict */
/** @typedef {{idea_id: string, title: string, summary: string, evidence_ids: string[], rank: number, score: number | null, verdict: VerdictLabel | null, verdict_details?: Verdict | null, reason: string}} Candidate */
/** @typedef {{outcome: "completed" | "insufficient_evidence", query: string, candidates: Candidate[], evidence: Evidence[], verdict: Verdict | null, reason: string | null}} RunResult */
/** @typedef {{idea_id: string, dimension: Dimension, claim: string, action: "keep" | "remove", reason: string, evidence_ids: string[]}} ClaimReview */

/**
 * @template {keyof HTMLElementTagNameMap} T
 * @param {T} tag
 * @param {string} [value]
 * @returns {HTMLElementTagNameMap[T]}
 */
function element(tag, value) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  return node;
}

/** @param {string} id @param {Evidence | undefined} evidence */
function sourceLink(id, evidence) {
  if (evidence) {
    try {
      const url = new URL(evidence.url);
      if (url.protocol === "https:" || url.protocol === "http:") {
        const link = element("a", `${evidence.source} (${id})`);
        link.href = url.href;
        return link;
      }
    } catch (error) {
      if (!(error instanceof TypeError)) throw error;
    }
  }
  return element("span", `${id} (source unavailable)`);
}

/** @param {string[]} ids @param {Map<string, Evidence>} evidence */
function citations(ids, evidence) {
  const list = element("ul");
  list.className = "citations";
  list.setAttribute("aria-label", "Cited sources");
  for (const id of new Set(ids)) {
    const item = element("li");
    item.append(sourceLink(id, evidence.get(id)));
    list.append(item);
  }
  return list;
}

/** @param {Verdict} verdict @param {string | null} reason */
function decisionReason(verdict, reason) {
  const failedGate = gateLabels.find(([gate]) => verdict.gates[gate] === "fail");
  if (failedGate) {
    const [gate, label] = failedGate;
    const detail = gate === "evidence" && reason ? reason : verdict.gate_explanations[gate];
    return detail ? `${label} gate failed. ${detail}` : `${label} gate failed.`;
  }
  if (reason) return reason;
  const { thresholds } = verdict;
  if (!thresholds) return "Review the gates and dimension scores below for the factors behind this decision.";
  if (verdict.verdict === "INSUFFICIENT_EVIDENCE") {
    return `Confidence is below the required ${percent.format(thresholds.min_confidence)}.`;
  }
  if (verdict.verdict === "GO") {
    return `All gates passed and the overall score met the Go threshold of ${thresholds.t_go}.`;
  }
  const belowFloor = verdict.scores
    .filter((score) => score.dimension !== "learning" && score.score < thresholds.floor)
    .map((score) => dimensionLabels[score.dimension]);
  if (verdict.verdict === "PIVOT" && belowFloor.length) {
    return `The following dimensions fell below the minimum of ${thresholds.floor} out of 5: ${belowFloor.join(", ")}.`;
  }
  const threshold = verdict.verdict === "PIVOT" ? thresholds.t_go : thresholds.t_no;
  return `All gates passed, but the overall score fell below ${threshold}.`;
}

/** @param {string} flip */
function sensitivityChange(flip) {
  const [kind, dimension, rawDelta] = flip.split(":");
  const label = dimensionLabels[/** @type {Dimension} */ (dimension)];
  if (!label || !rawDelta || !["weight", "score"].includes(kind)) return "A tested change flipped the verdict.";
  // Older engines serialized weight changes with the direction followed by 20%.
  const delta = kind === "weight" ? `${rawDelta[0]}20%` : `${rawDelta} point`;
  return `${label} ${kind} (${delta})`;
}

/** @param {Verdict} verdict @param {Map<string, Evidence>} evidence @param {string | null} reason @param {string | undefined} title @param {boolean} [challengeable] @param {ClaimReview[]} [reviews] */
function verdictCard(verdict, evidence, reason, title, challengeable = false, reviews = []) {
  const card = element("section");
  card.setAttribute("aria-label", "Verdict details");
  const heading = verdict.version > 1
    ? `${verdictLabels[verdict.verdict]} · Version ${verdict.version}`
    : verdictLabels[verdict.verdict];
  const badge = element("h3", heading);
  badge.className = "verdict-label";
  badge.dataset.verdict = verdict.verdict;
  card.append(badge);
  if (title) card.append(element("p", title));

  const metrics = element("dl");
  metrics.className = "result-metrics";
  for (const [label, value] of [
    ["Overall score", `${number.format(verdict.score)} / 100`],
    ["Confidence", percent.format(verdict.confidence)],
    ["Stability", verdict.stability === "STABLE" ? "Stable" : "Borderline"],
  ]) {
    const metric = element("div");
    metric.append(element("dt", label), element("dd", value));
    metrics.append(metric);
  }
  if (verdict.weakest_dimension !== undefined) {
    const metric = element("div");
    metric.append(element("dt", "Weakest dimension"), element("dd",
      verdict.weakest_dimension ? dimensionLabels[verdict.weakest_dimension] : "None flagged"));
    metrics.append(metric);
  }
  card.append(metrics);
  card.append(element("h4", "Why this verdict"), element("p", decisionReason(verdict, reason)));
  if (verdict.sensitivity) {
    const { runs, flipped, flips } = verdict.sensitivity;
    const sensitivity = element("details");
    sensitivity.append(element("summary", "Sensitivity check"));
    sensitivity.append(element("p", runs
      ? `${flipped} of ${runs} tested changes flipped the verdict.`
      : "A hard gate failed, so the engine did not vary the weights or scores."));
    if (flips.length) {
      sensitivity.open = verdict.stability === "BORDERLINE";
      const changes = element("ul");
      changes.append(...flips.map((flip) => element("li", sensitivityChange(flip))));
      sensitivity.append(changes);
    }
    card.append(sensitivity);
  }

  const gates = element("ul");
  gates.className = "result-list";
  gates.setAttribute("aria-label", "Verdict gates");
  for (const [gate, label] of gateLabels) {
    const item = element("li");
    const passed = verdict.gates[gate] === "pass";
    const status = element("strong", passed ? "Pass" : "Fail");
    status.className = passed ? "gate-pass" : "gate-fail";
    item.append(element("strong", `${label} · `), status);
    const explanation = verdict.gate_explanations[gate];
    if (explanation) item.append(element("p", explanation));
    gates.append(item);
  }
  card.append(element("h4", "Hard gates"), gates);

  const scores = element("ul");
  scores.className = "result-list";
  scores.setAttribute("aria-label", "Dimension scores");
  for (const score of verdict.scores) {
    const item = element("li");
    const weight = number.format(verdict.weights[score.dimension]);
    const review = reviews.slice().reverse().find((entry) => entry.idea_id === verdict.idea_id
      && entry.dimension === score.dimension && entry.claim === score.reason);
    item.append(
      element("strong", `${dimensionLabels[score.dimension]} · ${number.format(score.score)} / 5 · ${weight}% weight`),
      element("p", review?.action === "remove" ? "Claim removed after evidence review." : score.reason),
      citations(score.evidence_ids, evidence),
    );
    if (challengeable) {
      const objection = element("textarea");
      objection.className = "challenge-objection";
      objection.setAttribute("aria-label", `Evidence objection for ${dimensionLabels[score.dimension]}`);
      objection.placeholder = "State a specific objection supported by these cited sources";
      objection.maxLength = 5000;
      const button = element("button", "Challenge claim");
      button.type = "button";
      button.dataset.challengeIdeaId = verdict.idea_id;
      button.dataset.challengeDimension = score.dimension;
      const feedback = element("p");
      feedback.className = "challenge-feedback";
      feedback.setAttribute("aria-live", "polite");
      if (review) {
        const decision = review.action === "keep" ? "Claim defended" : "Claim removed from view";
        const versionNote = review.action === "remove" && verdict.version > 1
          ? `M11 recomputed version ${verdict.version} from the accepted objection.`
          : "The current M11 verdict is unchanged.";
        feedback.textContent = `${decision}. ${review.reason}. Evidence: ${review.evidence_ids.join(", ") || "none"}. ${versionNote}`;
      }
      item.append(objection, button, feedback);
    }
    scores.append(item);
  }
  card.append(element("h4", "Dimension scores"), scores);
  return card;
}

/** @param {Candidate[]} candidates @param {Map<string, Evidence>} evidence @param {ClaimReview[]} reviews */
function candidateList(candidates, evidence, reviews) {
  const section = element("section");
  section.setAttribute("aria-label", "Discovered ideas");
  const list = element("ol");
  list.className = "result-list";
  for (const candidate of candidates) {
    const item = element("li");
    item.append(element("strong", `${candidate.rank}. ${candidate.title}`));
    if (candidate.summary !== candidate.title) item.append(element("p", candidate.summary));
    if (candidate.verdict && candidate.score !== null) {
      const score = element("p", `${verdictLabels[candidate.verdict]} · ${number.format(candidate.score)} / 100`);
      score.className = "rank-score";
      item.append(score);
    }
    item.append(element("p", candidate.reason));
    if (candidate.evidence_ids.length) item.append(citations(candidate.evidence_ids, evidence));
    if (candidate.verdict_details) {
      const details = element("details");
      details.open = candidate.rank === 1;
      const summary = element("summary", "Verdict details");
      summary.setAttribute("aria-label", `Verdict details for ${candidate.title}`);
      const card = verdictCard(candidate.verdict_details, evidence, null, undefined, true, reviews);
      details.append(summary, card);
      item.append(details);
    }
    list.append(item);
  }
  section.append(element("h3", "Discovered ideas"), list);
  return section;
}

/**
 * @param {HTMLElement} container
 * @param {{kind: "discover" | "validate", status: string, verdict?: Verdict | null, result?: RunResult | null, challenge_reviews?: ClaimReview[]}} run
 */
export function showResult(container, run) {
  const outcome = run.result;
  const verdict = run.verdict ?? outcome?.verdict;
  const evidence = new Map(outcome?.evidence.map((item) => [item.evidence_id, item]));
  const candidates = outcome?.candidates ?? [];
  const reviews = run.challenge_reviews ?? [];
  const contents = [];
  if (run.kind === "discover" && candidates.length) contents.push(candidateList(candidates, evidence, reviews));

  const candidate = candidates.find((item) => item.idea_id === verdict?.idea_id);
  if (verdict && (run.kind === "validate" || !candidate?.verdict_details)) {
    const title = candidate ? (run.kind === "validate" ? candidate.summary : candidate.title) : undefined;
    contents.push(verdictCard(verdict, evidence, outcome?.reason ?? null, title, true, reviews));
    if (run.kind === "validate" && verdict.what_would_make_go?.length) {
      const options = element("section");
      options.setAttribute("aria-label", "What would make this GO");
      options.append(element("h3", "What would make this GO?"));
      const revised = element("textarea");
      revised.id = "revised-idea";
      revised.defaultValue = candidate?.summary ?? "";
      revised.setAttribute("aria-label", "Revised idea");
      revised.setAttribute("required", "");
      revised.setAttribute("minlength", "3");
      revised.maxLength = 10000;
      options.append(element("p", "Revise the idea, then apply a proposed change. The engine will check the available evidence again."), revised);
      const hours = element("input");
      hours.id = "revised-build-hours";
      hours.type = "number";
      hours.min = "0.1";
      hours.max = "100000";
      hours.step = "any";
      const hoursLabel = element("label", "Revised build hours (optional)");
      hoursLabel.append(hours);
      options.append(hoursLabel);
      for (const [index, proposal] of verdict.what_would_make_go.entries()) {
        const button = element("button", `Revise using: ${proposal.change}`);
        button.type = "button";
        button.dataset.proposalIndex = String(index);
        const action = element("div");
        action.className = "actions";
        action.append(button);
        options.append(action);
      }
      contents.push(options);
    }
  } else if (outcome?.outcome === "insufficient_evidence") {
    contents.unshift(
      element("h3", "Insufficient evidence"),
      element("p", outcome.reason ?? "The run could not collect enough evidence for a verdict."),
    );
  }

  if (evidence.size) {
    const details = element("details");
    const excerpts = element("ul");
    excerpts.className = "result-list";
    for (const [id, item] of evidence) {
      const excerpt = element("li");
      excerpt.append(sourceLink(id, item), element("blockquote", item.quote));
      excerpts.append(excerpt);
    }
    details.append(element("summary", "Source excerpts"), excerpts);
    contents.push(details);
  }

  const messages = {
    waiting_for_answer: "Add the missing context to continue validation.",
    waiting_for_approval: "The run is waiting for your decision on deep search.",
    completed: "This run completed without a result.",
    failed: "The run failed. See the activity above for details.",
    cancelled: "The run was cancelled.",
  };
  const message = messages[/** @type {keyof typeof messages} */ (run.status)] ?? "The run is in progress.";
  container.replaceChildren(...(contents.length ? contents : [element("p", message)]));
}

/**
 * @param {HTMLElement} container
 * @param {{left: {verdict: Verdict, result: RunResult}, right: {verdict: Verdict, result: RunResult}}} comparison
 */
export function showComparison(container, comparison) {
  const grid = element("div");
  grid.className = "comparison-grid";
  /** @type {[string, {verdict: Verdict, result: RunResult}][]} */
  const entries = [["First idea", comparison.left], ["Second idea", comparison.right]];
  for (const [label, run] of entries) {
    const column = element("section");
    const evidence = new Map(run.result.evidence.map((item) => [item.evidence_id, item]));
    const title = run.result.candidates.find((item) => item.idea_id === run.verdict.idea_id)?.summary;
    column.append(element("h3", label), verdictCard(run.verdict, evidence, run.result.reason, title));
    grid.append(column);
  }
  container.replaceChildren(grid);
  container.hidden = false;
}
