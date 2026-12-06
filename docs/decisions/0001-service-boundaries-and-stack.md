# ADR-0001: Service boundaries and baseline stack

Status: Accepted

Context: The assignment requires M1-M14 module boundaries, one container per deployable unit,
shared JSON contracts, a browser-facing gateway, relational persistence, Redis caching, a vector
store, model serving and Kubernetes deployment.

Options: (1) one monolith, (2) many unmanaged containers, (3) explicit module services with a
shared contract package and a small number of intentionally documented deployment groups.

Decision: Use Python 3.12, FastAPI and Pydantic for service contracts and browser JavaScript with
type checking for the UI. PostgreSQL stores application records, Redis supplies TTL caching, and
the retrieval service uses a persistent SQLite vector index on the corpus volume. The target is
Kubernetes. M6 retrieval and M7 trend analysis share the knowledge workload. The gateway serves
the UI and API through one entry point.

Why: This matches the supplied architecture and guide while keeping the local development stack
operable by a two-person team. Shared schemas reduce drift without making services a monolith.

Cost/risk: More containers and contracts increase operational work. Compose and kind provide an
integration environment. The single-volume SQLite index fits the measured corpus and limits the
deployment topology when retrieval spans multiple nodes.

AI use: AI assisted with the options and acceptance audit. The team checked the choices against the
running service and staging configuration.
