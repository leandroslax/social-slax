"""Human-controlled editorial platform. No social publishing worker exists."""

import hashlib
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Literal
import anyio
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..db import database
from ..models import User, Audit, now, uid
from ..security import current_user, roles, limited
from ..config import settings
from ..audiovisual.contracts import Contract
from ..intelligence.models import Trend
from ..intelligence.service import trend_dict
from ..professional.storage import root, lock, available, inspect, path_for
from .models import (
    Asset,
    RightsRecord,
    MetricSnapshot,
    MonitoredProfile,
    QueueItem,
    QueueControl,
    Publication,
)
from .service import (
    PLATFORMS,
    official_url,
    rights_for,
    utc,
    publication_hash,
    metric_out,
)

router = APIRouter(prefix="/api/platform", tags=["editorial-platform"])
Network = Literal["instagram", "facebook", "tiktok", "youtube", "x"]


def get(db, model, identifier):
    item = db.get(model, identifier)
    if not item:
        raise HTTPException(404, "Registro não encontrado.")
    return item


def log(db, user, action, item, details=None):
    db.add(
        Audit(
            actor_id=user.id,
            action="platform." + action,
            target_id=item.id,
            details=details or {},
        )
    )


class ExternalInput(Contract):
    platform: Network
    original_url: str = Field(max_length=1000)
    creator: str = Field(min_length=2, max_length=200)
    title: str = Field(min_length=5, max_length=300)
    published_at: datetime | None = None


class MetricsInput(Contract):
    views: int | None = Field(default=None, ge=0, le=10**12)
    likes: int | None = Field(default=None, ge=0, le=10**12)
    comments: int | None = Field(default=None, ge=0, le=10**12)
    shares: int | None = Field(default=None, ge=0, le=10**12)
    provenance: str = Field(min_length=20, max_length=300)


class ProfileInput(Contract):
    platform: Network
    url: str = Field(max_length=1000)


class RightsInput(Contract):
    uses: list[Literal["republication", "production", "reference"]] | None = Field(
        default=None, min_length=1, max_length=3
    )
    holder: str = Field(min_length=3, max_length=200)
    granted_by: str = Field(min_length=3, max_length=200)
    granted_at: datetime
    expires_at: datetime | None = None
    networks: list[
        Literal["instagram", "facebook", "tiktok", "youtube", "x", "production"]
    ] = Field(min_length=1, max_length=6)
    scope: str = Field(min_length=20, max_length=2000)
    confirmation_reference: str = Field(min_length=3, max_length=300)
    proof_asset_id: str = Field(max_length=36)
    notes: str = Field(default="", max_length=2000)


class Decision(Contract):
    evidence_reviewed: bool = False
    uses: list[Literal["republication", "production", "reference"]] | None = Field(
        default=None, min_length=1, max_length=3
    )
    action: Literal["review", "validate", "reject", "revoke"]
    notes: str = Field(min_length=20, max_length=2000)


class QueueInput(Contract):
    trend_id: str = Field(max_length=36)
    priority: int | None = Field(default=None, ge=0, le=100)
    estimate: int | None = Field(default=None, ge=0, le=10_000_000)


class QueueEdit(Contract):
    scheduled_at: datetime | None = None
    priority: int = Field(ge=0, le=100)
    action: Literal["draft", "ready", "paused", "cancelled"] = "draft"


class ControlInput(Contract):
    paused: bool = True
    daily_limit: int = Field(default=0, ge=0, le=20)
    budget: int = Field(default=0, ge=0, le=10_000_000)
    mode: Literal["manual", "assisted"] = "manual"


class PublicationInput(Contract):
    asset_id: str = Field(max_length=36)
    platform: Network
    title: str = Field(min_length=5, max_length=300)
    caption: str = Field(min_length=5, max_length=6000)
    credits: str = Field(min_length=3, max_length=1000)
    sources: list[str] = Field(default_factory=list, max_length=10)


class PublicationAction(Contract):
    action: Literal[
        "submit", "approve", "schedule", "cancel", "reject", "request_changes"
    ]
    scheduled_at: datetime | None = None


