"""All identities/credentials/media in this file are synthetic isolated fixtures."""

from datetime import timedelta
from urllib.parse import urlparse, parse_qs
import hashlib
import httpx
import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select, func
from app.config import settings
from app.db import SessionLocal
from app.models import User, Audit, now, LoginSession
from app.platform.models import Asset, Publication, RightsRecord
from app.platform.service import publication_hash
from app.instagram.models import InstagramAccount, OAuthAttempt
from app.instagram import service, reels
from app.instagram.provider import (
    MetaContract,
    InstagramError,
    SCOPES,
    mock_provider,
    authorization_url,
)
from app.instagram.vault import TokenVault


@pytest.fixture
def mock_mode(admin, monkeypatch, tmp_path):
    key = tmp_path / "keys"
    key.write_bytes(Fernet.generate_key())
    key.chmod(0o600)
    monkeypatch.setattr(settings(), "instagram_mode", "mock")
    monkeypatch.setattr(settings(), "instagram_vault_key_file", str(key))
    monkeypatch.setattr(settings(), "pro_media_root", str(tmp_path / "media"))
    return admin


def connect(client):
    start = client.post("/api/instagram/oauth/start", json={})
    assert start.status_code == 200, start.text
    url = start.json()["authorization_url"]
    state = parse_qs(urlparse(url).query)["state"][0]
    response = client.get(
        "/api/instagram/oauth/callback",
        params={"state": state, "code": "fixture-code"},
        follow_redirects=False,
    )
    assert response.status_code == 303 and response.headers["location"].endswith(
        "connected_mock"
    ), response.text
    return state


def fixture_publication(client, monkeypatch, approved=True):
    from app.professional.storage import root

    folder = root()
    video = folder / "fixture.mp4"
    video.write_bytes(b"only-mock-bytes-not-a-real-mp4")
    proof = folder / "proof.png"
    proof.write_bytes(b"proof-fixture")
    metadata = {
        "codec": "h264",
        "width": 1080,
        "height": 1920,
        "duration": 30,
        "fps": 30,
        "audio_codec": "aac",
        "audio_sample_rate": 48000,
        "video_bit_rate": 1_000_000,
        "audio_bit_rate": 64000,
    }
    monkeypatch.setattr(reels, "inspect", lambda *a: metadata)
    with SessionLocal() as db:
        u = db.scalar(select(User))
        a = Asset(
            created_by=u.id,
            origin="manual_own",
            kind="video",
            filename=video.name,
            sha256=hashlib.sha256(video.read_bytes()).hexdigest(),
            title="MOCK ONLY",
            metadata_json=metadata,
        )
        p = Asset(
            created_by=u.id,
            origin="manual_own",
            kind="proof",
            filename=proof.name,
            sha256=hashlib.sha256(proof.read_bytes()).hexdigest(),
            title="MOCK PROOF",
            metadata_json={},
        )
        db.add_all([a, p])
        db.flush()
        r = RightsRecord(
            asset_id=a.id,
            created_by=u.id,
            holder="TEST ONLY",
            granted_by="TEST ONLY",
            granted_at=now() - timedelta(days=1),
            networks=["instagram"],
            scope="TEST isolated usage permission only.",
            confirmation_reference="NO ACTUAL RIGHTS",
            proof_asset_id=p.id,
            state="validated",
            reviewer_id=u.id,
        )
        pub = Publication(
            asset_id=a.id,
            platform="instagram",
            created_by=u.id,
            revision=1,
            title="TEST ONLY",
            caption="Fixture caption #Teste",
            credits="Fixture person",
            sources=[],
            state="approved" if approved else "draft",
            approved_by=u.id if approved else None,
        )
        db.add_all([r, pub])
        db.flush()
        from rights_fixtures import bound_fixture

        bound_fixture(db, r, u.id, ["republication"])
        if approved:
            pub.approved_hash = publication_hash(pub)
        db.commit()
        return pub.id, a.id, r.id, metadata


