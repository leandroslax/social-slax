"""Phase 4.3 end-to-end editorial flow, fully simulated.

Covers: verified sources -> pauta -> script -> human approval -> render ->
video approval -> social connection -> publication -> receipt, plus duplicate
prevention and rights blocking. No network, no paid provider, no real publish.
"""

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.models import Audit, User
from app.production35.models import DemoJob35, ScriptVersion35
from app.automation37 import service as flow
from app.automation37.gates import video_binding
from app.social.models import SocialPublication
from test_automation37 import enabled as auto_env, prepare_video  # noqa: F401
from test_social40 import connect, publication


@pytest.fixture
def social_settings(monkeypatch, tmp_path):
    keyfile = tmp_path / "social_keys"
    keyfile.write_bytes(Fernet.generate_key())
    keyfile.chmod(0o600)
    monkeypatch.setattr(settings(), "social_enabled", True)
    monkeypatch.setattr(settings(), "social_vault_key_file", str(keyfile))


def test_full_flow_is_simulated_and_traceable(auto_env, social_settings, monkeypatch):  # noqa: F811
    identifier, jobid = prepare_video(auto_env, monkeypatch)
    with SessionLocal() as db:
        run = db.get(flow.Run37, identifier)
        script = db.get(ScriptVersion35, run.script_id)
        job = db.get(DemoJob35, jobid)
        user = db.get(User, run.actor_id)
        flow.decide(
            db,
            user,
            script,
            "video",
            "approve",
            video_binding(db, script, job),
            "Aprovação sintética de vídeo para o teste ponta a ponta.",
            job,
        )

    connect(auto_env, "instagram")
    created = auto_env.post(
        "/api/social/publications",
        json=publication("e2e43-flow", "instagram"),
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["published"] is False and body["real"] is False

    dispatched = auto_env.post(
        f"/api/social/publications/{body['id']}/dispatch", json={}
    ).json()
    assert dispatched["state"] == "simulated_published"
    assert dispatched["receipt"]["mode"] == "mock"
    assert dispatched["receipt"]["real"] is False
    assert dispatched["paid_calls"] == 0

    duplicate = auto_env.post(
        "/api/social/publications",
        json=publication("e2e43-flow", "instagram"),
    ).json()
    assert duplicate["id"] == body["id"]
    with SessionLocal() as db:
        assert len(list(db.scalars(select(SocialPublication)))) == 1

    third = auto_env.post(
        "/api/social/publications",
        json=publication("e2e43-third", "instagram", rights="third_party"),
    )
    assert third.status_code == 409
    assert third.json()["detail"] == "third_party_rights_blocked"

    pipe = auto_env.get(f"/api/editorial41/pipeline/{identifier}").json()
    states = {step["key"]: step["state"] for step in pipe["steps"]}
    assert states["approve_script"] == "done"
    assert states["approve_video"] == "done"
    assert pipe["published"] is False

    with SessionLocal() as db:
        actions = {row.action for row in db.scalars(select(Audit))}
    assert {
        "social.connection_started",
        "social.connected",
        "social.publication_created",
        "social.publication_dispatched",
    } <= actions


def test_real_publish_never_enabled_in_payloads(auto_env, social_settings):  # noqa: F811
    connect(auto_env, "instagram")
    status = auto_env.get("/api/social/status").json()
    assert status["real_publish_enabled"] is False
    assert status["oauth_mode"] == "mock"
    listing = auto_env.get("/api/social/connections").json()
    assert all(item["real_publish_enabled"] is False for item in listing["connections"])
