"""Configurable planning presets. No generated facts or media."""

TOPICS = {
    "politics": (
        "Política",
        "contextualizar decisão, impacto e limites das evidências",
    ),
    "football": (
        "Futebol",
        "situar partida, resultado ou contexto esportivo documentado",
    ),
    "skate": ("Skate", "valorizar modalidade, manobra ou evento descrito na fonte"),
    "sports": ("Esportes", "explicar desempenho e contexto sem inventar estatísticas"),
    "technology": ("Tecnologia", "explicar novidade, aplicação e limitações"),
    "science": ("Ciência", "distinguir achado, método e incerteza"),
    "economy": ("Economia", "atribuir indicadores à fonte, período e unidade"),
    "entertainment": (
        "Entretenimento",
        "situar evento e contexto cultural sem sensacionalismo",
    ),
    "general": ("Notícias gerais", "apresentar fato central, contexto e fonte"),
}
STYLES = {
    "journalistic": {
        "label": "Jornalístico",
        "narrative": "Objetiva, profissional e atribuída às fontes",
        "scene_count": 6,
        "pace": "balanced",
        "movement": "pan_left",
        "transition": "cut",
        "captions": "fade",
        "voice": "Entonação informativa, sem dramatizar fatos",
    },
    "dynamic": {
        "label": "Dinâmico",
        "narrative": "Frases curtas e linguagem clara",
        "scene_count": 8,
        "pace": "fast",
        "movement": "zoom_in",
        "transition": "cut",
        "captions": "highlight",
        "voice": "Ritmo ágil, preservando inteligibilidade",
    },
    "cinematic": {
        "label": "Cinematográfico",
        "narrative": "Contexto envolvente com fidelidade factual",
        "scene_count": 6,
        "pace": "measured",
        "movement": "pan_right",
        "transition": "crossfade",
        "captions": "fade",
        "voice": "Pausas planejadas, sem transformar hipótese em certeza",
    },
}


def resolve(topic="general", style="journalistic", scene_count=None):
    if topic not in TOPICS or style not in STYLES:
        raise ValueError("unknown_template")
    if scene_count is not None and not 3 <= scene_count <= 12:
        raise ValueError("invalid_scene_count")
    label, focus = TOPICS[topic]
    result = {
        "id": topic,
        "topic": label,
        "style": style,
        "revision": 1,
        "suggested_duration": 45,
        "hook": "Apresentar o fato central atribuído à fonte em até três segundos",
        "structure": [
            "gancho factual",
            "contexto e evidências",
            "limites e encerramento",
        ],
        "visual_description": focus,
        "closing": "Encerrar com contexto ou orientação para consultar a fonte, sem inventar fatos",
        **STYLES[style],
    }
    if scene_count is not None:
        result["scene_count"] = scene_count
    return result


def catalog():
    return {
        "topics": [{"id": k, "label": v[0]} for k, v in TOPICS.items()],
        "styles": [{"id": k, "label": v["label"]} for k, v in STYLES.items()],
        "presets": [resolve(topic, style) for topic in TOPICS for style in STYLES],
        "configuration_scope": "immutable_plan_revision",
        "real_generation": False,
    }
