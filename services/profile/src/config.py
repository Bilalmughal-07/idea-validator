"""Runtime configuration for M2."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    environment: str = "development"
    database_url: str = "sqlite:///./tmp/profile.db"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "development-only-change-me"
    access_token_minutes: int = 60
    service_version: str = "m2@v1"

    @classmethod
    def from_env(cls) -> Settings:
        settings = cls(
            environment=os.getenv("ENVIRONMENT", "development"),
            database_url=os.getenv("DATABASE_URL", "sqlite:///./tmp/profile.db"),
            redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            jwt_secret=os.getenv("JWT_SECRET", "development-only-change-me"),
            access_token_minutes=int(os.getenv("ACCESS_TOKEN_MINUTES", "60")),
        )
        if settings.environment == "production" and settings.jwt_secret == cls.jwt_secret:
            raise ValueError("JWT_SECRET must be set to a non-default value in production")
        return settings
