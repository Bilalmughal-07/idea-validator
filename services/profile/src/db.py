"""Database engine/session boundary for M2."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.engine.url import make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def build_engine(database_url: str) -> Engine:
    normalized = database_url
    if normalized.startswith("postgresql://"):
        normalized = normalized.replace("postgresql://", "postgresql+psycopg://", 1)
    kwargs: dict[str, object] = {"pool_pre_ping": True}
    url = make_url(normalized)
    if url.get_backend_name() == "sqlite":
        if url.database and url.database != ":memory:" and url.query.get("uri") != "true":
            Path(url.database).parent.mkdir(parents=True, exist_ok=True)
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(url, **kwargs)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_database(engine: Engine) -> None:
    from . import models  # noqa: F401 - registers all mapped tables on Base.metadata

    with engine.begin() as connection:
        if connection.dialect.name == "postgresql":
            # Both profile replicas may bootstrap a fresh database during the same rollout.
            connection.execute(text("SELECT pg_advisory_xact_lock(hashtext('idea_validator_m2'))"))
        Base.metadata.create_all(connection)


def check_database(session: Session) -> bool:
    session.execute(text("SELECT 1"))
    return True


def session_scope(factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    with factory() as session:
        yield session
