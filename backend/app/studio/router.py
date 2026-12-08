from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import database
from ..config import settings
from ..editorchat import provider
from ..models import Audit, User, now
from ..security import current_user, limited, roles
from ..intelligence.models import Trend
from ..intelligence.service import evidence, fingerprint, utc
from .models import Production, Script, VideoDecision, VideoJob
from .schemas import CreateProduction, DecisionInput, ScriptEdit, VersionInput
from .service import production_dict, safe_file, snapshot, source_verified, brief_draft

router = APIRouter(prefix="/api/studio", tags=["studio"])


@router.get("/status")
def status(user: User = Depends(current_user)):
    authorized = settings().editor_chat_qwen_authorized
    return {
        "qwen_authorized": authorized,
        "qwen_available": bool(authorized and provider.readiness()),
        "manual_script_available": True,
        "publishing_enabled": False,
    }


def get_production(db, production_id, version=None):
    p = db.scalar(
        select(Production).where(Production.id == production_id).with_for_update()
    )
    if not p:
        raise HTTPException(404, "Produção não encontrada.")
    if version is not None and p.version != version:
        raise HTTPException(409, "A produção mudou. Atualize antes de continuar.")
    return p


def inactive(db, p):
    jobs = list(
        db.scalars(
            select(VideoJob).where(
                VideoJob.production_id == p.id,
                VideoJob.state.in_(["queued", "running"]),
            )
        )
    )
    for job in jobs:
        if utc(job.heartbeat_at) < now() - timedelta(minutes=35):
            job.state, job.error, job.finished_at = (
                "failed",
                "worker_interrupted",
                now(),
            )
        else:
            raise HTTPException(
                409, "Há uma operação em andamento. Aguarde a conclusão."
            )


def dispatch(job):
    from ..worker import celery

    celery.send_task(
        "slax.studio.produce",
        args=[job.id],
        task_id=job.id,
        queue="slax-social" if job.kind == "script" else "slax-video",
    )


def enqueue(db, production, kind, user):
    inactive(db, production)
    job = VideoJob(
        production_id=production.id,
        script_id=production.script_id,
        kind=kind,
        actor_id=user.id,
    )
    db.add(job)
    db.flush()
    production.state = "PENDENTE" if kind == "script" else "PROCESSANDO"
    production.artifact_job_id = None
    production.version += 1
    db.add(
        Audit(
            actor_id=user.id,
            action="studio." + kind + "_requested",
            target_id=production.id,
            details={"job_id": job.id},
        )
    )
    db.commit()
    try:
        dispatch(job)
    except Exception:
        job.state, job.error = "failed", "queue_unavailable"
        production.state, production.last_error = "ERRO", "queue_unavailable"
        db.commit()
        raise HTTPException(
            503, "Fila indisponível. Tente novamente mais tarde."
        ) from None
    return {
        "job_id": job.id,
        "production_id": production.id,
        "version": production.version,
    }


