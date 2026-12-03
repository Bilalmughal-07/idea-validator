# API Contracts - Phase 1

This document records the initial contract surface. FastAPI generates the public OpenAPI document
from the typed models; internal modules will adopt the same schemas before they are wired into M3.

## Gateway

| Method | Path | Request | Response | Current phase |
|---|---|---|---|---|
| GET | `/health` | none | `HealthResponse` | Implemented |
| GET | `/ready` | none | `HealthResponse` | Implemented; dependency checks added in M2 |
| POST | `/auth/register` | `RegisterRequest` | `TokenResponse` | Gateway proxy to configured profile service |
| POST | `/auth/login` | `LoginRequest` | `TokenResponse` | Gateway proxy to configured profile service |
| GET | `/profile` | Bearer token | `StudentProfile` | Gateway proxy to configured profile service |
| PUT | `/profile` | Bearer token + `ProfileUpdateRequest` | `StudentProfile` | Gateway proxy to configured profile service |
| POST | `/discover` | `DiscoverRequest` | `RunStartedResponse` (202) | Gateway starts the M3 bounded workflow |
| POST | `/validate` | `ValidateRequest` | `RunStartedResponse` (202) | Gateway starts the M3 bounded workflow |
| GET | `/runs/{id}` | path ID | `RunStatusResponse` with typed `result` | Reads M2's stored checkpoint in deployed mode |
| POST | `/runs/{id}/approve` | `ApprovalRequest` | `RunStatusResponse` | Approval/decline boundary implemented |
| POST | `/runs/{id}/answer` | `ClarificationAnswer` | `RunStatusResponse` | Accepts one audience and problem answer for a waiting Validate run |
| GET | `/runs/{id}/events` | path ID, `follow`, `Last-Event-ID` | `RunEvent[]` or SSE stream | JSON and SSE replay. Use `?follow=1` for live events and status changes |
| GET | `/metrics` | none | JSON metrics | Implemented baseline |

The gateway also serves the dependency-free UI shell at `/ui/` (and `/`), which submits the two
public run contracts and renders lifecycle events plus the typed run result. The pipeline calls a
configured retrieval provider, four parallel scoring rubrics and the deterministic verdict engine.
Discover sets `rank` from the M11 decision, score, and confidence and includes optional
`verdict_details` on each scored candidate. The top-level verdict belongs to the leading candidate.
When retrieval is not configured, it returns `INSUFFICIENT_EVIDENCE` without inventing ideas or
scores. Deep-search requests pause before their costed step, show the estimated cost in the UI, and
continue only after an explicit approval. A decline records a cancellation. Set `live_events: true`
on Discover or Validate to receive a queued run ID. The browser follows the run's events until the
terminal state and then fetches its full result. A vague Validate request enters `waiting_for_answer`
before retrieval. `clarification_question` appears in status and live state. The same run uses the
answer in the evidence query and still waits for explicit approval if deep search was requested.

## Planned public endpoints

These are required by the Guide and remain service-owned behind the gateway proxy:

- profile service persistence and cache health remain separate runtime dependencies
- `POST /ideas/{id}/challenge`, `POST /ideas/{id}/whatif`
- `GET /ideas`, `GET /ideas/{id}/versions`, `GET /compare`

## Planned internal endpoints

- M5 `POST /fetch` and `GET /fetch/metrics` (implemented behind the source policy boundary)
- M6 `POST /search` (implemented with bounded filters, retrieval version, and citations)
- M6 `GET /index/status` (implemented with credential-free index counts)
- M10 `POST /score`
- M11 `POST /verdict`, `POST /whatif`
- M12 `POST /check` (implemented with cited-evidence claim checking)
- M12 `POST /approval` (implemented with explicit above-budget approval)
- M12 `POST /challenge` (implemented with bounded accepted-challenge adjustments)
- M8 `POST /debate` and `POST /debate/replay` (implemented with bounded evidence turns)
- M13 `POST /trace`, `GET /runs/{id}/trace`

The gateway reads `RETRIEVAL_URL` for the Bilal-owned retrieval `/search` boundary and fails closed
when that service is unavailable. All services must expose `/health` and `/ready`. Any contract
change requires a versioned schema update, contract tests and an ADR or an update to an existing ADR.