def test_vault_authenticated_binding_rotation_and_key_permissions(tmp_path):
    old, new = Fernet.generate_key(), Fernet.generate_key()
    v = TokenVault([old])
    cipher = v.seal("synthetic-only", "acct", 1)
    assert "synthetic-only" not in cipher
    with pytest.raises(InstagramError):
        v.open(cipher, "other", 1)
    with pytest.raises(InstagramError):
        v.open(cipher + "x", "acct", 1)
    rotated = TokenVault([new, old]).rotate(cipher)
    assert TokenVault([new]).open(rotated, "acct", 1) == "synthetic-only"
    key = tmp_path / "key"
    key.write_bytes(new)
    key.chmod(0o644)
    with pytest.raises(InstagramError):
        TokenVault.from_file(str(key))
    key.chmod(0o600)
    assert TokenVault.from_file(str(key))
    link = tmp_path / "link"
    link.symlink_to(key)
    with pytest.raises(InstagramError):
        TokenVault.from_file(str(link))


def test_real_transport_and_production_mock_blocked(mock_mode, monkeypatch):
    with pytest.raises(InstagramError):
        MetaContract(httpx.HTTPTransport(), "v25.0")
    monkeypatch.setattr(settings(), "environment", "production")
    assert mock_mode.post("/api/instagram/oauth/start", json={}).status_code == 409
    assert not mock_mode.get("/api/instagram/connection").json()["mock_actions_enabled"]


def test_oauth_state_cookie_replay_csrf_and_secret_absence(mock_mode):
    data = mock_mode.post("/api/instagram/oauth/start", json={}).json()
    state = parse_qs(urlparse(data["authorization_url"]).query)["state"][0]
    with SessionLocal() as db:
        attempt = db.scalar(select(OAuthAttempt))
        assert state not in attempt.state_hash
    wrong = mock_mode.get(
        "/api/instagram/oauth/callback",
        params={"state": "wrong-state-at-least-20-characters", "code": "fixture"},
        follow_redirects=False,
    )
    assert "invalid_expired" in wrong.headers["location"]
    # Invalid callbacks clear cookie; initiate a fresh attempt.
    state = connect(mock_mode)
    replay = mock_mode.get(
        "/api/instagram/oauth/callback",
        params={"state": state, "code": "fixture"},
        follow_redirects=False,
    )
    assert "invalid_expired" in replay.headers["location"]
    response = mock_mode.get("/api/instagram/connection")
    out = response.json()
    assert (
        out["simulated_connected"]
        and not out["connected"]
        and not out["publish_enabled"]
    )
    with SessionLocal() as db:
        acct = db.scalar(select(InstagramAccount))
        assert "mock-only-token" not in acct.token_ciphertext
        assert "mock-only-token" not in str(
            [a.details for a in db.scalars(select(Audit))]
        )
    assert (
        "access_token" not in response.text and "token_ciphertext" not in response.text
    )
    assert (
        mock_mode.post(
            "/api/instagram/oauth/start",
            json={},
            headers={"Origin": "https://evil.invalid"},
        ).status_code
        == 403
    )


@pytest.mark.parametrize(
    "failure",
    ["expired_state", "missing_cookie", "expired_session", "inactive_user", "denied"],
)
def test_oauth_failures(mock_mode, failure):
    r = mock_mode.post("/api/instagram/oauth/start", json={}).json()
    state = parse_qs(urlparse(r["authorization_url"]).query)["state"][0]
    with SessionLocal() as db:
        if failure == "expired_state":
            db.scalar(select(OAuthAttempt)).expires_at = now() - timedelta(seconds=1)
        if failure == "expired_session":
            db.scalar(select(LoginSession)).expires_at = now() - timedelta(seconds=1)
        if failure == "inactive_user":
            db.scalar(select(User)).active = False
        db.commit()
    if failure == "missing_cookie":
        mock_mode.cookies.clear()
    response = mock_mode.get(
        "/api/instagram/oauth/callback",
        params={
            "state": state,
            "code": "fixture",
            "error": "access_denied" if failure == "denied" else "",
        },
        follow_redirects=False,
    )
    assert "connected_mock" not in response.headers["location"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(InstagramAccount)) == 0


