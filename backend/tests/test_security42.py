"""Phase 4.2 security matrix: CSRF, RBAC, environment guards and no credential leak."""

from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.models import User
from test_social40 import enabled, connect  # noqa: F401
from test_videoapi39 import payload as video_payload


def test_origin_and_csrf_are_required_for_writes(admin):
    admin.headers.pop("X-Slax-Request", None)
    assert admin.post("/api/social/publications", json={}).status_code == 403
    admin.headers["X-Slax-Request"] = "1"
    admin.headers["Origin"] = "https://evil.invalid"
    assert admin.post("/api/social/publications", json={}).status_code == 403


def test_non_json_body_is_rejected(admin):
    response = admin.post(
        "/api/social/publications",
        content=b"{}",
        headers={"Content-Type": "text/plain"},
    )
    assert response.status_code == 415


def test_anonymous_requests_are_rejected(client):
    assert client.get("/api/social/connections").status_code == 401
    assert client.get("/api/editorial41/overview").status_code == 401
    assert client.get("/api/videoapi/status").status_code == 401


def test_viewer_is_blocked_on_new_write_endpoints(admin):
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert admin.post("/api/videoapi/generations", json={}).status_code == 403
    assert admin.post("/api/social/publications", json={}).status_code == 403
    assert admin.post("/api/automation37/runs", json={}).status_code == 403
    assert admin.get("/api/editorial41/pipeline/any").status_code == 403


def test_connection_payload_never_exposes_token(enabled):  # noqa: F811
    connect(enabled)
    body = enabled.get("/api/social/connections").text
    assert "mock-token-" not in body
    assert "token_ciphertext" not in body
    payload = enabled.get("/api/social/connections").json()
    for item in payload["connections"]:
        assert "token" not in item and "ciphertext" not in item


def test_production_disables_simulated_surfaces(enabled, monkeypatch):  # noqa: F811
    monkeypatch.setattr(settings(), "environment", "production")
    monkeypatch.setattr(settings(), "videoapi_enabled", True)
    assert enabled.post("/api/videoapi/generations", json=video_payload()).status_code == 409
    assert enabled.post("/api/social/connections/instagram/begin", json={}).status_code in (403, 409)


def test_audit_records_sensitive_actions(enabled):  # noqa: F811
    connect(enabled)
    from app.models import Audit

    with SessionLocal() as db:
        actions = {row.action for row in db.scalars(select(Audit))}
    assert "social.connection_started" in actions
    assert "social.connected" in actions
