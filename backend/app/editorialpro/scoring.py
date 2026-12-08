"""Editorial heuristics, not audience measurements or predictions."""

import re
import unicodedata
from datetime import datetime, timezone


def norm(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", text.lower())
        if not unicodedata.combining(c)
    )


def matches(text, config, query=""):
    text = norm(text)
    excluded = any(norm(k) in text for k in config.get("exclusions", []))
    terms = [query] if query else config["keywords"] + config.get("related", [])
    return not excluded and any(norm(k) in text for k in terms)


def trend_score(meta, config, recurrence=1):
    names = config["weights"]
    components = {k: None for k in names}
    reasons = {k: "Dados não disponíveis" for k in names}
    if meta.get("origin") == "youtube_api":
        return {
            "score": None,
            "coverage": 0,
            "components": components,
            "weights": names,
            "engine": "blocked-derived-youtube",
            "explanation": "Metadados oficiais exibidos separadamente. Pontuação derivada de dados YouTube bloqueada até autorização aplicável e homologação de políticas.",
            "metrics": meta.get("metrics", {}),
            "prediction": False,
        }
    text = norm(meta.get("title", "") + " " + meta.get("excerpt", ""))
    terms = config["keywords"] + config.get("related", [])
    hits = sum(norm(t) in text for t in terms)
    components["relevance"] = round(100 * hits / max(1, len(terms)))
    reasons["relevance"] = (
        "Correspondência lexical de termos; não é embedding semântico"
    )
    try:
        d = datetime.fromisoformat(meta["published_at"].replace("Z", "+00:00"))
        if not d.tzinfo:
            raise ValueError()
        age = (datetime.now(timezone.utc) - d).total_seconds() / 3600
        if age >= 0:
            components["recency"] = round(max(0, 100 * (1 - age / 168)))
            reasons["recency"] = "Idade em horas, decaimento linear em sete dias"
    except (KeyError, ValueError, TypeError):
        pass
    components["recurrence"] = min(100, 20 * recurrence)
    reasons["recurrence"] = (
        "Grupos editoriais distintos encontrados no conjunto; não audiência"
    )
    available = sum(names[k] for k, v in components.items() if v is not None)
    score = (
        round(
            sum(components[k] * names[k] for k in names if components[k] is not None)
            / available,
            1,
        )
        if available
        else None
    )
    return {
        "score": score,
        "coverage": round(available / sum(names.values()), 3),
        "components": components,
        "weights": names,
        "reasons": reasons,
        "engine": "lexical-editorial-v1",
        "prediction": False,
        "explanation": "Prioridade editorial relativa aos componentes disponíveis. Ausência de dados não é zero. Crescimento, engajamento, interesse, credibilidade e originalidade não foram presumidos.",
    }


def clip_score(segments, target):
    text = " ".join(s["text"] for s in segments)
    duration = segments[-1]["end"] - segments[0]["start"]
    complete = bool(re.search(r'[.!?…]["\x27”’]?$', text.strip()))
    components = {
        "opening": min(100, len(segments[0]["text"].split()) * 8),
        "context": 100 if complete else 35,
        "duration_fit": round(max(0, 100 * (1 - abs(duration - target) / target))),
        "visual_impact": None,
        "audio_quality": None,
        "retention": None,
        "independence": None,
        "originality": None,
        "editorial_safety": None,
    }
    values = [v for v in components.values() if v is not None]
    return {
        "score": round(sum(values) / len(values), 1),
        "components": components,
        "engine": "transcript-heuristic-v1",
        "coverage": len(values) / len(components),
        "target_seconds": target,
        "reasons": {
            "opening": "Proxy lexical: palavras da primeira unidade × 8, limitado a 100; não mede força real do gancho.",
            "context": "Pontuação final de frase é um sinal estrutural; contexto semântico precisa de revisão humana.",
            "duration_fit": "Proximidade da duração do trecho à duração-alvo.",
            "visual_impact": "Não avaliado semanticamente.",
            "audio_quality": "Indisponível nesta proposta baseada apenas em transcrição.",
            "retention": "Sem dados reais de retenção; nenhuma previsão foi feita.",
            "independence": "Independência semântica não confirmada automaticamente.",
            "originality": "Originalidade não comprovada pelo algoritmo.",
            "editorial_safety": "Exige revisão humana de fatos, contexto e direitos.",
        },
        "sentence_boundary": complete,
        "prediction": False,
        "warning": "Heurística de transcrição fornecida; requer revisão contextual. Não avalia veracidade, semântica multimodal ou viralização.",
    }
