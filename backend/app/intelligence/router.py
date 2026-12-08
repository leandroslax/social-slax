from typing import Literal
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import database
from ..models import Audit, User, now
from ..security import current_user, limited, roles
from .fetch import FetchError, validate_url
from .models import Analysis, Article, ResearchJob, Source, Trend, VerificationReview
from .service import (
    analysis_dict,
    article_dict,
    convert,
    evidence,
    fingerprint,
    independent_groups,
    trend_dict,
    utc,
)

router = APIRouter(prefix="/api/radar", tags=["radar"])


class SourceInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=3, max_length=100)
    feed_url: str = Field(max_length=1000)
    publisher_group: str = Field(min_length=3, max_length=100)
    region: str = Field(min_length=2, max_length=100)
    rights_notes: str = Field(min_length=20, max_length=1000)
    interval_minutes: int = Field(default=240, ge=60, le=1440)


class ToggleSource(BaseModel):
    enabled: bool


class HumanReview(BaseModel):
    state: Literal["confirmed", "partial", "unverified", "contradictory"]
    notes: str = Field(min_length=20, max_length=3000)
    evidence_ids: list[str] = Field(min_length=1, max_length=20)
    fingerprint: str = Field(min_length=64, max_length=64)


class ConvertInput(BaseModel):
    fingerprint: str = Field(min_length=64, max_length=64)
    analysis_id: str | None = None


def dispatch(job):
    from ..worker import celery

    celery.send_task("slax.radar." + job.kind, args=[job.id], task_id=job.id)


def enqueue(db, kind, actor, trend_id=None):
    pending = db.scalar(
        select(ResearchJob).where(
            ResearchJob.kind == kind,
            ResearchJob.trend_id == trend_id,
            ResearchJob.state.in_(["queued", "running"]),
        )
    )
    if pending:
        if utc(pending.created_at) < now() - timedelta(minutes=15):
            pending.state, pending.error, pending.finished_at = (
                "failed",
                "job_expired",
                now(),
            )
        else:
            raise HTTPException(409, "Já existe uma operação aguardando execução.")
    job = ResearchJob(kind=kind, actor_id=actor.id, trend_id=trend_id)
    db.add(job)
    db.flush()
    db.add(
        Audit(
            actor_id=actor.id, action="radar." + kind + "_requested", target_id=job.id
        )
    )
    db.commit()
    try:
        dispatch(job)
    except Exception:
        job.state, job.error = "failed", "queue_unavailable"
        db.commit()
        raise HTTPException(
            503, "Fila temporariamente indisponível. Nenhuma análise foi executada."
        ) from None
    return job_dict(job)


def job_dict(job):
    result = {
        k: getattr(job, k)
        for k in (
            "id",
            "kind",
            "state",
            "trend_id",
            "error",
            "details",
            "created_at",
            "finished_at",
        )
    }
    result["created_at"], result["finished_at"] = (
        utc(job.created_at),
        utc(job.finished_at),
    )
    return result


def get_trend(db, trend_id, lock=False):
    query = select(Trend).where(Trend.id == trend_id)
    trend = db.scalar(query.with_for_update() if lock else query)
    if not trend:
        raise HTTPException(404, "Tendência não encontrada.")
    return trend


@router.get("/sources")
def sources(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        {
            "id": s.id,
            "name": s.name,
            "feed_url": s.feed_url,
            "publisher_group": s.publisher_group,
            "region": s.region,
            "rights_notes": s.rights_notes,
            "enabled": s.enabled,
            "interval_minutes": s.interval_minutes,
            "last_attempt": utc(s.last_attempt),
            "last_success": utc(s.last_success),
            "last_error": s.last_error,
            "next_allowed": utc(s.next_allowed),
        }
        for s in db.scalars(select(Source).order_by(Source.name))
    ]


