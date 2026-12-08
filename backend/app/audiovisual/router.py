from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from ..db import database
from ..models import Audit, User
from ..security import current_user, roles, limited
from ..config import settings
from ..studio.models import Production, Script
from ..studio.router import get_production
from ..studio.service import source_verified
from ..intelligence.service import evidence, fingerprint
from ..intelligence.models import Trend
from .contracts import Contract, ScenePlan
from .costs import scenarios
from .models import (
    AudiovisualPlan,
    AudiovisualRun,
    ProviderUsage,
    EditorialPlanReview,
    SimulationBudgetDay,
)
from .engines import ScriptEngine
from .providers import catalog
from .quality import inspect

router = APIRouter(prefix="/api/audiovisual", tags=["audiovisual-preparation"])


class Prepare(Contract):
    template_id: Literal[
        "politics",
        "football",
        "skate",
        "sports",
        "technology",
        "science",
        "economy",
        "entertainment",
        "general",
    ] = "general"
    style: Literal["journalistic", "dynamic", "cinematic"] = "journalistic"
    platform: Literal["instagram", "tiktok", "youtube_shorts"] = "instagram"
    scene_count: int | None = Field(default=None, ge=3, le=12)

    production_version: int = Field(ge=1)
    duration_seconds: Literal[15, 30, 45, 60] = 45
    mode: Literal["economic", "hybrid", "premium"] = "economic"
    voice: Literal["mock:pt-BR-journalistic", "local:espeak-pt-br"] = (
        "mock:pt-BR-journalistic"
    )


class Edit(Contract):
    plan: ScenePlan


class Adjust(Contract):
    notes: str = Field(min_length=20, max_length=1000)
    visual_brief: str = Field(min_length=5, max_length=600)


class ReviewInput(Contract):
    action: Literal["request_changes", "ready_for_future"]
    notes: str = Field(min_length=20, max_length=2000)


class CancelInput(Contract):
    notes: str = Field(min_length=10, max_length=500)


class Simulate(Contract):
    simulated_estimate_micro_usd: int = Field(default=0, ge=0, le=1_000_000_000)

    idempotency_key: str = Field(
        min_length=8, max_length=80, pattern=r"^[a-zA-Z0-9:_-]+$"
    )


def plan_out(db, item):
    production = db.get(Production, item.production_id)
    stale = (
        production.script_id != item.script_id
        or fingerprint(evidence(db, production.trend_id)) != item.source_fingerprint
    )
    from .retention import analyze
    from .journalism import assess

    return {
        "retention": analyze(ScenePlan.model_validate(item.content)),
        "journalism": assess(
            ScenePlan.model_validate(item.content),
            production.source_snapshot,
            "confirmed"
            if source_verified(db, production)
            else db.get(Trend, production.trend_id).verification,
        ),
        "id": item.id,
        "production_id": item.production_id,
        "script_id": item.script_id,
        "revision": item.revision,
        "parent_id": item.parent_id,
        "content": item.content,
        "created_at": item.created_at,
        "stale": stale,
        "quality": inspect(
            ScenePlan.model_validate(item.content),
            {s["id"] for s in production.source_snapshot},
            source_verified(db, production),
        ),
        "runs": [
            {
                "id": r.id,
                "state": r.state,
                "error": r.error,
                "output": r.output,
                "attempts": r.attempts,
                "reviews": [
                    {"action": d.action, "notes": d.notes, "created_at": d.created_at}
                    for d in db.scalars(
                        select(EditorialPlanReview)
                        .where(EditorialPlanReview.run_id == r.id)
                        .order_by(EditorialPlanReview.created_at.desc())
                    )
                ],
                "created_at": r.created_at,
            }
            for r in db.scalars(
                select(AudiovisualRun)
                .where(AudiovisualRun.plan_id == item.id)
                .order_by(AudiovisualRun.created_at.desc())
                .limit(10)
            )
        ],
    }


def checked_plan(db, identifier):
    item = db.get(AudiovisualPlan, identifier)
    if not item:
        raise HTTPException(404, "Plano não encontrado.")
    return item


