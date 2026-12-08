"""Editorial control on existing records, with immutable audit and hash-bound decisions.

Source verification, media review, rights approval and publication authorization are
separate facts. This module never dispatches inference, render or publication.
"""

import hashlib
from sqlalchemy import select, update
from ..models import Audit, EditorialSettings, now
from ..professional.finance import digest, FinanceError
from ..professional.storage import path_for
from .models import Publication
from .service import rights_for

STATES = [
    "discovered",
    "verified",
    "scripted",
    "in_production",
    "awaiting_review",
    "approved",
    "scheduled",
    "rejected",
    "changes_requested",
    "cancelled",
    "failed",
]


def lock(db):
    if db.bind.dialect.name == "sqlite":
        db.execute(
            update(EditorialSettings).where(EditorialSettings.id == 1).values(id=1)
        )
    else:
        db.scalar(
            select(EditorialSettings).where(EditorialSettings.id == 1).with_for_update()
        )


def asset_hash(asset):
    return digest(
        [
            asset.id,
            asset.origin,
            asset.kind,
            asset.filename,
            asset.sha256,
            asset.title,
            asset.description,
            asset.creator,
            asset.original_url,
            asset.platform,
            asset.published_at.isoformat() if asset.published_at else None,
            asset.metadata_json.get("hashtags", []),
            asset.metadata_json.get("ownership_declaration"),
        ]
    )


def state(db, asset, network="instagram", use="republication"):
    review = asset.metadata_json.get("editorial_review") or {}
    stored = review.get("state", "discovered")
    current_hash = asset_hash(asset)
    current = review.get("asset_hash") == current_hash
    rights = False
    rights_id = None
    try:
        rights_id = rights_for(db, asset.id, network, use).id
        rights = True
    except FinanceError:
        pass
    approval = (
        stored == "approved"
        and current
        and rights
        and review.get("rights_id") == rights_id
        and bool(review.get("reviewer_id"))
        and review.get("platform") == network
        and review.get("intended_use") == use
    )
    displayed = "changes_requested" if review and not current else stored
    if stored == "approved" and not approval:
        displayed = "changes_requested"
    return {
        "asset_id": asset.id,
        "state": displayed,
        "stored_state": stored,
        "asset_hash": current_hash,
        "review_current": current,
        "content_approved": approval,
        "rights_compatible": rights,
        "target_network": network,
        "intended_use": use,
        "approval_enabled": displayed == "awaiting_review" and rights,
        "publish_enabled": False,
        "has_managed_video": bool(asset.kind == "video" and asset.filename),
        "notes": review.get("notes", ""),
        "reviewer_id": review.get("reviewer_id"),
        "manual_stages_skipped": ["scripted", "in_production"]
        if asset.origin != "ai"
        else [],
    }


def decide(db, asset, user, data):
    lock(db)
    db.refresh(asset)
    current = state(db, asset, data.platform, data.intended_use)
    action = data.action
    stage = current["state"]
    if action == "verify":
        if stage not in ("discovered", "changes_requested"):
            raise FinanceError("invalid_editorial_transition")
        owner = asset.creator or (
            asset.metadata_json.get("ownership_declaration") or {}
        ).get("holder")
        if (
            asset.origin in ("manual_own", "manual_third_party", "third_party")
            and not owner
        ):
            raise FinanceError("declared_ownership_required")
        target = "verified"
    elif action == "submit":
        if stage not in ("verified", "changes_requested"):
            raise FinanceError("verification_required_before_review")
        target = "awaiting_review"
    elif action == "approve":
        if (
            user.role != "admin"
            or stage != "awaiting_review"
            or not data.watched
            or data.asset_hash != current["asset_hash"]
        ):
            raise FinanceError("current_hash_human_review_and_admin_required")
        rights_for(db, asset.id, data.platform, data.intended_use)
        if asset.filename:
            try:
                path = path_for(asset.filename)
                with path.open("rb") as f:
                    actual = hashlib.file_digest(f, "sha256").hexdigest()
                if actual != asset.sha256:
                    raise ValueError()
            except (ValueError, OSError):
                raise FinanceError("media_integrity_failed") from None
        elif not asset.original_url:
            raise FinanceError("preview_or_original_link_required")
        target = "approved"
    elif action in ("reject", "request_changes"):
        if user.role != "admin" or stage != "awaiting_review":
            raise FinanceError("pending_review_and_admin_required")
        target = "rejected" if action == "reject" else "changes_requested"
    elif action == "cancel":
        if stage not in (
            "discovered",
            "verified",
            "awaiting_review",
            "changes_requested",
        ):
            raise FinanceError("invalid_editorial_transition")
        target = "cancelled"
    else:
        raise FinanceError("invalid_editorial_transition")
    proof = (
        rights_for(db, asset.id, data.platform, data.intended_use)
        if target == "approved"
        else None
    )
    asset.metadata_json = {
        **asset.metadata_json,
        "editorial_review": {
            "state": target,
            "asset_hash": asset_hash(asset),
            "reviewer_id": user.id,
            "rights_id": proof.id if proof else None,
            "platform": data.platform,
            "intended_use": data.intended_use,
            "notes": data.notes,
            "at": now().isoformat(),
        },
    }
    db.add(
        Audit(
            actor_id=user.id,
            action="editorial35.asset_" + action,
            target_id=asset.id,
            details={
                "from": stage,
                "to": target,
                "asset_hash": asset_hash(asset),
                "notes": data.notes,
                "platform": data.platform,
                "intended_use": data.intended_use,
                "publish_enabled": False,
            },
        )
    )
    db.commit()
    return state(db, asset, data.platform, data.intended_use)


