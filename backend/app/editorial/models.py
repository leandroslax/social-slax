from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
from ..models import now, uid


class EditorialDispatch(Base):
    __tablename__ = "editorial_dispatches"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    queue_id: Mapped[str] = mapped_column(
        ForeignKey("platform_queue_items.id"), unique=True
    )
    state: Mapped[str] = mapped_column(String(24), default="leased")
    lease: Mapped[str] = mapped_column(String(64))
    lease_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    day: Mapped[str] = mapped_column(String(10), index=True)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
