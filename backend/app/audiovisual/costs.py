"""Scenario arithmetic only. No assumed vendor prices and no live billing calls."""

from ..config import settings


def scenarios(duration=45):
    config = settings()
    # Explicit manual rates, USD micro-units, never advertised as verified prices.
    rates = {
        "script": config.av_script_micro_usd,
        "image": config.av_image_micro_usd,
        "video_second": config.av_video_second_micro_usd,
        "voice_minute": config.av_voice_minute_micro_usd,
    }

    def total(quantities):
        if any(rates[k] is None for k in quantities):
            return None
        return round(sum(rates[k] * v for k, v in quantities.items()))

    cases = [
        (
            "economic",
            {},
            "Infraestrutura existente + recursos próprios/gratuitos; custo marginal de API zero, custo da EC2 não calculado.",
        ),
        (
            "hybrid",
            {"script": 1, "image": 6, "voice_minute": duration / 60},
            "Hipótese: um roteiro, seis imagens e narração; composição local.",
        ),
        (
            "premium",
            {"script": 1, "video_second": duration, "voice_minute": duration / 60},
            "Hipótese: um roteiro, clipes totalizando a duração e narração; composição local.",
        ),
    ]
    return [
        {
            "mode": name,
            "duration_seconds": duration,
            "estimated_micro_usd": total(units),
            "currency": "USD",
            "rates_verified": False,
            "assumptions": notes,
            "units": units,
            "status": "scenario_only",
            "actual_billed_micro_usd": 0,
        }
        for name, units, notes in cases
    ]
