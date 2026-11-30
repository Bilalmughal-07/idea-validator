# M2 persistence, authentication, and cache boundary

M2 provides the profile service as a separate HTTP boundary. It owns registration, login, signed
access tokens, profile persistence, and cache observability. Routes depend on repositories and
domain services; they do not issue SQL or hash passwords directly.

## Storage

SQLAlchemy models cover the user/profile records plus the persistence tables needed by later run,
idea, verdict, approval, conversation, and trace modules. PostgreSQL is the deployment target;
SQLite is used for local and component tests. The SQL migration at
`services/profile/migrations/001_initial.sql` is a reference migration for PostgreSQL, while
`init_database` is intentionally limited to development/test bootstrap.

## Security

Passwords are Argon2-hashed and never returned. Access tokens are HS256 JWTs containing `sub`,
`email`, `iat`, and `exp`. Production refuses the development JWT secret. The API accepts only a
Bearer token and resolves the user from the database before returning a profile.

## Cache contract

`VersionedCache` exposes hit/miss metrics and uses a backend protocol so Redis can be used in
deployment while the in-memory backend supports deterministic tests. Verdict keys include user,
profile, rubric, configuration, and normalized idea versions; retrieval keys include retrieval
version and normalized query/filter inputs. A profile update increments its persisted version so
downstream cache keys can invalidate without deleting unrelated records.
