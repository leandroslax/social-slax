"""Phase 4.1 — read-only aggregation of the editorial pipeline.

It does not create a second workflow: it reads the existing Run37, script,
render, approvals and publication records, exposing the 17 steps with honest
state and blockers. Metrics are only reported when they actually exist.
"""

from zoneinfo import ZoneInfo

from sqlalchemy import func, select

from ..automation37.models import Decision37, Run37
from ..automation37.gates import approved_script, video_binding
from ..intelligence.models import ResearchJob
from ..models import now
from ..platform.models import MetricSnapshot
from ..production35.models import DemoJob35, ScriptVersion35
from ..social.models import SocialPublication
from ..studio.models import Production

STEP_LABELS = [
    ("collect_trends", "Coletar tendências"),
    ("verify_sources", "Verificar fontes"),
    ("classify_relevance", "Classificar relevância"),
    ("select_brief", "Selecionar pauta"),
    ("generate_script", "Gerar roteiro"),
    ("present_script", "Apresentar roteiro"),
    ("approve_script", "Aprovar roteiro"),
    ("prepare_video", "Preparar geração de vídeo"),
    ("generate_media", "Gerar ou importar mídia"),
    ("validate_rights", "Validar direitos e integridade"),
    ("present_preview", "Apresentar prévia"),
    ("approve_video", "Aprovar vídeo final"),
    ("select_networks", "Selecionar redes"),
    ("schedule", "Agendar publicação"),
    ("publish", "Publicar quando autorizado"),
    ("fetch_results", "Consultar resultados"),
    ("record_metrics", "Registrar métricas"),
]


def _step(key, state, detail=""):
    label = dict(STEP_LABELS)[key]
    return {"key": key, "label": label, "state": state, "detail": detail}


def _decision(db, script, stage, job_id=None):
    return db.scalar(
        select(Decision37)
        .where(
            Decision37.script_id == script.id,
            Decision37.stage == stage,
            Decision37.job_id == job_id,
        )
        .order_by(Decision37.created_at.desc(), Decision37.id.desc())
        .limit(1)
    )


def pipeline(db, run):
    research = db.get(ResearchJob, run.research_job_id) if run.research_job_id else None
    production = db.get(Production, run.production_id) if run.production_id else None
    script = db.get(ScriptVersion35, run.script_id) if run.script_id else None
    job = db.get(DemoJob35, run.job_id) if run.job_id else None

    script_ok = False
    video_ok = False
    video_approved = False
    if script:
        try:
            approved_script(db, script)
            script_ok = True
        except Exception:
            script_ok = False
    output = (job.output if job else None) or {}
    if job and script and output.get("real_video_file_created"):
        try:
            value = video_binding(db, script, job)
            video_ok = True
        except Exception:
            value = None
            video_ok = False
        decision = _decision(db, script, "video", job.id)
        video_approved = bool(
            decision
            and decision.action == "approve"
            and value is not None
            and decision.binding == value
        )
    else:
        value = None

    publication = db.scalar(
        select(SocialPublication).order_by(SocialPublication.created_at.desc()).limit(1)
    )

    steps = [
        _step(
            "collect_trends",
            "done" if research and research.state in ("succeeded", "partial") else
            "pending" if not research else "blocked",
            research.state if research else "sem coleta vinculada",
        ),
        _step(
            "verify_sources",
            "done" if production else "pending",
            "pauta com fontes verificadas" if production else "sem pauta",
        ),
        _step(
            "classify_relevance",
            "done" if production else "pending",
            "score editorial existente" if production else "sem classificação",
        ),
        _step(
            "select_brief",
            "done" if production else "pending",
            production.id if production else "nenhuma",
        ),
        _step(
            "generate_script",
            "done" if script else "pending",
            f"versão {script.revision}" if script else "sem roteiro",
        ),
        _step("present_script", "done" if script else "pending", "roteiro disponível" if script else ""),
        _step(
            "approve_script",
            "done" if script_ok else "blocked" if script else "pending",
            "aprovação versionada válida" if script_ok else
            "aprovação ausente, antiga ou invalidada" if script else "",
        ),
        _step("prepare_video", "done" if job else "pending", job.id if job else ""),
        _step(
            "generate_media",
            "done" if job and output.get("real_video_file_created") else
            "pending" if not job else "blocked",
            "arquivo real sintético" if job and output.get("real_video_file_created") else
            "mídia ainda não gerada" if not job else "sem arquivo validado",
        ),
        _step(
            "validate_rights",
            "done" if video_ok else "blocked" if job else "pending",
            "direitos, perfil e integridade atuais" if video_ok else
            "vínculo inválido ou incompleto" if job else "",
        ),
        _step("present_preview", "done" if video_ok else "pending", ""),
        _step(
            "approve_video",
            "done" if video_approved else "blocked" if job else "pending",
            "decisão humana atual" if video_approved else "aguardando decisão humana",
        ),
        _step(
            "select_networks",
            "pending",
            "seleção de redes ainda não vinculada a esta execução",
        ),
        _step(
            "schedule",
            "done" if publication and publication.scheduled_at else "pending",
            publication.scheduled_at.isoformat() if publication and publication.scheduled_at else "",
        ),
        _step(
            "publish",
            "done" if publication and publication.state == "simulated_published" else "pending",
            "simulado, nunca real" if publication and publication.state == "simulated_published" else "",
        ),
        _step("fetch_results", "unavailable", "APIs oficiais não homologadas"),
        _step("record_metrics", "unavailable", "somente métricas realmente disponibilizadas"),
    ]

    # O primeiro passo não concluído vira o "atual", sem reescrever bloqueios.
    for item in steps:
        if item["state"] == "pending":
            item["state"] = "current"
            break

    approvals = {}
    if script:
        for stage, target in (("script", None), ("video", job.id if job else None)):
            decision = _decision(db, script, stage, target)
            approvals[stage] = (
                {
                    "action": decision.action,
                    "actor_id": decision.actor_id,
                    "at": decision.created_at.isoformat(),
                    "valid": script_ok if stage == "script" else video_approved,
                }
                if decision
                else {"action": None, "valid": False}
            )

    blockers = [item["key"] for item in steps if item["state"] == "blocked"]
    return {
        "run_id": run.id,
        "day": run.day,
        "state": run.state,
        "steps": steps,
        "approvals": approvals,
        "blockers": blockers,
        "published": False,
        "real_publication_enabled": False,
        "paid_calls": 0,
    }


