"""Phase 4.5 — three local video models (no external API).

They produce an explicit render plan for the existing FFmpeg renderer:
vertical 9:16, 1080x1920, 15/20/30 s, with hook/development/closing.
"""

from dataclasses import dataclass

from .errors import ProductionError


@dataclass(frozen=True)
class Template45:
    name: str
    label: str
    description: str
    max_card_seconds: float
    accent: str
    hook_share: float


TEMPLATES = {
    "fast_news": Template45(
        "fast_news",
        "Notícia rápida",
        "Fato central em 15 s, ritmo direto e uma fonte.",
        2.5,
        "0xB5E481",
        0.22,
    ),
    "curiosity": Template45(
        "curiosity",
        "Curiosidade informativa",
        "Pergunta de abertura, contexto curto e fechamento com ressalva.",
        3.5,
        "0xE8B86D",
        0.25,
    ),
    "trend_summary": Template45(
        "trend_summary",
        "Resumo de tendência",
        "O que está crescendo, por que importa e o que ainda não se sabe.",
        4.0,
        "0x8AA9FF",
        0.20,
    ),
}

DURATIONS = (15, 20, 30)


def get(name):
    try:
        return TEMPLATES[name]
    except KeyError:
        raise ProductionError("unknown_local_video_template") from None


def catalog():
    return [
        {
            "name": item.name,
            "label": item.label,
            "description": item.description,
            "max_card_seconds": item.max_card_seconds,
            "accent": item.accent,
            "durations": list(DURATIONS),
            "width": 1080,
            "height": 1920,
            "aspect": "9:16",
        }
        for item in TEMPLATES.values()
    ]


def _sentences(text):
    parts = [part.strip() for part in str(text).replace("\n", " ").split(".")]
    return [part + "." for part in parts if part]


def plan(name, title, narration, duration=15):
    if duration not in DURATIONS:
        raise ProductionError("invalid_local_video_duration")
    template = get(name)
    sentences = _sentences(narration) or [str(narration).strip()]
    if not sentences or not sentences[0]:
        raise ProductionError("empty_local_video_script")
    hook_count = max(1, round(len(sentences) * template.hook_share))
    closing_count = max(1, round(len(sentences) * 0.2)) if len(sentences) > 2 else 0
    body_end = max(hook_count, len(sentences) - closing_count)
    groups = [
        ("hook", sentences[:hook_count]),
        ("development", sentences[hook_count:body_end]),
        ("closing", sentences[body_end:]),
    ]
    scenes = []
    for role, group in groups:
        if not group:
            continue
        text = " ".join(group).strip()
        if not text:
            continue
        scenes.append({"role": role, "text": text})
    if not scenes:
        raise ProductionError("empty_local_video_script")
    weights = {"hook": 0.25, "development": 0.55, "closing": 0.20}
    total = sum(weights[scene["role"]] for scene in scenes)
    elapsed = 0.0
    for index, scene in enumerate(scenes):
        if index == len(scenes) - 1:
            seconds = round(duration - elapsed, 3)
        else:
            seconds = round(duration * weights[scene["role"]] / total, 3)
            elapsed += seconds
        scene["seconds"] = max(0.5, seconds)
        scene["max_card_seconds"] = template.max_card_seconds
    return {
        "template": template.name,
        "label": template.label,
        "title": title,
        "duration": duration,
        "width": 1080,
        "height": 1920,
        "aspect": "9:16",
        "accent": template.accent,
        "scenes": scenes,
        "human_approval_required": True,
        "publish_enabled": False,
    }
