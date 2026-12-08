"""Deterministic scene preparation reuses the existing script; no inference."""

import re
from .contracts import Scene, ScenePlan


def plan_scenes(
    content,
    duration=45,
    mode="economic",
    voice="mock:pt-BR-journalistic",
    scene_count=6,
):
    words = content["narration"].split()
    # A short fact-based opening; the supplied script remains the source of all speech.
    count = scene_count
    first = min(7, max(1, len(words) // 10))
    remaining = words[first:]
    groups = [words[:first]] + [
        remaining[
            round(i * len(remaining) / (count - 1)) : round(
                (i + 1) * len(remaining) / (count - 1)
            )
        ]
        for i in range(count - 1)
    ]
    edges = [0, 3] + [
        round(3 + (duration - 3) * i / (count - 1), 3) for i in range(1, count)
    ]
    scenes = []
    for i, group in enumerate(groups):
        text = " ".join(group)
        scenes.append(
            Scene(
                id=f"scene-{i + 1}",
                start=edges[i],
                end=edges[i + 1],
                role="hook"
                if i == 0
                else "closing"
                if i == count - 1
                else "development",
                narration=text,
                visual_brief="Selecionar mídia pertinente às fontes: "
                + re.sub(r"\s+", " ", content["title"])[:180],
                evidence_ids=content["evidence_ids"],
                movement="zoom_in" if i % 2 == 0 else "pan_left",
                transition="cut" if i == 0 else "crossfade",
            )
        )
    return ScenePlan(duration_seconds=duration, mode=mode, voice=voice, scenes=scenes)


def composition_spec(plan):
    """Declarative FFmpeg edit decision list, not an executable shell/filter string."""
    return {
        "engine": "ffmpeg",
        "execution": "disabled_phase31",
        "width": 1080,
        "height": 1920,
        "aspect_ratio": "9:16",
        "video_codec": "h264",
        "audio_codec": "aac",
        "duration_seconds": plan.duration_seconds,
        "scenes": [
            {
                "id": s.id,
                "in": s.start,
                "out": s.end,
                "movement": s.movement,
                "transition": s.transition,
                "captions": s.caption_style,
                "asset_ids": [a.id for a in s.assets],
                "synthetic_disclosure_required": any(
                    a.rights.synthetic for a in s.assets
                ),
            }
            for s in plan.scenes
        ],
        "audio": {
            "voice": plan.voice,
            "speed": plan.speed,
            "ducking": True,
            "licensed_music_required": True,
        },
        "branding": "Social SLAX",
        "publish_enabled": False,
    }