def overview(db):
    day = now().astimezone(ZoneInfo("America/Sao_Paulo")).date().isoformat()
    runs = list(db.scalars(select(Run37).where(Run37.day == day)))
    counts = {}
    for run in runs:
        counts[run.state] = counts.get(run.state, 0) + 1
    publications = list(db.scalars(select(SocialPublication)))
    pub_counts = {}
    for item in publications:
        pub_counts[item.state] = pub_counts.get(item.state, 0) + 1
    snapshots = db.scalar(select(func.count()).select_from(MetricSnapshot))
    return {
        "day": day,
        "runs": {"total": len(runs), "by_state": counts},
        "awaiting": {
            "script": sum(1 for run in runs if run.state == "awaiting_script_review"),
            "video": sum(1 for run in runs if run.state == "awaiting_video_review"),
            "blocked": sum(1 for run in runs if run.state == "blocked"),
        },
        "publications": {"total": len(publications), "by_state": pub_counts},
        "metrics": {
            "snapshots": snapshots or 0,
            "engagement_available": bool(snapshots),
            "source": "manual_admin" if snapshots else None,
        },
        "real_publication_enabled": False,
        "paid_calls": 0,
    }


def metrics(db):
    publications = list(db.scalars(select(SocialPublication)))
    by_platform = {}
    for item in publications:
        bucket = by_platform.setdefault(
            item.platform, {"total": 0, "simulated_published": 0, "scheduled": 0}
        )
        bucket["total"] += 1
        if item.state == "simulated_published":
            bucket["simulated_published"] += 1
        if item.state == "scheduled":
            bucket["scheduled"] += 1

    snapshots = list(
        db.scalars(
            select(MetricSnapshot).order_by(MetricSnapshot.observed_at.desc()).limit(100)
        )
    )
    totals = {key: 0 for key in ("views", "likes", "comments", "shares")}
    for snapshot in snapshots:
        for key in totals:
            value = (snapshot.metrics or {}).get(key)
            if isinstance(value, int):
                totals[key] += value
    available = bool(snapshots)
    return {
        "publications": by_platform,
        "metrics": {
            "available": available,
            "source": "manual_admin" if available else None,
            "snapshots": len(snapshots),
            "totals": totals if available else {key: None for key in totals},
            "engagement_rate": None,
            "note": (
                "Somente registros manuais do administrador; nenhuma API oficial de métricas."
                if available
                else "Nenhuma métrica disponível: APIs oficiais não homologadas."
            ),
        },
        "real_publication_enabled": False,
    }


def publish_gate(db, run):
    """Read-only explanation of what still blocks publication."""
    item = pipeline(db, run)
    return {
        "run_id": run.id,
        "blocked": True,
        "blockers": item["blockers"],
        "approvals": item["approvals"],
        "published": False,
        "reason": "Publicação real desabilitada por construção nesta fase.",
    }
