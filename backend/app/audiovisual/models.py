from datetime import datetime
from sqlalchemy import (
    BigInteger,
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


class AudiovisualPlan(Base):
    __tablename__ = "av_scene_plans"
    __table_args__ = (UniqueConstraint("production_id", "revision"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    production_id: Mapped[str] = mapped_column(
        ForeignKey("video_productions.id"), index=True
    )
    script_id: Mapped[str] = mapped_column(ForeignKey("video_scripts.id"))
    parent_id: Mapped[str | None] = mapped_column(
        ForeignKey("av_scene_plans.id"), nullable=True
    )
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    revision: Mapped[int] = mapped_column(Integer)
    content: Mapped[dict] = mapped_column(JSON)
    source_fingerprint: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AudiovisualRun(Base):
    __tablename__ = "av_simulation_runs"
    __table_args__ = (UniqueConstraint("plan_id", "idempotency_key"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    plan_id: Mapped[str] = mapped_column(ForeignKey("av_scene_plans.id"), index=True)
    requested_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    lease_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    idempotency_key: Mapped[str] = mapped_column(String(80))
    state: Mapped[str] = mapped_column(String(20), default="queued")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(String(60), nullable=True)
    output: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    heartbeat_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ProviderUsage(Base):
    __tablename__ = "av_provider_usage"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    run_id: Mapped[str] = mapped_column(ForeignKey("av_simulation_runs.id"), index=True)
    capability: Mapped[str] = mapped_column(String(30))
    provider: Mapped[str] = mapped_column(String(80))
    billed_micro_usd: Mapped[int] = mapped_column(Integer, default=0)
    details: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SimulationBudgetDay(Base):
    __tablename__ = "av_simulation_budget_days"
    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    reserved: Mapped[int] = mapped_column(BigInteger, default=0)
    consumed: Mapped[int] = mapped_column(BigInteger, default=0)


class SimulationReservation(Base):
    __tablename__ = "av_simulation_reservations"
    __table_args__ = (UniqueConstraint("run_id", "request_key"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    run_id: Mapped[str] = mapped_column(ForeignKey("av_simulation_runs.id"), index=True)
    production_id: Mapped[str] = mapped_column(
        ForeignKey("video_productions.id"), index=True
    )
    day: Mapped[str] = mapped_column(ForeignKey("av_simulation_budget_days.day"))
    month: Mapped[str | None] = mapped_column(
        ForeignKey("av_simulation_budget_months.month"), nullable=True
    )
    request_key: Mapped[str] = mapped_column(String(100))
    amount: Mapped[int] = mapped_column(BigInteger)
    consumed: Mapped[int] = mapped_column(BigInteger, default=0)
    state: Mapped[str] = mapped_column(String(20), default="reserved")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class EditorialPlanReview(Base):
    __tablename__ = "av_editorial_plan_reviews"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    run_id: Mapped[str] = mapped_column(ForeignKey("av_simulation_runs.id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(30))
    notes: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SimulationBudgetMonth(Base):
    __tablename__ = "av_simulation_budget_months"
    month: Mapped[str] = mapped_column(String(7), primary_key=True)
    reserved: Mapped[int] = mapped_column(BigInteger, default=0)
    consumed: Mapped[int] = mapped_column(BigInteger, default=0)


class GenerationConsent(Base):
    __tablename__ = "av_generation_consents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    plan_id: Mapped[str] = mapped_column(ForeignKey("av_scene_plans.id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    quote_hash: Mapped[str] = mapped_column(String(64))
    mode: Mapped[str] = mapped_column(String(20))
    notes: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SceneArtifact(Base):
    __tablename__ = "av_scene_artifacts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    production_id: Mapped[str] = mapped_column(
        ForeignKey("video_productions.id"), index=True
    )
    cache_key: Mapped[str] = mapped_column(String(64), unique=True)
    scene_id: Mapped[str] = mapped_column(String(40))
    provider: Mapped[str] = mapped_column(String(80))
    content: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
