"""Additive isolated orchestration. No real publication states or provider credentials."""

from datetime import datetime
from sqlalchemy import (
    String,
    Integer,
    Boolean,
    JSON,
    ForeignKey,
    DateTime,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
from ..models import uid, now


class Policy37(Base):
    __tablename__ = "automation37_policy"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    paused: Mapped[bool] = mapped_column(Boolean, default=True)
    hour: Mapped[int] = mapped_column(Integer, default=2)
    minute: Mapped[int] = mapped_column(Integer, default=0)
    daily_limit: Mapped[int] = mapped_column(Integer, default=3)
    auto_authorized_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    collect_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    tts_authorized: Mapped[bool] = mapped_column(Boolean, default=False)
    configured_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )


class Decision37(Base):
    __tablename__ = "automation37_decisions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    script_id: Mapped[str] = mapped_column(
        ForeignKey("av35_script_versions.id"), index=True
    )
    job_id: Mapped[str | None] = mapped_column(
        ForeignKey("av35_demo_jobs.id"), nullable=True
    )
    stage: Mapped[str] = mapped_column(String(16))
    action: Mapped[str] = mapped_column(String(24))
    binding: Mapped[str] = mapped_column(String(64))
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    notes: Mapped[str] = mapped_column(String(2000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Run37(Base):
    __tablename__ = "automation37_runs"
    __table_args__ = (UniqueConstraint("actor_id", "request_key"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    request_key: Mapped[str] = mapped_column(String(80))
    request_hash: Mapped[str] = mapped_column(String(64))
    day: Mapped[str] = mapped_column(String(10), index=True)
    state: Mapped[str] = mapped_column(String(32), default="queued")
    production_id: Mapped[str | None] = mapped_column(
        ForeignKey("video_productions.id"), nullable=True
    )
    research_job_id: Mapped[str | None] = mapped_column(
        ForeignKey("research_jobs.id"), nullable=True
    )
    script_id: Mapped[str | None] = mapped_column(
        ForeignKey("av35_script_versions.id"), nullable=True
    )
    job_id: Mapped[str | None] = mapped_column(
        ForeignKey("av35_demo_jobs.id"), nullable=True
    )
    coordinator_lease: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    coordinator_lease_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    collection_attempts: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    events: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
