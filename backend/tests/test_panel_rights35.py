"""Isolated synthetic rights and editorial workflow regression tests."""

import pytest
from app.db import SessionLocal
from app.config import settings
from app.platform.models import Asset, RightsRecord
from app.professional.storage import path_for
from test_platform33 import external, rights, decision


@pytest.fixture
def media(admin, monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), "pro_media_root", str(tmp_path / "platform"))
    return admin


NOTES = "Synthetic human test review; no real publication or authorization."


def act(client, asset, action, **extra):
    return client.post(
        f"/api/editorial35/assets/{asset}/decision",
        json={"action": action, "platform": "youtube", "notes": NOTES, **extra},
    )


def test_evidence_checkbox_and_full_review(media):
    asset = external(media)
    rid = rights(media, asset)
    assert decision(media, rid, "review").status_code == 200
    rejected = media.post(
        f"/api/platform/rights/{rid}/decision",
        json={"action": "validate", "notes": NOTES},
    )
    assert rejected.status_code == 409
    assert decision(media, rid, "validate").status_code == 200
    assert act(media, asset, "verify").status_code == 200
    assert act(media, asset, "submit").status_code == 200
    state = media.get(f"/api/editorial35/assets/{asset}?platform=youtube").json()
    assert state["approval_enabled"]
    assert (
        act(media, asset, "approve", asset_hash=state["asset_hash"]).status_code == 409
    )
    approved = act(
        media, asset, "approve", asset_hash=state["asset_hash"], watched=True
    )
    assert approved.status_code == 200, approved.text
    assert not approved.json()["publish_enabled"]
    assert (
        media.get(f"/api/editorial35/assets/{asset}?platform=instagram").json()["state"]
        != "approved"
    )
    assert decision(media, rid, "revoke").status_code == 200
    assert (
        media.get(f"/api/editorial35/assets/{asset}?platform=youtube").json()["state"]
        == "changes_requested"
    )


@pytest.mark.parametrize("mutation", ["identity", "proof", "scope"])
def test_changes_invalidate_bound_authorization(media, mutation):
    asset = external(media)
    rid = rights(media, asset)
    assert decision(media, rid, "review").status_code == 200
    assert decision(media, rid, "validate").status_code == 200
    with SessionLocal() as db:
        record = db.get(RightsRecord, rid)
        if mutation == "identity":
            db.get(Asset, asset).creator = "Different identity after review"
        elif mutation == "scope":
            record.scope = "Different authorization scope after human review."
        else:
            path_for(db.get(Asset, record.proof_asset_id).filename).write_bytes(
                b"tampered"
            )
        db.commit()
    rows = media.get(f"/api/platform/assets/{asset}/rights").json()
    assert not rows[0]["effective"]


def test_review_never_implies_ownership_and_metrics_stay_unavailable(media):
    asset = external(media)
    row = next(r for r in media.get("/api/platform/assets").json() if r["id"] == asset)
    assert row["origin_class"] == "third_party"
    assert row["metrics"]["views"] is None
    assert not row["licensed_or_authorized"]
    response = media.post(f"/api/editorial35/assets/{asset}/suggestions", json={})
    assert response.status_code == 200
    assert response.json()["ai_generated"] is False
    assert response.json()["paid_calls"] == 0
    assert act(media, asset, "approve", watched=True).status_code == 409
    assert media.get("/api/editorial35/overview").json()["publish_enabled"] is False


def test_proof_does_not_have_video_lifecycle(media):
    from test_platform33 import proof

    pid = proof(media)
    assert media.get(f"/api/editorial35/assets/{pid}").status_code == 404


def test_source_update_preserves_origin_and_rejects_internal_url(media):
    asset = external(media)
    endpoint = f"/api/platform/assets/{asset}/source"
    body = {
        "platform": "youtube",
        "creator": "Reviewed synthetic author",
        "original_url": "https://www.youtube.com/watch/updated-test",
    }
    assert media.post(
        endpoint, json={**body, "original_url": "http://127.0.0.1/private"}
    ).status_code in (409, 422)
    result = media.post(endpoint, json=body)
    assert result.status_code == 200
    assert result.json()["origin"] == "third_party"
    assert result.json()["downloaded"] is False


@pytest.mark.parametrize("role", ["viewer", "editor"])
def test_only_admin_can_approve_content(media, role):
    from app.models import User
    from sqlalchemy import select

    asset = external(media)
    assert act(media, asset, "verify").status_code == 200
    assert act(media, asset, "submit").status_code == 200
    with SessionLocal() as db:
        db.scalar(select(User)).role = role
        db.commit()
    assert act(media, asset, "approve", watched=True).status_code in (403, 409)
    assert media.get("/api/editorial35/overview").status_code == 200
