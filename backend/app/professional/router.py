from datetime import datetime, timedelta, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..db import database
from ..models import User, Audit, now
from ..security import current_user, roles, limited
from ..config import settings
from ..audiovisual.contracts import Contract
from ..audiovisual.models import AudiovisualPlan
from .models import (
    Account,
    FinancialGrant,
    PaidOperation,
    ProviderLicense,
    VideoVersion,
    VideoReview,
    RenderJob,
)
from .finance import digest, current_plan, FinanceError, reconcile
from .clients import ProviderRequest, credential, ProviderFailure
from .storage import path_for
from . import execution

router = APIRouter(prefix="/api/professional", tags=["professional-video"])


def get(db, model, identifier):
    item = db.get(model, identifier)
    if not item:
        raise HTTPException(404, "Registro não encontrado.")
    return item


def operation_out(item):
    return {
        k: getattr(item, k)
        for k in [
            "id",
            "grant_id",
            "provider",
            "operation",
            "state",
            "estimate",
            "reserved",
            "actual",
            "remote_id",
            "error",
            "cancel_requested",
            "polls",
            "created_at",
            "updated_at",
            "result",
        ]
    }


class GrantInput(Contract):
    plan_id: str = Field(max_length=36)
    reference: str = Field(min_length=20, max_length=300)
    cap: int = Field(gt=0, le=10_000_000)
    max_calls: int = Field(default=7, ge=1, le=10)
    providers: list[Literal["openai", "runway", "elevenlabs"]] = Field(
        min_length=1, max_length=3
    )


class Reference(Contract):
    reference: str = Field(min_length=20, max_length=300)


class Billing(Reference):
    actual: int = Field(ge=0, le=100_000_000)


class LicenseInput(Reference):
    provider: Literal["openai", "elevenlabs", "runway"]
    proof_asset_id: str = Field(max_length=36)
    expires_at: datetime
    commercial_use: bool


class RenderInput(Contract):
    plan_id: str = Field(max_length=36)
    audio_operation_id: str = Field(max_length=36)
    visual_asset_ids: list[str] = Field(min_length=3, max_length=12)
    key: str = Field(min_length=8, max_length=80, pattern=r"^[a-zA-Z0-9:_-]+$")


class ReviewInput(Contract):
    action: Literal["approve", "reject", "request_changes"]
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    notes: str = Field(min_length=20, max_length=2000)


@router.get("/status")
def status(user: User = Depends(current_user), db: Session = Depends(database)):
    account = db.get(Account, 1)
    configured = {}
    for p in ["openai", "elevenlabs", "runway"]:
        try:
            credential(p)
            configured[p] = True
        except ProviderFailure:
            configured[p] = False
    return {
        "paid_enabled": settings().pro_paid_enabled
        and bool(account and account.enabled),
        "daily_limit": account.daily_limit if account else 0,
        "monthly_limit": account.monthly_limit if account else 0,
        "credentials_configured": configured,
        "voice_configured": bool(settings().pro_elevenlabs_voice_id),
        "publication_enabled": False,
        "real_provider_validation": "pending_credentials_and_financial_authorization",
    }


