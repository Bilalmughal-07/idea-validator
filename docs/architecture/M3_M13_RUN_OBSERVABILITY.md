# M3/M13 Run Approval, Events, and Traces

The gateway creates a bounded M3 workflow for every Discover or Validate request. A normal request
runs the zero-cost local pipeline. A request with `deep_search: true` pauses before the chargeable
pipeline step and reports `waiting_for_approval` with `pending_cost_usd`. `POST /runs/{id}/approve`
requires an explicit `approve` or `decline` decision. Declining records `run_cancelled` and does not
call retrieval, scoring, or the verdict engine.

`GET /runs/{id}/events` returns recorded lifecycle events. With `Accept: text/event-stream`,
the same records are encoded as SSE `run_event` frames, followed by an `end` frame. Live event
delivery during an active step remains a separate integration task.

Each executed pipeline records a M13 trace available from `GET /runs/{id}/trace`:

- retrieval records the query and only evidence IDs (or a safe retrieval-unavailable error);
- scoring records emitted or abstained dimensions and the selected backend;
- the deterministic verdict engine records the verdict, score, confidence, and gates.

The gateway metrics aggregate trace steps, cost, cache hits, and errors. Trace payloads deliberately
exclude passwords, authentication tokens, and raw service-error bodies.

The workflow runner treats a reused completed dependency as valid when an approved child step resumes.
This preserves the approved run's deterministic earlier output while avoiding an unnecessary repeat of
the acceptance step.

With `RUN_DATABASE_URL` set, M2 stores the validated request, outcome, approval, events and
trace in `run_states`. Apply `services/profile/migrations/002_run_states.sql` before routing traffic
to the gateways. The profile service's schema bootstrap also creates the table for a new local
deployment. A standalone gateway with no run database uses process-local storage for development.

An approval changes the stored revision in one database transaction before the expensive step
begins. A second replica sees the updated revision or receives HTTP 409. The database transaction
ends before calling downstream services. If a worker dies after claiming a run, a read after the
execution deadline marks the run failed and preserves the approval, preventing a second charge.

The core workflow runs the restart and approval race tests against PostgreSQL. Kubernetes runtime
verification and peer review remain pending.
