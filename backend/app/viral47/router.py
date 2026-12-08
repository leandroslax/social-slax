from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audiovisual.contracts import Contract
from ..db import database
from ..models import User
from ..security import current_user, roles
from . import service
from .errors import ViralError
from .models import ViralCandidate, ViralRecommendation

router = APIRouter(prefix="/api/viral47", tags=["viral-47"])


class CandidateIn(Contract):
    url: str = Field(min_length=10, max_length=500, pattern=r"^https://")
    author: str = Field(default="", max_length=120)
    caption: str = Field(default="", max_length=2200)
    hashtags: list[str] = Field(default_factory=list, max_length=30)
    audio_name: str = Field(default="", max_length=160)
    audio_creator: str = Field(default="", max_length=120)
    theme: str = Field(default="", max_length=80)
    platform: Literal["instagram", "tiktok", "youtube", "facebook"] = "instagram"
    origin: Literal["own", "third_party"] = "third_party"


class RightsIn(Contract):
    holder: str = Field(min_length=2, max_length=160)
    authorizer: str = Field(min_length=2, max_length=160)
    license_type: str = Field(min_length=2, max_length=80)
    evidence: str = Field(min_length=10, max_length=2000)
    platforms: list[Literal["instagram", "tiktok", "youtube", "facebook", "x"]] = Field(default_factory=list, max_length=6)
    commercial: bool = False
    edit_allowed: bool = False
    status: Literal["pending", "authorized", "refused", "revoked"] = "pending"
    valid_until: datetime | None = None


def _candidate(db, identifier):
    row = db.get(ViralCandidate, identifier)
    if not row:
        raise HTTPException(404, "Candidato não encontrado.")
    return row


@router.get("/candidates")
def candidates(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    rows = list(db.scalars(select(ViralCandidate).order_by(ViralCandidate.collected_at.desc()).limit(50)))
    return {
        "candidates": [
            service.serialize(row) | {"analysis": service.score(db, row)} for row in rows
        ],
        "mode_note": "Dados manuais/mock e importações oficiais identificadas; sem busca automatizada de TikTok, Instagram ou Facebook.",
    }


@router.post("/candidates", status_code=201)
def add_candidate(
    data: CandidateIn,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    row = service.add_candidate(db, user, data)
    return service.serialize(row) | {"analysis": service.score(db, row)}


@router.post("/seed", status_code=201)
def seed(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    rows = service.seed(db, user)
    return {
        "created": len(rows),
        "mode": "mock",
        "candidates": [service.serialize(row) for row in rows],
        "note": "Dataset de demonstração identificado como MOCK.",
    }


@router.get("/audios")
def audios(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    return service.audio_ranking(db)


@router.get("/themes")
def themes(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    return service.theme_ranking(db)


@router.get("/candidates/{identifier}")
def detail(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    row = _candidate(db, identifier)
    rights = service.rights_for(db, identifier)
    recs = list(
        db.scalars(
            select(ViralRecommendation).where(ViralRecommendation.candidate_id == identifier)
        )
    )
    return service.serialize(row) | {
        "analysis": service.score(db, row),
        "rights": [
            {
                "id": r.id,
                "status": r.status,
                "platforms": r.platforms,
                "holder": r.holder,
                "license_type": r.license_type,
                "valid_until": r.valid_until.isoformat() if r.valid_until else None,
            }
            for r in rights
        ],
        "recommendations": [service.serialize_recommendation(db, rec, row) for rec in recs],
    }


@router.post("/candidates/{identifier}/analyze")
def analyze(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.analyze(db, user, _candidate(db, identifier))


@router.post("/candidates/{identifier}/rights", status_code=201)
def rights(
    identifier: str,
    data: RightsIn,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    row = service.register_rights(db, user, _candidate(db, identifier), data)
    return {"id": row.id, "status": row.status, "platforms": row.platforms}


@router.post("/candidates/{identifier}/recommendations", status_code=201)
def recommendations(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    candidate = _candidate(db, identifier)
    rows = service.build_recommendations(db, user, candidate)
    return {
        "recommendations": [
            service.serialize_recommendation(db, row, candidate) for row in rows
        ]
    }


@router.post("/recommendations/{identifier}/approve")
def approve(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    row = db.get(ViralRecommendation, identifier)
    if not row:
        raise HTTPException(404, "Recomendação não encontrada.")
    candidate = _candidate(db, row.candidate_id)
    service.approve(db, user, row, candidate)
    return service.serialize_recommendation(db, row, candidate)


@router.post("/recommendations/{identifier}/queue")
def queue(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    row = db.get(ViralRecommendation, identifier)
    if not row:
        raise HTTPException(404, "Recomendação não encontrada.")
    candidate = _candidate(db, row.candidate_id)
    service.queue(db, user, row)
    return service.serialize_recommendation(db, row, candidate)


@router.get("/discovery-status")
def discovery_status(user: User = Depends(roles("admin", "editor"))):
    from ..config import settings
    return {"platforms": [{"platform": "youtube", "manual_links": True, "automated_search": settings().pro_youtube_read_enabled, "state": "configured" if settings().pro_youtube_read_enabled else "credential_required"}] + [{"platform": name, "manual_links": True, "automated_search": False,
                           "state": "connector_not_implemented"} for name in ["tiktok", "instagram", "facebook"]],
            "note": "Links manuais não comprovam viralidade. Busca automática depende de conectores oficiais e acesso permitido; não há scraping ou download automático.",
            "publication_enabled": False}


@router.post("/discoveries/{identifier}/import", status_code=201)
def import_discovery(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    from .discovery import import_youtube
    row = import_youtube(db, user, identifier)
    return service.serialize(row) | {"analysis": service.score(db, row)}


@router.get("/feed")
def feed(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    rows = list(db.scalars(select(ViralCandidate).order_by(ViralCandidate.collected_at.desc()).limit(200)))
    groups = {}
    for row in rows:
        analysis = service.score(db, row)
        item = {
            "id": row.id,
            "platform": row.platform,
            "url": row.url,
            "author": row.author,
            "caption": row.caption,
            "theme": row.theme or "Geral",
            "metrics": row.metrics,
            "audio": {"name": row.audio_name, "creator": row.audio_creator},
            "mode": row.mode,
            "score": analysis["score"],
            "band": analysis["band"],
            "insufficient": analysis["insufficient"],
        }
        groups.setdefault(item["theme"], []).append(item)
    categories = [
        {"name": name, "items": sorted(items, key=lambda x: -(x["score"] or 0))}
        for name, items in sorted(groups.items())
    ]
    return {
        "categories": categories,
        "total": len(rows),
        "mode_note": "Catálogo MOCK/manual. Descoberta oficial por plataforma exige APIs autorizadas.",
    }
