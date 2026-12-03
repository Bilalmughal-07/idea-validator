# U9 history and comparison evidence

Issue: #100. Branch: `feat/hanan/idea-history-compare`.

Acceptance evidence from the local worktree:

- `python -m pytest tests -q` passed 139 tests.
- `python -m ruff check schemas services/gateway services/orchestration services/profile tests/gateway` passed.
- `python -m mypy schemas services/gateway services/orchestration services/profile` passed.
- `npm run check:web` passed lint, type check, 9 component tests and production build.
- SQL-backed gateway tests stored two signed-in Validate runs, returned only the owner's runs in
  `/history`, compared two distinct scored ideas with six dimensions each, rejected a same-idea
  comparison with 409, and rejected an unauthenticated or foreign-owner comparison.
- Browser component test displayed two saved runs, fetched `/compare` with the bearer token,
  rendered two cards and 12 cited dimension rows.

Hosted CI, peer review, and integration into `dev` remain pending. The local API tests use SQLite
when `TEST_RUN_DATABASE_URL` is absent; the hosted runtime integration job uses PostgreSQL.

The first hosted Python job exposed a test-isolation assumption: `TEST_RUN_DATABASE_URL` is shared
across tests, so older runs owned by the same test user legitimately appear in history. The test
now checks that its two newly created runs are present while the separate foreign-owner assertion
checks isolation. The original failed CI run remains available as evidence.
