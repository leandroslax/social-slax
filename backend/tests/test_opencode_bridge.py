import importlib.util
from pathlib import Path
import pytest

p = Path(__file__).resolve().parents[2] / "deploy/opencode_editor_bridge.py"
s = importlib.util.spec_from_file_location("editor_bridge", p)
bridge = importlib.util.module_from_spec(s)
s.loader.exec_module(bridge)


def test_bridge_rejects_unapproved_models_tools_and_large_context():
    allowed = {
        "prompt": "Texto sintético.",
        "model": {"providerID": "openai", "id": "gpt-5.6-sol"},
    }
    assert bridge.checked_payload(allowed) == allowed
    for data in [
        {**allowed, "tools": ["shell"]},
        {**allowed, "model": {"providerID": "qwen", "id": "other"}},
        {**allowed, "prompt": "x" * 8001},
        {**allowed, "model": None},
    ]:
        with pytest.raises(ValueError):
            bridge.checked_payload(data)
