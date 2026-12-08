"""Phase 4.7 — viral candidates, observations, rights and recommendations."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..models import now, uid


class ViralCandidate(Base):
    __tablename__ = "viral_candidates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    platform: Mapped[str] = mapped_column(String(20), default="instagram")
    url: Mapped[str] = mapped_column(String(500), unique=True)
    author: Mapped[str] = mapped_column(String(120), default="")
    caption: Mapped[str] = mapped_column(Text, default="")
    hashtags: Mapped[list] = mapped_column(JSON, default=list)
    audio_name: Mapped[str] = mapped_column(String(160), default="")
    audio_creator: Mapped[str] = mapped_column(String(120), default="")
    theme: Mapped[str] = mapped_column(String(80), default="")
    origin: Mapped[str] = mapped_column(String(20), default="third_party")
    mode: Mapped[str] = mapped_column(String(10), default="mock")
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class ViralObservation(Base):
    __tablename__ = "viral_observations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    candidate_id: Mapped[str] = mapped_column(
        ForeignKey("viral_candidates.id", ondelete="CASCADE"), index=True
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    views: Mapped[int | None] = mapped_column(Integer, nullable=True)
    likes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comments: Mapped[int | None] = mapped_column(Integer, nullable=True)
    shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(10), default="mock")


class ViralRights(Base):
    __tablename__ = "viral_rights"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    candidate_id: Mapped[str] = mapped_column(
        ForeignKey("viral_candidates.id", ondelete="CASCADE"), index=True
    )
    holder: Mapped[str] = mapped_column(String(160), default="")
    authorizer: Mapped[str] = mapped_column(String(160), default="")
    license_type: Mapped[str] = mapped_column(String(80), default="")
    evidence: Mapped[str] = mapped_column(Text, default="")
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    platforms: Mapped[list] = mapped_column(JSON, default=list)
    commercial: Mapped[bool] = mapped_column(Boolean, default=False)
    edit_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    updated_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class ViralRecommendation(Base):
    __tablename__ = "viral_recommendations"
    __table_args__ = (UniqueConstraint("candidate_id", "platform"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    candidate_id: Mapped[str] = mapped_column(
        ForeignKey("viral_candidates.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(20))
    rationale: Mapped[str] = mapped_column(Text, default="")
    format: Mapped[str] = mapped_column(String(80), default="")
    duration: Mapped[str] = mapped_column(String(40), default="")
    title: Mapped[str] = mapped_column(String(200), default="")
    caption: Mapped[str] = mapped_column(Text, default="")
    hashtags: Mapped[list] = mapped_column(JSON, default=list)
    state: Mapped[str] = mapped_column(String(20), default="suggested", index=True)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
