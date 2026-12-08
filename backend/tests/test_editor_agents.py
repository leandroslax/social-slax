import uuid
import json
import httpx
from sqlalchemy import select
from app.config import settings
from app.editorchat import provider
from app.editorchat.models import Turn
from app.db import SessionLocal


def test_specialist_agents_call_provider_and_cannot_apply_reports(admin, monkeypatch):
    monkeypatch.setattr(settings(), "editor_chat_qwen_authorized", True)
    calls = []

    def transport(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "existing-local-model"}]})
        calls.append(json.loads(req.content))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "reply": "Relatório ou proposta para revisão.",
                                    "title": None,
                                    "body": "Texto fornecido pela equipe para revisão editorial.",
                                }
                            )
                        }
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 10},
            },
        )

    monkeypatch.setattr(
        provider,
        "client",
        lambda: httpx.Client(
            transport=httpx.MockTransport(transport), base_url="http://qwen.local"
        ),
    )
    c = admin.post(
        "/api/editor-chat/conversations",
        json={
            "title": "Exemplo da equipe editorial",
            "body": "Texto fornecido pela equipe para revisão editorial.",
        },
    ).json()
    base = "/api/editor-chat/conversations/" + c["id"]
    run = str(uuid.uuid4())
    for role in ["selection", "evidence", "script", "quality"]:
        payload = {
            "role": role,
            "run_key": run,
            "version": c["version"],
            "focus": "Revisar o texto fornecido.",
        }
        r = admin.post(base + "/agent-steps", json=payload)
        assert r.status_code == 200, (role,len(calls),r.text)
        c = r.json()
        turn = c["turns"][-1]
        assert (
            turn["metrics"]["agent_role"] == role and turn["metrics"]["real_inference"]
        )
        assert (turn["proposal"] is not None) == (role == "script")
        assert len(
            admin.post(base + "/agent-steps", json=payload).json()["turns"]
        ) == len(c["turns"])
        if role != "script":
            assert (
                admin.post(
                    base + "/proposals/" + turn["id"] + "/apply",
                    json={"version": c["version"], "confirmed": True},
                ).status_code
                == 404
            )
    assert (
        len(calls) == 4
        and len(c["turns"]) == 4
        and c["content"]["body"]
        == "Texto fornecido pela equipe para revisão editorial."
    )
    assert (
        admin.post(
            base + "/agent-steps",
            json={"role": "publish", "run_key": run, "version": c["version"]},
        ).status_code
        == 422
    )
    with SessionLocal() as db:
        assert all(not t.applied for t in db.scalars(select(Turn)))


def test_agents_require_authorization_and_keep_external_gates_closed(admin):
    c = admin.post(
        "/api/editor-chat/conversations", json={"title": "Exemplo sem autorização"}
    ).json()
    assert (
        admin.post(
            "/api/editor-chat/conversations/" + c["id"] + "/agent-steps",
            json={
                "role": "script",
                "run_key": str(uuid.uuid4()),
                "version": c["version"],
            },
        ).status_code
        == 409
    )
    state = admin.get("/api/editor-chat/agents").json()
    assert (
        not state["openai_enabled"]
        and not state["paid_enabled"]
        and not state["publication_enabled"]
    )
