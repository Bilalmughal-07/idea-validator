"""Relational records for the M2 application and run index."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class UserRecord(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ProfileRecord(Base):
    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    skills: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    hours_per_week: Mapped[int] = mapped_column(Integer, nullable=False)
    weeks_available: Mapped[int] = mapped_column(Integer, nullable=False)
    team_size: Mapped[int] = mapped_column(Integer, nullable=False)
    compute: Mapped[str] = mapped_column(String(32), nullable=False)
    goal: Mapped[str] = mapped_column(String(32), nullable=False)
    interests: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class IdeaRecord(Base):
    __tablename__ = "ideas"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(128), ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class IdeaVersionRecord(Base):
    __tablename__ = "idea_versions"

    idea_id: Mapped[str] = mapped_column(String(128), ForeignKey("ideas.id"), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    verdict_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class VerdictRecord(Base):
    __tablename__ = "verdicts"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    idea_id: Mapped[str] = mapped_column(String(128), index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DimensionScoreRecord(Base):
    __tablename__ = "dimension_scores"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    verdict_id: Mapped[str] = mapped_column(String(128), ForeignKey("verdicts.id"), index=True)
    dimension: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    evidence: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)


class ApprovalRecord(Base):
    __tablename__ = "approvals"

    run_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RunStateRecord(Base):
    __tablename__ = "run_states"
    __table_args__ = (CheckConstraint("revision >= 0", name="run_states_revision_nonnegative"),)

    run_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    trace_steps: Mapped[int] = mapped_column(Integer, nullable=False)
    trace_cost_usd: Mapped[float] = mapped_column(Float, nullable=False)
    trace_cache_hits: Mapped[int] = mapped_column(Integer, nullable=False)
    trace_errors: Mapped[int] = mapped_column(Integer, nullable=False)


class ConversationRecord(Base):
    __tablename__ = "conversations"

    run_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    idea_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    turns: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)


class TraceIndexRecord(Base):
    __tablename__ = "traces_index"

    run_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False)


class CacheVersionRecord(Base):
    __tablename__ = "cache_versions"

    __table_args__ = (UniqueConstraint("user_id", "cache_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(128), index=True)
    cache_name: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
