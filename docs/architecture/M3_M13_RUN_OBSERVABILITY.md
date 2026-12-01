# M3/M13 Run Approval, Events, and Traces

The gateway creates a bounded M3 workflow for every Discover or Validate request. A normal request
runs the zero-cost local pipeline. A request with `deep_search: true` pauses before the chargeable
pipeline step and reports `waiting_for_approval` with `pending_cost_usd`. `POST /runs/{id}/approve`
requires an explicit `approve` or `decline` decision. Declining records `run_cancelled` and does not
call retrieval, scoring, or the verdict engine.

`GET /runs/{id}/events` returns the durable event list. When the client sends
`Accept: text/event-stream`, the same records are encoded as SSE `run_event` frames, followed by an
`end` frame. The current in-memory implementation delivers recorded lifecycle events; it does not
claim a production persistent broker or a live multi-instance stream.

Each executed pipeline records a M13 trace available from `GET /runs/{id}/trace`:

- retrieval records the query and only evidence IDs (or a safe retrieval-unavailable error);
- scoring records emitted or abstained dimensions and the selected backend;
- the deterministic verdict engine records the verdict, score, confidence, and gates.

The gateway metrics aggregate trace steps, cost, cache hits, and errors. Trace payloads deliberately
exclude passwords, authentication tokens, and raw service-error bodies.

The workflow runner treats a reused completed dependency as valid when an approved child step resumes.
This preserves the approved run's deterministic earlier output while avoiding an unnecessary repeat of
the acceptance step.

Verification is local component and regression coverage. Persistent M2/M13 storage, a production event
broker, Kubernetes runtime evidence, and a peer-reviewed merge remain pending.
