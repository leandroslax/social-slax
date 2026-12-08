from sqlalchemy import select, func
from ..db import SessionLocal
from ..models import now, uid, Audit
from ..audiovisual.contracts import ScenePlan
from ..audiovisual.models import AudiovisualPlan
from ..platform.models import Asset
from ..platform.service import rights_for
from .models import RenderJob, PaidOperation, FinancialGrant, VideoVersion
from .finance import current_plan, digest
from .storage import path_for
from .render import compose


def render_job(identifier):
    with SessionLocal() as db:
        # A single worker plus row claim and filesystem lock bound local work.
        job = db.scalar(
            select(RenderJob).where(RenderJob.id == identifier).with_for_update()
        )
        if not job or job.state != "queued":
            return
        if job.cancel_requested:
            job.state = "cancelled"
            db.commit()
            return
        job.state = "running"
        job.updated_at = now()
        db.commit()
        try:
            plan = db.get(AudiovisualPlan, job.plan_id)
            current_plan(db, plan)
            contract = ScenePlan.model_validate(plan.content)
            operation = db.get(PaidOperation, job.spec["audio_operation_id"])
            grant = db.get(FinancialGrant, operation.grant_id) if operation else None
            if (
                not operation
                or operation.state not in ("completed", "reconciled")
                or operation.operation != "voice"
                or grant.plan_id != plan.id
            ):
                raise ValueError("completed_plan_narration_required")
            result = operation.result
            expected = " ".join(s.narration for s in contract.scenes)
            alignment = result.get("alignment", {})
            from .clients import alignment_cues

            cues = alignment_cues(alignment, expected)
            audio = db.get(Asset, result["audio_asset_id"])
            import hashlib

            audio_path = path_for(audio.filename)
            if hashlib.sha256(audio_path.read_bytes()).hexdigest() != audio.sha256:
                raise ValueError("narration_hash_mismatch")
            visuals = []
            for identifier_ in job.spec["visual_asset_ids"]:
                asset = db.get(Asset, identifier_)
                if not asset or asset.kind not in ("image", "video"):
                    raise ValueError("visual_asset_required")
                rights_for(db, asset.id, "production")
                path = path_for(asset.filename)
                import hashlib

                if hashlib.sha256(path.read_bytes()).hexdigest() != asset.sha256:
                    raise ValueError("media_hash_mismatch")
                visuals.append(path)

            def checkpoint():
                db.refresh(job)
                if job.cancel_requested:
                    raise ValueError("render_cancelled")

            artifact_id = uid()
            measured = compose(
                contract,
                path_for(audio.filename),
                cues,
                visuals,
                artifact_id,
                checkpoint,
            )
            # Evidence can change while FFmpeg is working; recheck before persist.
            current_plan(db, plan)
            db.scalar(
                select(AudiovisualPlan)
                .where(AudiovisualPlan.id == plan.id)
                .with_for_update()
            )
            revision = (
                db.scalar(
                    select(func.max(VideoVersion.revision)).where(
                        VideoVersion.plan_id == plan.id
                    )
                )
                or 0
            ) + 1
            db.add(
                Asset(
                    id=artifact_id,
                    created_by=job.created_by,
                    origin="ai",
                    kind="video",
                    filename=measured["filename"],
                    sha256=measured["sha256"],
                    title="Social SLAX — prévia para revisão",
                    metadata_json=measured,
                )
            )
            version = VideoVersion(
                plan_id=plan.id,
                revision=revision,
                created_by=job.created_by,
                source_fingerprint=plan.source_fingerprint,
                plan_hash=digest(plan.content),
                artifact_id=artifact_id,
                sha256=measured["sha256"],
                metadata_json=measured,
                state="awaiting_review",
            )
            db.add(version)
            db.flush()
            job.version_id = version.id
            job.state = "completed"
            job.updated_at = now()
            db.add(
                Audit(
                    actor_id=job.created_by,
                    action="professional.render_completed",
                    target_id=version.id,
                    details={"human_approved": False, "published": False},
                )
            )
            db.commit()
        except Exception:
            db.rollback()
            job = db.get(RenderJob, identifier)
            if job:
                job.state = "cancelled" if job.cancel_requested else "failed"
                job.error = "render_failed_requires_review"
                job.updated_at = now()
                db.commit()
