"""Editorial platform data; no automatic distribution or unverified connections."""

from datetime import datetime
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
from ..models import now, uid


class Asset(Base):
    __tablename__ = "platform_assets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    origin: Mapped[str] = mapped_column(String(24))
    kind: Mapped[str] = mapped_column(String(12))
    filename: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    platform: Mapped[str | None] = mapped_column(String(20), nullable=True)
    creator: Mapped[str | None] = mapped_column(String(200), nullable=True)
    original_url: Mapped[str | None] = mapped_column(
        String(1000), unique=True, nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class RightsRecord(Base):
    __tablename__ = "platform_rights_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("platform_assets.id"), index=True)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    holder: Mapped[str] = mapped_column(String(200))
    granted_by: Mapped[str] = mapped_column(String(200))
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    networks: Mapped[list] = mapped_column(JSON)
    scope: Mapped[str] = mapped_column(Text)
    confirmation_reference: Mapped[str] = mapped_column(String(300))
    proof_asset_id: Mapped[str] = mapped_column(ForeignKey("platform_assets.id"))
    notes: Mapped[str] = mapped_column(Text, default="")
    state: Mapped[str] = mapped_column(String(24), default="registered")
    reviewer_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MetricSnapshot(Base):
    __tablename__ = "platform_metric_snapshots"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("platform_assets.id"), index=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    metrics: Mapped[dict] = mapped_column(JSON)
    provenance: Mapped[str] = mapped_column(String(300))
    input_method: Mapped[str] = mapped_column(String(30), default="manual_admin")


class MonitoredProfile(Base):
    __tablename__ = "platform_monitored_profiles"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    platform: Mapped[str] = mapped_column(String(20))
    url: Mapped[str] = mapped_column(String(1000), unique=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))


class QueueControl(Base):
    __tablename__ = "platform_queue_control"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    paused: Mapped[bool] = mapped_column(Boolean, default=True)
    daily_limit: Mapped[int] = mapped_column(Integer, default=0)
    budget: Mapped[int] = mapped_column(BigInteger, default=0)
    mode: Mapped[str] = mapped_column(String(20), default="manual")


class QueueItem(Base):
    __tablename__ = "platform_queue_items"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    trend_id: Mapped[str] = mapped_column(ForeignKey("radar_trends.id"), index=True)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    priority: Mapped[int] = mapped_column(Integer, default=0)
    estimate: Mapped[int] = mapped_column(BigInteger, default=0)
    state: Mapped[str] = mapped_column(String(24), default="draft")
    rationale: Mapped[dict] = mapped_column(JSON)
    scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Publication(Base):
    __tablename__ = "platform_publications"
    __table_args__ = (UniqueConstraint("asset_id", "platform", "revision"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("platform_assets.id"), index=True)
    platform: Mapped[str] = mapped_column(String(20))
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    revision: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(300))
    caption: Mapped[str] = mapped_column(Text)
    credits: Mapped[str] = mapped_column(Text)
    sources: Mapped[list] = mapped_column(JSON)
    state: Mapped[str] = mapped_column(String(24), default="draft")
    approved_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    approved_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
