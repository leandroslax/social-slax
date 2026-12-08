from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy.orm import Session
from ..db import database
from ..models import User, Audit
from ..security import current_user, roles, limited
from ..audiovisual.contracts import Contract
from .models import Asset
from . import editorial

router = APIRouter(prefix="/api/editorial35", tags=["editorial-panel-rights"])


class EditorialDecision(Contract):
    action: Literal[
        "verify", "submit", "approve", "reject", "request_changes", "cancel"
    ]
    platform: Literal["instagram", "facebook", "youtube", "tiktok", "x"] = "instagram"
    intended_use: Literal["republication", "production", "reference"] = "republication"
    notes: str = Field(min_length=20, max_length=2000)
    asset_hash: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    watched: bool = False


def asset(db, identifier):
    item = db.get(Asset, identifier)
    if not item or item.kind != "video":
        raise HTTPException(404, "Vídeo não encontrado.")
    return item


@router.get("/overview")
def overview(user: User = Depends(current_user), db: Session = Depends(database)):
    return editorial.overview(db, user)


@router.get("/assets/{identifier}")
def state(
    identifier: str,
    platform: Literal["instagram", "facebook", "youtube", "tiktok", "x"] = "instagram",
    intended_use: Literal["republication", "production", "reference"] = "republication",
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    result = editorial.state(db, asset(db, identifier), platform, intended_use)
    if user.role == "viewer":
        result.pop("notes", None)
    return result


@router.post("/assets/{identifier}/decision")
def decision(
    identifier: str,
    data: EditorialDecision,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("editorial35-decision:" + user.id, 30, 900)
    return editorial.decide(db, asset(db, identifier), user, data)


@router.post("/assets/{identifier}/suggestions")
def suggestions(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("local-editorial-suggestions:" + user.id, 20, 3600)
    item = asset(db, identifier)
    owner = item.creator or (item.metadata_json.get("ownership_declaration") or {}).get(
        "holder"
    )
    title = (
        item.title
        if item.title != "Upload para revisão"
        else "Vídeo enviado para revisão editorial"
    )
    description = item.description or (
        "Material atribuído a "
        + owner
        + ". Confira contexto, créditos e direitos antes de aprovar."
        if owner
        else "Confira contexto, autoria e direitos antes de aprovar este vídeo."
    )
    db.add(
        Audit(
            actor_id=user.id,
            action="editorial35.local_suggestions",
            target_id=item.id,
            details={
                "method": "deterministic_editorial",
                "ai_generated": False,
                "saved": False,
                "paid_calls": 0,
            },
        )
    )
    db.commit()
    return {
        "title": title,
        "description": description,
        "hashtags": ["#SocialSLAX"],
        "method": "deterministic_editorial",
        "ai_generated": False,
        "saved": False,
        "human_review_required": True,
        "paid_calls": 0,
    }