def test_refresh_expiration_and_disconnect(mock_mode):
    connect(mock_mode)
    assert mock_mode.post("/api/instagram/refresh", json={}).status_code == 409
    with SessionLocal() as db:
        a = db.scalar(select(InstagramAccount))
        a.issued_at = now() - timedelta(days=2)
        db.commit()
    assert mock_mode.post("/api/instagram/refresh", json={}).status_code == 200
    with SessionLocal() as db:
        a = db.scalar(select(InstagramAccount))
        a.expires_at = now() - timedelta(seconds=1)
        db.commit()
    assert mock_mode.get("/api/instagram/connection").json()["state"] == "expired"
    assert mock_mode.post("/api/instagram/refresh", json={}).status_code == 409
    response = mock_mode.post("/api/instagram/disconnect", json={})
    assert response.json()["local_credentials_removed"]
    with SessionLocal() as db:
        assert db.scalar(select(InstagramAccount)).token_ciphertext is None


@pytest.mark.parametrize(
    "status,body,code",
    [
        (
            401,
            {"error": {"code": 190, "message": "SECRET RAW MUST NEVER LEAK"}},
            "authentication_failed",
        ),
        (403, {"error": {"code": 10}}, "permissions_denied"),
        (429, {}, "rate_limited"),
        (503, {}, "provider_rejected"),
    ],
)
def test_meta_errors_redacted_and_no_retry(status, body, code):
    calls = []
    p = MetaContract(
        httpx.MockTransport(
            lambda r: (calls.append(r) or httpx.Response(status, json=body))
        ),
        "v25.0",
    )
    with pytest.raises(InstagramError) as exc:
        p.publish("123", "456", "synthetic-token")
    assert str(exc.value) == code and len(calls) == 1
    assert exc.value.uncertain == (status >= 500)


def test_contract_methods_scopes_and_paths():
    calls = []

    def handler(r):
        calls.append(r)
        path = r.url.path
        if path.endswith("/oauth/access_token"):
            return httpx.Response(200, json={"access_token": "fixture-short"})
        if path.endswith("access_token"):
            return httpx.Response(
                200, json={"access_token": "fixture-long", "expires_in": 5184000}
            )
        if path.endswith("/permissions"):
            return httpx.Response(
                200,
                json={"data": [{"permission": s, "status": "granted"} for s in SCOPES]},
            )
        if path.endswith("/me"):
            return httpx.Response(200, json={"user_id": "123", "username": "fixture"})
        return httpx.Response(200, json={"id": "456"})

    p = MetaContract(httpx.MockTransport(handler), "v25.0")
    t = p.exchange("code", "123", "fake-app-secret", "https://social.example/callback")
    assert t["access_token"] == "fixture-long"
    assert p.identity(t["access_token"])["id"] == "123"
    assert p.permissions(t["access_token"]) == sorted(SCOPES)
    assert (
        p.create_reel(
            "123", "fixture-long", "https://media.invalid/test.mp4", "caption"
        )
        == "456"
    )
    assert p.publish("123", "456", "fixture-long") == "456"
    assert calls[0].url.host == "api.instagram.com" and calls[0].method == "POST"
    assert all(
        r.url.host in ("api.instagram.com", "graph.instagram.com") for r in calls
    )
    assert "media_type=REELS" in calls[-2].content.decode()
    url = authorization_url("123", "https://social.example/callback", "fixture-state")
    assert url.startswith("https://www.instagram.com/oauth/authorize?")
    assert "pages_show_list" not in url


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"access_token": "short", "expires_in": -1},
        {"data": [{}, {}]},
        {"access_token": "short", "data": [{}]},
    ],
)
def test_bad_token_contract_rejected(body):
    p = MetaContract(
        httpx.MockTransport(lambda r: httpx.Response(200, json=body)), "v25.0"
    )
    with pytest.raises(InstagramError):
        p.exchange("code", "id", "secret", "https://example.invalid")


