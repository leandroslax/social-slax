import uuid
import json
import pytest
import httpx
from test_accounts18 import accounts as accounts  # noqa: F401
from sqlalchemy import select
from app.models import Brief, User, Audit
from app.db import SessionLocal
from app.config import settings
from app.editorchat import provider


def start(c, **kwargs):
    r = c.post("/api/editor-chat/conversations", json=kwargs)
    assert r.status_code == 201, r.text
    return r.json()


def send(c, chat, text, **kwargs):
    return c.post(
        "/api/editor-chat/conversations/" + chat["id"] + "/messages",
        json={
            "key": str(uuid.uuid4()),
            "version": chat["version"],
            "text": text,
            **kwargs,
        },
    )


def test_local_proposal_review_and_versions(admin):
    chat = start(admin, title="Texto original", body="Primeira frase. Segunda frase.")
    r = send(admin, chat, "título: Um novo título")
    assert r.status_code == 200
    r = r.json()
    turn = r["turns"][-1]
    assert (
        r["content"]["title"] == "Texto original"
        and turn["proposal"]["body"] == chat["content"]["body"]
    )
    path = (
        "/api/editor-chat/conversations/"
        + r["id"]
        + "/proposals/"
        + turn["id"]
        + "/apply"
    )
    assert (
        admin.post(path, json={"version": r["version"], "confirmed": False}).status_code
        == 422
    )
    applied = admin.post(path, json={"version": r["version"], "confirmed": True})
    assert applied.status_code == 200
    applied = applied.json()
    assert (
        applied["content"]["title"] == "Um novo título"
        and applied["turns"][0]["applied"]
    )
    assert (
        admin.post(path, json={"version": 1, "confirmed": True}).json()["version"]
        == applied["version"]
    )
    second = send(admin, applied, 'substitua "Segunda" por "Outra"').json()
    assert second["turns"][-1]["proposal"]["title"] == "Um novo título"
    assert second["turns"][-1]["proposal"]["body"] == "Primeira frase. Outra frase."


def test_brief_returns_to_draft_without_changing_sources(admin):
    b = admin.post(
        "/api/briefs",
        json={
            "title": "Pauta de teste",
            "summary": "Texto da fonte.",
            "category": "Tecnologia",
            "sources": ["https://example.com"],
            "risk": "low",
        },
    ).json()
    with SessionLocal() as db:
        row = db.get(Brief, b["id"])
        row.status = "approved"
        row.verification_notes = "Revisão anterior"
        db.commit()
    chat = start(admin, brief_id=b["id"])
    answer = send(admin, chat, "título: Pauta revisada").json()
    t = answer["turns"][-1]
    assert (
        admin.post(
            f"/api/editor-chat/conversations/{chat['id']}/proposals/{t['id']}/apply",
            json={"version": answer["version"], "confirmed": True},
        ).status_code
        == 200
    )
    with SessionLocal() as db:
        row = db.get(Brief, b["id"])
        assert (
            row.status == "draft"
            and row.version == b["version"] + 1
            and row.sources == b["sources"]
        )
        assert row.reviewed_by is None and row.verification_notes == ""


def test_stale_brief_and_chat_rejected(admin):
    b = admin.post(
        "/api/briefs",
        json={
            "title": "Pauta original",
            "summary": "Original.",
            "category": "Geral",
            "sources": [],
            "risk": "low",
        },
    ).json()
    chat = start(admin, brief_id=b["id"])
    r = send(admin, chat, "título: Nova proposta").json()
    assert send(admin, chat, "título: Outra proposta").status_code == 409
    with SessionLocal() as db:
        row = db.get(Brief, b["id"])
        row.version += 1
        row.summary = "Alteração legítima mais recente."
        db.commit()
    t = r["turns"][-1]
    assert (
        admin.post(
            f"/api/editor-chat/conversations/{chat['id']}/proposals/{t['id']}/apply",
            json={"version": r["version"], "confirmed": True},
        ).status_code
        == 409
    )
    assert send(admin, r, "texto: Sobrescrever").status_code == 409


def test_unknown_requests_are_not_fake_ai(admin):
    chat = start(admin)
    r = send(admin, chat, "Deixe mais direto e reduza para 30 segundos").json()
    assert r["turns"][-1]["proposal"] is None
    assert "sem IA" in r["turns"][-1]["reply"]
    assert send(admin, r, "Reescreva", engine="qwen").status_code == 409


def test_idempotency_and_csrf(admin):
    chat = start(admin)
    data = {"key": str(uuid.uuid4()), "version": 1, "text": "título: Proposta repetida"}
    url = "/api/editor-chat/conversations/" + chat["id"] + "/messages"
    a = admin.post(url, json=data).json()
    b = admin.post(url, json=data).json()
    assert len(a["turns"]) == len(b["turns"]) == 1
    assert (
        admin.post(url, json={**data, "text": "título: Outra proposta"}).status_code
        == 409
    )
    assert (
        admin.post(
            url,
            json={**data, "key": str(uuid.uuid4())},
            headers={"Origin": "https://bad.invalid"},
        ).status_code
        == 403
    )
    admin.cookies.clear()
    assert admin.get("/api/editor-chat/conversations").status_code == 401


