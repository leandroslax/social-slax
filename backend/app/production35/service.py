from datetime import timedelta
import hashlib
from sqlalchemy import select, func, update
from ..config import settings
from ..models import User, Audit, now, EditorialSettings
from ..db import SessionLocal
from ..professional.finance import digest
from ..studio.models import Production
from ..studio.service import source_verified
from ..intelligence.service import evidence, fingerprint
from .contracts import ScriptRequest, DemoRequest
from .models import ScriptVersion35, DemoJob35
from .scripts import proposal, selection, ProductionError
from . import render


def enabled():
    return settings().environment in ("test", "development") and settings().av35_enabled


def require_enabled():
    if not enabled():
        raise ProductionError("isolated_production35_disabled")


def audit(db, actor, action, target, details=None):
    db.add(
        Audit(
            actor_id=actor,
            action="production35." + action,
            target_id=target,
            details=details or {},
        )
    )


def lock(db):
    if db.bind.dialect.name == "sqlite":
        # SQLite ignores FOR UPDATE. Obtain a write reservation before admissions.
        db.execute(
            update(EditorialSettings).where(EditorialSettings.id == 1).values(id=1)
        )
    else:
        db.scalar(
            select(EditorialSettings).where(EditorialSettings.id == 1).with_for_update()
        )


def current(db, script):
    if script.synthetic:
        return
    production = db.get(Production, script.production_id)
    if (
        not production
        or not source_verified(db, production)
        or fingerprint(evidence(db, production.trend_id)) != script.source_fingerprint
    ):
        raise ProductionError("sources_changed_or_unverified")


def create_script(db, user, data: ScriptRequest, transport=None, commit=True):
    require_enabled()
    lock(db)
    production = db.get(Production, data.production_id)
    if not production or not source_verified(db, production):
        raise ProductionError("human_verified_current_sources_required")
    claims = [c.model_dump() for c in data.claims]
    # Validate before giving untrusted snippets to the model.
    content = proposal(
        claims,
        production.source_snapshot,
        data.tone,
        data.duration,
        production.source_snapshot[0]["title"],
    )
    metrics = {"provider": "editorial-deterministic", "real_inference": False}
    if data.use_qwen:
        # Never hold a database row lock through inference.
        snapshot = production.source_fingerprint
        db.commit()
        order, metrics = selection(claims, data.tone, transport)
        lock(db)
        db.refresh(production)
        if snapshot != production.source_fingerprint or not source_verified(
            db, production
        ):
            raise ProductionError("sources_changed_during_inference")
        content = proposal(
            claims,
            production.source_snapshot,
            data.tone,
            data.duration,
            production.source_snapshot[0]["title"],
            order,
        )
    revision = (
        db.scalar(
            select(func.max(ScriptVersion35.revision)).where(
                ScriptVersion35.production_id == production.id
            )
        )
        or 0
    ) + 1
    item = ScriptVersion35(
        production_id=production.id,
        revision=revision,
        actor_id=user.id,
        content=content | {"provider_metrics": metrics},
        source_fingerprint=production.source_fingerprint,
    )
    db.add(item)
    db.flush()
    audit(
        db,
        user.id,
        "script_proposed",
        item.id,
        {"revision": revision, "tone": data.tone, "human_review_required": True},
    )
    if commit:
        db.commit()
    return item


def synthetic_content(tone, duration):
    text = "Esta demonstração utiliza apenas formas gráficas originais e narração sintética autorizada."
    claims = [
        {
            "id": "demo-original",
            "text": text,
            "kind": "fact",
            "evidence_id": "synthetic35",
        }
    ]
    content = proposal(
        claims,
        [
            {
                "id": "synthetic35",
                "excerpt": text,
                "url": "asset://synthetic35",
                "source": "Fixture original de demonstração",
            }
        ],
        tone,
        duration,
        "Demonstração técnica Social SLAX",
        synthetic=True,
    )
    if duration > 15:
        # Explicit original technical fixture, never presented as a news claim.
        paragraphs = [
            "Este é um ensaio técnico, sem notícia real. As cenas utilizam cores e formas originais. A voz em português brasileiro foi criada localmente com autorização para esta demonstração.",
            "As legendas acompanham grupos de palavras dentro do tempo medido da fala. A revisão humana deve conferir clareza, pronúncia e ritmo antes de aprovar qualquer uso do material.",
            "Nenhuma publicação externa ocorre neste teste. Aprovar um roteiro não autoriza publicar um vídeo. Fontes, direitos e decisões precisam continuar válidos durante todo o fluxo editorial.",
            "O arquivo vertical permite testar reprodução e download autenticado. Esta amostra não representa uma reportagem e não oferece evidência de veracidade sobre acontecimentos do mundo real.",
        ]
        count = {30: 2, 45: 3, 60: 4}[duration]
        content["sections"] = [
            content["sections"][0],
            *[
                {
                    "role": "development",
                    "text": text,
                    "evidence_ids": [],
                    "synthetic": True,
                }
                for text in paragraphs[:count]
            ],
            content["sections"][-1],
        ]
    return content