def save_plan(db, production, content, user, parent=None):
    known = {s["id"] for s in production.source_snapshot}
    for scene in content.scenes:
        if not set(scene.evidence_ids) <= known or any(
            not set(a.evidence_ids) <= known for a in scene.assets
        ):
            raise HTTPException(422, "Use somente evidências da produção.")
        if any(not set(c.evidence_ids) <= known for c in scene.claims):
            raise HTTPException(
                422, "Afirmações devem citar evidências desta produção."
            )
    # Phase 3.1 records rights claims but does not grant verification authority via JSON.
    for scene in content.scenes:
        for asset in scene.assets:
            if asset.rights.verified_by or asset.relevance_reviewed:
                raise HTTPException(
                    422,
                    "Verificação de mídia exige fluxo específico; não pode ser atribuída nesta etapa.",
                )
    revision = (
        db.scalar(
            select(func.max(AudiovisualPlan.revision)).where(
                AudiovisualPlan.production_id == production.id
            )
        )
        or 0
    ) + 1
    item = AudiovisualPlan(
        production_id=production.id,
        script_id=production.script_id,
        created_by=user.id,
        parent_id=parent.id if parent else None,
        revision=revision,
        content=content.model_dump(),
        source_fingerprint=production.source_fingerprint,
    )
    db.add(item)
    db.flush()
    db.add(
        Audit(
            actor_id=user.id,
            action="audiovisual.plan_created",
            target_id=item.id,
            details={
                "revision": revision,
                "parent_id": item.parent_id,
                "phase": "preparation_only",
            },
        )
    )
    db.commit()
    return plan_out(db, item)


@router.get("/capabilities")
def capabilities(user: User = Depends(current_user)):
    return {
        "phase": "3.2",
        "local_fixture_render_enabled": settings().environment == "test"
        and settings().av_local_fixture_render,
        "execution": "simulation_only",
        "real_api_calls": False,
        "real_media_generation": False,
        "publish_enabled": False,
        "providers": catalog(),
        "voices": [
            {
                "id": "mock:pt-BR-journalistic",
                "label": "Voz simulada PT-BR — sem áudio",
            },
            {
                "id": "local:espeak-pt-br",
                "label": "eSpeak PT-BR existente — não executado nesta etapa",
            },
        ],
        "cost_scenarios": scenarios(),
    }


