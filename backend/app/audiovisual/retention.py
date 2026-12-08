"""Explainable structural checks; never a prediction of reach/viral performance."""

import re
from collections import Counter


def analyze(plan):
    texts = [s.narration for s in plan.scenes]
    tokens = [re.findall(r"\w+", text.lower()) for text in texts]
    counts = [len(t) for t in tokens]
    total = sum(counts)
    seconds = plan.duration_seconds
    longest = max(counts, default=0)
    repeated = len(tokens) - len({tuple(t) for t in tokens})
    frequent = [
        w
        for w, n in Counter(w for t in tokens for w in t if len(w) > 4).items()
        if n > max(4, len(tokens))
    ]
    rates = [n / (s.end - s.start) for n, s in zip(counts, plan.scenes)]
    opening = " ".join(texts[:2])
    signals = [
        (
            "hook",
            plan.scenes[0].end <= 3 and 2 <= counts[0] <= 9,
            f"{counts[0]} palavras em {plan.scenes[0].end:g}s",
        ),
        (
            "clarity",
            len(set(re.findall(r"\w+", opening.lower()))) >= 8,
            "Vocabulário inicial; clareza semântica requer revisão",
        ),
        (
            "pace",
            all(0.8 <= r <= 3.5 for r in rates),
            "Palavras por segundo por cena: " + ", ".join(f"{r:.1f}" for r in rates),
        ),
        ("text_density", longest <= 30, f"Maior cena: {longest} palavras"),
        (
            "duration",
            abs(total / 2.5 - seconds) <= seconds * 0.4,
            f"Estimativa a 150 palavras/min: {total / 2.5:.1f}s; não mede TTS",
        ),
        (
            "distribution",
            len(plan.scenes) >= 3 and all(n > 1 for n in counts),
            "Informação distribuída em cenas não vazias",
        ),
        (
            "repetition",
            not repeated and not frequent,
            f"{repeated} cenas idênticas; {len(frequent)} termos muito repetidos",
        ),
        (
            "transitions",
            all(s.transition in ("cut", "crossfade") for s in plan.scenes),
            "Transições previstas; sem avaliação audiovisual real",
        ),
        (
            "closing",
            plan.scenes[-1].role == "closing" and counts[-1] >= 4,
            "Encerramento estrutural presente",
        ),
        (
            "platform",
            plan.platform in ("instagram", "tiktok", "youtube_shorts")
            and 15 <= seconds <= 60,
            "Formato planejado vertical de 15–60 segundos",
        ),
    ]
    return {
        "score": sum(10 for _, passed, _ in signals if passed),
        "maximum": 100,
        "kind": "structural_heuristic",
        "signals": [
            {
                "id": key,
                "passed": bool(passed),
                "points": 10 if passed else 0,
                "explanation": detail,
            }
            for key, passed, detail in signals
        ],
        "estimated_speech_seconds": round(total / 2.5, 1),
        "word_count": total,
        "disclaimer": "Não prevê viralização, audiência ou retenção real; não altera fatos.",
        "facts_modified": False,
    }