@router.post("/sources", status_code=201)
def create_source(
    data: SourceInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    limited("radar-source:" + user.id, 5, 3600)
    try:
        validate_url(data.feed_url)
    except FetchError:
        raise HTTPException(
            422,
            "Use um feed HTTPS público, sem credenciais, porta alternativa ou fragmento.",
        ) from None
    if db.scalar(select(func.count()).select_from(Source)) >= 20:
        raise HTTPException(409, "Limite inicial de 20 fontes atingido.")
    if db.scalar(select(Source).where(Source.feed_url == data.feed_url)):
        raise HTTPException(409, "Esta fonte já está cadastrada.")
    source = Source(**data.model_dump())
    db.add(source)
    db.flush()
    db.add(Audit(actor_id=user.id, action="radar.source_created", target_id=source.id))
    db.commit()
    return {"id": source.id}


@router.patch("/sources/{source_id}")
def toggle_source(
    source_id: str,
    data: ToggleSource,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(404, "Fonte não encontrada.")
    source.enabled = data.enabled
    db.add(
        Audit(
            actor_id=user.id,
            action="radar.source_toggled",
            target_id=source.id,
            details={"enabled": data.enabled},
        )
    )
    db.commit()
    return {"id": source.id, "enabled": source.enabled}


@router.get("/trends")
def trends(
    region: str = Query("", max_length=100),
    state: str = Query("", max_length=100),
    city: str = Query("", max_length=100),
    source_id: str = Query("", max_length=36),
    days: int = Query(0, ge=0, le=365),
    min_score: int = Query(0, ge=0, le=100),
    viral: bool = False,
    category: str = Query("", max_length=60),
    limit: int = Query(30, ge=1, le=50),
    offset: int = Query(0, ge=0, le=550),
    diversify: bool = False,
    national: bool = False,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    query = select(Trend)
    if region:
        query = query.where(
            Trend.region.in_(["Santa Catarina", "Florianópolis"])
            if region == "Santa Catarina"
            else Trend.region == region
        )
    if state and state != "Brasil":
        query = query.where(Trend.region == state)
    if city:
        query = query.where(Trend.region == city)
    if source_id:
        query = query.where(
            Trend.id.in_(select(Article.trend_id).where(Article.source_id == source_id))
        )
    if days:
        query = query.where(Trend.last_seen >= now() - timedelta(days=days))
    rows = [
        trend_dict(db, t, national=national)
        for t in db.scalars(query.order_by(Trend.last_seen.desc()).limit(600))
    ]
    if category:
        rows = [row for row in rows if row["category"] == category]
    if min_score:
        rows = [row for row in rows if row["editorial_score"] >= min_score]
    for row in rows:
        # Viral potential requires engagement data that no authorized API provides today.
        row["viral_potential"] = None
        row["viral_basis"] = "engagement_metrics_unavailable"
    rows.sort(
        key=lambda t: (
            -t["editorial_score"],
            -(t["published_at"].timestamp() if t["published_at"] else 0),
            t["id"],
        )
    )
    if diversify:
        from .service import diversify_editorial

        rows = diversify_editorial(rows)
    return {
        "items": rows[offset : offset + limit],
        "total": len(rows),
        "window_limit": 600,
        "ranking_mode": "editorial_diverse" if diversify else "editorial",
        "selection_note": "Top 1 editorial preservado; demais temas alternados sem ocultar notícias."
        if diversify
        else "Ordem da pontuação editorial.",
        "disclaimer": "Recorrência em RSS não mede popularidade. Pontuação editorial calculada por região, atualidade e repetição; não é garantia de veracidade.",
        "filters_applied": {
            "region": region,
            "state": state,
            "city": city,
            "source_id": source_id,
            "days": days,
            "min_score": min_score,
            "viral": viral,
            "category": category,
        },
        "metrics_availability": {
            "engagement": "unavailable",
            "views": "unavailable",
            "viral_potential": "unavailable",
            "reason": "Nenhuma API oficial de métricas homologada; filtro viral não classifica sem dados.",
        },
    }


@router.get("/trends/{trend_id}")
def detail(
    trend_id: str,
    national: bool = False,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    trend = get_trend(db, trend_id)
    reviews = db.scalars(
        select(VerificationReview)
        .where(VerificationReview.trend_id == trend_id)
        .order_by(VerificationReview.created_at.desc())
        .limit(20)
    )
    return {
        **trend_dict(db, trend, national=national),
        "articles": [article_dict(a, s) for a, s in evidence(db, trend_id)],
        "analyses": [
            analysis_dict(a)
            for a in db.scalars(
                select(Analysis)
                .where(Analysis.trend_id == trend_id)
                .order_by(Analysis.created_at.desc())
                .limit(20)
            )
        ],
        "reviews": [
            {
                "id": r.id,
                "state": r.state,
                "notes": r.notes,
                "evidence_ids": r.evidence_ids,
                "created_at": utc(r.created_at),
                "fingerprint": r.fingerprint,
            }
            for r in reviews
        ],
    }


@router.post("/collect", status_code=202)
def collect(
    user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)
):
    limited("radar-collect", 1, 300)
    return enqueue(db, "collect", user)


@router.post("/trends/{trend_id}/analyze", status_code=202)
def analyze(
    trend_id: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("radar-analysis:" + user.id, 3, 60)
    get_trend(db, trend_id, lock=True)
    return enqueue(db, "analyze", user, trend_id)


@router.get("/jobs")
def jobs(
    limit: int = Query(20, ge=1, le=50),
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    return [
        job_dict(j)
        for j in db.scalars(
            select(ResearchJob).order_by(ResearchJob.created_at.desc()).limit(limit)
        )
    ]


@router.get("/jobs/{job_id}")
def job(
    job_id: str, user: User = Depends(current_user), db: Session = Depends(database)
):
    item = db.get(ResearchJob, job_id)
    if not item:
        raise HTTPException(404, "Operação não encontrada.")
    return job_dict(item)


@router.get("/analyses")
def history(
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    return {
        "items": [
            analysis_dict(a) | {"trend_id": a.trend_id}
            for a in db.scalars(
                select(Analysis)
                .order_by(Analysis.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
        ],
        "total": db.scalar(select(func.count()).select_from(Analysis)),
    }


@router.post("/trends/{trend_id}/verification")
def verify(
    trend_id: str,
    data: HumanReview,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    trend = get_trend(db, trend_id, lock=True)
    rows = evidence(db, trend_id)
    fp = fingerprint(rows)
    if data.fingerprint != fp:
        raise HTTPException(409, "As evidências mudaram. Atualize antes de revisar.")
    ids = set(data.evidence_ids)
    selected = [(a, s) for a, s in rows if a.id in ids]
    if len(selected) != len(ids):
        raise HTTPException(422, "Use somente evidências registradas nesta tendência.")
    if data.state == "confirmed" and len(independent_groups(selected)) < 2:
        raise HTTPException(
            422,
            "Confirmação exige evidências de pelo menos dois grupos editoriais distintos, sem cópias idênticas.",
        )
    trend.verification, trend.verification_notes = data.state, data.notes
    trend.reviewed_by, trend.review_fingerprint = user.id, fp
    db.add(
        VerificationReview(
            trend_id=trend_id,
            actor_id=user.id,
            state=data.state,
            notes=data.notes,
            evidence_ids=sorted(ids),
            fingerprint=fp,
        )
    )
    db.add(
        Audit(
            actor_id=user.id,
            action="radar.verified",
            target_id=trend_id,
            details={"state": data.state, "fingerprint": fp},
        )
    )
    db.commit()
    return trend_dict(db, trend)


@router.post("/trends/{trend_id}/convert", status_code=201)
def to_brief(
    trend_id: str,
    data: ConvertInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    trend = get_trend(db, trend_id, lock=True)
    if data.fingerprint != fingerprint(evidence(db, trend_id)):
        raise HTTPException(
            409, "As evidências mudaram. Atualize antes de criar a pauta."
        )
    try:
        brief = convert(db, trend, user.id, data.analysis_id)
    except ValueError:
        raise HTTPException(
            409, "Sugestão desatualizada ou sem evidências. Gere uma nova análise."
        ) from None
    db.commit()
    return {"brief_id": brief.id, "status": brief.status}


@router.get("/taxonomy/regions")
def taxonomy(user: User = Depends(current_user)):
    from .feeds import REGIONS, CATEGORIES

    return {
        "regions": ["Brasil", "Florianópolis"] + REGIONS,
        "categories": CATEGORIES,
        "coverage": "Cobertura depende das fontes cadastradas; não significa presença em todos os municípios.",
        "viral_metrics_available": False,
    }
