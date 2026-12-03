# M8/M12 guardrails and bounded debate

M12 checks claims against explicitly cited evidence IDs. A claim without existing citations or with
terms absent from the cited text is unsupported. Input rails reject prompt-injection markers,
oversized input, and NUL bytes; source text is sanitized before it becomes evidence. Work above the
configured budget returns an approval-required result and does not proceed without explicit approval.

The guardrails service exposes `POST /check` for typed claim verification and `POST /approval` for
the budget boundary. Claim checks require existing evidence IDs and return missing terms when the
claim is not supported. Approval requests are bounded, default to not approved, and allow work
above budget only when `approved: true` is supplied.

`POST /challenge` applies the same evidence check to a challenge claim. A supported challenge is
kept and returns the fixed M11-compatible adjustment of 0.5 score and 0.1 confidence; an
unsupported or uncited challenge is removed and returns no adjustment.

M8 runs a bounded ideator/gap-analyst/skeptic sequence. The loop stops with
`INSUFFICIENT_EVIDENCE` when fewer than three cited evidence items exist or the skeptic cannot
support the candidate claim. Every substantive turn carries the candidate evidence IDs, and the
fixed role order/max-rounds makes replay deterministic.

The agents service exposes bounded `POST /debate` and `POST /debate/replay` contracts. Both return
the role turns, cited evidence IDs, status, reason, and a canonical replay digest. The request
limits candidate text, evidence count, and rounds; missing evidence produces
`INSUFFICIENT_EVIDENCE` rather than an invented claim.
