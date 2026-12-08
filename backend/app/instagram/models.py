"""Isolated Instagram state. Credentials are encrypted; mock records never imply live access."""

from datetime import datetime
from sqlalchemy import String, Text, Integer, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
from ..models import now, uid


class InstagramAccount(Base):
    __tablename__ = "instagram_accounts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    slot: Mapped[int] = mapped_column(Integer, unique=True, default=1)
    provider_id: Mapped[str] = mapped_column(String(80))
    username: Mapped[str] = mapped_column(String(100))
    mode: Mapped[str] = mapped_column(String(20), default="mock")
    state: Mapped[str] = mapped_column(String(30), default="disconnected")
    scopes: Mapped[list] = mapped_column(JSON, default=list)
    token_ciphertext: Mapped[str | None] = mapped_column(Text, nullable=True)
    generation: Mapped[int] = mapped_column(Integer, default=1)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_by: Mapped[str] = mapped_column(ForeignKey("users.id"))


class OAuthAttempt(Base):
    __tablename__ = "instagram_oauth_attempts"
    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    binding_hash: Mapped[str] = mapped_column(String(64))
    session_hash: Mapped[str] = mapped_column(String(64))
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    consumed: Mapped[bool] = mapped_column(Boolean, default=False)
    invalidated: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ReelOperation(Base):
    __tablename__ = "instagram_reel_operations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True)
    publication_id: Mapped[str] = mapped_column(ForeignKey("platform_publications.id"))
    account_id: Mapped[str] = mapped_column(ForeignKey("instagram_accounts.id"))
    account_generation: Mapped[int] = mapped_column(Integer)
    media_sha256: Mapped[str] = mapped_column(String(64))
    rights_id: Mapped[str] = mapped_column(ForeignKey("platform_rights_records.id"))
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    mode: Mapped[str] = mapped_column(String(20), default="mock")
    state: Mapped[str] = mapped_column(String(30), default="prepared")
    container_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    remote_media_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