@router.get("/productions")
def productions(
    limit: int = Query(30, ge=1, le=50),
    offset: int = Query(0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    return [
        production_dict(db, p)
        for p in db.scalars(
            select(Production)
            .order_by(Production.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
    ]


@router.post("/productions", status_code=201)
def create(
    data: CreateProduction,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    trend = db.scalar(select(Trend).where(Trend.id == data.trend_id).with_for_update())
    if not trend:
        raise HTTPException(404, "Notícia não encontrada no radar.")
    existing = db.scalar(select(Production).where(Production.trend_id == trend.id))
    if existing:
        return production_dict(db, existing, True)
    rows = evidence(db, trend.id)
    if not rows:
        raise HTTPException(422, "A notícia precisa de fontes rastreáveis.")
    p = Production(
        trend_id=trend.id,
        created_by=user.id,
        source_snapshot=snapshot(db, trend.id),
        source_fingerprint=fingerprint(rows),
    )
    db.add(p)
    db.flush()
    db.add(Audit(actor_id=user.id, action="studio.created", target_id=p.id))
    db.commit()
    return production_dict(db, p, True)


@router.get("/productions/{production_id}")
def detail(
    production_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    return production_dict(db, get_production(db, production_id), True)


@router.post("/productions/{production_id}/script", status_code=202)
def script(
    production_id: str,
    data: VersionInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    p = get_production(db, production_id, data.version)
    if not settings().editor_chat_qwen_authorized:
        raise HTTPException(409, "Qwen não autorizado. Edite o roteiro manualmente; nenhuma geração iniciada.")
    if not provider.readiness():
        raise HTTPException(409, "Qwen indisponível. Edite o roteiro manualmente ou aguarde; nenhuma geração iniciada.")
    limited("studio-script:" + user.id, 3, 60)
    inactive(db, p)
    p.source_snapshot = snapshot(db, p.trend_id)
    p.source_fingerprint = fingerprint(evidence(db, p.trend_id))
    p.script_id = None
    return enqueue(db, p, "script", user)


@router.get("/productions/{production_id}/brief-draft")
def linked_brief_draft(
    production_id: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    p = get_production(db, production_id)
    try:
        return brief_draft(db, p)
    except LookupError:
        raise HTTPException(404, "Pauta vinculada não encontrada.") from None
    except ValueError:
        raise HTTPException(409, "Revise e aprove a pauta vinculada e confirme as fontes atuais antes de usar o rascunho.") from None


@router.put("/productions/{production_id}/script")
def edit(
    production_id: str,
    data: ScriptEdit,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    p = get_production(db, production_id, data.version)
    inactive(db, p)
    if not set(data.content.evidence_ids) <= {a["id"] for a in p.source_snapshot}:
        raise HTTPException(
            422, "O roteiro só pode referenciar evidências desta produção."
        )
    script = Script(
        production_id=p.id,
        author_id=user.id,
        origin="human",
        content=data.content.model_dump(),
        duration_seconds=data.duration_seconds,
        watermark=data.watermark,
        music_enabled=data.music_enabled,
        source_fingerprint=p.source_fingerprint,
        source_snapshot=p.source_snapshot,
    )
    db.add(script)
    db.flush()
    p.script_id, p.state, p.artifact_job_id, p.last_error = (
        script.id,
        "ROTEIRO",
        None,
        None,
    )
    p.version += 1
    db.add(
        Audit(
            actor_id=user.id,
            action="studio.script_edited",
            target_id=p.id,
            details={"script_id": script.id},
        )
    )
    db.commit()
    return production_dict(db, p, True)


@router.post("/productions/{production_id}/{operation}", status_code=202)
def process(
    production_id: str,
    operation: str,
    data: VersionInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    if operation not in ("audio", "render"):
        raise HTTPException(404, "Operação não disponível.")
    limited("studio-render:" + user.id, 6, 3600)
    p = get_production(db, production_id, data.version)
    if not p.script_id:
        raise HTTPException(422, "Crie e revise um roteiro antes de gerar mídia.")
    if fingerprint(evidence(db, p.trend_id)) != p.source_fingerprint:
        raise HTTPException(
            409, "As fontes mudaram. Regenere o roteiro e revise novamente."
        )
    return enqueue(db, p, operation, user)


@router.post("/productions/{production_id}/decision/{action}")
def decision(
    production_id: str,
    action: str,
    data: DecisionInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    if action not in ("approve", "reject"):
        raise HTTPException(404)
    p = get_production(db, production_id, data.version)
    inactive(db, p)
    job = db.get(VideoJob, p.artifact_job_id) if p.artifact_job_id else None
    if (
        p.state != "REVISAO"
        or not job
        or job.state != "succeeded"
        or "video" not in job.files
    ):
        raise HTTPException(
            409, "Somente vídeos finalizados em revisão podem receber uma decisão."
        )
    if action == "approve" and (
        not data.watched
        or not source_verified(db, p)
        or not job.metrics.get("verified_at_render")
    ):
        raise HTTPException(
            422,
            "Assista à prévia, confirme as fontes no radar ou na pauta e renderize novamente antes de aprovar.",
        )
    db.add(
        VideoDecision(
            production_id=p.id,
            script_id=p.script_id,
            job_id=job.id,
            actor_id=user.id,
            action=action,
            notes=data.notes,
        )
    )
    p.state = "APROVADO" if action == "approve" else "REJEITADO"
    p.version += 1
    db.add(
        Audit(
            actor_id=user.id,
            action="studio." + action,
            target_id=p.id,
            details={"job_id": job.id, "script_id": p.script_id},
        )
    )
    db.commit()
    return production_dict(db, p, True)


@router.get("/files/{job_id}/{kind}")
def file(
    job_id: str,
    kind: str,
    download: bool = False,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    job = db.get(VideoJob, job_id)
    if not job or job.state != "succeeded" or kind not in job.files:
        raise HTTPException(404, "Arquivo indisponível.")
    try:
        path = safe_file(job.files[kind])
    except ValueError:
        raise HTTPException(404, "Arquivo indisponível.") from None
    types = {
        "video": "video/mp4",
        "audio": "audio/wav",
        "poster": "image/png",
        "subtitles": "application/x-subrip",
        "manifest": "application/json",
        "captions": "application/json",
    }
    return FileResponse(
        path,
        media_type=types.get(kind, "application/octet-stream"),
        filename=path.name if download else None,
    )
