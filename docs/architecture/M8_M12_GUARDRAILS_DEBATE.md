# M8/M12 guardrails and bounded debate

M12 checks claims against explicitly cited evidence IDs. A claim without existing citations or with
terms absent from the cited text is unsupported. Input rails reject prompt-injection markers,
oversized input, and NUL bytes; source text is sanitized before it becomes evidence. Work above the
configured budget returns an approval-required result and does not proceed without explicit approval.

M8 runs a bounded ideator/gap-analyst/skeptic sequence. The loop stops with
`INSUFFICIENT_EVIDENCE` when fewer than three cited evidence items exist or the skeptic cannot
support the candidate claim. Every substantive turn carries the candidate evidence IDs, and the
fixed role order/max-rounds makes replay deterministic.
