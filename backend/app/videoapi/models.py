from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..models import now, uid


class VideoAPIGeneration(Base):
    """Durable request for an external video generation provider.

    The row is the source of truth for the editorial flow: a generation never
    publishes anything and never becomes approval by itself.
    """

    __tablename__ = "videoapi_generations"
    __table_args__ = (
        UniqueConstraint("actor_id", "key", name="uq_videoapi_generation_actor_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    actor_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str] = mapped_column(String(40), index=True)
    key: Mapped[str] = mapped_column(String(80))
    day: Mapped[str] = mapped_column(String(10), index=True)
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    prompt: Mapped[str] = mapped_column(Text)
    duration: Mapped[int] = mapped_column(Integer)
    aspect: Mapped[str] = mapped_column(String(8), default="9:16")
    rights: Mapped[str] = mapped_column(String(20))
    rights_evidence: Mapped[str] = mapped_column(String(300), default="")
    script_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    request: Mapped[dict] = mapped_column(JSON, default=dict)
    estimate_micro_usd: Mapped[int] = mapped_column(Integer, default=0)
    external_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    polls: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(String(120), nullable=True)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    actual_micro_usd: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_source: Mapped[str] = mapped_column(String(20), default="estimate")
    review_state: Mapped[str] = mapped_column(String(20), default="pending")
    reviewed_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now, onupdate=now
    )