def publication_gate(db, p):
    from .service import publication_hash

    try:
        rights_for(db, p.asset_id, p.platform)
        rights = True
    except FinanceError:
        rights = False
    approved = (
        p.state in ("approved", "scheduled")
        and bool(p.approved_by)
        and p.approved_hash == publication_hash(p)
    )
    return {
        "editorial_approval_current": approved,
        "rights_current": rights,
        "effective_editorial_approval": approved and rights,
        "external_delivery_enabled": False,
    }


def overview(db, user):
    from ..intelligence.models import Trend
    from ..intelligence.service import trend_dict, evidence, fingerprint
    from ..studio.models import Production, Script, VideoJob
    from ..studio.service import source_verified
    from ..production35.models import ScriptVersion35, DemoJob35
    from ..professional.models import PaidOperation, VideoVersion, RenderJob
    from ..audiovisual.models import AudiovisualPlan

    trends = []
    for t in db.scalars(select(Trend).order_by(Trend.last_seen.desc()).limit(20)):
        score = trend_dict(db, t, national=True)
        p = db.scalar(select(Production).where(Production.trend_id == t.id))
        verified = (
            source_verified(db, p)
            if p
            else bool(
                t.reviewed_by
                and t.review_fingerprint
                and t.review_fingerprint == fingerprint(evidence(db, t.id))
                and t.verification == "confirmed"
            )
        )
        script = db.get(Script, p.script_id) if p and p.script_id else None
        latest = (
            db.scalar(
                select(ScriptVersion35)
                .where(ScriptVersion35.production_id == p.id)
                .order_by(ScriptVersion35.revision.desc())
            )
            if p
            else None
        )
        job = (
            db.scalar(
                select(DemoJob35)
                .where(DemoJob35.script_id == latest.id)
                .order_by(DemoJob35.created_at.desc())
            )
            if latest
            else None
        )
        stage = "verified" if verified else "discovered"
        if verified and (script or latest):
            stage = "scripted"
        if job:
            stage = {
                "queued": "scripted",
                "running": "in_production",
                "awaiting_review": "awaiting_review",
                "demo_approved": "approved",
                "rejected": "rejected",
                "changes_requested": "changes_requested",
                "cancelled": "cancelled",
                "failed": "failed",
            }.get(job.state, stage)
        legacy = (
            db.get(VideoJob, p.artifact_job_id) if p and p.artifact_job_id else None
        )
        legacy_info = None
        if not job and legacy:
            stage = {
                "queued": "scripted",
                "running": "in_production",
                "failed": "failed",
                "cancelled": "cancelled",
                "completed": "awaiting_review",
                "succeeded": "awaiting_review",
            }.get(legacy.state, stage)
            stage = {
                "REVISAO": "awaiting_review",
                "APROVADO": "approved",
                "REJEITADO": "rejected",
            }.get(p.state, stage)
            legacy_info = {
                "id": legacy.id,
                "state": legacy.state,
                "preview_url": "/api/studio/files/" + legacy.id + "/video"
                if legacy.files.get("video")
                else None,
                "output": {},
                "estimated_api_micro_usd": None,
                "actual_api_micro_usd": None,
                "approval_kind": "editorial_only",
            }
        if not job and p:
            pro_job = db.scalar(
                select(RenderJob)
                .join(AudiovisualPlan, RenderJob.plan_id == AudiovisualPlan.id)
                .where(AudiovisualPlan.production_id == p.id)
                .order_by(RenderJob.created_at.desc())
                .limit(1)
            )
            if pro_job and (not legacy or pro_job.created_at > legacy.created_at):
                version = (
                    db.get(VideoVersion, pro_job.version_id)
                    if pro_job.version_id
                    else None
                )
                stage = {
                    "queued": "scripted",
                    "running": "in_production",
                    "failed": "failed",
                    "cancelled": "cancelled",
                }.get(pro_job.state, stage)
                if version:
                    stage = {
                        "awaiting_review": "awaiting_review",
                        "approved": "approved",
                        "rejected": "rejected",
                        "changes_requested": "changes_requested",
                    }.get(version.state, stage)
                legacy_info = {
                    "id": pro_job.id,
                    "state": pro_job.state,
                    "preview_url": "/api/professional/versions/"
                    + version.id
                    + "/preview"
                    if version
                    else None,
                    "output": {},
                    "estimated_api_micro_usd": None,
                    "actual_api_micro_usd": None,
                    "approval_kind": "editorial_only",
                }
        if not verified and stage not in (
            "cancelled",
            "failed",
            "rejected",
            "changes_requested",
        ):
            stage = "discovered"
        versions = []
        if p:
            versions += [
                {
                    "id": s.id,
                    "revision": s.revision,
                    "origin": s.content.get("provider_metrics", {}).get(
                        "provider", "editorial-deterministic"
                    ),
                    "tone": s.content["tone"],
                    "content": s.content,
                    "sources_current": s.source_fingerprint == p.source_fingerprint
                    and verified,
                }
                for s in db.scalars(
                    select(ScriptVersion35)
                    .where(ScriptVersion35.production_id == p.id)
                    .order_by(ScriptVersion35.revision.desc())
                    .limit(10)
                )
            ]
        if script:
            versions.append(
                {
                    "id": script.id,
                    "origin": script.origin,
                    "content": script.content,
                    "sources_current": verified,
                }
            )
        trends.append(
            {
                "id": t.id,
                "production_id": p.id if p else None,
                "title": t.title,
                "category": t.category,
                "region": t.region,
                "state": stage,
                "source_verification": t.verification,
                "human_sources_verified": verified,
                "editorial_score": score["editorial_score"],
                "score_kind": "editorial_not_popularity",
                "sources": [
                    {"id": a.id, "source": s.name, "url": a.url, "title": a.title}
                    for a, s in evidence(db, t.id)
                ],
                "scripts": versions,
                "job": {
                    "id": job.id,
                    "state": job.state,
                    "preview_url": "/api/production35/jobs/" + job.id + "/preview"
                    if job.state
                    in (
                        "awaiting_review",
                        "demo_approved",
                        "rejected",
                        "changes_requested",
                    )
                    else None,
                    "output": job.output,
                    "estimated_api_micro_usd": 0,
                    "actual_api_micro_usd": 0
                    if job.output.get("real_video_file_created")
                    else None,
                    "approval_kind": "demo_only",
                }
                if job
                else legacy_info,
                "publish_enabled": False,
            }
        )
    operations = (
        [
            {
                "id": o.id,
                "provider": o.provider,
                "state": o.state,
                "estimated_micro_usd": o.estimate,
                "actual_micro_usd": o.actual,
            }
            for o in db.scalars(
                select(PaidOperation)
                .order_by(PaidOperation.created_at.desc())
                .limit(25)
            )
        ]
        if user.role != "viewer"
        else []
    )
    publications = [
        {
            "id": p.id,
            "asset_id": p.asset_id,
            "title": p.title,
            "state": p.state,
            "platform": p.platform,
            "revision": p.revision,
            "scheduled_at": p.scheduled_at,
            **publication_gate(db, p),
        }
        for p in db.scalars(
            select(Publication).order_by(Publication.created_at.desc()).limit(25)
        )
    ]
    history = (
        [
            {
                "id": a.id,
                "action": a.action,
                "target_id": a.target_id,
                "created_at": a.created_at,
                "actor_id": a.actor_id,
                "details": a.details,
            }
            for a in db.scalars(
                select(Audit)
                .where(
                    (Audit.action.like("platform.%"))
                    | (Audit.action.like("editorial35.%"))
                    | (Audit.action.like("production35.%"))
                )
                .order_by(Audit.created_at.desc())
                .limit(30)
            )
        ]
        if user.role in ("admin", "editor")
        else []
    )
    return {
        "states": STATES,
        "trends": trends,
        "operations": operations,
        "publications": publications,
        "history": history,
        "publish_enabled": False,
        "automatic_publication": False,
        "limits": {"trends": 20, "operations": 25, "publications": 25, "history": 30},
    }
