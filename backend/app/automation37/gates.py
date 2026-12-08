from sqlalchemy import select, func
from ..models import User
from ..professional.finance import digest
from ..production35.models import ScriptVersion35
from ..production35.errors import ProductionError
from .models import Decision37


def binding(db, script):
    from ..production35.service import current

    current(db, script)
    if (
        script.production_id
        and db.scalar(
            select(func.max(ScriptVersion35.revision)).where(
                ScriptVersion35.production_id == script.production_id
            )
        )
        != script.revision
    ):
        raise ProductionError("script_superseded")
    sources = []
    if script.production_id:
        from ..studio.models import Production
        from ..intelligence.service import evidence

        production = db.get(Production, script.production_id)
        sources = [
            [
                a.id,
                a.url,
                a.title,
                a.excerpt,
                a.content_hash,
                s.id,
                s.publisher_group,
                s.rights_notes,
            ]
            for a, s in evidence(db, production.trend_id)
        ]
        sources.append(production.source_snapshot)
    return digest(
        [script.id, script.revision, script.content, script.source_fingerprint, sources]
    )


def latest(db, script, stage, job_id=None):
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


def approved_script(db, script):
    value = binding(db, script)
    decision = latest(db, script, "script")
    reviewer = db.get(User, decision.actor_id) if decision else None
    if (
        not decision
        or decision.action != "approve"
        or decision.binding != value
        or not reviewer
        or not reviewer.active
        or reviewer.role != "admin"
    ):
        raise ProductionError("current_versioned_script_approval_required")
    return value


def video_binding(db, script, job):
    from ..production35.service import file_for

    value = approved_script(db, script)
    file_for(job)
    quality = job.output.get("quality", {})
    if (
        not job.output.get("real_video_file_created")
        or job.output.get("rights") != "original_synthetic_demo_only"
        or not job.output.get("synthetic_media")
        or not quality.get("full_decode_validated")
        or (quality.get("width"), quality.get("height")) != (1080, 1920)
        or (quality.get("video_codec"), quality.get("audio_codec")) != ("h264", "aac")
    ):
        raise ProductionError("current_technical_profile_and_original_rights_required")
    return digest([value, job.id, job.output])


def denial_binding(script, job=None):
    """Deny current stored version even if evidence/media has become ineligible.

    Does not authorize reading a file, render, scheduling or publication.
    Approval still goes through binding()/video_binding() exclusively.
    """
    return digest(
        [
            "denial-only-v38",
            script.id,
            script.revision,
            script.content,
            script.source_fingerprint,
            job.id if job else None,
            job.output if job else None,
        ]
    )