def test_manual_revision_audit_and_reader_denied(admin):
    chat = start(admin, body="Original")
    r = send(admin, chat, "Alterar somente texto", manual_body="Texto manual").json()
    assert r["turns"][-1]["proposal"]["title"] == chat["content"]["title"]
    with SessionLocal() as db:
        assert db.scalar(select(Audit).where(Audit.action == "editor_chat.message"))
        row = db.scalar(select(User))
        row.role = "viewer"
        db.commit()
    assert admin.get("/api/editor-chat/conversations").status_code == 200
    assert send(admin, r, "texto: Novo").status_code == 403


def test_ids_outside_workspace_missing(admin):
    assert (
        admin.get("/api/editor-chat/conversations/" + str(uuid.uuid4())).status_code
        == 404
    )
    assert (
        admin.post(
            "/api/editor-chat/conversations", json={"brief_id": str(uuid.uuid4())}
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("title", "Título com número 987654"),
        ("body", '"Uma citação inventada"'),
        ("body", "Veja https://unknown.invalid/fake"),
    ],
)
def test_qwen_rejects_unsupported_facts(admin, monkeypatch, field, value):
    from app import security

    monkeypatch.setattr(settings(), "editor_chat_qwen_authorized", True)

    def handler(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "existing-qwen"}]})
        answer = {
            "reply": "Proposta editorial",
            "title": "Título original",
            "body": "Texto original.",
        }
        answer[field] = value
        return httpx.Response(
            200, json={"choices": [{"message": {"content": json.dumps(answer)}}]}
        )

    monkeypatch.setattr(
        provider,
        "client",
        lambda: httpx.Client(
            transport=httpx.MockTransport(handler), base_url="http://qwen.local"
        ),
    )
    chat = start(admin, title="Título original", body="Texto original.")
    r = send(admin, chat, "Proponha uma revisão", engine="qwen")
    assert r.status_code == 503
    assert (
        len(admin.get("/api/editor-chat/conversations/" + chat["id"]).json()["turns"])
        == 0
    )
    assert security.cache.get("radar:qwen-lock") is None


def test_qwen_valid_contract_and_lock(admin, monkeypatch):
    monkeypatch.setattr(settings(), "editor_chat_qwen_authorized", True)

    def handler(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "existing-qwen"}]})
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "reply": "Proposta para revisão.",
                                    "title": "Título revisado",
                                    "body": "Texto original.",
                                }
                            )
                        }
                    }
                ],
                "usage": {"prompt_tokens": 50, "completion_tokens": 20},
            },
        )

    monkeypatch.setattr(
        provider,
        "client",
        lambda: httpx.Client(
            transport=httpx.MockTransport(handler), base_url="http://qwen.local"
        ),
    )
    chat = start(admin, title="Título original", body="Texto original.")
    r = send(admin, chat, "Altere apenas o título", engine="qwen")
    assert r.status_code == 200, r.text
    assert r.json()["turns"][-1]["metrics"]["prompt_tokens"] == 50
    from app import security

    security.cache.set("radar:qwen-lock", "other", ex=30)
    assert send(admin, r.json(), "Altere título", engine="qwen").status_code == 409


def test_real_workspace_databases_hide_conversations(accounts):  # noqa: F811
    a, b, *_ = accounts
    chat = start(a, title="Conversa privada do proprietário", body="Texto privado.")
    assert b.get("/api/editor-chat/conversations").json() == []
    assert b.get("/api/editor-chat/conversations/" + chat["id"]).status_code == 404
    assert (
        b.post(
            "/api/editor-chat/conversations/" + chat["id"] + "/messages",
            json={"key": str(uuid.uuid4()), "version": 1, "text": "texto: indevido"},
        ).status_code
        == 404
    )
    assert a.get("/api/editor-chat/conversations/" + chat["id"]).status_code == 200


def test_unavailable_global_lock_prevents_inference(admin, monkeypatch):
    monkeypatch.setattr(settings(), "editor_chat_qwen_authorized", True)

    class BrokenCache:
        def set(self, *args, **kwargs):
            raise ConnectionError("synthetic Redis failure")

    monkeypatch.setattr(provider, "shared_cache", lambda: BrokenCache())
    chat = start(admin)
    assert send(admin, chat, "Reescreva", engine="qwen").status_code == 503


def test_qwen_partial_fields_preserve_original(admin, monkeypatch):
    monkeypatch.setattr(settings(), "editor_chat_qwen_authorized", True)

    def handler(req):
        if req.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "existing-qwen"}]})
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "reply": "Proposta de título, sem aplicação.",
                                    "title": "Título mais direto",
                                    "body": None,
                                }
                            )
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(
        provider,
        "client",
        lambda: httpx.Client(
            transport=httpx.MockTransport(handler), base_url="http://qwen.local"
        ),
    )
    chat = start(
        admin,
        title="Título original",
        body="Corpo que precisa permanecer exatamente igual.",
    )
    r = send(admin, chat, "Altere apenas título", engine="qwen")
    assert r.status_code == 200, r.text
    assert r.json()["turns"][-1]["proposal"]["body"] == chat["content"]["body"]
