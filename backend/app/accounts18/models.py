from datetime import datetime
from sqlalchemy import (
    String,
    Text,
    Boolean,
    Integer,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
from ..models import uid, now


class Identity(Base):
    __tablename__ = "account18_identities"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    default_workspace_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Workspace(Base):
    __tablename__ = "account18_workspaces"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(100))
    kind: Mapped[str] = mapped_column(String(20))
    owner_id: Mapped[str] = mapped_column(ForeignKey("account18_identities.id"))
    runtime: Mapped[dict] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Membership(Base):
    __tablename__ = "account18_memberships"
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("account18_workspaces.id"), primary_key=True
    )
    identity_id: Mapped[str] = mapped_column(
        ForeignKey("account18_identities.id"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(20))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AccountSession(Base):
    __tablename__ = "account18_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    identity_id: Mapped[str] = mapped_column(
        ForeignKey("account18_identities.id"), index=True
    )
    workspace_id: Mapped[str] = mapped_column(ForeignKey("account18_workspaces.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Invitation(Base):
    __tablename__ = "account18_invitations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("account18_workspaces.id"))
    email: Mapped[str] = mapped_column(String(254))
    role: Mapped[str] = mapped_column(String(20))
    state: Mapped[str] = mapped_column(String(20), default="pending")
    created_by: Mapped[str] = mapped_column(ForeignKey("account18_identities.id"))
    accepted_by: Mapped[str | None] = mapped_column(
        ForeignKey("account18_identities.id"), nullable=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AccountEvent(Base):
    __tablename__ = "account18_events"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str | None] = mapped_column(
        ForeignKey("account18_workspaces.id"), nullable=True
    )
    identity_id: Mapped[str | None] = mapped_column(
        ForeignKey("account18_identities.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(60))
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Registration(Base):
    __tablename__ = 'account18_registrations'
    id: Mapped[str] = mapped_column(String(36),primary_key=True,default=uid)
    email: Mapped[str] = mapped_column(String(254),unique=True,index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(Text)
    token_hash: Mapped[str] = mapped_column(String(64),unique=True,index=True)
    state: Mapped[str] = mapped_column(String(24),default='pending',index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=now)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True),nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True),nullable=True)
    identity_id: Mapped[str | None] = mapped_column(String(36),nullable=True)
    workspace_id: Mapped[str | None] = mapped_column(String(36),nullable=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True),nullable=True)
    attempts: Mapped[int] = mapped_column(Integer,default=0)
    error_code: Mapped[str] = mapped_column(String(64),default='')