def test_reels_complete_mock_idempotent_explicit_and_rights_recheck(
    mock_mode, monkeypatch
):
    connect(mock_mode)
    pub, asset, right, metadata = fixture_publication(mock_mode, monkeypatch)
    first = mock_mode.post("/api/instagram/reels", json={"publication_id": pub})
    assert first.status_code == 200, first.text
    identifier = first.json()["id"]
    url = "/api/instagram/reels/" + identifier + "/action"
    assert (
        mock_mode.post("/api/instagram/reels", json={"publication_id": pub}).json()[
            "id"
        ]
        == identifier
    )
    assert (
        mock_mode.post(
            url, json={"action": "publish", "explicit_approval": True}
        ).status_code
        == 409
    )
    assert (
        mock_mode.post(url, json={"action": "create"}).json()["state"] == "processing"
    )
    assert mock_mode.post(url, json={"action": "poll"}).json()["state"] == "ready"
    assert mock_mode.post(url, json={"action": "publish"}).status_code == 409
    with SessionLocal() as db:
        db.get(RightsRecord, right).state = "revoked"
        db.commit()
    assert (
        mock_mode.post(
            url, json={"action": "publish", "explicit_approval": True}
        ).status_code
        == 409
    )
    with SessionLocal() as db:
        db.get(RightsRecord, right).state = "validated"
        db.commit()
    done = mock_mode.post(
        url, json={"action": "publish", "explicit_approval": True}
    ).json()
    assert done["state"] == "simulated_published" and not done["published"]
    assert (
        mock_mode.post(
            url, json={"action": "publish", "explicit_approval": True}
        ).json()
        == done
    )
    assert mock_mode.get("/api/instagram/radar").json()["items"] == []


@pytest.mark.parametrize(
    "failure",
    [
        "unapproved",
        "altered_file",
        "expired_rights",
        "changed_caption",
        "bad_audio",
        "oversize_caption",
        "changed_account",
        "bad_proof",
    ],
)
def test_reels_preconditions(mock_mode, monkeypatch, failure):
    connect(mock_mode)
    pub, asset, right, metadata = fixture_publication(
        mock_mode, monkeypatch, approved=failure != "unapproved"
    )
    with SessionLocal() as db:
        if failure == "altered_file":
            db.get(Asset, asset).sha256 = "0" * 64
        if failure == "expired_rights":
            db.get(RightsRecord, right).expires_at = now() - timedelta(seconds=1)
        if failure == "changed_caption":
            db.get(Publication, pub).caption = "Altered text after approval"
        if failure == "bad_audio":
            metadata["audio_sample_rate"] = 44100
        if failure == "oversize_caption":
            p = db.get(Publication, pub)
            p.caption = "x" * 2300
            p.approved_hash = publication_hash(p)
        if failure == "bad_proof":
            db.get(Asset, db.get(RightsRecord, right).proof_asset_id).sha256 = "0" * 64
        db.commit()
    if failure == "changed_account":
        identifier = mock_mode.post(
            "/api/instagram/reels", json={"publication_id": pub}
        ).json()["id"]
        mock_mode.post("/api/instagram/disconnect", json={})
        connect(mock_mode)
        response = mock_mode.post(
            "/api/instagram/reels/" + identifier + "/action", json={"action": "create"}
        )
    else:
        response = mock_mode.post("/api/instagram/reels", json={"publication_id": pub})
    assert response.status_code == 409, response.text


def test_reel_uncertain_post_not_retried(mock_mode, monkeypatch):
    connect(mock_mode)
    pub, *_ = fixture_publication(mock_mode, monkeypatch)
    identifier = mock_mode.post(
        "/api/instagram/reels", json={"publication_id": pub}
    ).json()["id"]
    calls = []

    def fail(*a):
        calls.append(1)
        raise InstagramError("provider_unavailable", True)

    p = mock_provider()
    monkeypatch.setattr(p, "create_reel", fail)
    monkeypatch.setattr(service, "mock_provider", lambda: p)
    url = "/api/instagram/reels/" + identifier + "/action"
    assert mock_mode.post(url, json={"action": "create"}).json()["state"] == "uncertain"
    assert mock_mode.post(url, json={"action": "create"}).json()["state"] == "uncertain"
    assert len(calls) == 1


