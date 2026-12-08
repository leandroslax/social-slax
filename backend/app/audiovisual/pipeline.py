"""Mock-only orchestration. Returns no audio/video bytes and approves nothing."""

import time
from .contracts import ScenePlan
from .engines import (
    EngineContext,
    ScriptEngine,
    VisualEngine,
    VoiceEngine,
    VideoEngine,
    QualityControl,
)
from .providers import configured_router


def simulate(plan, evidence_ids, run_id, sources_verified=False, router=None):
    plan = ScenePlan.model_validate(plan).model_copy(deep=True)
    router = router or configured_router()
    started = time.monotonic()
    context = EngineContext(router, run_id, sorted(evidence_ids), plan.duration_seconds)
    ScriptEngine.simulate(context, plan)
    VisualEngine.simulate(context, plan)
    VoiceEngine.simulate(context, plan)
    return {
        "simulation": True,
        "state": "simulated",
        "stages": context.stages,
        "plan": plan.model_dump(),
        "composition": VideoEngine.prepare(plan),
        "quality": QualityControl.preflight(plan, evidence_ids, sources_verified),
        "provider_events": router.events,
        "metrics": {
            "processing_ms": round((time.monotonic() - started) * 1000),
            "billed_micro_usd": 0,
        },
        "files": [],
        "real_video_created": False,
        "human_approval": False,
        "publish_enabled": False,
    }