@router.get("/assets")
def assets(
    origin: str | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    query = select(Asset).where(Asset.kind != "proof")
    if origin:
        query = query.where(Asset.origin == origin)
    rows = list(db.scalars(query.order_by(Asset.created_at.desc()).limit(100)))
    out = []
    for a in rows:
        rights = list(
            db.scalars(
                select(RightsRecord)
                .where(RightsRecord.asset_id == a.id)
                .order_by(RightsRecord.created_at.desc())
                .limit(10)
            )
        )
        from .rights import review_out

        rights_statuses = [review_out(db, r) for r in rights]
        effective = [r for r in rights_statuses if r["effective"]]
        out.append(
            {
                k: getattr(a, k)
                for k in [
                    "id",
                    "origin",
                    "kind",
                    "title",
                    "description",
                    "platform",
                    "creator",
                    "original_url",
                    "published_at",
                    "metadata_json",
                    "created_at",
                ]
            }
            | {
                "has_file": bool(a.filename),
                "label": "VÍDEO EXISTENTE — CONTEÚDO DE TERCEIROS"
                if a.origin in ("third_party", "manual_third_party")
                else "VÍDEO PRÓPRIO ENVIADO MANUALMENTE"
                if a.origin == "manual_own"
                else "VÍDEO ORIGINAL GERADO PELO SOCIAL SLAX"
                if a.origin == "ai"
                else "ORIGEM NÃO CLASSIFICADA — REVISÃO NECESSÁRIA",
                "origin_class": "third_party"
                if a.origin in ("third_party", "manual_third_party")
                else "manual_own"
                if a.origin == "manual_own"
                else "slax_generated"
                if a.origin == "ai"
                else "unknown",
                "licensed_or_authorized": bool(effective),
                "ownership_declaration": a.metadata_json.get("ownership_declaration"),
                "rights_status": "validated" if effective else "pending",
                "rights_records": rights_statuses,
            }
            | metric_out(db, a)
        )
    return sorted(
        out,
        key=lambda a: (a["views_per_hour"] is not None, a["views_per_hour"] or 0),
        reverse=True,
    )


@router.post("/assets/external", status_code=201)
def external(
    data: ExternalInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    official_url(data.platform, data.original_url)
    prior = db.scalar(select(Asset).where(Asset.original_url == data.original_url))
    if prior:
        return {"id": prior.id, "duplicate": True}
    if data.published_at and (
        data.published_at.tzinfo is None or data.published_at > now()
    ):
        raise HTTPException(422, "Data de publicação inválida.")
    item = Asset(
        created_by=user.id,
        origin="third_party",
        kind="video",
        title=data.title,
        platform=data.platform,
        creator=data.creator,
        original_url=data.original_url,
        published_at=data.published_at,
    )
    db.add(item)
    db.flush()
    log(db, user, "external_registered", item)
    db.commit()
    return {"id": item.id, "publication_enabled": False, "downloaded": False}


@router.post("/assets/{identifier}/metrics", status_code=201)
def metrics(
    identifier: str,
    data: MetricsInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    asset = get(db, Asset, identifier)
    if asset.origin != "third_party":
        raise HTTPException(422, "Métricas externas exigem conteúdo de terceiros.")
    limited("manual-metrics:" + user.id, 30, 3600)
    values = data.model_dump(exclude={"provenance"})
    item = MetricSnapshot(
        asset_id=asset.id,
        metrics=values,
        provenance=data.provenance,
        input_method="manual_admin",
    )
    db.add(item)
    log(
        db,
        user,
        "metrics_recorded",
        asset,
        {"method": "manual_admin", "provenance": data.provenance},
    )
    db.commit()
    return metric_out(db, asset)


@router.get("/profiles")
def profiles(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    return [
        {
            "id": p.id,
            "platform": p.platform,
            "url": p.url,
            "enabled": False,
            "status": "awaiting_official_api_credentials",
        }
        for p in db.scalars(select(MonitoredProfile).limit(100))
    ]


@router.post("/profiles", status_code=201)
def profile(
    data: ProfileInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    official_url(data.platform, data.url)
    if db.scalar(select(MonitoredProfile).where(MonitoredProfile.url == data.url)):
        raise HTTPException(409, "Perfil já cadastrado.")
    item = MonitoredProfile(
        platform=data.platform, url=data.url, created_by=user.id, enabled=False
    )
    db.add(item)
    db.flush()
    log(db, user, "profile_registered", item)
    db.commit()
    return {"id": item.id, "enabled": False}


@router.post("/assets/upload", status_code=201)
async def upload(
    request: Request,
    kind: Literal["video", "proof"] = "video",
    ownership: Literal["own", "third_party"] = "own",
    owner_name: str = "",
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    if len(owner_name) > 200 or (owner_name and len(owner_name.strip()) < 3):
        raise HTTPException(422, "Informe o titular declarado em até 200 caracteres.")
    limited("upload:" + user.id, 10, 3600)
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415, "Envie bytes do arquivo.")
    limit = (settings().pro_upload_max_mb if kind == "video" else 8) * 1024**2
    size = 0
    identifier = uid()
    pending = None
    try:
        with lock():
            fd, name = tempfile.mkstemp(prefix="upload-", dir=root())
            pending = Path(name)
            with os.fdopen(fd, "wb") as file:
                async for chunk in request.stream():
                    size += len(chunk)
                    if size > limit:
                        raise HTTPException(413, "Arquivo excede o limite permitido.")
                    available(len(chunk))
                    file.write(chunk)
            if not size:
                raise HTTPException(422, "Arquivo vazio.")
            info = await anyio.to_thread.run_sync(inspect, pending, kind)
            sha = hashlib.sha256(pending.read_bytes()).hexdigest()
            filename = identifier + "." + info["extension"]
            pending.rename(root() / filename)
            pending = None
        item = Asset(
            id=identifier,
            created_by=user.id,
            origin="manual_own" if ownership == "own" else "manual_third_party",
            kind=kind,
            filename=filename,
            sha256=sha,
            title="Upload para revisão",
            metadata_json=info
            | {
                "ownership_declaration": {
                    "holder": owner_name.strip()
                    or (user.name if ownership == "own" else None),
                    "declared_by": user.id,
                    "ownership": ownership,
                    "verified": False,
                }
            },
        )
        db.add(item)
        log(
            db,
            user,
            "uploaded",
            item,
            {"bytes": size, "sha256": sha, "rights_validated": False},
        )
        db.commit()
        return {
            "id": item.id,
            "metadata": info,
            "rights_status": "pending",
            "published": False,
        }
    except ValueError:
        raise HTTPException(
            422,
            "Arquivo inválido, recurso ocupado ou limite de armazenamento atingido.",
        ) from None
    finally:
        if pending:
            pending.unlink(missing_ok=True)


@router.get("/assets/{identifier}/file")
def asset_file(
    identifier: str, user: User = Depends(current_user), db: Session = Depends(database)
):
    asset = get(db, Asset, identifier)
    if asset.kind == "proof" and user.role not in ("admin", "editor"):
        raise HTTPException(403, "Comprovante restrito à equipe editorial.")
    if not asset.filename:
        raise HTTPException(404, "Arquivo não armazenado; consulte o link original.")
    path = path_for(asset.filename)
    if hashlib.sha256(path.read_bytes()).hexdigest() != asset.sha256:
        raise HTTPException(409, "Integridade inválida.")
    mime = asset.metadata_json.get("mime", "application/octet-stream")
    return FileResponse(
        path,
        media_type=mime,
        filename="social-slax-" + asset.id + path.suffix,
        content_disposition_type="attachment" if asset.kind == "proof" else "inline",
    )


@router.post("/assets/{identifier}/rights", status_code=201)
def rights(
    identifier: str,
    data: RightsInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    asset = get(db, Asset, identifier)
    proof = get(db, Asset, data.proof_asset_id)
    if (
        proof.kind != "proof"
        or data.granted_at.tzinfo is None
        or data.granted_at > now()
        or data.expires_at
        and (data.expires_at.tzinfo is None or data.expires_at <= data.granted_at)
    ):
        raise HTTPException(422, "Comprovante e datas válidas são obrigatórios.")
    from .editorial import lock

    lock(db)
    values = data.model_dump(exclude={"uses"})
    from datetime import timezone

    values["granted_at"] = data.granted_at.astimezone(timezone.utc)
    values["expires_at"] = (
        data.expires_at.astimezone(timezone.utc) if data.expires_at else None
    )
    item = RightsRecord(
        asset_id=asset.id,
        created_by=user.id,
        **values,
        state="registered",
    )
    db.add(item)
    db.flush()
    log(
        db,
        user,
        "rights_registered",
        item,
        {
            "networks": data.networks,
            "proof_id": proof.id,
            "uses": data.uses
            or (
                ["production"] if data.networks == ["production"] else ["republication"]
            ),
        },
    )
    db.commit()
    return {"id": item.id, "state": item.state, "keyword_is_not_proof": True}


@router.post("/rights/{identifier}/decision")
def rights_decision(
    identifier: str,
    data: Decision,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    from .editorial import lock

    lock(db)
    item = get(db, RightsRecord, identifier)
    review_details = {}
    if data.action == "validate":
        if not data.evidence_reviewed:
            raise HTTPException(
                409, "Declare a revisão humana do comprovante antes de aprovar."
            )
        if (
            item.state != "in_review"
            or item.expires_at
            and utc(item.expires_at) <= now()
        ):
            raise HTTPException(
                409, "A autorização precisa estar em revisão e vigente."
            )
        from .rights import approval_details, requested_uses

        review_details = approval_details(
            db, item, data.uses or requested_uses(db, item)
        )
    allowed = {
        "review": {"registered"},
        "validate": {"in_review"},
        "reject": {"registered", "in_review"},
        "revoke": {"validated"},
    }
    if item.state not in allowed[data.action]:
        raise HTTPException(409, "Transição de direitos inválida.")
    item.state = {
        "review": "in_review",
        "validate": "validated",
        "reject": "rejected",
        "revoke": "revoked",
    }[data.action]
    item.reviewer_id = user.id
    log(
        db,
        user,
        "rights_" + data.action,
        item,
        {"notes": data.notes, "networks": item.networks, **review_details},
    )
    db.commit()
    return {"id": item.id, "state": item.state, "published": False}


@router.get("/queue")
def queue(user: User = Depends(current_user), db: Session = Depends(database)):
    control = db.get(QueueControl, 1)
    return {
        "control": {
            k: getattr(control, k) for k in ["paused", "daily_limit", "budget", "mode"]
        }
        if control
        else {"paused": True, "daily_limit": 0, "budget": 0, "mode": "manual"},
        "execution_enabled": False,
        "items": [
            {
                k: getattr(q, k)
                for k in [
                    "id",
                    "trend_id",
                    "priority",
                    "estimate",
                    "state",
                    "rationale",
                    "scheduled_at",
                ]
            }
            for q in db.scalars(
                select(QueueItem)
                .order_by(QueueItem.priority.desc(), QueueItem.created_at)
                .limit(100)
            )
        ],
    }


@router.post("/queue", status_code=201)
def queue_create(
    data: QueueInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    from ..editorial.service import control_lock

    control_lock(db)
    trend = get(db, Trend, data.trend_id)
    score = trend_dict(db, trend, national=True)
    existing = db.scalar(
        select(QueueItem).where(
            QueueItem.trend_id == trend.id,
            QueueItem.state.not_in(["cancelled", "completed"]),
        )
    )
    if existing:
        return {"id": existing.id, "duplicate": True}
    rationale = {
        "editorial_score": score["editorial_score"],
        "components": score["score_components"],
        "verification": score["verification"],
        "available_sources": score["article_count"],
        "engagement_measured": None,
        "cost_estimate_micro_usd": data.estimate,
        "capacity_checked_at_execution": False,
        "human_final_decision": True,
    }
    item = QueueItem(
        trend_id=trend.id,
        created_by=user.id,
        priority=data.priority
        if data.priority is not None
        else score["editorial_score"],
        estimate=data.estimate if data.estimate is not None else 0,
        rationale=rationale,
    )
    db.add(item)
    db.flush()
    log(db, user, "queue_added", item)
    db.commit()
    return {"id": item.id, "state": item.state}


@router.post("/queue/control")
def control(
    data: ControlInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    from ..editorial.service import control_lock

    item = control_lock(db)
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    db.add(
        Audit(
            actor_id=user.id,
            action="platform.queue_control",
            details=data.model_dump() | {"execution_enabled": False},
        )
    )
    db.commit()
    return {"saved": True, "execution_enabled": False}


@router.post("/queue/{identifier}")
def queue_edit(
    identifier: str,
    data: QueueEdit,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = get(db, QueueItem, identifier)
    from ..editorial.service import edit

    if data.scheduled_at and data.scheduled_at.tzinfo is None:
        raise HTTPException(422, "Informe fuso horário no agendamento.")
    edit(db, item, user.id, data.action, data.priority, data.scheduled_at)
    return {"id": item.id, "state": item.state}


@router.get("/connections")
def connections(user: User = Depends(current_user)):
    from ..instagram.preparation import connection_status

    return [connection_status(p) for p in PLATFORMS]


@router.post("/connections/{platform}/{action}")
def connection(
    platform: Network,
    action: Literal["connect", "reconnect", "disconnect"],
    data: dict,
    user: User = Depends(roles("admin")),
):
    if platform == "instagram" and action == "disconnect":
        from ..db import SessionLocal
        from ..instagram.service import disconnect

        with SessionLocal() as db:
            return disconnect(db, user.id)
    if action == "disconnect":
        return {"connected": False, "tokens_stored": False}
    raise HTTPException(
        409,
        "OAuth ainda não implementado; aplicativo oficial e permissões são dependências externas. Nenhuma conexão foi simulada.",
    )


@router.get("/publications")
def publications(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        {
            k: getattr(p, k)
            for k in [
                "id",
                "asset_id",
                "platform",
                "revision",
                "title",
                "caption",
                "credits",
                "sources",
                "state",
                "scheduled_at",
                "approved_by",
            ]
        }
        | {"external_delivery_enabled": False}
        for p in db.scalars(
            select(Publication).order_by(Publication.created_at.desc()).limit(100)
        )
    ]


@router.post("/publications", status_code=201)
def publication_create(
    data: PublicationInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    asset = db.scalar(select(Asset).where(Asset.id == data.asset_id).with_for_update())
    if not asset or asset.kind != "video":
        raise HTTPException(422, "Selecione um vídeo.")
    from ..intelligence.fetch import validate_url

    for url in data.sources:
        validate_url(url)
    revision = (
        db.scalar(
            select(func.max(Publication.revision)).where(
                Publication.asset_id == asset.id, Publication.platform == data.platform
            )
        )
        or 0
    ) + 1
    item = Publication(**data.model_dump(), revision=revision, created_by=user.id)
    db.add(item)
    db.flush()
    log(db, user, "publication_draft", item)
    db.commit()
    return {"id": item.id, "state": item.state, "revision": revision}


@router.post("/publications/{identifier}/action")
def publication_action(
    identifier: str,
    data: PublicationAction,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = db.scalar(
        select(Publication).where(Publication.id == identifier).with_for_update()
    )
    if not item:
        raise HTTPException(404, "Publicação não encontrada.")
    if data.action in ("reject", "request_changes"):
        if user.role != "admin" or item.state != "awaiting_review":
            raise HTTPException(403, "Decisão exige administrador e revisão pendente.")
        item.state = "rejected" if data.action == "reject" else "changes_requested"
        item.approved_by, item.approved_hash = None, None
    elif data.action == "cancel":
        if item.state not in ("draft", "awaiting_review", "approved", "scheduled"):
            raise HTTPException(409, "Estado inválido.")
        item.state = "cancelled"
    elif data.action == "submit":
        if item.state != "draft":
            raise HTTPException(409, "Estado inválido.")
        item.state = "awaiting_review"
    elif data.action == "approve":
        if user.role != "admin" or item.state != "awaiting_review":
            raise HTTPException(
                403, "Aprovação individual exige administrador e revisão pendente."
            )
        rights_for(db, item.asset_id, item.platform)
        asset = get(db, Asset, item.asset_id)
        if asset.origin == "ai":
            from ..professional.models import VideoVersion
            from ..professional.finance import current_plan
            from ..audiovisual.models import AudiovisualPlan

            version = db.scalar(
                select(VideoVersion).where(VideoVersion.artifact_id == asset.id)
            )
            if not version or version.state != "approved":
                raise HTTPException(409, "Versão do vídeo ainda não aprovada.")
            current_plan(db, get(db, AudiovisualPlan, version.plan_id))
        item.state = "approved"
        item.approved_by = user.id
        item.approved_hash = publication_hash(item)
    else:
        if item.state != "approved" or item.approved_hash != publication_hash(item):
            raise HTTPException(409, "Aprovação válida é obrigatória.")
        rights_for(db, item.asset_id, item.platform)
        if (
            data.scheduled_at is None
            or data.scheduled_at.tzinfo is None
            or data.scheduled_at <= now()
        ):
            raise HTTPException(422, "Informe data futura com fuso horário.")
        # Scheduling is an editorial record. No publishing worker is registered.
        item.scheduled_at = data.scheduled_at
        item.state = "scheduled"
    log(
        db,
        user,
        "publication_" + data.action,
        item,
        {"platform": item.platform, "external_delivery_enabled": False},
    )
    db.commit()
    return {"id": item.id, "state": item.state, "external_delivery_enabled": False}


class MetadataInput(Contract):
    title: str = Field(min_length=5, max_length=300)
    description: str = Field(default="", max_length=6000)
    hashtags: list[str] = Field(default_factory=list, max_length=20)


@router.post("/assets/{identifier}/metadata")
def metadata_edit(
    identifier: str,
    data: MetadataInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = get(db, Asset, identifier)
    if any(len(tag) > 80 for tag in data.hashtags):
        raise HTTPException(422, "Hashtag muito longa.")
    item.title = data.title
    item.description = data.description
    item.metadata_json = dict(item.metadata_json) | {
        "hashtags": data.hashtags,
        "editorial_origin": "manual",
    }
    log(db, user, "metadata_edited", item)
    db.commit()
    return {"saved": True, "ai_generated": False}


@router.get("/assets/{identifier}/rights")
def rights_history(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    get(db, Asset, identifier)
    from .rights import review_out

    return [
        {
            k: getattr(r, k)
            for k in [
                "id",
                "holder",
                "granted_by",
                "granted_at",
                "expires_at",
                "networks",
                "scope",
                "confirmation_reference",
                "proof_asset_id",
                "notes",
                "state",
                "reviewer_id",
            ]
        }
        | review_out(db, r, verify_bytes=True)
        for r in db.scalars(
            select(RightsRecord)
            .where(RightsRecord.asset_id == identifier)
            .order_by(RightsRecord.created_at.desc())
        )
    ]


class SourceContext(Contract):
    platform: Network
    creator: str = Field(min_length=2, max_length=200)
    original_url: str = Field(max_length=1000)
    published_at: datetime | None = None


@router.post("/assets/{identifier}/source")
def source_context(
    identifier: str,
    data: SourceContext,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = get(db, Asset, identifier)
    if item.origin not in ("third_party", "manual_third_party"):
        raise HTTPException(
            409,
            "A origem original do SLAX não pode ser convertida por este formulário.",
        )
    official_url(data.platform, data.original_url)
    if data.published_at and (
        data.published_at.tzinfo is None or data.published_at > now()
    ):
        raise HTTPException(422, "Data de publicação inválida.")
    other = db.scalar(
        select(Asset).where(
            Asset.original_url == data.original_url, Asset.id != item.id
        )
    )
    if other:
        raise HTTPException(409, "Link original já cadastrado em outro material.")
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    log(
        db,
        user,
        "source_context_edited",
        item,
        {"platform": item.platform, "origin_preserved": item.origin},
    )
    db.commit()
    return {
        "saved": True,
        "origin": item.origin,
        "rights_recheck_required": True,
        "downloaded": False,
    }
