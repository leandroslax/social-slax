"""Phase 4.5: three local video models produce valid vertical plans."""

import pytest

from app.production35 import templates45


def test_catalog_has_three_models():
    names = {item["name"] for item in templates45.catalog()}
    assert names == {"fast_news", "curiosity", "trend_summary"}


@pytest.mark.parametrize("name", ["fast_news", "curiosity", "trend_summary"])
@pytest.mark.parametrize("duration", [15, 20, 30])
def test_plan_is_vertical_and_covers_duration(name, duration):
    narration = (
        "A Defesa Civil confirmou a interdição da ponte nesta manhã. "
        "O trânsito foi desviado para a rota alternativa. "
        "Ainda não há previsão de liberação."
    )
    plan = templates45.plan(name, "Teste sintético", narration, duration)
    assert plan["width"] == 1080 and plan["height"] == 1920
    assert plan["aspect"] == "9:16"
    assert plan["duration"] == duration
    assert plan["human_approval_required"] is True
    assert plan["publish_enabled"] is False
    scenes = plan["scenes"]
    assert scenes and scenes[0]["role"] == "hook"
    assert abs(sum(scene["seconds"] for scene in scenes) - duration) < 0.01
    assert all(scene["text"].strip() for scene in scenes)


def test_invalid_template_and_duration():
    with pytest.raises(Exception):
        templates45.plan("unknown", "t", "texto.", 15)
    with pytest.raises(Exception):
        templates45.plan("fast_news", "t", "texto.", 45)
