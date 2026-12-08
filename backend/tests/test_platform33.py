from datetime import timedelta
import pytest
from sqlalchemy import select
from app.db import SessionLocal
from app.models import now
from app.config import settings
from app.platform.models import Asset, RightsRecord, MetricSnapshot
from app.platform.service import rights_for
from app.professional.finance import FinanceError
from app.professional.storage import path_for
from app.intelligence.feeds import region_for, category_for, CATEGORIES

PNG = bytes.fromhex("89504e470d0a1a0a") + b"test-proof-is-never-executed"


@pytest.fixture
def media(admin, monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), "pro_media_root", str(tmp_path / "platform"))
    return admin


def external(client, url="https://www.youtube.com/watch/test-video"):
    r = client.post(
        "/api/platform/assets/external",
        json={
            "platform": "youtube",
            "original_url": url,
            "creator": "Synthetic test author",
            "title": "Synthetic test video metadata",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def proof(client):
    r = client.post(
        "/api/platform/assets/upload?kind=proof",
        content=PNG,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def rights(client, identifier, networks=None):
    pid = proof(client)
    r = client.post(
        "/api/platform/assets/" + identifier + "/rights",
        json={
            "holder": "Test rights holder",
            "granted_by": "Test authorized person",
            "granted_at": (now() - timedelta(hours=1)).isoformat(),
            "expires_at": (now() + timedelta(days=1)).isoformat(),
            "networks": networks or ["youtube"],
            "scope": "Synthetic test permission for commercial republication.",
            "confirmation_reference": "Keyword alone is not proof",
            "proof_asset_id": pid,
            "notes": "Unit test data only, not a real rights approval.",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def decision(client, identifier, action):
    return client.post(
        "/api/platform/rights/" + identifier + "/decision",
        json={
            "action": action,
            "evidence_reviewed": action == "validate",
            "notes": "Human test decision with documentary evidence.",
        },
    )


def test_official_connection_status_is_never_fake(media):
    rows = media.get("/api/platform/connections").json()
    assert len(rows) == 5 and all(
        not r["connected"] and not r["connect_enabled"] for r in rows
    )
    assert (
        media.post("/api/platform/connections/youtube/connect", json={}).status_code
        == 409
    )
    assert not media.post(
        "/api/platform/connections/youtube/disconnect", json={}
    ).json()["tokens_stored"]


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/video",
        "https://youtube.com.evil.example/video",
        "https://www.youtube.com/watch?token=secret",
        "https://u:p@www.youtube.com/path",
    ],
)
def test_external_url_validation(media, url):
    assert media.post(
        "/api/platform/assets/external",
        json={
            "platform": "youtube",
            "original_url": url,
            "creator": "Author",
            "title": "Example external metadata",
        },
    ).status_code in (409, 422)


def test_third_party_identity_null_metrics_and_dedup(media):
    identifier = external(media)
    assert external(media) == identifier
    row = media.get("/api/platform/assets").json()[0]
    assert (
        row["origin"] == "third_party"
        and row["label"] == "VÍDEO EXISTENTE — CONTEÚDO DE TERCEIROS"
    )
    assert (
        all(v is None for v in row["metrics"].values())
        and row["views_per_hour"] is None
    )
    assert not row["has_file"] and row["rights_status"] == "pending"
    assert media.get("/api/platform/assets/" + identifier + "/file").status_code == 404


@pytest.mark.parametrize(
    "body", [b"<script>alert(1)</script>", b"MZ-not-a-video", b"", b"PKfakezip"]
)
def test_upload_rejects_non_media_and_cleans_temp(media, body):
    r = media.post(
        "/api/platform/assets/upload",
        content=body,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 422
    from pathlib import Path

    assert not list(Path(settings().pro_media_root).glob("upload-*"))


def test_upload_requires_origin_and_permissions(media):
    assert (
        media.post(
            "/api/platform/assets/upload?kind=proof",
            content=PNG,
            headers={
                "Content-Type": "application/octet-stream",
                "Origin": "https://evil.example",
            },
        ).status_code
        == 403
    )
    media.post(
        "/api/users",
        json={
            "name": "Viewer",
            "email": "viewer33@example.com",
            "password": "test-password-with-length-33",
            "role": "viewer",
        },
    )
    media.post("/api/auth/logout", json={})
    assert (
        media.post(
            "/api/auth/login",
            json={
                "email": "viewer33@example.com",
                "password": "test-password-with-length-33",
            },
        ).status_code
        == 200
    )
    assert (
        media.post(
            "/api/platform/assets/upload?kind=proof",
            content=PNG,
            headers={"Content-Type": "application/octet-stream"},
        ).status_code
        == 403
    )
    assert (
        media.post(
            "/api/platform/assets/external",
            json={
                "platform": "youtube",
                "original_url": "https://www.youtube.com/test",
                "creator": "Test",
                "title": "Test title",
            },
        ).status_code
        == 403
    )


def test_proof_is_private_attachment_and_hash_checked(media):
    identifier = proof(media)
    response = media.get("/api/platform/assets/" + identifier + "/file")
    assert (
        response.status_code == 200
        and "attachment" in response.headers["content-disposition"]
    )
    with SessionLocal() as db:
        item = db.get(Asset, identifier)
        path = path_for(item.filename)
        path.write_bytes(b"changed")
    assert media.get("/api/platform/assets/" + identifier + "/file").status_code == 409


def test_keyword_does_not_validate_rights_and_revocation_is_effective(media):
    identifier = external(media)
    rid = rights(media, identifier)
    assert decision(media, rid, "validate").status_code == 409
    with SessionLocal() as db:
        with pytest.raises(FinanceError):
            rights_for(db, identifier, "youtube")
    assert decision(media, rid, "review").status_code == 200
    assert decision(media, rid, "validate").json()["state"] == "validated"
    with SessionLocal() as db:
        assert rights_for(db, identifier, "youtube").id == rid
        with pytest.raises(FinanceError):
            rights_for(db, identifier, "instagram")
    assert decision(media, rid, "revoke").json()["state"] == "revoked"
    with SessionLocal() as db:
        with pytest.raises(FinanceError):
            rights_for(db, identifier, "youtube")


def test_expired_rights_do_not_authorize_use(media):
    identifier = external(media)
    rid = rights(media, identifier)
    decision(media, rid, "review")
    decision(media, rid, "validate")
    with SessionLocal() as db:
        db.get(RightsRecord, rid).expires_at = now() - timedelta(seconds=1)
        db.commit()
        with pytest.raises(FinanceError):
            rights_for(db, identifier, "youtube")


def test_metrics_growth_uses_two_real_observations_and_marks_manual(media):
    identifier = external(media)
    assert (
        media.post(
            "/api/platform/assets/" + identifier + "/metrics",
            json={
                "views": 200,
                "provenance": "Manually observed on original publication.",
            },
        ).status_code
        == 201
    )
    with SessionLocal() as db:
        first = db.scalar(select(MetricSnapshot))
        first.observed_at = now() - timedelta(hours=2)
        db.commit()
    result = media.post(
        "/api/platform/assets/" + identifier + "/metrics",
        json={
            "views": 600,
            "provenance": "Second manual observation on original publication.",
        },
    ).json()
    assert (
        199 < result["views_per_hour"] < 201
        and result["metric_origin"] == "manual_admin"
    )
    assert result["metrics"]["shares"] is None


def test_publication_workflow_requires_rights_and_never_sends(media):
    identifier = external(media)
    r = media.post(
        "/api/platform/publications",
        json={
            "asset_id": identifier,
            "platform": "youtube",
            "title": "Editorial title",
            "caption": "Caption manually reviewed.",
            "credits": "Test author",
            "sources": ["https://www.example.com/source"],
        },
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    path = "/api/platform/publications/" + pid + "/action"
    assert (
        media.post(path, json={"action": "submit"}).json()["state"] == "awaiting_review"
    )
    assert media.post(path, json={"action": "approve"}).status_code == 409
    rid = rights(media, identifier)
    decision(media, rid, "review")
    decision(media, rid, "validate")
    approved = media.post(path, json={"action": "approve"}).json()
    assert approved["state"] == "approved" and not approved["external_delivery_enabled"]
    assert (
        media.post(
            path,
            json={
                "action": "schedule",
                "scheduled_at": (now() - timedelta(hours=1)).isoformat(),
            },
        ).status_code
        == 422
    )
    scheduled = media.post(
        path,
        json={
            "action": "schedule",
            "scheduled_at": (now() + timedelta(hours=1)).isoformat(),
        },
    ).json()
    assert (
        scheduled["state"] == "scheduled" and not scheduled["external_delivery_enabled"]
    )
    assert media.post(path, json={"action": "cancel"}).json()["state"] == "cancelled"


def test_profiles_remain_disabled_without_api_credentials(media):
    r = media.post(
        "/api/platform/profiles",
        json={"platform": "youtube", "url": "https://www.youtube.com/@slax-test"},
    )
    assert r.status_code == 201 and not r.json()["enabled"]
    assert (
        media.get("/api/platform/profiles").json()[0]["status"]
        == "awaiting_official_api_credentials"
    )


def test_national_taxonomy_and_region_detection(media):
    assert len(media.get("/api/radar/taxonomy/regions").json()["regions"]) == 29
    assert category_for("Inflação e economia brasileira") == "Economia"
    assert category_for("Operação policial de segurança pública") == "Segurança"
    assert region_for("Educação em Pernambuco", "Brasil") == "Pernambuco"
    assert region_for("Recursos para educação", "Brasil") == "Brasil"
    assert region_for("Ações em São Paulo e Minas Gerais", "Brasil") == "Brasil"
    assert "Tendências e assuntos virais" in CATEGORIES


def test_youtube_watch_query_is_supported_without_tracking(media):
    r = media.post(
        "/api/platform/assets/external",
        json={
            "platform": "youtube",
            "original_url": "https://www.youtube.com/watch?v=abcDEF_1234",
            "creator": "Synthetic test author",
            "title": "A valid watch URL metadata only",
        },
    )
    assert r.status_code == 201
