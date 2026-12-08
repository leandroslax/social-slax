"""Immutable planning/quotes; list prices are reference scenarios, never authorization."""

import hashlib
import json
import math
from .contracts import ScenePlan

VERIFIED_ON = "2026-11-05"


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def providers():
    return [
        {
            "id": "mock-local",
            "capabilities": ["image", "video", "voice"],
            "integration": "mock",
            "availability": "local",
            "rate_micro_usd": 0,
            "price_unit": "fixture",
            "commercial_rights": "synthetic test only",
        },
        {
            "id": "licensed-local",
            "capabilities": ["image", "video"],
            "integration": "local_registry",
            "availability": "requires_verified_asset",
            "rate_micro_usd": 0,
            "price_unit": "existing_asset",
            "commercial_rights": "per asset evidence required",
        },
        {
            "id": "openai-image",
            "capabilities": ["image"],
            "integration": "http_codec_mock_tested",
            "availability": "not_account_verified",
            "rate_micro_usd": None,
            "price_unit": "tokens and image parameters",
            "documentation": "https://developers.openai.com/api/docs/guides/image-generation",
            "commercial_rights": "terms and input rights require review",
        },
        {
            "id": "runway-video",
            "capabilities": ["video", "image_to_video"],
            "integration": "http_codec_mock_tested",
            "availability": "not_account_verified",
            "model": "gen4_turbo",
            "rate_micro_usd": 50000,
            "price_unit": "second; 5 or 10 second clip",
            "documentation": "https://docs.dev.runwayml.com/guides/pricing/",
            "commercial_rights": "terms and input rights require review",
        },
        {
            "id": "openai-voice",
            "capabilities": ["voice"],
            "integration": "http_codec_mock_tested",
            "availability": "not_account_verified",
            "rate_micro_usd": None,
            "price_unit": "tokens; estimate not fixed duration price",
            "documentation": "https://developers.openai.com/api/docs/guides/text-to-speech",
            "commercial_rights": "AI disclosure and terms review required",
        },
        {
            "id": "elevenlabs-voice",
            "capabilities": ["voice", "alignment"],
            "integration": "http_codec_mock_tested",
            "availability": "not_account_verified",
            "rate_micro_usd": None,
            "price_unit": "model and plan dependent",
            "documentation": "https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps",
            "commercial_rights": "paid plan/voice rights require review",
        },
        {
            "id": "luma",
            "capabilities": ["video"],
            "integration": "evaluated_not_implemented",
            "availability": "new Agents API requires schema validation",
            "rate_micro_usd": None,
            "commercial_rights": "not_verified",
        },
        {
            "id": "kling-direct",
            "capabilities": ["video"],
            "integration": "evaluated_not_implemented",
            "availability": "documentation_requires_access",
            "rate_micro_usd": None,
            "commercial_rights": "not_verified",
        },
        {
            "id": "openai-video",
            "capabilities": [],
            "integration": "unavailable_retired",
            "availability": "Videos API removed 2026-09-24",
            "rate_micro_usd": None,
            "documentation": "https://developers.openai.com/api/docs/deprecations",
            "commercial_rights": "not_applicable",
        },
    ]


def build(plan: ScenePlan):
    shots = []
    for scene in plan.scenes:
        provider = scene.visual_provider
        if provider == "runway-video":
            clip_seconds = 5 if scene.end - scene.start <= 5 else 10
            quantity = math.ceil((scene.end - scene.start) / clip_seconds)
            estimate = clip_seconds * quantity * 50000
        elif provider in ("mock-local", "licensed-local"):
            estimate = 0
        else:
            estimate = None
        shots.append(
            {
                "scene_id": scene.id,
                "start": scene.start,
                "end": scene.end,
                "prompt": scene.visual_brief,
                "narration": scene.narration,
                "caption": scene.caption_text or scene.narration,
                "provider": provider,
                "media_kind": scene.media_kind,
                "local_asset_id": scene.local_asset_id,
                "estimate_micro_usd": estimate,
                "estimate_basis": "reference list price; not a live quote",
                "evidence_ids": scene.evidence_ids,
                "movement": scene.movement,
                "transition": scene.transition,
            }
        )
    total = (
        None
        if any(s["estimate_micro_usd"] is None for s in shots)
        else sum(s["estimate_micro_usd"] for s in shots)
    )
    result = {
        "plan_hash": digest(plan.model_dump()),
        "scenes": shots,
        "voice": plan.voice_profile,
        "speed": plan.speed,
        "soundtrack": plan.soundtrack,
        "format": {
            "width": 1080,
            "height": 1920,
            "container": "mp4",
            "video": "h264",
            "audio": "aac",
        },
        "estimated_visual_micro_usd": total,
        "total_estimate_complete": False,
        "voice_cost_included": False,
        "authorized_paid_micro_usd": 0,
        "actual_billed_micro_usd": 0,
        "checked_on": VERIFIED_ON,
        "human_consent_required": True,
        "external_calls_enabled": False,
        "disclaimer": "Estimativa de referência; voz, impostos, tentativas e insumos externos podem acrescentar custos. Custos desconhecidos bloqueiam geração paga.",
    }
    result["quote_hash"] = digest(result)
    return result
