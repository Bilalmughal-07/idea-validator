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
| GET | `/runs/{id}` | path ID | `RunStatusResponse` with typed `result` | Implemented with in-memory store |
| POST | `/runs/{id}/approve` | `ApprovalRequest` | `RunStatusResponse` | Approval/decline boundary implemented |
| GET | `/runs/{id}/events` | path ID | `RunEvent[]` | M3 lifecycle events implemented; SSE/WebSocket remains pending |
| GET | `/metrics` | none | JSON metrics | Implemented baseline |

The gateway also serves the dependency-free UI shell at `/ui/` (and `/`), which submits the two
public run contracts and renders lifecycle events plus the typed run result. The pipeline calls a
configured retrieval provider, four parallel scoring rubrics and the deterministic verdict engine.
When retrieval is not configured, it returns `INSUFFICIENT_EVIDENCE` without inventing ideas or
scores. Persistent runtime storage, complete interactive approval UI and live SSE/WebSocket stream
remain pending.

## Planned public endpoints

These are required by the Guide and remain service-owned behind the gateway proxy:

- profile service persistence and cache health remain separate runtime dependencies
- `POST /runs/{id}/answer`, `POST /runs/{id}/approve`
- `POST /ideas/{id}/challenge`, `POST /ideas/{id}/whatif`
- `GET /ideas`, `GET /ideas/{id}/versions`, `GET /compare`

## Planned internal endpoints

- M5 `POST /fetch`
- M6 `POST /search`
- M10 `POST /score`
- M11 `POST /verdict`, `POST /whatif`
- M12 `POST /check`
- M13 `POST /trace`, `GET /runs/{id}/trace`

The gateway reads `RETRIEVAL_URL` for the Bilal-owned retrieval `/search` boundary and fails closed
when that service is unavailable. All services must expose `/health` and `/ready`. Any contract
change requires a versioned schema update, contract tests and an ADR or an update to an existing ADR.
