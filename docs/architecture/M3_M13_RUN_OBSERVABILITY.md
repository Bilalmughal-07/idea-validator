# M3/M13 Run Approval, Events, and Traces

The gateway creates a bounded M3 workflow for every Discover or Validate request. A normal request
runs the zero-cost local pipeline. A request with `deep_search: true` pauses before the chargeable
pipeline step and reports `waiting_for_approval` with `pending_cost_usd`. `POST /runs/{id}/approve`
requires an explicit `approve` or `decline` decision. Declining records `run_cancelled` and does not
call retrieval, scoring, or the verdict engine.

`GET /runs/{id}/events` returns recorded lifecycle events. With `Accept: text/event-stream`,
the same records are encoded as SSE `run_event` frames. The `follow=1` query option adds live
updates and `run_state` frames for status and spend. Frames have sequential IDs. The gateway
honors `Last-Event-ID`, sends keep-alives, and sends `end` once the terminal snapshot is stored.
Clients can request asynchronous execution with `live_events: true` on Discover or Validate.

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

Compose and Kubernetes publish only the M1 gateway. M1 forwards workflow requests to the internal
M3 orchestration service and trace reads to M13. M3 calls the separate scoring service and the
deterministic M11 service. M3 and M13 use the shared M2 run database. The scoring service reports
whether its configured backend or the deterministic fallback supplied the scores.

The core workflow runs restart and approval tests against PostgreSQL. The integrated workflow
also runs `scripts.smoke_core --replica-url` against two gateway and two orchestration processes.
It checks that both sides see the same pending approval, only one request can claim it, and both
replicas return the same completed result and trace. The same smoke test opens an SSE stream on
one gateway and approves the run through the other gateway. It checks that tool calls begin after
approval and that the stream delivers the completed status. Kubernetes runtime verification and
peer review remain pending.
