# ADR-0003: Public data and injection policy

Status: Accepted

Context: Scouts need public ideas from at least three platforms, while the guide requires official
APIs first, terms/robots/rate compliance, provenance, snapshots and treating fetched text as data.

Options: (1) scrape any convenient page, (2) use direct browser/model calls, (3) route approved
connectors through M5 with allow-list, cache, sanitizer, rate/backoff and provenance.

Decision: Use option 3. M4 never reaches the internet directly. M5 exposes a narrow fetch contract,
stores source/date metadata, strips or labels model-directed instructions, caches permitted data and
enforces domain/rate/robots policy. Kubernetes NetworkPolicy grants internet egress only to M5.

Why: It satisfies the ethics/security requirements and keeps evidence reproducible even when a source
is unavailable.

Cost/risk: API keys and provider quotas are external dependencies; all failures are explicit and
snapshots are retained. No private data or credentials enter the repository.

AI use: Drafted from the source policy; connector terms and implementation behavior must be checked
by the members.
