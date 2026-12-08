import json
import httpx
import pytest
from fastapi import HTTPException
from app.editorchat import opencode
from app.config import settings


def test_opencode_disabled_without_network(monkeypatch):
    def unexpected(req):
        pytest.fail("Disabled adapter must never call network")

    with pytest.raises(HTTPException) as e:
        opencode.generate("Teste de contrato.", httpx.MockTransport(unexpected))
    assert e.value.status_code == 409


def test_stateless_opencode_contract_and_auth_failures(monkeypatch):
    monkeypatch.setattr(settings(), "editor_opencode_authorized", True)
    monkeypatch.setattr(
        settings(), "editor_opencode_socket", "/run/opencode/editor.sock"
    )
    monkeypatch.setattr(settings(), "editor_opencode_model", "synthetic-model")

    def handler(req):
        assert req.url.path == "/api/experimental/generate/text"
        body = json.loads(req.content)
        assert body == {
            "prompt": "Conteúdo sintético de teste.",
            "model": {"providerID": "openai", "id": "synthetic-model"},
        }
        assert "authorization" not in req.headers
        return httpx.Response(
            200, json={"data": {"text": "Resposta sintética; contrato simulado."}}
        )

    text, metrics = opencode.generate(
        "Conteúdo sintético de teste.", httpx.MockTransport(handler)
    )
    assert (
        text.startswith("Resposta sintética")
        and not metrics["tokens_reported"]
        and not metrics["external_cost_verified"]
    )
    with pytest.raises(HTTPException) as e:
        opencode.generate("Teste", httpx.MockTransport(lambda r: httpx.Response(401)))
    assert e.value.status_code == 503


def test_opencode_size_and_schema_guards(monkeypatch):
    monkeypatch.setattr(settings(), "editor_opencode_authorized", True)
    monkeypatch.setattr(
        settings(), "editor_opencode_socket", "/run/opencode/editor.sock"
    )
    monkeypatch.setattr(settings(), "editor_opencode_model", "synthetic-model")
    with pytest.raises(HTTPException) as e:
        opencode.generate("x" * 8001)
    assert e.value.status_code == 422
    for response in [{"data": {"text": None}}, {"data": {}}, {}]:
        with pytest.raises(HTTPException) as e:
            opencode.generate(
                "Teste",
                httpx.MockTransport(lambda r: httpx.Response(200, json=response)),
            )
        assert e.value.status_code == 503
