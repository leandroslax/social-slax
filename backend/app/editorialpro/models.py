"""Additive editorial intelligence; every table lives in the selected workspace DB."""

from datetime import datetime
from sqlalchemy import (
    String,
    Text,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
from ..models import uid, now


class Topic(Base):
    __tablename__ = "pro_topics"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(120))
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    next_run: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Discovery(Base):
    __tablename__ = "pro_discoveries"
    __table_args__ = (
        UniqueConstraint(
            "topic_id", "provider", "external_id", name="uq_pro_discovery"
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    topic_id: Mapped[str] = mapped_column(ForeignKey("pro_topics.id"), index=True)
    provider: Mapped[str] = mapped_column(String(20))
    external_id: Mapped[str] = mapped_column(String(1500))
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class Observation(Base):
    __tablename__ = "pro_observations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    discovery_id: Mapped[str] = mapped_column(
        ForeignKey("pro_discoveries.id"), index=True
    )
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Job(Base):
    __tablename__ = "pro_jobs"
    __table_args__ = (UniqueConstraint("kind", "key", name="uq_pro_job_idempotency"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    kind: Mapped[str] = mapped_column(String(24))
    key: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str] = mapped_column(String(100), default="")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    lease: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    search_calls: Mapped[int] = mapped_column(Integer, default=0)
    api_units: Mapped[int] = mapped_column(Integer, default=0)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now, onupdate=now
    )


class Brand(Base):
    __tablename__ = "pro_brands"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(100))
    revision: Mapped[int] = mapped_column(Integer, default=1)
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))


class BrandVersion(Base):
    __tablename__ = "pro_brand_versions"
    __table_args__ = (
        UniqueConstraint("brand_id", "revision", name="uq_pro_brand_revision"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    brand_id: Mapped[str] = mapped_column(ForeignKey("pro_brands.id"), index=True)
    revision: Mapped[int] = mapped_column(Integer)
    config: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Transcript(Base):
    __tablename__ = "pro_transcripts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    source_id: Mapped[str] = mapped_column(ForeignKey("reshare_sources.id"), index=True)
    source_hash: Mapped[str] = mapped_column(String(64))
    segments: Mapped[list] = mapped_column(JSON)
    provenance: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Clip(Base):
    __tablename__ = "pro_clips"
    __table_args__ = (
        UniqueConstraint("transcript_id", "start", "end", name="uq_pro_clip_interval"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    transcript_id: Mapped[str] = mapped_column(
        ForeignKey("pro_transcripts.id"), index=True
    )
    start: Mapped[float] = mapped_column(Float)
    end: Mapped[float] = mapped_column(Float)
    score: Mapped[dict] = mapped_column(JSON)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Policy(Base):
    __tablename__ = "pro_policies"
    brand_id: Mapped[str] = mapped_column(ForeignKey("pro_brands.id"), primary_key=True)
    mode: Mapped[str] = mapped_column(String(30), default="manual")
    authorization: Mapped[dict] = mapped_column(JSON, default=dict)
    paused: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


class Decision(Base):
    __tablename__ = "pro_decisions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    job_id: Mapped[str | None] = mapped_column(
        ForeignKey("pro_jobs.id"), nullable=True, index=True
    )
    agent: Mapped[str] = mapped_column(String(50))
    reason: Mapped[str] = mapped_column(String(160))
    evidence: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
