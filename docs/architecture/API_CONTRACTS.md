# API Contracts - Phase 1

This document records the initial contract surface. FastAPI generates the public OpenAPI document
from the typed models; internal modules will adopt the same schemas before they are wired into M3.

## Gateway

| Method | Path | Request | Response | Current phase |
|---|---|---|---|---|
| GET | `/health` | none | `HealthResponse` | Implemented |
| GET | `/ready` | none | `HealthResponse` | Implemented; dependency checks added in M2 |
| POST | `/discover` | `DiscoverRequest` | `RunStartedResponse` (202) | Skeleton implemented |
| POST | `/validate` | `ValidateRequest` | `RunStartedResponse` (202) | Skeleton implemented |
| GET | `/runs/{id}` | path ID | `RunStatusResponse` | Implemented with in-memory store |
| GET | `/runs/{id}/events` | path ID | `RunEvent[]` | Implemented; SSE/WebSocket is an M3 task |
| GET | `/metrics` | none | JSON metrics | Implemented baseline |

## Planned public endpoints

These are required by the Guide and are not yet implemented in the Phase 1 skeleton:

- `POST /auth/register`, `POST /auth/login`
- `GET, PUT /profile`
- `POST /runs/{id}/answer`, `POST /runs/{id}/approve`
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

All services must expose `/health` and `/ready`. Any contract change requires a versioned schema
update, contract tests and an ADR or an update to an existing ADR.
