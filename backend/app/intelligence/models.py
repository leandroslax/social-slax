from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..models import now, uid


class Source(Base):
    __tablename__ = 'radar_sources'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(100))
    feed_url: Mapped[str] = mapped_column(String(1000), unique=True)
    publisher_group: Mapped[str] = mapped_column(String(100))
    region: Mapped[str] = mapped_column(String(100))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    interval_minutes: Mapped[int] = mapped_column(Integer, default=240)
    rights_notes: Mapped[str] = mapped_column(Text)
    etag: Mapped[str | None] = mapped_column(String(300), nullable=True)
    modified: Mapped[str | None] = mapped_column(String(200), nullable=True)
    last_attempt: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_success: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_allowed: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(80), nullable=True)


class Trend(Base):
    __tablename__ = 'radar_trends'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    title: Mapped[str] = mapped_column(String(300))
    category: Mapped[str] = mapped_column(String(60))
    region: Mapped[str] = mapped_column(String(100), index=True)
    verification: Mapped[str] = mapped_column(String(30), default='unverified')
    verification_notes: Mapped[str] = mapped_column(Text, default='')
    reviewed_by: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    review_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    flags: Mapped[list] = mapped_column(JSON, default=list)
    brief_id: Mapped[str | None] = mapped_column(ForeignKey('briefs.id'), nullable=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Article(Base):
    __tablename__ = 'radar_articles'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    source_id: Mapped[str] = mapped_column(ForeignKey('radar_sources.id'), index=True)
    trend_id: Mapped[str] = mapped_column(ForeignKey('radar_trends.id'), index=True)
    url: Mapped[str] = mapped_column(String(1500), unique=True)
    title: Mapped[str] = mapped_column(String(300))
    excerpt: Mapped[str] = mapped_column(String(600))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    content_hash: Mapped[str] = mapped_column(String(64))
    date_warning: Mapped[str | None] = mapped_column(String(60), nullable=True)


class ResearchJob(Base):
    __tablename__ = 'research_jobs'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    kind: Mapped[str] = mapped_column(String(20))
    state: Mapped[str] = mapped_column(String(20), default='queued', index=True)
    trend_id: Mapped[str | None] = mapped_column(ForeignKey('radar_trends.id'), nullable=True)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    error: Mapped[str | None] = mapped_column(String(80), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Analysis(Base):
    __tablename__ = 'radar_analyses'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    trend_id: Mapped[str] = mapped_column(ForeignKey('radar_trends.id'), index=True)
    job_id: Mapped[str] = mapped_column(ForeignKey('research_jobs.id'))
    state: Mapped[str] = mapped_column(String(20))
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    evidence_fingerprint: Mapped[str] = mapped_column(String(64))
    model: Mapped[str | None] = mapped_column(String(200), nullable=True)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completion_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class VerificationReview(Base):
    __tablename__ = 'radar_verification_reviews'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    trend_id: Mapped[str] = mapped_column(ForeignKey('radar_trends.id'), index=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    state: Mapped[str] = mapped_column(String(30))
    notes: Mapped[str] = mapped_column(Text)
    evidence_ids: Mapped[list] = mapped_column(JSON)
    fingerprint: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
