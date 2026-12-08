from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
from ..models import now, uid


class Production(Base):
    __tablename__ = "video_productions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    trend_id: Mapped[str] = mapped_column(ForeignKey("radar_trends.id"), unique=True)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    state: Mapped[str] = mapped_column(String(20), default="PENDENTE")
    version: Mapped[int] = mapped_column(Integer, default=1)
    script_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    artifact_job_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_snapshot: Mapped[list] = mapped_column(JSON)
    source_fingerprint: Mapped[str] = mapped_column(String(64))
    last_error: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now, onupdate=now
    )


class Script(Base):
    __tablename__ = "video_scripts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    production_id: Mapped[str] = mapped_column(
        ForeignKey("video_productions.id"), index=True
    )
    author_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    origin: Mapped[str] = mapped_column(String(20))
    content: Mapped[dict] = mapped_column(JSON)
    duration_seconds: Mapped[int] = mapped_column(Integer)
    watermark: Mapped[str] = mapped_column(String(60))
    music_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    model: Mapped[str | None] = mapped_column(String(200), nullable=True)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completion_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    inference_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_snapshot: Mapped[list] = mapped_column(JSON)
    source_fingerprint: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class VideoJob(Base):
    __tablename__ = "video_jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    production_id: Mapped[str] = mapped_column(
        ForeignKey("video_productions.id"), index=True
    )
    script_id: Mapped[str | None] = mapped_column(
        ForeignKey("video_scripts.id"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(20))
    state: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    error: Mapped[str | None] = mapped_column(String(80), nullable=True)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    files: Mapped[dict] = mapped_column(JSON, default=dict)
    heartbeat_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class VideoDecision(Base):
    __tablename__ = "video_decisions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    production_id: Mapped[str] = mapped_column(
        ForeignKey("video_productions.id"), index=True
    )
    script_id: Mapped[str] = mapped_column(ForeignKey("video_scripts.id"))
    job_id: Mapped[str] = mapped_column(ForeignKey("video_jobs.id"))
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(20))
    notes: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
