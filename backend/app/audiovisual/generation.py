"""Scene-wise mock generation integrated with existing runs, leases and audit.

External codecs are tested separately with HTTP fixtures. They are never represented
as live generations by this orchestrator. Paid generation is hard-blocked.
"""

import time
from pathlib import Path
from sqlalchemy import select
from .contracts import ScenePlan
from .models import SceneArtifact, GenerationConsent
from .storyboard import build, digest
from ..config import settings


def prepare(db, production, script, plan, run_id, checkpoint):
    from .models import AudiovisualRun

    run = db.get(AudiovisualRun, run_id)
    mode = run.output.get("generation_mode", "mock")
    consent = db.get(GenerationConsent, run.output.get("consent_id"))
    content = ScenePlan.model_validate(plan.content)
    story = build(content)
    if (
        not consent
        or consent.plan_id != plan.id
        or consent.mode != mode
        or consent.quote_hash != story["quote_hash"]
    ):
        raise ValueError("missing_current_generation_consent")
    if mode not in ("mock", "local_fixture"):
        raise ValueError("paid_generation_blocked")
    results = []
    trace = []
    events = []
    started = time.monotonic()
    for scene in content.scenes:
        name = "scene_" + scene.id
        checkpoint(name)
        begin = time.monotonic()
        key = digest(
            {
                "production_id": production.id,
                "script_id": script.id,
                "scene": scene.model_dump(exclude={"start", "end", "role"}),
                "seconds": scene.end - scene.start,
                "voice": content.voice_profile,
                "speed": content.speed,
                "mode": mode,
                "source_fingerprint": production.source_fingerprint,
            }
        )
        item = db.scalar(select(SceneArtifact).where(SceneArtifact.cache_key == key))
        reused = item is not None
        if item is None:
            artifact = {
                "scene_id": scene.id,
                "execution": "mock",
                "requested_provider": scene.visual_provider,
                "visual_reference": "mock://visual/" + key,
                "voice_reference": "mock://voice/" + key,
                "generation_api_called": False,
                "billed_micro_usd": 0,
                "narration": scene.narration,
                "caption": scene.caption_text or scene.narration,
            }
            # Commit cache checkpoints so worker loss can recover completed scenes. An
            # immutable UNIQUE key prevents duplicated scene artifacts across attempts.
            from sqlalchemy.dialects.postgresql import insert as pg_insert
            from sqlalchemy.dialects.sqlite import insert as sqlite_insert

            insert = (
                pg_insert if db.bind.dialect.name == "postgresql" else sqlite_insert
            )
            from ..models import uid, now

            db.execute(
                insert(SceneArtifact)
                .values(
                    id=uid(),
                    production_id=production.id,
                    cache_key=key,
                    scene_id=scene.id,
                    provider=scene.visual_provider,
                    content=artifact,
                    created_at=now(),
                )
                .on_conflict_do_nothing(index_elements=["cache_key"])
            )
            db.commit()
            item = db.scalar(
                select(SceneArtifact).where(SceneArtifact.cache_key == key)
            )
        results.append({**item.content, "reused": reused, "cache_key": key})
        duration = round((time.monotonic() - begin) * 1000)
        checkpoint(name, "completed", duration)
        trace.append({"stage": name, "duration_ms": duration, "state": "completed"})
        events.append(
            {
                "provider": "mock-local",
                "requested_provider": scene.visual_provider,
                "capability": scene.media_kind,
                "status": "reused" if reused else "simulated",
                "billed_micro_usd": 0,
            }
        )
    files = []
    local = None
    if mode == "local_fixture":
        if settings().environment != "test" or not settings().av_local_fixture_render:
            raise ValueError("local_fixture_render_disabled")
        from .compositor import render, synthetic_assets

        root = Path(settings().av_generation_root)
        synthetic_assets(root)
        local = render(
            content,
            root,
            digest({"run": run_id, "plan": content.model_dump()}),
            checkpoint,
            allow_test=True,
        )
        files = [local["file"]]
    checkpoint("human_review_required", "completed", 0)
    return {
        "pipeline_kind": "generation32",
        "generation_mode": mode,
        "consent_id": consent.id,
        "simulation": True,
        "state": "simulated",
        "scenes": results,
        "storyboard": story,
        "trace": trace,
        "provider_events": events,
        "files": files,
        "local_test": local,
        "real_video_created": False,
        "local_test_video_created": bool(local),
        "human_approval": False,
        "publish_enabled": False,
        "editorial_state": "awaiting_human_review",
        "quality": {
            "issues": [
                "synthetic_test_requires_human_review",
                "external_providers_not_live_validated",
            ]
        },
        "metrics": {
            "processing_ms": round((time.monotonic() - started) * 1000),
            "billed_micro_usd": 0,
        },
        "real_billed_micro_usd": 0,
        "estimated_tokens": 0,
    }
