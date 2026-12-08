"""Durable YouTube connection, OAuth attempts and uploads (simulated)."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..models import now, uid


class YouTubeConnection(Base):
    __tablename__ = "youtube_connections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    channel_name: Mapped[str] = mapped_column(String(100), default="")
    channel_handle: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(30), default="not_configured")
    scopes: Mapped[list] = mapped_column(JSON, default=list)
    token_ciphertext: Mapped[str | None] = mapped_column(Text, nullable=True)
    generation: Mapped[int] = mapped_column(Integer, default=1)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class YouTubeOAuthAttempt(Base):
    __tablename__ = "youtube_oauth_attempts"

    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    consumed: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class YouTubeUpload(Base):
    __tablename__ = "youtube_uploads"
    __table_args__ = (UniqueConstraint("actor_id", "key", name="uq_youtube_upload_actor_key"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    connection_id: Mapped[str] = mapped_column(ForeignKey("youtube_connections.id"))
    key: Mapped[str] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    video_ref: Mapped[str] = mapped_column(String(300))
    state: Mapped[str] = mapped_column(String(24), default="prepared", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    receipt: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
