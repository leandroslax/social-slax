import httpx
import pytest
from sqlalchemy import select
from app.db import SessionLocal
from app.models import User
from app.instagram.models import ReelOperation
from app.instagram import reels
from app.instagram.provider import InstagramError
from test_instagram_technical34 import mock_mode, connect, fixture_publication  # noqa: F401


@pytest.mark.parametrize(
    "outcome", ["published", "unknown", "not_found", "mismatch", "failure"]
)
def test_receipt_reconciliation_is_mock_read_only_and_correlated(
    mock_mode, monkeypatch, outcome
):
    connect(mock_mode)
    pub, *_ = fixture_publication(mock_mode, monkeypatch)
    identifier = mock_mode.post(
        "/api/instagram/reels", json={"publication_id": pub}
    ).json()["id"]
    with SessionLocal() as db:
        item = db.get(ReelOperation, identifier)
        item.state = "uncertain"
        item.container_id = "fixture_container"
        db.commit()
        actor = db.scalar(select(User)).id
        calls = []
        receipt = {
            "outcome": outcome,
            "fingerprint": item.fingerprint,
            "account_id": item.account_id,
            "account_generation": item.account_generation,
            "container_id": item.container_id,
            "media_id": "fixture_remote",
        }
        if outcome == "mismatch":
            receipt["outcome"] = "published"
            receipt["fingerprint"] = "different"

        def handle(r):
            calls.append(r)
            return httpx.Response(503 if outcome == "failure" else 200, json=receipt)

        if outcome in ("mismatch", "failure"):
            with pytest.raises(InstagramError):
                reels.reconcile(db, identifier, actor, httpx.MockTransport(handle))
            assert item.state == "uncertain"
        else:
            result = reels.reconcile(db, identifier, actor, httpx.MockTransport(handle))
            assert result.state == (
                "simulated_published" if outcome == "published" else "uncertain"
            )
            assert not reels.output(result)["published"]
            if outcome == "published":
                reels.reconcile(db, identifier, actor, httpx.MockTransport(handle))
                assert len(calls) == 1
        assert calls and all(
            r.method == "GET" and r.url.host == "reconciliation.invalid" for r in calls
        )
        with pytest.raises(InstagramError, match="live_transport_disabled"):
            item.state = "uncertain"
            db.commit()
            reels.reconcile(db, identifier, actor, httpx.HTTPTransport())
