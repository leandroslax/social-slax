from datetime import datetime
from sqlalchemy import (
    String,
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


class ScriptVersion35(Base):
    __tablename__ = "av35_script_versions"
    __table_args__ = (UniqueConstraint("production_id", "revision"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    production_id: Mapped[str | None] = mapped_column(
        ForeignKey("video_productions.id"), nullable=True
    )
    revision: Mapped[int] = mapped_column(Integer)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    content: Mapped[dict] = mapped_column(JSON)
    source_fingerprint: Mapped[str] = mapped_column(String(64))
    synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DemoJob35(Base):
    __tablename__ = "av35_demo_jobs"
    __table_args__ = (UniqueConstraint("actor_id", "request_key"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    script_id: Mapped[str] = mapped_column(ForeignKey("av35_script_versions.id"))
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    request_key: Mapped[str] = mapped_column(String(80))
    request_hash: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    lease: Mapped[int] = mapped_column(Integer, default=0)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    config: Mapped[dict] = mapped_column(JSON)
    output: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(String(60), nullable=True)
    heartbeat_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
