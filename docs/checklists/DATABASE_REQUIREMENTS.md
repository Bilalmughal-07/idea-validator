# Database Requirements

- [ ] Postgres migrations create users, profiles, ideas, versions, verdicts, dimension scores, approvals, conversations and traces index.
- [ ] Knowledge metadata stores cards, card sources, niches, niche stats and ingestion runs.
- [ ] Every card retains source, URL, fetched/published dates and cleaned text.
- [ ] Every chunk/evidence item resolves to a card and source citation.
- [ ] Vector store records embeddings and metadata with card/chunk IDs.
- [ ] Redis stores only TTL-bound cache entries with profile/rubric/config-aware keys.
- [ ] Backups/snapshots and idempotent ingestion are documented and tested.
