"""Phase 4.7: mock discovery, viral score, rights and republish queue."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db import SessionLocal
from app.models import User
from app.viral47.models import ViralCandidate


def seed(client):
    response = client.post("/api/viral47/seed", json={})
    assert response.status_code == 201, response.text
    return client.get("/api/viral47/candidates").json()["candidates"]


def candidate(client, url_fragment):
    rows = client.get("/api/viral47/candidates").json()["candidates"]
    return next(row for row in rows if url_fragment in row["url"])


def test_seed_is_explicitly_mock(admin):
    rows = seed(admin)
    assert len(rows) == 3
    assert all(row["mode"] == "mock" for row in rows)
    payload = admin.get("/api/viral47/candidates").json()
    assert "mock" in payload["mode_note"]


def test_score_with_full_series(admin):
    seed(admin)
    body = candidate(admin, "demo-001")
    analysis = body["analysis"]
    assert 0 <= analysis["score"] <= 100
    assert analysis["confidence"] == 1.0
    assert analysis["components"]["growth"]["available"] is True
    assert analysis["components"]["engagement"]["available"] is True
    assert analysis["band"] in ("max", "high", "monitor")
    assert analysis["disclaimer"]


def test_score_without_metrics_is_insufficient(admin):
    seed(admin)
    body = candidate(admin, "demo-003")
    analysis = body["analysis"]
    assert analysis["insufficient"] is True
    assert analysis["band"] == "insufficient_data"
    assert analysis["confidence"] < 0.5


def test_manual_candidate_deduplicates(admin):
    url = "https://mock.invalid/instagram/reel/manual-777"
    first = admin.post(
        "/api/viral47/candidates",
        json={"url": url, "author": "@teste", "caption": "Teste manual?", "theme": "tecnologia", "origin": "own"},
    )
    second = admin.post(
        "/api/viral47/candidates",
        json={"url": url, "author": "@teste", "caption": "Teste manual?", "theme": "tecnologia", "origin": "own"},
    )
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    with SessionLocal() as db:
        assert len(list(db.scalars(select(ViralCandidate)))) == 1


def test_recommendations_cover_five_platforms(admin):
    seed(admin)
    target = candidate(admin, "demo-001")
    body = admin.post(f"/api/viral47/candidates/{target['id']}/recommendations", json={}).json()
    platforms = {item["platform"] for item in body["recommendations"]}
    assert platforms == {"instagram", "tiktok", "youtube", "facebook", "x"}
    assert all(item["rights_ok"] is False for item in body["recommendations"])
    assert all(item["integration"] == "mock" for item in body["recommendations"])


def test_approval_blocked_without_rights(admin):
    seed(admin)
    target = candidate(admin, "demo-001")
    recs = admin.post(f"/api/viral47/candidates/{target['id']}/recommendations", json={}).json()
    response = admin.post(f"/api/viral47/recommendations/{recs['recommendations'][0]['id']}/approve", json={})
    assert response.status_code == 409
    assert response.json()["detail"] == "rights_required_before_approval"


def test_authorized_rights_allow_approval_and_queue(admin):
    seed(admin)
    target = candidate(admin, "demo-001")
    rights = admin.post(
        f"/api/viral47/candidates/{target['id']}/rights",
        json={
            "holder": "Titular teste",
            "authorizer": "Autorizante teste",
            "license_type": "autorizacao escrita",
            "evidence": "Mensagem sintética de autorização registrada em teste.",
            "platforms": ["instagram", "tiktok", "youtube", "facebook", "x"],
            "status": "authorized",
            "commercial": True, "edit_allowed": True,
        },
    )
    assert rights.status_code == 201
    recs = admin.post(f"/api/viral47/candidates/{target['id']}/recommendations", json={}).json()["recommendations"]
    approved = admin.post(f"/api/viral47/recommendations/{recs[0]['id']}/approve", json={})
    assert approved.status_code == 200 and approved.json()["state"] == "approved"
    queued = admin.post(f"/api/viral47/recommendations/{recs[0]['id']}/queue", json={})
    assert queued.status_code == 200 and queued.json()["state"] == "queued"


def test_expired_rights_block_approval(admin):
    seed(admin)
    target = candidate(admin, "demo-001")
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    admin.post(
        f"/api/viral47/candidates/{target['id']}/rights",
        json={
            "holder": "Titular",
            "authorizer": "Autorizante",
            "license_type": "licenca",
            "evidence": "Evidência sintética com validade expirada para teste.",
            "platforms": ["instagram"],
            "status": "authorized",
            "commercial": True, "edit_allowed": True,
            "valid_until": past,
        },
    )
    recs = admin.post(f"/api/viral47/candidates/{target['id']}/recommendations", json={}).json()["recommendations"]
    instagram = next(item for item in recs if item["platform"] == "instagram")
    detail = admin.get(f"/api/viral47/candidates/{target['id']}").json()
    assert detail["rights"][0]["valid_until"] is not None, detail["rights"]
    assert instagram["rights_ok"] is False, instagram
    response = admin.post(f"/api/viral47/recommendations/{instagram['id']}/approve", json={})
    assert response.status_code == 409, response.text


def test_own_content_needs_no_rights(admin):
    seed(admin)
    target = candidate(admin, "demo-003")
    recs = admin.post(f"/api/viral47/candidates/{target['id']}/recommendations", json={}).json()["recommendations"]
    assert recs[0]["rights_ok"] is True
    approved = admin.post(f"/api/viral47/recommendations/{recs[0]['id']}/approve", json={})
    assert approved.status_code == 200


def test_audio_ranking_is_sample_only(admin):
    seed(admin)
    body = admin.get("/api/viral47/audios").json()
    beat = next(item for item in body["audios"] if item["name"] == "Beat Verão 2026")
    assert beat["occurrences"] == 2
    assert "amostra" in body["note"]


def test_viewer_cannot_seed_or_approve(admin):
    seed(admin)
    target = candidate(admin, "demo-003")
    recs = admin.post(f"/api/viral47/candidates/{target['id']}/recommendations", json={}).json()["recommendations"]
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert admin.post("/api/viral47/seed", json={}).status_code == 403
    assert admin.post(f"/api/viral47/recommendations/{recs[0]['id']}/approve", json={}).status_code == 403
    assert admin.get("/api/viral47/candidates").status_code == 403


def test_queue_requires_approval(admin):
    seed(admin)
    target = candidate(admin, "demo-003")
    recs = admin.post(f"/api/viral47/candidates/{target['id']}/recommendations", json={}).json()["recommendations"]
    response = admin.post(f"/api/viral47/recommendations/{recs[0]['id']}/queue", json={})
    assert response.status_code == 409
    assert response.json()["detail"] == "approval_required_before_queue"
