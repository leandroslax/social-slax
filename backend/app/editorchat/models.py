from datetime import datetime
from sqlalchemy import (
    String,
    Text,
    Integer,
    JSON,
    ForeignKey,
    DateTime,
    UniqueConstraint,
    Boolean,
)
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
from ..models import uid, now


class Conversation(Base):
    __tablename__ = "editor_conversations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    brief_id: Mapped[str | None] = mapped_column(ForeignKey("briefs.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(180))
    content: Mapped[dict] = mapped_column(JSON)
    baseline: Mapped[str] = mapped_column(String(64))
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Turn(Base):
    __tablename__ = "editor_turns"
    __table_args__ = (
        UniqueConstraint(
            "conversation_id", "request_key", name="uq_editor_turn_request"
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("editor_conversations.id"), index=True
    )
    request_key: Mapped[str] = mapped_column(String(80))
    request_hash: Mapped[str] = mapped_column(String(64))
    instruction: Mapped[str] = mapped_column(Text)
    reply: Mapped[str] = mapped_column(Text)
    before: Mapped[dict] = mapped_column(JSON)
    proposal: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    baseline: Mapped[str] = mapped_column(String(64))
    engine: Mapped[str] = mapped_column(String(24))
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    applied: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
