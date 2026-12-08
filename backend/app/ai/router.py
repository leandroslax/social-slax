import time
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.orm import Session

from ..audiovisual.contracts import Contract
from ..db import database
from ..models import User
from ..security import roles
from . import service

router = APIRouter(prefix="/api/ai", tags=["ai-settings"])


class SettingsIn(Contract):
    engine: Literal["alibaba", "qwen", "custom"]
    custom_base_url: str = Field(default="", max_length=300)
    custom_model: str = Field(default="", max_length=120)
    api_key: str | None = Field(default=None, max_length=500)


@router.get("/settings")
def status(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    return service.status(db)


@router.put("/settings")
def save(data: SettingsIn, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    return service.save(db, user, data)


@router.post("/test")
def test(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    started = time.monotonic()
    text, cost, label = service.generate(db, "Responda apenas: OK")
    return {
        "ok": True,
        "engine": label,
        "latency_ms": int((time.monotonic() - started) * 1000),
        "sample": (text or "")[:120],
        "cost_micro_usd": cost,
    }
