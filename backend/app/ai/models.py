from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from ..models import now


class AISettings(Base):
    __tablename__ = "ai_settings"

    id: Mapped[str] = mapped_column(String(20), primary_key=True, default="owner")
    engine: Mapped[str] = mapped_column(String(20), default="alibaba")
    custom_base_url: Mapped[str] = mapped_column(String(300), default="")
    custom_model: Mapped[str] = mapped_column(String(120), default="")
    custom_key: Mapped[str] = mapped_column(Text, default="")
    updated_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
