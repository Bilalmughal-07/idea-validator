# API Requirements

- [ ] `POST /auth/register` and `/auth/login`.
- [ ] `GET, PUT /profile`.
- [ ] `POST /discover`, `/validate` returning run IDs.
- [ ] `GET /runs/{id}` and `/runs/{id}/events` using SSE or WebSocket.
- [ ] `POST /runs/{id}/answer` and `/approve`.
- [ ] `POST /ideas/{id}/challenge` and `/whatif`.
- [ ] `GET /ideas`, `/ideas/{id}/versions`, `/compare`.
- [ ] `GET /metrics` and `/health`, `/ready` on every service.
- [ ] M5 `/fetch`, M6 `/search`, M10 `/score`, M11 `/verdict` and `/whatif`, M12 `/check`, M13 `/trace` and run trace read.
- [ ] OpenAPI/contracts and contract tests match runtime behavior.
