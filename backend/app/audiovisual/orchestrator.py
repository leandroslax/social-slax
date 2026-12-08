"""Editorial preparation trace; no image/voice/video production is performed."""

import time
from .contracts import ScenePlan
from . import retention, journalism, memory
from .pipeline import simulate
from ..intelligence.models import Trend
from .engines import NewsIntelligence


class Cancelled(Exception):
    pass


def prepare(db, production, script, plan, run_id, checkpoint, router=None):
    trace = []

    def stage(name, fn):
        checkpoint(name)
        started = time.monotonic()
        try:
            result = fn()
        except Exception:
            checkpoint(name, "failed", round((time.monotonic() - started) * 1000))
            raise
        duration = round((time.monotonic() - started) * 1000)
        checkpoint(name, "completed", duration)
        trace.append({"stage": name, "state": "completed", "duration_ms": duration})
        return result

    news = stage(
        "news_and_classification",
        lambda: {
            "trend_id": production.trend_id,
            "source_fingerprint": production.source_fingerprint,
        },
    )
    trend = db.get(Trend, production.trend_id)
    state = (
        "confirmed"
        if NewsIntelligence.assess(db, production)["sources_verified"]
        else trend.verification
        if trend
        else "unverified"
    )
    verified = stage("source_verification", lambda: state)
    history = stage("editorial_memory", lambda: memory.inspect(db, production, script))
    stage("editorial_selection", lambda: news)
    content = stage(
        "script_and_scene_plan", lambda: ScenePlan.model_validate(plan.content)
    )
    analysis = stage("retention_analysis", lambda: retention.analyze(content))
    claims = stage(
        "journalistic_validation",
        lambda: journalism.assess(content, production.source_snapshot, verified),
    )
    output = stage(
        "simulated_provider_pipeline",
        lambda: simulate(
            content,
            script.content["evidence_ids"],
            run_id,
            verified == "confirmed",
            router=router,
        ),
    )
    stage("quality_control", lambda: output["quality"])
    stage("human_review_required", lambda: None)
    output.update(
        {
            "trace": trace,
            "retention": analysis,
            "journalism": claims,
            "editorial_memory": history,
            "editorial_state": "awaiting_human_review",
            "future_production_ready": False,
            "estimated_tokens": sum(len(s.narration) // 4 for s in content.scenes),
            "token_measurement": "character_heuristic_not_actual_tokens",
        }
    )
    return output