def test_callback_and_publication_roles(mock_mode):
    connect(mock_mode)
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert mock_mode.post("/api/instagram/oauth/start", json={}).status_code == 403
    assert (
        mock_mode.post(
            "/api/instagram/reels", json={"publication_id": "missing"}
        ).status_code
        == 403
    )
    assert mock_mode.post("/api/instagram/disconnect", json={}).status_code == 403
    mock_mode.cookies.clear()
    assert mock_mode.get("/api/instagram/connection").status_code == 401


def test_new_start_invalidates_old_state_and_disconnect_pending_flow(mock_mode):
    first = mock_mode.post("/api/instagram/oauth/start", json={}).json()[
        "authorization_url"
    ]
    mock_mode.post("/api/instagram/oauth/start", json={}).json()["authorization_url"]
    old = parse_qs(urlparse(first).query)["state"][0]
    r = mock_mode.get(
        "/api/instagram/oauth/callback",
        params={"state": old, "code": "fixture"},
        follow_redirects=False,
    )
    assert "invalid_expired" in r.headers["location"]
    fresh = mock_mode.post("/api/instagram/oauth/start", json={}).json()[
        "authorization_url"
    ]
    state = parse_qs(urlparse(fresh).query)["state"][0]
    mock_mode.post("/api/instagram/disconnect", json={})
    r = mock_mode.get(
        "/api/instagram/oauth/callback",
        params={"state": state, "code": "fixture"},
        follow_redirects=False,
    )
    assert "invalid_expired" in r.headers["location"]


def test_refresh_auth_failure_invalidates_credential(mock_mode, monkeypatch):
    connect(mock_mode)
    with SessionLocal() as db:
        db.scalar(select(InstagramAccount)).issued_at = now() - timedelta(days=2)
        db.commit()
    p = mock_provider()

    def denied(*a):
        raise InstagramError("authentication_failed")

    monkeypatch.setattr(p, "refresh", denied)
    monkeypatch.setattr(service, "mock_provider", lambda: p)
    assert mock_mode.post("/api/instagram/refresh", json={}).status_code == 409
    with SessionLocal() as db:
        a = db.scalar(select(InstagramAccount))
        assert a.token_ciphertext is None and a.state == "reauthorization_required"


def test_mock_suggestions_do_not_edit_or_spend(mock_mode, monkeypatch):
    pub, asset, *_ = fixture_publication(mock_mode, monkeypatch)
    url = "/api/instagram/assets/" + asset + "/suggestions"
    assert mock_mode.post(url, json={}).status_code == 409
    result = mock_mode.post(url, json={"authorize_simulation": True}).json()
    assert (
        result["mode"] == "mock"
        and not result["ai_generated"]
        and not result["saved"]
        and result["paid_calls"] == 0
    )
    with SessionLocal() as db:
        assert db.get(Asset, asset).title == "MOCK ONLY"


def test_reel_cancel_and_file_probe_error(mock_mode, monkeypatch):
    connect(mock_mode)
    pub, *_ = fixture_publication(mock_mode, monkeypatch)
    identifier = mock_mode.post(
        "/api/instagram/reels", json={"publication_id": pub}
    ).json()["id"]
    url = "/api/instagram/reels/" + identifier + "/action"
    assert mock_mode.post(url, json={"action": "cancel"}).json()["state"] == "cancelled"
    assert mock_mode.post(url, json={"action": "create"}).json()["state"] == "cancelled"

    def bad(*a):
        raise ValueError("private raw error")

    monkeypatch.setattr(reels, "inspect", bad)
    response = mock_mode.post("/api/instagram/reels", json={"publication_id": pub})
    assert response.status_code == 409 and "private raw" not in response.text