@router.get("/productions/{production_id}/plans")
def plans(
    production_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    get_production(db, production_id)
    return [
        plan_out(db, p)
        for p in db.scalars(
            select(AudiovisualPlan)
            .where(AudiovisualPlan.production_id == production_id)
            .order_by(AudiovisualPlan.revision.desc())
            .limit(20)
        )
    ]


@router.post("/productions/{production_id}/plans", status_code=201)
def create(
    production_id: str,
    data: Prepare,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("av-plan:" + user.id, 10, 60)
    production = get_production(db, production_id, data.production_version)
    script = db.get(Script, production.script_id) if production.script_id else None
    if not script:
        raise HTTPException(422, "Crie um roteiro antes de planejar cenas.")
    if fingerprint(evidence(db, production.trend_id)) != production.source_fingerprint:
        raise HTTPException(409, "As evidências mudaram; revise o roteiro.")
    return save_plan(
        db,
        production,
        ScriptEngine.plan(
            script.content,
            data.duration_seconds,
            data.mode,
            data.voice,
            data.template_id,
            data.style,
            data.platform,
            data.scene_count,
        ),
        user,
    )


@router.put("/plans/{plan_id}")
def edit(
    plan_id: str,
    data: Edit,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = checked_plan(db, plan_id)
    production = get_production(db, item.production_id)
    if (
        production.script_id != item.script_id
        or fingerprint(evidence(db, production.trend_id)) != item.source_fingerprint
    ):
        raise HTTPException(409, "Plano desatualizado; crie um novo planejamento.")
    return save_plan(db, production, data.plan, user, item)


def dispatch(run):
    from ..worker import celery

    celery.send_task(
        "slax.audiovisual.simulate", args=[run.id], task_id=run.id, queue="slax-social"
    )


@router.post("/plans/{plan_id}/simulate", status_code=202)
def simulate_plan(
    plan_id: str,
    data: Simulate,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = checked_plan(db, plan_id)
    production = get_production(db, item.production_id)
    if (
        production.script_id != item.script_id
        or fingerprint(evidence(db, production.trend_id)) != item.source_fingerprint
    ):
        raise HTTPException(409, "Plano desatualizado; simulação bloqueada.")
    old = db.scalar(
        select(AudiovisualRun).where(
            AudiovisualRun.plan_id == item.id,
            AudiovisualRun.idempotency_key == data.idempotency_key,
        )
    )
    if old:
        return {"run_id": old.id, "state": old.state, "reused": True}
    if db.scalar(
        select(AudiovisualRun).where(
            AudiovisualRun.plan_id == item.id,
            AudiovisualRun.state.in_(["queued", "running"]),
        )
    ):
        raise HTTPException(409, "Já existe simulação pendente neste plano.")
    limited("av-simulate:" + user.id, 10, 3600)
    run = AudiovisualRun(
        plan_id=item.id, requested_by=user.id, idempotency_key=data.idempotency_key
    )
    db.add(run)
    db.flush()
    from .budget import reserve, BudgetRejected

    try:
        reserve(
            db,
            run,
            production.id,
            data.simulated_estimate_micro_usd,
            settings().av_per_video_budget_micro_usd,
            settings().av_daily_budget_micro_usd,
        )
    except BudgetRejected as error:
        db.rollback()
        raise HTTPException(422, str(error)) from None
    db.add(
        Audit(
            actor_id=user.id,
            action="audiovisual.simulation_requested",
            target_id=item.id,
            details={"run_id": run.id, "simulation": True},
        )
    )
    db.commit()
    try:
        dispatch(run)
    except Exception:
        run.state, run.error = "failed", "queue_unavailable"
        from .budget import reconcile

        reconcile(db, run.id)
        db.commit()
        raise HTTPException(503, "Fila indisponível; nenhuma mídia gerada.") from None
    return {"run_id": run.id, "state": run.state, "reused": False}


@router.post("/plans/{plan_id}/scenes/{scene_id}/regenerate", status_code=201)
def regenerate_scene(
    plan_id: str,
    scene_id: str,
    data: Adjust,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = checked_plan(db, plan_id)
    production = get_production(db, item.production_id)
    if (
        production.script_id != item.script_id
        or fingerprint(evidence(db, production.trend_id)) != item.source_fingerprint
    ):
        raise HTTPException(409, "Plano desatualizado; crie novo planejamento.")
    content = ScenePlan.model_validate(item.content)
    scene = next((s for s in content.scenes if s.id == scene_id), None)
    if scene is None:
        raise HTTPException(404, "Cena não encontrada.")
    scene.visual_brief, scene.assets = data.visual_brief, []
    content.adjustment_notes = data.notes
    result = save_plan(db, production, content, user, item)
    db.add(
        Audit(
            actor_id=user.id,
            action="audiovisual.scene_regeneration_prepared",
            target_id=result["id"],
            details={"scene_id": scene_id, "actual_generation": False},
        )
    )
    db.commit()
    return result


@router.get("/templates")
def templates(user: User = Depends(current_user)):
    from .templates import catalog as template_catalog

    return template_catalog()


@router.get("/productions/{production_id}/memory")
def editorial_memory(
    production_id: str,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    from .memory import inspect as inspect_memory

    production = get_production(db, production_id)
    script = db.get(Script, production.script_id) if production.script_id else None
    if not script:
        raise HTTPException(422, "Crie um roteiro primeiro.")
    return inspect_memory(db, production, script)


@router.post("/runs/{run_id}/cancel")
def cancel_run(
    run_id: str,
    data: CancelInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    from .tasks import cancel

    run = db.scalar(
        select(AudiovisualRun).where(AudiovisualRun.id == run_id).with_for_update()
    )
    if not run:
        raise HTTPException(404, "Execução não encontrada.")
    result = cancel(db, run, user, data.notes)
    return {"id": result.id, "state": result.state, "publish_enabled": False}


@router.post("/runs/{run_id}/review")
def review_plan(
    run_id: str,
    data: ReviewInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    run = db.scalar(
        select(AudiovisualRun).where(AudiovisualRun.id == run_id).with_for_update()
    )
    if not run or run.state != "simulated":
        raise HTTPException(409, "Simule o plano antes da revisão.")
    plan = checked_plan(db, run.plan_id)
    production = get_production(db, plan.production_id)
    if (
        production.script_id != plan.script_id
        or fingerprint(evidence(db, production.trend_id)) != plan.source_fingerprint
    ):
        raise HTTPException(409, "Plano desatualizado.")
    if data.action == "ready_for_future":
        if any(
            r["production_id"] != production.id
            for r in run.output.get("editorial_memory", {}).get("duplicates", [])
        ):
            raise HTTPException(
                422,
                "Roteiro repetido em outra produção; revise a pauta antes de prosseguir.",
            )
        from .journalism import assess

        findings = assess(
            ScenePlan.model_validate(plan.content),
            production.source_snapshot,
            "confirmed",
        )
        if not source_verified(db, production) or any(
            c["issues"] for c in findings["claims"]
        ):
            raise HTTPException(
                422,
                "Confirme as fontes e resolva as afirmações sem apoio antes de preparar produção futura.",
            )
    db.add(
        EditorialPlanReview(
            run_id=run.id, reviewer_id=user.id, action=data.action, notes=data.notes
        )
    )
    run.output = {
        **run.output,
        "editorial_state": data.action,
        "future_production_ready": data.action == "ready_for_future",
        "human_approval": False,
        "real_video_created": False,
        "publish_enabled": False,
    }
    db.add(
        Audit(
            actor_id=user.id,
            action="audiovisual.editorial_review",
            target_id=run.id,
            details={"decision": data.action, "video_approval": False},
        )
    )
    db.commit()
    return {
        "editorial_state": data.action,
        "video_approved": False,
        "publish_enabled": False,
    }


@router.get("/observability")
def observability(
    user: User = Depends(roles("admin")), db: Session = Depends(database)
):
    from .. import security
    from .models import SimulationReservation

    counts = dict(
        db.execute(
            select(AudiovisualRun.state, func.count()).group_by(AudiovisualRun.state)
        ).all()
    )
    try:
        queue = security.cache.llen("slax-social")
    except Exception:
        queue = None
    runs = list(
        db.scalars(
            select(AudiovisualRun).order_by(AudiovisualRun.created_at.desc()).limit(100)
        )
    )
    days = list(
        db.scalars(
            select(SimulationBudgetDay)
            .order_by(SimulationBudgetDay.day.desc())
            .limit(7)
        )
    )
    from .models import SimulationBudgetMonth

    monthly = list(
        db.scalars(
            select(SimulationBudgetMonth)
            .order_by(SimulationBudgetMonth.month.desc())
            .limit(12)
        )
    )
    return {
        "simulated_monthly_budgets": [
            {
                "month": m.month,
                "reserved_micro_usd": m.reserved,
                "consumed_micro_usd": m.consumed,
            }
            for m in monthly
        ],
        "states": counts,
        "queue_size": queue,
        "queue_measurement": "redis_queue_only_excludes_active_and_reserved",
        "attempts": sum(r.attempts for r in runs),
        "estimated_tokens": sum(r.output.get("estimated_tokens", 0) for r in runs),
        "recent_traces": [
            {
                "run_id": r.id,
                "state": r.state,
                "error": r.error,
                "wait_ms": r.output.get("wait_ms"),
                "trace": r.output.get("trace", []),
                "metrics": r.output.get("metrics", {}),
            }
            for r in runs
        ],
        "provider_events": db.scalar(select(func.count()).select_from(ProviderUsage)),
        "simulated_reservations": db.scalar(
            select(func.count()).select_from(SimulationReservation)
        ),
        "simulated_budgets": [
            {
                "day": d.day,
                "reserved_micro_usd": d.reserved,
                "consumed_micro_usd": d.consumed,
            }
            for d in days
        ],
        "real_billed_micro_usd": 0,
        "publish_enabled": False,
    }


class ConsentInput(Contract):
    quote_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    mode: Literal["mock", "local_fixture"] = "mock"
    acknowledged: bool
    notes: str = Field(min_length=20, max_length=1000)


class GenerationInput(Contract):
    consent_id: str = Field(min_length=1, max_length=36)
    mode: Literal["mock", "local_fixture"] = "mock"
    idempotency_key: str = Field(
        min_length=8, max_length=80, pattern=r"^[A-Za-z0-9:_-]+$"
    )


@router.get("/generation/providers")
def generation_providers(user: User = Depends(current_user)):
    from .storyboard import providers

    return {
        "providers": providers(),
        "checked_on": "2026-11-05",
        "live_verified": False,
        "paid_authorized_micro_usd": 0,
        "local_fixture_enabled": settings().environment == "test"
        and settings().av_local_fixture_render,
    }


@router.get("/plans/{plan_id}/storyboard")
def storyboard(
    plan_id: str, user: User = Depends(current_user), db: Session = Depends(database)
):
    from .storyboard import build

    return build(ScenePlan.model_validate(checked_plan(db, plan_id).content))


@router.post("/plans/{plan_id}/generation-consent", status_code=201)
def generation_consent(
    plan_id: str,
    data: ConsentInput,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    from fastapi import HTTPException
    from .storyboard import build
    from .models import GenerationConsent

    limited("av-consent:" + user.id, 10, 60)
    plan = checked_plan(db, plan_id)
    if (
        not data.acknowledged
        or data.quote_hash
        != build(ScenePlan.model_validate(plan.content))["quote_hash"]
    ):
        raise HTTPException(422, "Confirme o storyboard e a estimativa atuais.")
    if data.mode == "local_fixture" and (
        settings().environment != "test" or not settings().av_local_fixture_render
    ):
        raise HTTPException(403, "Teste local desativado neste ambiente.")
    item = GenerationConsent(
        plan_id=plan.id,
        reviewer_id=user.id,
        quote_hash=data.quote_hash,
        mode=data.mode,
        notes=data.notes,
    )
    db.add(item)
    db.flush()
    db.add(
        Audit(
            actor_id=user.id,
            action="audiovisual.test_generation_consent",
            target_id=plan.id,
            details={
                "mode": data.mode,
                "consent_id": item.id,
                "paid_authorized_micro_usd": 0,
                "no_editorial_approval": True,
            },
        )
    )
    db.commit()
    return {
        "id": item.id,
        "mode": item.mode,
        "paid_authorized_micro_usd": 0,
        "content_approved": False,
    }


@router.post("/plans/{plan_id}/generation", status_code=202)
def generation_run(
    plan_id: str,
    data: GenerationInput,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    from fastapi import HTTPException
    from .models import GenerationConsent
    from .storyboard import build
    from .budget import reserve, BudgetRejected

    limited("av-generation:" + user.id, 8, 3600)
    plan = checked_plan(db, plan_id)
    production = get_production(db, plan.production_id)
    if (
        production.script_id != plan.script_id
        or fingerprint(evidence(db, production.trend_id)) != plan.source_fingerprint
    ):
        raise HTTPException(409, "Plano desatualizado.")
    old = db.scalar(
        select(AudiovisualRun).where(
            AudiovisualRun.plan_id == plan.id,
            AudiovisualRun.idempotency_key == data.idempotency_key,
        )
    )
    if old:
        if (
            old.output.get("generation_mode") != data.mode
            or old.output.get("consent_id") != data.consent_id
        ):
            raise HTTPException(409, "Chave já usada com outra configuração.")
        return {"run_id": old.id, "state": old.state, "reused": True}
    if db.scalar(
        select(AudiovisualRun).where(
            AudiovisualRun.plan_id == plan.id,
            AudiovisualRun.state.in_(["queued", "running"]),
        )
    ):
        raise HTTPException(409, "Já existe execução pendente.")
    consent = db.get(GenerationConsent, data.consent_id)
    if (
        not consent
        or consent.plan_id != plan.id
        or consent.mode != data.mode
        or consent.quote_hash
        != build(ScenePlan.model_validate(plan.content))["quote_hash"]
    ):
        raise HTTPException(
            422, "Autorização humana de teste ausente ou desatualizada."
        )
    if data.mode == "local_fixture" and (
        settings().environment != "test" or not settings().av_local_fixture_render
    ):
        raise HTTPException(403, "Renderização de teste bloqueada.")
    run = AudiovisualRun(
        plan_id=plan.id,
        requested_by=user.id,
        idempotency_key=data.idempotency_key,
        output={
            "pipeline_kind": "generation32",
            "generation_mode": data.mode,
            "consent_id": consent.id,
        },
    )
    db.add(run)
    db.flush()
    try:
        reserve(
            db,
            run,
            production.id,
            0,
            settings().av_per_video_budget_micro_usd,
            settings().av_daily_budget_micro_usd,
            monthly_limit=settings().av_monthly_budget_micro_usd,
        )
    except BudgetRejected:
        db.rollback()
        raise HTTPException(422, "Limite financeiro do teste excedido.") from None
    db.add(
        Audit(
            actor_id=user.id,
            action="audiovisual.test_generation_requested",
            target_id=plan.id,
            details={"run_id": run.id, "mode": data.mode, "paid_calls": False},
        )
    )
    db.commit()
    try:
        dispatch(run)
    except Exception:
        from .budget import reconcile

        run.state, run.error = "failed", "queue_unavailable"
        reconcile(db, run.id)
        db.commit()
        raise HTTPException(503, "Fila de teste indisponível.") from None
    return {"run_id": run.id, "state": run.state, "reused": False}


@router.get("/runs/{run_id}/preview")
def generation_preview(
    run_id: str, user: User = Depends(current_user), db: Session = Depends(database)
):
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    from pathlib import Path

    if settings().environment != "test" or not settings().av_local_fixture_render:
        raise HTTPException(403, "Prévia sintética desativada neste ambiente.")
    run = db.get(AudiovisualRun, run_id)
    if (
        not run
        or run.state != "simulated"
        or run.output.get("generation_mode") != "local_fixture"
    ):
        raise HTTPException(404, "Prévia não disponível.")
    root = Path(settings().av_generation_root).resolve()
    name = run.output.get("local_test", {}).get("file", "")
    path = root / name
    if (
        not name
        or path.is_symlink()
        or not path.is_file()
        or not path.resolve().is_relative_to(root)
    ):
        raise HTTPException(404, "Arquivo indisponível.")
    return FileResponse(
        path, media_type="video/mp4", filename="social-slax-teste-sintetico.mp4"
    )