@router.get("/grants")
def grants(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    return [
        {
            k: getattr(g, k)
            for k in [
                "id",
                "plan_id",
                "cap",
                "reserved",
                "consumed",
                "calls",
                "max_calls",
                "providers",
                "state",
                "expires_at",
            ]
        }
        for g in db.scalars(
            select(FinancialGrant).order_by(FinancialGrant.created_at.desc()).limit(100)
        )
    ]


@router.post("/grants", status_code=201)
def grant_create(
    data: GrantInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    plan = get(db, AudiovisualPlan, data.plan_id)
    item = FinancialGrant(
        plan_id=plan.id,
        created_by=user.id,
        reference=data.reference,
        plan_hash=digest(plan.content),
        source_fingerprint=plan.source_fingerprint,
        providers=data.providers,
        cap=data.cap,
        max_calls=data.max_calls,
        state="pending",
        expires_at=now() + timedelta(hours=24),
    )
    db.add(item)
    db.flush()
    db.add(
        Audit(
            actor_id=user.id,
            action="professional.financial_request",
            target_id=item.id,
            details={"cap": data.cap, "authorization_granted": False},
        )
    )
    db.commit()
    return {"id": item.id, "state": item.state, "paid_enabled": False}


@router.post("/grants/{identifier}/authorize")
def authorize(
    identifier: str,
    data: Reference,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    account = db.scalar(select(Account).where(Account.id == 1).with_for_update())
    if not settings().pro_paid_enabled or not account or not account.enabled:
        raise FinanceError("paid_execution_disabled")
    item = get(db, FinancialGrant, identifier)
    if item.state != "pending":
        raise FinanceError("grant_not_pending")
    current_plan(db, get(db, AudiovisualPlan, item.plan_id))
    item.state = "authorized"
    item.reference = data.reference
    db.add(
        Audit(
            actor_id=user.id,
            action="professional.financial_authorized",
            target_id=item.id,
            details={
                "cap": item.cap,
                "providers": item.providers,
                "reference": data.reference,
            },
        )
    )
    db.commit()
    return {"id": item.id, "state": item.state}


@router.post("/grants/{identifier}/revoke")
def revoke(
    identifier: str,
    data: Reference,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    db.scalar(select(Account).where(Account.id == 1).with_for_update())
    item = get(db, FinancialGrant, identifier)
    item.state = "revoked"
    db.add(
        Audit(
            actor_id=user.id,
            action="professional.financial_revoked",
            target_id=item.id,
            details={"reference": data.reference},
        )
    )
    db.commit()
    return {"id": item.id, "state": item.state}


@router.post("/licenses")
def license_record(
    data: LicenseInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    from ..platform.models import Asset

    proof = get(db, Asset, data.proof_asset_id)
    expiration = data.expires_at
    if (
        expiration.tzinfo is None
        or expiration <= now()
        or proof.kind != "proof"
        or not data.commercial_use
    ):
        raise HTTPException(
            422, "Comprovante comercial e validade futura são obrigatórios."
        )
    item = db.get(ProviderLicense, data.provider)
    if not item:
        item = ProviderLicense(provider=data.provider)
        db.add(item)
    item.verified_by = user.id
    item.reference = data.reference
    item.proof_asset_id = proof.id
    item.expires_at = expiration
    item.commercial_use = True
    db.add(
        Audit(
            actor_id=user.id,
            action="professional.license_recorded",
            target_id=proof.id,
            details={"provider": data.provider, "reference": data.reference},
        )
    )
    db.commit()
    return {
        "provider": item.provider,
        "recorded": True,
        "independent_legal_guarantee": False,
    }


@router.get("/operations")
def operations(
    user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)
):
    return [
        operation_out(r)
        for r in db.scalars(
            select(PaidOperation).order_by(PaidOperation.created_at.desc()).limit(100)
        )
    ]


@router.post("/grants/{identifier}/operations")
def submit(
    identifier: str,
    data: ProviderRequest,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("professional-submit:" + user.id, 10, 3600)
    return operation_out(execution.submit(db, identifier, data))


@router.post("/operations/{identifier}/poll")
def poll(
    identifier: str,
    data: Reference,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("professional-poll:" + user.id, 30, 600)
    item = db.scalar(
        select(PaidOperation).where(PaidOperation.id == identifier).with_for_update()
    )
    if not item:
        raise HTTPException(404, "Operação não encontrada.")
    return operation_out(execution.poll(db, item))


@router.post("/operations/{identifier}/cancel")
def cancel(
    identifier: str,
    data: Reference,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    return operation_out(
        execution.cancel(db, get(db, PaidOperation, identifier), user.id)
    )


@router.post("/operations/{identifier}/reconcile")
def billing(
    identifier: str,
    data: Billing,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return operation_out(
        reconcile(db, identifier, data.actual, user.id, data.reference)
    )


@router.post("/render", status_code=202)
def render(
    data: RenderInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("professional-render:" + user.id, 5, 3600)
    plan = get(db, AudiovisualPlan, data.plan_id)
    current_plan(db, plan)
    old = db.scalar(
        select(RenderJob).where(
            RenderJob.plan_id == plan.id, RenderJob.request_key == data.key
        )
    )
    spec = data.model_dump(exclude={"key"})
    if old:
        if old.spec != spec:
            raise FinanceError("idempotency_conflict")
        return {"id": old.id, "state": old.state}
    db.scalar(select(Account).where(Account.id == 1).with_for_update())
    pending = db.scalar(
        select(func.count())
        .select_from(RenderJob)
        .where(RenderJob.state.in_(["queued", "running"]))
    )
    if pending:
        raise FinanceError("render_concurrency_limit")
    job = RenderJob(
        plan_id=plan.id, created_by=user.id, request_key=data.key, spec=spec
    )
    db.add(job)
    db.flush()
    db.add(
        Audit(
            actor_id=user.id, action="professional.render_requested", target_id=job.id
        )
    )
    db.commit()
    from ..worker import celery

    try:
        celery.send_task(
            "slax.professional.render",
            args=[job.id],
            queue="slax-video",
            task_id=job.id,
        )
    except Exception:
        job.state = "failed"
        job.error = "queue_unavailable"
        db.commit()
        raise HTTPException(503, "Fila indisponível.") from None
    return {"id": job.id, "state": job.state}


@router.get("/renders")
def renders(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        {
            k: getattr(j, k)
            for k in ["id", "plan_id", "state", "error", "version_id", "created_at"]
        }
        for j in db.scalars(
            select(RenderJob).order_by(RenderJob.created_at.desc()).limit(100)
        )
    ]


@router.post("/renders/{identifier}/cancel")
def cancel_render(
    identifier: str,
    data: Reference,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    job = get(db, RenderJob, identifier)
    job.cancel_requested = True
    if job.state == "queued":
        job.state = "cancelled"
    db.add(
        Audit(
            actor_id=user.id,
            action="professional.render_cancel_requested",
            target_id=job.id,
        )
    )
    db.commit()
    return {"id": job.id, "state": job.state}


@router.get("/versions")
def versions(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        {
            k: getattr(v, k)
            for k in [
                "id",
                "plan_id",
                "revision",
                "artifact_id",
                "sha256",
                "state",
                "metadata_json",
                "created_at",
            ]
        }
        for v in db.scalars(
            select(VideoVersion).order_by(VideoVersion.created_at.desc()).limit(100)
        )
    ]


@router.get("/versions/{identifier}/preview")
def preview(
    identifier: str, user: User = Depends(current_user), db: Session = Depends(database)
):
    from ..platform.models import Asset

    item = get(db, VideoVersion, identifier)
    asset = get(db, Asset, item.artifact_id)
    path = path_for(asset.filename)
    import hashlib

    if hashlib.sha256(path.read_bytes()).hexdigest() != item.sha256:
        raise HTTPException(409, "Integridade do vídeo inválida.")
    return FileResponse(
        path,
        media_type="video/mp4",
        filename="social-slax-" + item.id + ".mp4",
        content_disposition_type="inline",
    )


@router.post("/versions/{identifier}/review")
def review(
    identifier: str,
    data: ReviewInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = db.scalar(
        select(VideoVersion).where(VideoVersion.id == identifier).with_for_update()
    )
    if not item:
        raise HTTPException(404, "Versão não encontrada.")
    if item.sha256 != data.sha256:
        raise FinanceError("stale_video_hash")
    if data.action == "approve":
        current_plan(db, get(db, AudiovisualPlan, item.plan_id))
    if item.state != "awaiting_review":
        raise FinanceError("immutable_review_requires_new_version")
    item.state = {
        "approve": "approved",
        "reject": "rejected",
        "request_changes": "changes_requested",
    }[data.action]
    db.add(
        VideoReview(
            version_id=item.id,
            reviewer_id=user.id,
            action=data.action,
            notes=data.notes,
            artifact_sha256=item.sha256,
        )
    )
    db.add(
        Audit(
            actor_id=user.id,
            action="professional.video_" + data.action,
            target_id=item.id,
            details={"sha256": item.sha256, "publication_enabled": False},
        )
    )
    db.commit()
    return {"id": item.id, "state": item.state, "published": False}


@router.get("/dossiers")
def dossiers(user: User = Depends(current_user), db: Session = Depends(database)):
    from ..studio.models import Production, Script
    from ..studio.service import source_verified

    rows = []
    for plan in db.scalars(
        select(AudiovisualPlan).order_by(AudiovisualPlan.created_at.desc()).limit(50)
    ):
        production = db.get(Production, plan.production_id)
        script = db.get(Script, plan.script_id)
        rows.append(
            {
                "id": plan.id,
                "revision": plan.revision,
                "title": script.content.get("title", "Roteiro para revisão"),
                "source_verified": source_verified(db, production),
            }
        )
    return rows


@router.get("/dossiers/{identifier}")
def dossier(
    identifier: str, user: User = Depends(current_user), db: Session = Depends(database)
):
    from ..studio.models import Production, Script
    from ..studio.service import source_verified, snapshot

    plan = get(db, AudiovisualPlan, identifier)
    production = get(db, Production, plan.production_id)
    script = get(db, Script, plan.script_id)
    return {
        "id": plan.id,
        "revision": plan.revision,
        "script": script.content,
        "sources": snapshot(db, production.trend_id),
        "plan": plan.content,
        "source_verified": source_verified(db, production),
        "plan_hash": digest(plan.content),
        "source_fingerprint": plan.source_fingerprint,
        "publication_enabled": False,
    }


class AccountInput(Contract):
    enabled: bool = False
    daily_limit: int = Field(default=0, ge=0, le=10_000_000)
    monthly_limit: int = Field(default=0, ge=0, le=100_000_000)
    financial_reference: str = Field(min_length=20, max_length=300)


@router.post("/account/limits")
def account_limits(
    data: AccountInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    if data.enabled and not settings().pro_paid_enabled:
        raise FinanceError("paid_execution_disabled")
    if data.enabled and (
        data.daily_limit <= 0 or data.monthly_limit < data.daily_limit
    ):
        raise FinanceError("invalid_account_limits")
    account = db.scalar(select(Account).where(Account.id == 1).with_for_update())
    if not account:
        account = Account(id=1)
        db.add(account)
    account.enabled = data.enabled
    account.daily_limit = data.daily_limit
    account.monthly_limit = data.monthly_limit
    db.add(
        Audit(
            actor_id=user.id,
            action="professional.account_limits",
            details=data.model_dump(),
        )
    )
    db.commit()
    return {
        "enabled": account.enabled,
        "daily_limit": account.daily_limit,
        "monthly_limit": account.monthly_limit,
        "editorial_approval": False,
    }


@router.post("/renders/{identifier}/recover")
def recover_render(
    identifier: str,
    data: Reference,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    job = db.scalar(
        select(RenderJob).where(RenderJob.id == identifier).with_for_update()
    )
    if not job:
        raise HTTPException(404, "Tarefa não encontrada.")
    stamp = (
        job.updated_at.replace(tzinfo=timezone.utc)
        if job.updated_at.tzinfo is None
        else job.updated_at
    )
    if job.state not in ("queued", "running") or now() - stamp < timedelta(minutes=10):
        raise FinanceError("render_not_stale")
    job.state = "failed"
    job.error = "stale_render_requires_new_request_key"
    job.updated_at = now()
    db.add(
        Audit(
            actor_id=user.id,
            action="professional.render_recovered",
            target_id=job.id,
            details={"reference": data.reference, "retry_requires_new_key": True},
        )
    )
    db.commit()
    return {"id": job.id, "state": job.state, "retry_requires_new_key": True}
