import re
from datetime import datetime, timedelta
from uuid import UUID
import hashlib
import struct
import zlib
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import FileResponse
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from ..db import database
from ..models import User, now
from ..config import settings
from ..security import current_user, roles
from ..intelligence.models import Source
from . import service as s, media, scoring
from .models import (
    Topic,
    Discovery,
    Observation,
    Job,
    Brand,
    BrandVersion,
    Transcript,
    Clip,
    Decision,
    Policy,
)
from .contracts import (
    ReviewInput,
    TopicInput,
    Search,
    BrandInput,
    TranscriptInput,
    ClipInput,
    RenderInput,
    PolicyInput,
)
from .youtube import BoundaryError, video_id

router = APIRouter(prefix="/api/pro", tags=["professional-editorial"])


def require(user: User = Depends(current_user)):
    s.require()


def boundary(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except BoundaryError as e:
        raise HTTPException(409, str(e)) from None


def job_dict(row):
    return {
        "id": row.id,
        "kind": row.kind,
        "state": row.state,
        "error": row.error,
        "result": row.result,
        "attempts": row.attempts,
        "search_calls": row.search_calls,
        "api_units": row.api_units,
        "created_at": row.created_at,
        "published": False,
        "paid_calls": 0,
    }


def brand_dict(row):
    return {
        "id": row.id,
        "name": row.name,
        "revision": row.revision,
        "config": row.config,
    }


def clip_dict(row):
    return {
        "id": row.id,
        "start": row.start,
        "end": row.end,
        "text": row.text,
        "score": row.score,
        "transcript_id": row.transcript_id,
    }


def dispatch(row):
    if settings().environment == "test":
        s.run_job(row.id)
    else:
        from ..worker import celery

        celery.send_task("slax.pro.execute", args=[row.id], queue="slax-video")


@router.get("/status")
def status(user: User = Depends(current_user)):
    available = s.available()
    return {
        "available": available,
        "mode": ("production-controlled" if settings().environment == "production" else "isolated-development") if available else "blocked",
        "youtube_read_authorized": settings().pro_youtube_read_enabled,
        "youtube_live_homologated": False,
        "asr_authorized": settings().pro_asr_authorized,
        "publication_enabled": False,
        "paid_enabled": False,
        "agents": s.AGENTS,
        "limits": {
            "max_media_seconds": 7200,
            "signal_analysis_seconds": 600,
            "max_clip_seconds": 60,
            "simultaneous_jobs": 1,
        },
        "reason": "Release controlado; leitura YouTube, ASR e publicação mantêm autorizações independentes.",
    }


@router.get("/topics", dependencies=[Depends(require)])
def topics(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        {
            "id": r.id,
            "name": r.name,
            "enabled": r.enabled,
            "config": r.config,
            "next_run": r.next_run,
        }
        for r in db.scalars(select(Topic).order_by(Topic.created_at).limit(100))
    ]


@router.post("/topics", status_code=201, dependencies=[Depends(require)])
def topic_create(
    data: TopicInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    if len(list(db.scalars(select(Topic.id).limit(101)))) >= 100:
        raise HTTPException(409, "Limite de assuntos do ambiente.")
    for identifier in data.source_ids:
        s.get(db, Source, identifier)
    if data.brand_id:
        s.get(db, Brand, data.brand_id)
    row = Topic(
        name=data.name,
        enabled=data.enabled,
        config=data.model_dump(),
        created_by=user.id,
    )
    db.add(row)
    db.flush()
    s.audit(db, user, "topic.created", row.id)
    db.commit()
    return {"id": row.id, "name": row.name, "config": row.config}


@router.put("/topics/{identifier}", dependencies=[Depends(require)])
def topic_update(
    identifier: UUID,
    data: TopicInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    row = s.get(db, Topic, str(identifier))
    for sid in data.source_ids:
        s.get(db, Source, sid)
    if data.brand_id:
        s.get(db, Brand, data.brand_id)
    row.name = data.name
    row.config = data.model_dump()
    row.enabled = data.enabled
    s.audit(db, user, "topic.updated", row.id)
    db.commit()
    return {"id": row.id}


@router.post(
    "/topics/{identifier}/research", status_code=202, dependencies=[Depends(require)]
)
def research(
    identifier: UUID,
    data: Search,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    topic = s.get(db, Topic, str(identifier))
    if not topic.enabled:
        raise HTTPException(409, "Assunto pausado.")
    if data.url:
        boundary(video_id, data.url)
    if data.url and data.provider != "youtube":
        raise HTTPException(422, "URL de vídeo requer provider youtube.")
    if data.published_after:
        try:
            d = datetime.fromisoformat(data.published_after.replace("Z", "+00:00"))
            if not d.tzinfo:
                raise ValueError()
        except ValueError:
            raise HTTPException(422, "Data ISO com fuso obrigatória.") from None
    row = s.enqueue(
        db,
        user,
        "research",
        data.key,
        {"topic_id": topic.id, "search": data.model_dump()},
    )
    dispatch(row)
    db.refresh(row)
    return job_dict(row)


@router.get("/topics/{identifier}/discoveries", dependencies=[Depends(require)])
def discoveries(
    identifier: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    topic = s.get(db, Topic, str(identifier))
    rows = list(
        db.scalars(
            select(Discovery)
            .where(Discovery.topic_id == topic.id)
            .order_by(Discovery.observed_at.desc())
            .limit(100)
        )
    )
    rows = [
        r
        for r in rows
        if not r.expires_at
        or __import__("app.intelligence.service", fromlist=["utc"]).utc(r.expires_at)
        > now()
    ]
    groups = len(
        set(r.metadata_json.get("publisher") for r in rows if r.provider == "rss")
    )
    return [
        {
            "id": r.id,
            "provider": r.provider,
            "metadata": r.metadata_json,
            "observed_at": r.observed_at,
            "expires_at": r.expires_at,
            "score": scoring.trend_score(r.metadata_json, topic.config, max(1, groups)),
        }
        for r in rows
    ]


@router.delete("/discoveries/{identifier}", dependencies=[Depends(require)])
def forget_discovery(
    identifier: UUID,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    row = s.get(db, Discovery, str(identifier))
    db.execute(delete(Observation).where(Observation.discovery_id == row.id))
    db.delete(row)
    s.audit(db, user, "metadata.deleted", str(identifier), {"upstream_affected": False})
    db.commit()
    return {"deleted": True, "upstream_affected": False}


@router.get("/brands", dependencies=[Depends(require)])
def brands(user: User = Depends(current_user), db: Session = Depends(database)):
    return [brand_dict(r) for r in db.scalars(select(Brand).limit(30))]


@router.post("/brands", status_code=201, dependencies=[Depends(require)])
def brand_create(
    data: BrandInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    if (
        db.scalar(select(__import__("sqlalchemy").func.count()).select_from(Brand))
        >= 30
    ):
        raise HTTPException(409, "Limite de marcas.")
    cfg = data.model_dump(exclude={"revision"})
    row = Brand(name=data.name, revision=1, config=cfg, created_by=user.id)
    db.add(row)
    db.flush()
    db.add(BrandVersion(brand_id=row.id, revision=1, config=cfg))
    db.add(Policy(brand_id=row.id))
    s.audit(db, user, "brand.created", row.id)
    db.commit()
    return brand_dict(row)


@router.put("/brands/{identifier}", dependencies=[Depends(require)])
def brand_update(
    identifier: UUID,
    data: BrandInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    row = db.scalar(select(Brand).where(Brand.id == str(identifier)).with_for_update())
    if not row:
        raise HTTPException(404, "Marca não encontrada.")
    if row.revision != data.revision:
        raise HTTPException(409, "Versão da marca desatualizada.")
    cfg = {
        **data.model_dump(exclude={"revision"}),
        **{k: v for k, v in row.config.items() if k in ("logo_id", "logo_sha256")},
    }
    row.name = data.name
    row.revision += 1
    row.config = cfg
    db.add(BrandVersion(brand_id=row.id, revision=row.revision, config=cfg))
    s.audit(db, user, "brand.versioned", row.id, {"revision": row.revision})
    db.commit()
    return brand_dict(row)


@router.get("/brands/{identifier}/versions", dependencies=[Depends(require)])
def brand_versions(
    identifier: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    s.get(db, Brand, str(identifier))
    return [
        {"revision": r.revision, "config": r.config, "created_at": r.created_at}
        for r in db.scalars(
            select(BrandVersion)
            .where(BrandVersion.brand_id == str(identifier))
            .order_by(BrandVersion.revision.desc())
        )
    ]


@router.post("/brands/{identifier}/logo", dependencies=[Depends(require)])
def logo_upload(
    identifier: UUID,
    file: UploadFile = File(...),
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    row = db.scalar(select(Brand).where(Brand.id == str(identifier)).with_for_update())
    if not row:
        raise HTTPException(404, "Marca não encontrada.")
    raw = file.file.read(1_048_577)
    if len(raw) > 1_048_576 or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(422, "Envie PNG válido até 1 MiB.")
    try:
        offset = 8
        ended = False
        width = height = 0
        while offset < len(raw):
            size = struct.unpack(">I", raw[offset : offset + 4])[0]
            kind = raw[offset + 4 : offset + 8]
            body = raw[offset + 8 : offset + 8 + size]
            crc = struct.unpack(">I", raw[offset + 8 + size : offset + 12 + size])[0]
            if zlib.crc32(kind + body) & 0xFFFFFFFF != crc:
                raise ValueError()
            if kind == b"IHDR":
                width, height = struct.unpack(">II", body[:8])
            if kind == b"acTL":
                raise ValueError()
            offset += size + 12
            if kind == b"IEND":
                ended = True
                break
        if (
            not ended
            or offset != len(raw)
            or not 1 <= width <= 2048
            or not 1 <= height <= 2048
        ):
            raise ValueError()
    except (ValueError, struct.error):
        raise HTTPException(422, "PNG inválido ou dimensões excessivas.") from None
    import uuid

    logo_id = str(uuid.uuid4())
    folder = boundary(media.root) / "brands" / row.id
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    (folder / (logo_id + ".png")).write_bytes(raw)
    row.revision += 1
    row.config = {
        **row.config,
        "logo_id": logo_id,
        "logo_sha256": hashlib.sha256(raw).hexdigest(),
    }
    db.add(BrandVersion(brand_id=row.id, revision=row.revision, config=row.config))
    s.audit(db, user, "brand.logo_uploaded", row.id, {"revision": row.revision})
    db.commit()
    return brand_dict(row)


@router.get("/brands/{identifier}/logo", dependencies=[Depends(require)])
def logo_file(
    identifier: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    brand = s.get(db, Brand, str(identifier))
    ref = brand.config.get("logo_id")
    if not ref:
        raise HTTPException(404, "Logotipo não configurado.")
    return FileResponse(
        boundary(media.root) / "brands" / brand.id / (str(UUID(ref)) + ".png"),
        media_type="image/png",
    )


@router.post(
    "/sources/{identifier}/transcript", status_code=201, dependencies=[Depends(require)]
)
def transcript_upload(
    identifier: UUID,
    data: TranscriptInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    source, _ = boundary(media.source_guard, db, str(identifier))
    if source.rights_class != "own" and user.role != "admin":
        raise HTTPException(
            403,
            "Transcrição de terceiros exige conferência administrativa de direitos.",
        )
    if source.rights_class != "own":
        evidence = source.evidence.strip()
        if (
            not source.author.strip()
            or len(evidence) < 20
            or not (
                re.search(r"https://[^\s]+", evidence)
                or re.search(r"\b[a-fA-F0-9]{64}\b", evidence)
            )
        ):
            raise HTTPException(
                422,
                "Mídia de terceiros exige autor e referência verificável da autorização (URL HTTPS ou hash documental), além da revisão administrativa.",
            )
    previous = 0
    for segment in data.segments:
        if segment.start < previous or segment.end > source.duration + 0.05:
            raise HTTPException(
                422, "Segmentos sobrepostos, fora de ordem ou fora da duração da mídia."
            )
        previous = segment.end
    if data.expires_at:
        try:
            d = datetime.fromisoformat(data.expires_at.replace("Z", "+00:00"))
            if not d.tzinfo or d <= now():
                raise ValueError()
        except ValueError:
            raise HTTPException(
                422, "Validade deve ser futura e incluir fuso."
            ) from None
    proof = {
        "engine": "human-provided",
        "attestation": data.attestation,
        "language": data.language,
        "platforms": data.platforms,
        "expires_at": data.expires_at.replace("Z", "+00:00")
        if data.expires_at
        else None,
        "actor_id": user.id,
        "source_evidence": source.evidence,
        "source_hash": source.sha256,
    }
    row = Transcript(
        source_id=source.id,
        source_hash=source.sha256,
        segments=[x.model_dump() for x in data.segments],
        provenance=proof,
        created_by=user.id,
    )
    db.add(row)
    db.flush()
    s.audit(
        db,
        user,
        "transcript.recorded",
        row.id,
        {"source_id": source.id, "engine": "human-provided"},
    )
    db.commit()
    return {"id": row.id, "provenance": proof, "segments": row.segments}


@router.post(
    "/sources/{identifier}/analyze", status_code=202, dependencies=[Depends(require)]
)
def analyze_source(
    identifier: UUID,
    data: Search,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    boundary(media.source_guard, db, str(identifier))
    row = s.enqueue(db, user, "analyze", data.key, {"source_id": str(identifier)})
    dispatch(row)
    db.refresh(row)
    return job_dict(row)


@router.post("/transcripts/{identifier}/clips", dependencies=[Depends(require)])
def suggest_clips(
    identifier: UUID,
    data: ClipInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    row = s.get(db, Transcript, str(identifier))
    profile = None
    if data.automatic:
        from .profiles import automatic_profile

        profile = boundary(automatic_profile, data.platform)
    clips = boundary(s.candidates, db, row, data.targets)
    if profile and clips:
        clips = [
            max(
                (
                    c
                    for c in clips
                    if c.end - c.start <= profile["local_clip_cap_seconds"]
                ),
                key=lambda c: (c.score["score"], c.end - c.start),
            )
        ]
        db.add(
            Decision(
                agent="Clip Director",
                reason="automatic_heuristic_selection_review_required",
                evidence={
                    "profile": profile,
                    "transcript_id": row.id,
                    "clip_id": clips[0].id,
                },
            )
        )

    s.audit(db, user, "clips.suggested", row.id, {"count": len(clips)})
    db.commit()
    return [clip_dict(c) for c in clips]


@router.get("/clips", dependencies=[Depends(require)])
def clips(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        clip_dict(r)
        for r in db.scalars(select(Clip).order_by(Clip.created_at.desc()).limit(100))
    ]


@router.post(
    "/clips/{identifier}/render", status_code=202, dependencies=[Depends(require)]
)
def clip_render(
    identifier: UUID,
    data: RenderInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    clip = s.get(db, Clip, str(identifier))
    transcript = s.get(db, Transcript, clip.transcript_id)
    source, _ = boundary(media.source_guard, db, transcript.source_id)
    boundary(media.authorized_transcript, transcript, source, data.platform)
    brand = s.get(db, Brand, data.brand_id)
    start = clip.start if data.start is None else data.start
    end = clip.end if data.end is None else data.end
    if not 0 <= start < end <= source.duration or end - start > 60.01:
        raise HTTPException(
            422, "Corte deve estar dentro da mídia e durar até 60 segundos."
        )
    payload = {
        "clip_id": clip.id,
        "transcript_id": transcript.id,
        "source_id": source.id,
        "source_hash": source.sha256,
        "brand_id": brand.id,
        "brand_revision": brand.revision,
        "platform": data.platform,
        "start": start,
        "end": end,
        "preview": data.preview,
    }
    row = s.enqueue(db, user, "render", data.key, payload)
    dispatch(row)
    db.refresh(row)
    return job_dict(row)


@router.get("/jobs", dependencies=[Depends(require)])
def jobs(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        job_dict(r)
        for r in db.scalars(select(Job).where(Job.kind != 'publish_chat').order_by(Job.created_at.desc()).limit(100))
    ]


@router.post("/jobs/{identifier}/{action}", dependencies=[Depends(require)])
def job_action(
    identifier: UUID,
    action: str,
    data: ReviewInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    row = s.get(db, Job, str(identifier))
    if row.kind == 'publish_chat':
        raise HTTPException(404, 'Gerencie este pedido pelo Chat de publicação.')
    if row.kind == "render" and user.role != "admin":
        raise HTTPException(403, "Ação de render exige administrador.")
    if action == "cancel":
        if row.state not in ("queued", "running"):
            raise HTTPException(409, "Job já encerrado.")
        row.state = "cancelled"
        row.lease = None
    elif action == "retry":
        if row.state not in ("failed", "blocked") or row.attempts >= 3:
            raise HTTPException(409, "Retentativa indisponível.")
        row.state = "queued"
        row.error = ""
    elif action == "approve":
        if not data.watched or len(data.notes.strip()) < 20:
            raise HTTPException(
                422,
                "Assista à versão e registre a revisão de áudio, legendas, contexto e direitos.",
            )
        if (
            user.role != "admin"
            or row.kind != "render"
            or row.state != "succeeded"
            or row.payload["preview"]
        ):
            raise HTTPException(
                409, "Aprovação exige render final e revisão administrativa."
            )
        source, _ = boundary(media.source_guard, db, row.payload["source_id"])
        transcript = s.get(db, Transcript, row.payload["transcript_id"])
        boundary(
            media.authorized_transcript, transcript, source, row.payload["platform"]
        )
        row.result = {
            **row.result,
            "review": "approved",
            "approved_by": user.id,
            "reviewed_at": now().isoformat(),
        }
    elif action == "reject":
        if len(data.notes.strip()) < 20:
            raise HTTPException(422, "Registre o motivo da rejeição.")
        if user.role != "admin" or row.kind != "render" or row.state != "succeeded":
            raise HTTPException(409, "Decisão indisponível.")
        row.result = {**row.result, "review": "rejected", "reviewed_by": user.id}
    else:
        raise HTTPException(404, "Ação inexistente.")
    s.audit(
        db,
        user,
        "job." + action,
        row.id,
        {"watched": data.watched, "notes": data.notes}
        if action in ("approve", "reject")
        else {},
    )
    db.commit()
    if action == "retry":
        dispatch(row)
        db.refresh(row)
    return job_dict(row)


@router.get("/jobs/{identifier}/media", dependencies=[Depends(require)])
def job_media(
    identifier: UUID,
    download: bool = False,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    row = s.get(db, Job, str(identifier))
    if row.kind == 'publish_chat':
        raise HTTPException(404, 'Gerencie este pedido pelo Chat de publicação.')
    if row.kind != "render" or row.state != "succeeded":
        raise HTTPException(404, "Prévia não disponível.")
    source, _ = boundary(media.source_guard, db, row.payload["source_id"])
    transcript = s.get(db, Transcript, row.payload["transcript_id"])
    boundary(media.authorized_transcript, transcript, source, row.payload["platform"])
    if download and row.result.get("review") != "approved":
        raise HTTPException(409, "Exportação exige aprovação humana.")
    path = boundary(media.root) / row.id / "video.mp4"
    if not path.is_file():
        raise HTTPException(404, "Artefato indisponível.")
    return FileResponse(
        path,
        media_type="video/mp4",
        filename="r4dar-" + row.id + ".mp4" if download else None,
    )


@router.get("/decisions", dependencies=[Depends(require)])
def decisions(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        {
            "job_id": r.job_id,
            "agent": r.agent,
            "reason": r.reason,
            "evidence": r.evidence,
            "created_at": r.created_at,
        }
        for r in db.scalars(
            select(Decision).order_by(Decision.created_at.desc()).limit(100)
        )
    ]


@router.put("/brands/{identifier}/policy", dependencies=[Depends(require)])
def policy_update(
    identifier: UUID,
    data: PolicyInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    s.get(db, Brand, str(identifier))
    row = s.get(db, Policy, str(identifier))
    if data.mode != "manual" and (not data.expires_at or data.steps != ["research"]):
        raise HTTPException(
            422, "Automação permitida somente para pesquisa, com validade explícita."
        )
    if data.expires_at:
        try:
            expiry = datetime.fromisoformat(data.expires_at.replace("Z", "+00:00"))
            if not expiry.tzinfo or not now() < expiry <= now() + __import__(
                "datetime"
            ).timedelta(days=30):
                raise ValueError()
        except ValueError:
            raise HTTPException(
                422, "Validade deve estar entre agora e 30 dias."
            ) from None
    for job in db.scalars(
        select(Job).where(Job.state.in_(["queued", "running"])).limit(100)
    ):
        if job.payload.get("authorization", {}).get("brand_id") == str(identifier):
            job.state = "cancelled"
            job.lease = None
    row.mode = data.mode
    row.paused = data.paused
    row.version += 1
    row.authorization = {
        "actor_id": user.id,
        "reason": data.reason,
        "steps": data.steps,
        "expires_at": data.expires_at.replace("Z", "+00:00")
        if data.expires_at
        else None,
        "granted_at": now().isoformat(),
    }
    s.audit(
        db,
        user,
        "policy.updated",
        row.brand_id,
        {"version": row.version, "paused": row.paused, "mode": row.mode},
    )
    db.commit()
    return {
        "mode": row.mode,
        "paused": row.paused,
        "authorization": row.authorization,
        "publication_enabled": False,
        "paid_enabled": False,
    }


@router.post(
    "/sources/{identifier}/transcribe", status_code=202, dependencies=[Depends(require)]
)
def transcribe_source(
    identifier: UUID,
    data: Search,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    boundary(media.source_guard, db, str(identifier))
    from .asr import ready

    boundary(ready)
    raise HTTPException(
        409,
        "ASR offline preparado; ingestão automática aguarda homologação do modelo e dos direitos. Use transcrição autorizada com timestamps.",
    )


@router.get("/clips/{identifier}/metadata", dependencies=[Depends(require)])
def clip_metadata(
    identifier: UUID,
    platform: str = Query(default="reels", pattern="^(reels|shorts|tiktok|facebook)$"),
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    clip = s.get(db, Clip, str(identifier))
    transcript = s.get(db, Transcript, clip.transcript_id)
    source, _ = boundary(media.source_guard, db, transcript.source_id)
    boundary(media.authorized_transcript, transcript, source, platform)
    title = clip.text.split(".")[0][:90]
    tags = {
        "reels": ["#reels"],
        "shorts": ["#shorts"],
        "tiktok": ["#video"],
        "facebook": ["#reels"],
    }[platform]
    return {
        "title": title,
        "description": clip.text[:1000] + " Fonte: " + source.author,
        "hashtags": tags,
        "platform": platform,
        "language": transcript.provenance["language"],
        "engine": "local-extractive-not-ai",
        "best_time": None,
        "performance_prediction": None,
        "requires_human_review": True,
    }


@router.get("/brands/{identifier}/policy", dependencies=[Depends(require)])
def policy_read(
    identifier: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    s.get(db, Brand, str(identifier))
    row = s.get(db, Policy, str(identifier))
    return {
        "mode": row.mode,
        "paused": row.paused,
        "authorization": row.authorization,
        "version": row.version,
        "publication_enabled": False,
        "paid_enabled": False,
    }


@router.get("/sources/{identifier}/media", dependencies=[Depends(require)])
def source_media(
    identifier: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    _, path = boundary(media.source_guard, db, str(identifier))
    return FileResponse(path, media_type="video/mp4")


class BatchIn(BaseModel):
    topic_ids: list[UUID] = Field(min_length=1, max_length=12)
    days: int = Field(default=7, ge=1, le=30)
    min_views: int = Field(default=10000, ge=0)
    min_likes: int = Field(default=1000, ge=0)
    query: str = Field(default="", max_length=160)


@router.post("/research/batch", status_code=202, dependencies=[Depends(require)])
def research_batch(
    data: BatchIn,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    import uuid
    jobs = []
    for identifier in data.topic_ids:
        topic = s.get(db, Topic, str(identifier))
        key = uuid.uuid4().hex
        search = {
            "provider": "youtube", "query": data.query, "kind": "video",
            "duration": "short", "order": "viewCount",
            "published_after": (now() - timedelta(days=data.days)).isoformat(),
            "min_views": data.min_views, "min_likes": data.min_likes, "key": key,
        }
        row = s.enqueue(db, user, "research", "batch:" + str(identifier) + ":" + key,
                        {"topic_id": topic.id, "search": search})
        dispatch(row)
        jobs.append(row.id)
    return {"jobs": jobs, "count": len(jobs)}
