"""Small replaceable engines; only the provider layer may ever implement inference.

In this phase all requests are simulation descriptors, never media bytes.
"""

from dataclasses import dataclass, field
from .contracts import Capability, MediaAsset, ProviderRequest, Rights
from .planning import composition_spec, plan_scenes
from .quality import inspect
from ..intelligence.service import evidence, fingerprint
from ..studio.service import source_verified


class NewsIntelligence:
    @staticmethod
    def assess(db, production):
        return {
            "evidence_ids": {a["id"] for a in production.source_snapshot},
            "current_fingerprint": fingerprint(evidence(db, production.trend_id)),
            "sources_verified": source_verified(db, production),
        }


@dataclass
class EngineContext:
    router: object
    run_id: str
    evidence_ids: list[str]
    duration: int
    stages: list = field(default_factory=list)

    def request(self, capability, text, suffix):
        result = self.router.execute(
            ProviderRequest(
                capability=capability,
                text=text,
                duration_seconds=self.duration,
                evidence_ids=self.evidence_ids[:5],
                idempotency_key=f"{self.run_id}:{suffix}",
            )
        )
        self.stages.append(result.model_dump())
        return result


class ScriptEngine:
    @staticmethod
    def plan(
        content,
        duration=45,
        mode="economic",
        voice="mock:pt-BR-journalistic",
        template_id="general",
        style="journalistic",
        platform="instagram",
        scene_count=None,
    ):
        from .templates import resolve
        from .contracts import Claim

        preset = resolve(template_id, style, scene_count)
        result = plan_scenes(
            content, duration, mode, voice, scene_count=preset["scene_count"]
        )
        result.template_id, result.style, result.platform = template_id, style, platform
        for scene in result.scenes:
            scene.movement, scene.transition, scene.caption_style = (
                preset["movement"],
                preset["transition"],
                preset["captions"],
            )
            scene.visual_brief = (
                preset["visual_description"] + ". " + scene.visual_brief
            )[:600]
            scene.claims = [
                Claim(
                    text=scene.narration, kind="fact", evidence_ids=scene.evidence_ids
                )
            ]
        return result

    @staticmethod
    def simulate(context, plan):
        return context.request(
            Capability.SCRIPT, " ".join(s.narration for s in plan.scenes), "script"
        )


class VisualEngine:
    @staticmethod
    def simulate(context, plan):
        for index, scene in enumerate(plan.scenes):
            context.request(
                Capability.MEDIA_SEARCH, scene.visual_brief, f"search-{index}"
            )
            result = context.request(
                Capability.IMAGE if index % 2 == 0 else Capability.VIDEO,
                scene.visual_brief,
                f"visual-{index}",
            )
            scene.assets = [
                MediaAsset(
                    id=f"mock-asset-{index}",
                    kind="image" if index % 2 == 0 else "video",
                    reference=result.reference,
                    evidence_ids=scene.evidence_ids,
                    rights=Rights(
                        origin="Simulation fixture; no real file",
                        license="SIMULATION-NOT-A-LICENSE",
                        synthetic=True,
                        simulated=True,
                    ),
                )
            ]


class VoiceEngine:
    @staticmethod
    def simulate(context, plan):
        context.request(
            Capability.VOICE, " ".join(s.narration for s in plan.scenes), "voice"
        )
        context.request(
            Capability.TRANSCRIPTION, "Simulação de marcações de legenda.", "captions"
        )


class VideoEngine:
    @staticmethod
    def prepare(plan):
        return composition_spec(plan)


class QualityControl:
    @staticmethod
    def preflight(plan, evidence_ids, sources_verified=False):
        return inspect(plan, evidence_ids, sources_verified)
