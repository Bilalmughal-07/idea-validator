"""Persistence repositories kept separate from routes and domain services."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from schemas import ComputeAvailability, Goal, ProfileUpdateRequest, StudentProfile

from .models import ProfileRecord, UserRecord


class DuplicateUserError(Exception):
    pass


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_email(self, email: str) -> UserRecord | None:
        return self.session.scalar(select(UserRecord).where(UserRecord.email == email))

    def get(self, user_id: str) -> UserRecord | None:
        return self.session.get(UserRecord, user_id)

    def create(self, email: str, password_hash: str) -> UserRecord:
        if self.get_by_email(email):
            raise DuplicateUserError(email)
        record = UserRecord(
            id=f"u_{uuid4().hex[:12]}",
            email=email,
            password_hash=password_hash,
            created_at=datetime.now(UTC),
        )
        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)
        return record


class ProfileRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, user_id: str) -> ProfileRecord | None:
        return self.session.get(ProfileRecord, user_id)

    def save(self, user_id: str, request: ProfileUpdateRequest) -> ProfileRecord:
        record = self.get(user_id)
        now = datetime.now(UTC)
        if record is None:
            record = ProfileRecord(user_id=user_id, version=1, updated_at=now)
            self.session.add(record)
        else:
            record.version += 1
            record.updated_at = now
        record.skills = request.skills
        record.hours_per_week = request.hours_per_week
        record.weeks_available = request.weeks_available
        record.team_size = request.team_size
        record.compute = request.compute.value
        record.goal = request.goal.value
        record.interests = request.interests
        self.session.commit()
        self.session.refresh(record)
        return record

    @staticmethod
    def to_schema(record: ProfileRecord) -> StudentProfile:
        return StudentProfile(
            user_id=record.user_id,
            skills=record.skills,
            hours_per_week=record.hours_per_week,
            weeks_available=record.weeks_available,
            team_size=record.team_size,
            compute=ComputeAvailability(record.compute),
            goal=Goal(record.goal),
            interests=record.interests,
        )
