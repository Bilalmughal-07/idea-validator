from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool

from services.profile.src.api import create_app
from services.profile.src.cache import InMemoryCache, VersionedCache
from services.profile.src.config import Settings
from services.profile.src.db import build_engine, build_session_factory, init_database


def app_client() -> Iterator[TestClient]:
    engine: Engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    init_database(engine)
    session_factory = build_session_factory(engine)
    settings = Settings(environment="test", database_url="sqlite://", jwt_secret="test-secret")
    app = create_app(
        settings,
        session_factory=session_factory,
        cache=VersionedCache(InMemoryCache()),
    )
    with TestClient(app) as client:
        yield client


def test_auth_profile_round_trip_and_versioning() -> None:
    with next(app_client()) as client:
        register = client.post(
            "/auth/register",
            json={"email": "student@example.com", "password": "long-enough-password"},
        )
        assert register.status_code == 201
        token = register.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        duplicate = client.post(
            "/auth/register",
            json={"email": "student@example.com", "password": "long-enough-password"},
        )
        assert duplicate.status_code == 409

        login = client.post(
            "/auth/login",
            json={"email": "student@example.com", "password": "long-enough-password"},
        )
        assert login.status_code == 200

        profile = {
            "skills": ["python", "research"],
            "hours_per_week": 10,
            "weeks_available": 8,
            "team_size": 1,
            "compute": "laptop",
            "goal": "course_project",
            "interests": ["education"],
        }
        first = client.put("/profile", headers=headers, json=profile)
        assert first.status_code == 200
        assert first.json()["user_id"].startswith("u_")

        updated = {**profile, "hours_per_week": 12}
        second = client.put("/profile", headers=headers, json=updated)
        assert second.status_code == 200
        assert second.json()["hours_per_week"] == 12

        fetched = client.get("/profile", headers=headers)
        assert fetched.status_code == 200
        assert fetched.json()["hours_per_week"] == 12


def test_profile_requires_authentication_and_ready_checks_dependencies() -> None:
    with next(app_client()) as client:
        assert client.get("/profile").status_code == 401
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200
        assert client.get("/metrics").json()["cache_hits"] == 0


def test_file_database_can_initialize_on_a_clean_checkout(tmp_path: Path) -> None:
    path = tmp_path / "new" / "directory" / "profile.db"
    engine = build_engine(f"sqlite:///{path.as_posix()}")
    try:
        init_database(engine)
        assert path.is_file()
    finally:
        engine.dispose()