def enqueue(db, user, script, key, authorized, soundtrack, commit=True):
    require_enabled()
    lock(db)
    current(db, script)
    if not script.synthetic:
        from ..automation37.gates import approved_script

        approved_script(db, script)
    if not authorized:
        raise ProductionError("explicit_local_tts_authorization_required")
    request_hash = digest([script.id, authorized, soundtrack])
    prior = db.scalar(
        select(DemoJob35).where(
            DemoJob35.actor_id == user.id, DemoJob35.request_key == key
        )
    )
    if prior:
        if prior.request_hash != request_hash:
            raise ProductionError("idempotency_key_conflict")
        return prior
    pending = db.scalar(
        select(func.count())
        .select_from(DemoJob35)
        .where(DemoJob35.state.in_(["queued", "running"]))
    )
    if pending >= 10:
        raise ProductionError("demo_queue_capacity")
    today = now().replace(hour=0, minute=0, second=0, microsecond=0)
    if (
        db.scalar(
            select(func.count())
            .select_from(DemoJob35)
            .where(DemoJob35.created_at >= today)
        )
        >= 20
    ):
        raise ProductionError("demo_daily_capacity")
    item = DemoJob35(
        script_id=script.id,
        actor_id=user.id,
        request_key=key,
        request_hash=request_hash,
        config={"local_tts_authorized": authorized, "synthetic_soundtrack": soundtrack},
    )
    db.add(item)
    db.flush()
    audit(
        db,
        user.id,
        "demo_queued",
        item.id,
        {"script_id": script.id, "paid_calls": 0, "tts_authorized": True},
    )
    if commit:
        db.commit()
    return item


def create_demo(db, user, data: DemoRequest):
    require_enabled()
    lock(db)
    prior = db.scalar(
        select(DemoJob35).where(
            DemoJob35.actor_id == user.id, DemoJob35.request_key == data.key
        )
    )
    content = synthetic_content(data.tone, data.duration)
    if prior:
        script = db.get(ScriptVersion35, prior.script_id)
        if script.content != content or prior.config != {
            "local_tts_authorized": data.authorize_local_tts,
            "synthetic_soundtrack": data.synthetic_soundtrack,
        }:
            raise ProductionError("idempotency_key_conflict")
        return prior
    if not data.authorize_local_tts:
        raise ProductionError("explicit_local_tts_authorization_required")
    script = ScriptVersion35(
        revision=1,
        actor_id=user.id,
        content=content,
        source_fingerprint=digest(content["sources"]),
        synthetic=True,
    )
    db.add(script)
    db.flush()
    return enqueue(
        db, user, script, data.key, data.authorize_local_tts, data.synthetic_soundtrack
    )


def serialize(job):
    return {
        k: getattr(job, k)
        for k in (
            "id",
            "script_id",
            "state",
            "attempts",
            "error",
            "output",
            "created_at",
        )
    } | {"publish_enabled": False, "paid_calls": 0}


def claim(db, identifier):
    require_enabled()
    lock(db)
    moment = now()
    item = db.get(DemoJob35, identifier)
    if not item or item.state not in ("queued", "running"):
        return None
    actor = db.get(User, item.actor_id)
    if not actor or not actor.active or actor.role not in ("admin", "editor"):
        item.state, item.error = "cancelled", "actor_permission_revoked"
        item.lease += 1
        db.commit()
        return None
    expired = list(
        db.scalars(
            select(DemoJob35).where(
                DemoJob35.state == "running",
                DemoJob35.heartbeat_at <= moment - timedelta(minutes=4),
            )
        )
    )
    for stale in expired:
        stale.state = "queued"
        stale.lease += 1
        audit(db, stale.actor_id, "expired_lease_fenced", stale.id)
    db.flush()
    active = db.scalar(
        select(DemoJob35).where(
            DemoJob35.state == "running",
            DemoJob35.heartbeat_at > moment - timedelta(minutes=4),
        )
    )
    if active:
        return None
    if item.attempts >= 3:
        item.state, item.error = "failed", "recovery_limit"
        db.commit()
        return None
    item.state = "running"
    item.lease += 1
    item.attempts += 1
    item.heartbeat_at = moment
    result = (item.id, item.lease, item.script_id, dict(item.config))
    db.commit()
    return result


