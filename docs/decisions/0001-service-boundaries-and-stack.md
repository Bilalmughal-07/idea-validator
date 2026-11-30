# ADR-0001: Service boundaries and baseline stack

Status: Proposed

Context: The assignment requires M1-M14 module boundaries, one container per deployable unit,
shared JSON contracts, a browser-facing gateway, relational persistence, Redis caching, a vector
store, model serving and Kubernetes deployment.

Options: (1) one monolith, (2) many unmanaged containers, (3) explicit module services with a
shared contract package and a small number of intentionally documented deployment groups.

Decision: Use Python 3.12/FastAPI/Pydantic for backend services, React/TypeScript for the UI,
PostgreSQL for application and knowledge metadata, Redis for TTL caches, a dedicated vector-store
service for embeddings, and Kubernetes as the target topology. Keep M1-M14 contracts explicit;
group only when the group has a single Dockerfile, health contract and traceable ownership.

Why: This matches the supplied architecture and guide while keeping the local development stack
operable by a two-person team. Shared schemas reduce drift without making services a monolith.

Cost/risk: More containers and contracts increase operational work; Compose and a thin early cluster
path reduce integration risk. The exact vector store and UI framework remain provisional until
resource compatibility is checked.

AI use: Drafted from the supplied requirements; the members must confirm tools and measured costs.
