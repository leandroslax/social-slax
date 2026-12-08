from datetime import timedelta
import httpx
import pytest
from sqlalchemy import select, func
from app.db import SessionLocal
from app.models import User, Audit, now
from app.platform.models import Asset, Publication, RightsRecord
from app.platform.service import publication_hash
from app.instagram.preparation import preparation


def draft(client, platform="instagram", approved=False, rights=False, metadata=None):
    with SessionLocal() as db:
        user = db.scalar(select(User))
        asset = Asset(
            created_by=user.id,
            origin="manual_own",
            kind="video",
            title="[TESTE34] Local metadata only",
            filename="synthetic-test.mp4",
            sha256="a" * 64,
            metadata_json=metadata
            or {"width": 1080, "height": 1920, "duration": 45, "codec": "h264"},
        )
        db.add(asset)
        db.flush()
        p = Publication(
            asset_id=asset.id,
            platform=platform,
            created_by=user.id,
            revision=1,
            title="[TESTE34] Editorial draft",
            caption="Test caption only.",
            credits="Test rights holder",
            sources=[],
            state="approved" if approved else "draft",
            approved_by=user.id if approved else None,
        )
        db.add(p)
        db.flush()
        if approved:
            p.approved_hash = publication_hash(p)
        if rights:
            proof = Asset(
                created_by=user.id,
                origin="manual_own",
                kind="proof",
                title="[TESTE] Metadata only",
                metadata_json={},
            )
            db.add(proof)
            db.flush()
            db.add(
                RightsRecord(
                    asset_id=asset.id,
                    created_by=user.id,
                    holder="Synthetic test holder",
                    granted_by="Synthetic test person",
                    granted_at=now(),
                    expires_at=now() + timedelta(days=1),
                    networks=["instagram"],
                    scope="Only isolated unit test metadata.",
                    confirmation_reference="Fixture not real permission",
                    proof_asset_id=proof.id,
                    state="validated",
                    reviewer_id=user.id,
                )
            )
        db.commit()
        return p.id, asset.id


def test_preparation_reports_owner_context_not_verified_account(admin):
    data = admin.get("/api/instagram/preparation").json()
    assert data["owner_reported_context"]["account_type"] == "BUSINESS"
    assert (
        data["owner_reported_context"]["verification"]
        == "reported_by_owner_not_verified_by_api"
    )
    assert data["account"] is None and data["metrics"] is None
    assert not data["connected"] and not data["publish_enabled"]
    assert data["permissions"] == [] and data["scopes_granted"] == []
    assert not any(data["capabilities"].values())
    assert not data["callback_registered_or_active"]


def test_no_network_even_if_credentials_or_flags_appear(admin, monkeypatch):
    monkeypatch.setenv("INSTAGRAM_ENABLED", "true")
    monkeypatch.setenv("INSTAGRAM_APP_SECRET", "not-a-real-secret-fixture")
    monkeypatch.setattr(
        httpx.HTTPTransport,
        "handle_request",
        lambda *a, **kw: pytest.fail("Preparation must not call any API"),
    )
    assert not admin.get("/api/instagram/preparation").json()["connect_enabled"]
    assert (
        "not-a-real-secret-fixture" not in admin.get("/api/instagram/preparation").text
    )
    assert (
        admin.post("/api/platform/connections/instagram/connect", json={}).status_code
        == 409
    )


def test_instagram_is_only_initial_integration_without_erasing_other_networks(admin):
    rows = admin.get("/api/platform/connections").json()
    assert len(rows) == 5
    assert [r["platform"] for r in rows if r["initial_integration"]] == ["instagram"]
    assert all(
        r["status"] == "out_of_scope_initial_integration"
        for r in rows
        if r["platform"] != "instagram"
    )
    assert all(not r["connected"] for r in rows)


def test_preflight_never_grants_external_execution(admin):
    identifier, asset_id = draft(admin, approved=True, rights=True)
    with SessionLocal() as db:
        before = db.scalar(select(func.count()).select_from(Audit))
    response = admin.get("/api/instagram/publications/" + identifier + "/preflight")
    assert response.status_code == 200
    data = response.json()
    assert data["local_editorial_approved"]
    assert not data[
        "compatible_rights_recorded"
    ]  # Metadata alone is not a bound evidence review.
    assert not data["eligible_for_external_execution"] and not data["published"]
    assert data["remote_calls"] == 0 and not data["media_integrity_verified"]
    assert "instagram_connection_unavailable" in data["blockers"]
    assert "audio_and_frame_rate_require_final_probe" in data["warnings"]
    with SessionLocal() as db:
        assert db.get(Publication, identifier).state == "approved"
        assert db.scalar(select(func.count()).select_from(Audit)) == before
        asset = db.get(Asset, asset_id)
        asset.sha256 = "b" * 64
        db.commit()
    assert (
        admin.get("/api/instagram/publications/" + identifier + "/preflight").json()[
            "proposal_fingerprint"
        ]
        != data["proposal_fingerprint"]
    )


def test_stale_approval_and_rights_block_preflight(admin):
    identifier, _ = draft(admin, approved=True, rights=True)
    with SessionLocal() as db:
        db.get(Publication, identifier).caption = "Edited after approval."
        db.scalar(select(RightsRecord)).expires_at = now() - timedelta(seconds=1)
        db.commit()
    data = admin.get("/api/instagram/publications/" + identifier + "/preflight").json()
    assert "current_editorial_approval_required" in data["blockers"]
    assert "current_instagram_rights_required" in data["blockers"]


@pytest.mark.parametrize("duration", [None, True, 2, 61])
def test_unknown_or_outside_local_media_profile_is_not_ready(admin, duration):
    identifier, _ = draft(
        admin, metadata={"width": 720, "height": 1280, "duration": duration}
    )
    data = admin.get("/api/instagram/publications/" + identifier + "/preflight").json()
    assert "local_vertical_export_profile_required" in data["blockers"]
    assert "local_duration_profile_3_to_60s_required" in data["blockers"]


def test_other_platform_not_promoted_to_instagram(admin):
    identifier, _ = draft(admin, platform="youtube")
    data = admin.get("/api/instagram/publications/" + identifier + "/preflight").json()
    assert (
        "platform_out_of_initial_scope" in data["blockers"]
        and data["platform"] == "youtube"
    )


def test_authentication_and_callback_remain_blocked(admin):
    assert (
        admin.get("/api/instagram/oauth/callback?code=synthetic-test").status_code
        == 422
    )
    admin.cookies.clear()
    assert admin.get("/api/instagram/preparation").status_code == 401
    assert admin.get("/api/instagram/publications/missing/preflight").status_code == 401


def test_minimum_permission_proposal_does_not_request_messages():
    p = preparation()
    assert p["proposed_scopes"]["read_own_account"] == ["instagram_business_basic"]
    assert p["proposed_scopes"]["future_explicit_publishing"] == [
        "instagram_business_basic",
        "instagram_business_content_publish",
    ]