def execute(identifier):
    with SessionLocal() as db:
        reservation = claim(db, identifier)
    if not reservation:
        return {"state": "not_claimed"}
    _, lease, script_id, config = reservation
    with SessionLocal() as db:
        script = db.get(ScriptVersion35, script_id)
        content = dict(script.content)

    def checkpoint():
        with SessionLocal() as check:
            item = check.get(DemoJob35, identifier)
            if not item or item.state != "running" or item.lease != lease:
                raise ProductionError("job_cancelled_or_lease_lost")
            actor = check.get(User, item.actor_id)
            if not actor or not actor.active or actor.role not in ("admin", "editor"):
                raise ProductionError("actor_permission_revoked")
            checked_script = check.get(ScriptVersion35, script_id)
            current(check, checked_script)
            if not checked_script.synthetic:
                from ..automation37.gates import approved_script

                approved_script(check, checked_script)
            changed = check.execute(
                update(DemoJob35)
                .where(
                    DemoJob35.id == identifier,
                    DemoJob35.state == "running",
                    DemoJob35.lease == lease,
                )
                .values(heartbeat_at=now())
            ).rowcount
            if changed != 1:
                raise ProductionError("job_cancelled_or_lease_lost")
            check.commit()

    try:
        checkpoint()
        # Each attempt uses a separate directory; old/approved artifacts are never overwritten.
        attempt_id = identifier if lease == 1 else str(__import__("uuid").uuid4())
        result = render.render(
            content,
            attempt_id,
            config["local_tts_authorized"],
            config["synthetic_soundtrack"],
            checkpoint,
        )
        checkpoint()
        with SessionLocal() as db:
            item = db.get(DemoJob35, identifier)
            changed = db.execute(
                update(DemoJob35)
                .where(
                    DemoJob35.id == identifier,
                    DemoJob35.state == "running",
                    DemoJob35.lease == lease,
                )
                .values(state="awaiting_review", output=result, heartbeat_at=now())
            ).rowcount
            if changed:
                audit(
                    db,
                    item.actor_id,
                    "demo_ready",
                    identifier,
                    {"sha256": result["sha256"], "paid_calls": 0},
                )
            db.commit()
        return {"state": "awaiting_review"}
    except Exception as exc:
        code = (
            str(exc) if isinstance(exc, ProductionError) else "demo_processing_failed"
        )
        with SessionLocal() as db:
            item = db.get(DemoJob35, identifier)
            changed = db.execute(
                update(DemoJob35)
                .where(
                    DemoJob35.id == identifier,
                    DemoJob35.state == "running",
                    DemoJob35.lease == lease,
                )
                .values(state="failed", error=code[:60])
            ).rowcount
            if changed:
                audit(db, item.actor_id, "demo_failed", identifier, {"code": code[:60]})
            db.commit()
        return {"state": "failed", "error": code}


def cancel(db, user, item):
    lock(db)
    db.refresh(item)
    if item.state not in ("queued", "running"):
        raise ProductionError("only_active_job_can_cancel")
    item.state = "cancelled"
    item.lease += 1
    audit(db, user.id, "cancelled", item.id)
    db.commit()


def file_for(item):
    name = item.output.get("file", "")
    path = render.root() / name
    if (
        not name
        or not re_safe(name)
        or path.is_symlink()
        or not path.is_file()
        or not path.resolve().is_relative_to(render.root())
    ):
        raise ProductionError("demo_file_unavailable")
    if hashlib.sha256(path.read_bytes()).hexdigest() != item.output.get("sha256"):
        raise ProductionError("demo_integrity_failed")
    return path


def re_safe(name):
    import re

    return bool(re.fullmatch(r"[a-f0-9-]{36}/preview\.mp4", name))


def dispatch_recovery(identifier):
    from ..worker import celery

    celery.send_task(
        "slax.production35.render",
        args=[identifier],
        task_id=identifier,
        queue="slax-video",
    )


def maintenance():
    if not enabled():
        return {"state": "disabled", "requeued": 0}
    recovered = []
    with SessionLocal() as db:
        lock(db)
        stale = list(
            db.scalars(
                select(DemoJob35).where(
                    DemoJob35.state == "running",
                    DemoJob35.heartbeat_at < now() - timedelta(minutes=4),
                )
            )
        )
        for item in stale:
            item.lease += 1
            if item.attempts >= 3:
                item.state, item.error = "failed", "recovery_limit"
            else:
                item.state, item.heartbeat_at = "queued", now()
                recovered.append(item.id)
            audit(
                db,
                item.actor_id,
                "automatic_recovery",
                item.id,
                {"attempts": item.attempts, "paid_calls": 0},
            )
        # A queued job with unavailable broker is retained and redispatched at a bounded interval.
        for item in db.scalars(
            select(DemoJob35)
            .where(
                DemoJob35.state == "queued",
                DemoJob35.heartbeat_at < now() - timedelta(minutes=5),
            )
            .limit(10)
        ):
            if item.id not in recovered:
                recovered.append(item.id)
            item.heartbeat_at = now()
        db.commit()
    failed = 0
    for identifier in recovered:
        try:
            dispatch_recovery(identifier)
        except Exception:
            failed += 1
    return {
        "requeued": len(recovered) - failed,
        "broker_unavailable": failed,
        "paid_calls": 0,
    }