@pytest.mark.parametrize("extension", ["mp4", "mov"])
def test_real_synthetic_upload_probe_preview_and_reel_contract(
    mock_mode, monkeypatch, tmp_path, extension
):
    import subprocess
    import shutil

    if not shutil.which("ffmpeg"):
        pytest.skip(
            "ffmpeg absent locally; mandatory real fixture validation runs in isolated EC2 tools"
        )
    from app.professional import storage

    path = tmp_path / ("synthetic." + extension)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "1",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=1080x1920:r=24:d=3",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=mono",
            "-t",
            "3",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-threads",
            "1",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "64k",
            "-ar",
            "48000",
            "-shortest",
            str(path),
        ],
        check=True,
        capture_output=True,
        timeout=25,
    )
    uploaded = mock_mode.post(
        "/api/platform/assets/upload",
        content=path.read_bytes(),
        headers={"Content-Type": "application/octet-stream"},
    )
    assert uploaded.status_code == 201, uploaded.text
    data = uploaded.json()
    assert data["metadata"]["extension"] == extension
    assert (
        data["metadata"]["audio_codec"] == "aac"
        and data["metadata"]["audio_sample_rate"] == 48000
    )
    file_url = "/api/platform/assets/" + data["id"] + "/file"
    response = mock_mode.get(file_url)
    assert response.status_code == 200 and response.content == path.read_bytes()
    connect(mock_mode)
    pub, _, rights, _ = fixture_publication(mock_mode, monkeypatch)
    with SessionLocal() as db:
        publication = db.get(Publication, pub)
        publication.asset_id = data["id"]
        publication.approved_hash = publication_hash(publication)
        db.get(RightsRecord, rights).asset_id = data["id"]
        db.commit()
    monkeypatch.setattr(reels, "inspect", storage.inspect)
    result = mock_mode.post("/api/instagram/reels", json={"publication_id": pub})
    # Replacing the media invalidates the previous human rights binding.
    assert result.status_code == 409, result.text
    from rights_fixtures import bound_fixture
    with SessionLocal() as db:
        record = db.get(RightsRecord, rights)
        bound_fixture(db, record, record.reviewer_id, ["republication"])
        db.commit()
    result = mock_mode.post("/api/instagram/reels", json={"publication_id": pub})
    assert result.status_code == 200, result.text
    assert not result.json()["published"]
    mock_mode.cookies.clear()
    assert mock_mode.get(file_url).status_code == 401


def test_permission_revocation_rechecked_before_reel(mock_mode, monkeypatch):
    connect(mock_mode)
    pub, *_ = fixture_publication(mock_mode, monkeypatch)
    provider = mock_provider()
    monkeypatch.setattr(provider, "permissions", lambda token: [])
    monkeypatch.setattr(service, "mock_provider", lambda: provider)
    assert (
        mock_mode.post("/api/instagram/reels", json={"publication_id": pub}).status_code
        == 409
    )
    with SessionLocal() as db:
        account = db.scalar(select(InstagramAccount))
        assert (
            account.token_ciphertext is None
            and account.state == "reauthorization_required"
        )


def test_oauth_disconnect_during_provider_call_cannot_reconnect(mock_mode, monkeypatch):
    provider = mock_provider()
    original = provider.exchange

    def exchange(*args):
        with SessionLocal() as db:
            actor = db.scalar(select(User))
            service.disconnect(db, actor.id)
        return original(*args)

    monkeypatch.setattr(provider, "exchange", exchange)
    monkeypatch.setattr(service, "mock_provider", lambda: provider)
    start = mock_mode.post("/api/instagram/oauth/start", json={}).json()[
        "authorization_url"
    ]
    state = parse_qs(urlparse(start).query)["state"][0]
    response = mock_mode.get(
        "/api/instagram/oauth/callback",
        params={"state": state, "code": "fixture"},
        follow_redirects=False,
    )
    assert response.headers["location"].endswith("oauth_attempt_superseded")
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(InstagramAccount)) == 0


def test_role_revoked_during_callback_does_not_store_token(mock_mode, monkeypatch):
    provider = mock_provider()
    original = provider.exchange

    def exchange(*args):
        with SessionLocal() as db:
            actor = db.scalar(select(User))
            actor.active = False
            db.commit()
        return original(*args)

    monkeypatch.setattr(provider, "exchange", exchange)
    monkeypatch.setattr(service, "mock_provider", lambda: provider)
    start = mock_mode.post("/api/instagram/oauth/start", json={}).json()[
        "authorization_url"
    ]
    state = parse_qs(urlparse(start).query)["state"][0]
    response = mock_mode.get(
        "/api/instagram/oauth/callback",
        params={"state": state, "code": "fixture"},
        follow_redirects=False,
    )
    assert response.headers["location"].endswith("session_revoked_during_authorization")
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(InstagramAccount)) == 0
