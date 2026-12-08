"""Persisted mock Reel lifecycle. No actual media delivery or publishing capability."""

import hashlib
from sqlalchemy import select, update
from ..models import now
from ..platform.models import Asset, Publication
from ..platform.service import rights_for, publication_hash, utc
from ..professional.storage import path_for, inspect
from ..professional.finance import digest
from .models import ReelOperation
from .provider import InstagramError, SCOPES
from .service import credential, audit


def validate_publication(db, publication):
    if not publication or publication.platform != "instagram":
        raise InstagramError("instagram_publication_required")
    if (
        publication.state not in ("approved", "scheduled")
        or not publication.approved_by
        or publication.approved_hash != publication_hash(publication)
    ):
        raise InstagramError("current_human_approval_required")
    rights = rights_for(db, publication.asset_id, "instagram")
    asset = db.get(Asset, publication.asset_id)
    if not asset or asset.kind != "video" or not asset.filename:
        raise InstagramError("managed_video_required")
    try:
        path = path_for(asset.filename)
        with path.open("rb") as file:
            sha = hashlib.file_digest(file, "sha256").hexdigest()
        if sha != asset.sha256:
            raise InstagramError("media_integrity_failed")
        media = inspect(path, "video")
        proof = db.get(Asset, rights.proof_asset_id)
        proof_path = path_for(proof.filename) if proof and proof.filename else None
        if (
            not proof_path
            or hashlib.sha256(proof_path.read_bytes()).hexdigest() != proof.sha256
        ):
            raise InstagramError("rights_proof_integrity_failed")
    except (ValueError, OSError, TypeError) as exc:
        if isinstance(exc, InstagramError):
            raise
        raise InstagramError("invalid_managed_media") from None
    if not (
        media["codec"] in ("h264", "hevc")
        and (media["width"], media["height"]) == (1080, 1920)
        and 3 <= media["duration"] <= 60
        and media.get("audio_codec") == "aac"
        and media.get("audio_sample_rate") == 48000
        and 23 <= media.get("fps", 0) <= 60
        and 0 < media.get("video_bit_rate", 0) <= 25_000_000
        and 0 < media.get("audio_bit_rate", 0) <= 128_000
    ):
        raise InstagramError("reel_technical_profile_invalid")
    if asset.origin == "ai":
        from ..professional.models import VideoVersion
        from ..professional.finance import current_plan
        from ..audiovisual.models import AudiovisualPlan

        version = db.scalar(
            select(VideoVersion).where(VideoVersion.artifact_id == asset.id)
        )
        if not version or version.state != "approved" or version.sha256 != sha:
            raise InstagramError("video_version_approval_required")
        current_plan(db, db.get(AudiovisualPlan, version.plan_id))
    caption = publication.caption + "\n\nCréditos: " + publication.credits
    if (
        len(caption) > 2200
        or len([w for w in caption.split() if w.startswith("#")]) > 30
    ):
        raise InstagramError("caption_or_hashtag_limit")
    return asset, rights, sha, caption


def prepare(db, publication_id, actor):
    account, _, _ = credential(db, SCOPES)
    publication = db.get(Publication, publication_id)
    asset, rights, sha, caption = validate_publication(db, publication)
    fingerprint = digest(
        [publication_hash(publication), sha, account.id, account.generation, rights.id]
    )
    existing = db.scalar(
        select(ReelOperation).where(ReelOperation.fingerprint == fingerprint)
    )
    if existing:
        return existing
    item = ReelOperation(
        fingerprint=fingerprint,
        publication_id=publication.id,
        account_id=account.id,
        account_generation=account.generation,
        media_sha256=sha,
        rights_id=rights.id,
        actor_id=actor,
    )
    db.add(item)
    db.flush()
    audit(
        db,
        actor,
        "reel_prepared_mock",
        item.id,
        {"fingerprint": fingerprint, "mode": "mock"},
    )
    db.commit()
    return item


def output(item):
    return {
        k: getattr(item, k)
        for k in ("id", "publication_id", "state", "mode", "error_code", "created_at")
    } | {
        "published": False,
        "simulated_published": item.state == "simulated_published",
        "real_execution_enabled": False,
    }


def step(db, identifier, action, actor, explicit=False):
    item = db.scalar(
        select(ReelOperation).where(ReelOperation.id == identifier).with_for_update()
    )
    if not item:
        raise InstagramError("operation_not_found")
    if action == "cancel":
        if item.state not in ("prepared", "processing", "ready"):
            raise InstagramError("operation_cannot_be_cancelled")
        item.state = "cancelled"
        audit(db, actor, "reel_cancelled", item.id)
        db.commit()
        return item
    if item.state in (
        "simulated_published",
        "uncertain",
        "failed",
        "cancelled",
        "submitting",
        "creating",
    ):
        return item  # unknown POST results are never retried automatically
    account, provider, token = credential(db, SCOPES)
    publication = db.get(Publication, item.publication_id)
    asset, rights, sha, caption = validate_publication(db, publication)
    if (account.id, account.generation, sha, rights.id) != (
        item.account_id,
        item.account_generation,
        item.media_sha256,
        item.rights_id,
    ):
        raise InstagramError("proposal_requires_new_approval")
    expected = digest(
        [publication_hash(publication), sha, account.id, account.generation, rights.id]
    )
    if item.fingerprint != expected:
        raise InstagramError("proposal_requires_new_approval")
    if publication.scheduled_at and utc(publication.scheduled_at) > now():
        raise InstagramError("scheduled_time_not_due")
    if action == "publish" and (not explicit or item.state != "ready"):
        raise InstagramError("explicit_approval_and_ready_container_required")
    if (
        action == "create"
        and item.state != "prepared"
        or action == "poll"
        and item.state != "processing"
    ):
        raise InstagramError("invalid_reel_transition")
    if action not in ("create", "poll", "publish"):
        raise InstagramError("invalid_reel_transition")
    prior = item.state
    target = {"create": "creating", "publish": "submitting", "poll": "processing"}[
        action
    ]
    # Commit intent before any mutating provider call; a crash leaves a non-retryable state.
    changed = db.execute(
        update(ReelOperation)
        .where(ReelOperation.id == item.id, ReelOperation.state == prior)
        .values(state=target)
    ).rowcount
    if changed != 1:
        raise InstagramError("operation_already_claimed")
    audit(db, actor, "reel_" + action + "_intent", item.id, {"mode": "mock"})
    db.commit()
    try:
        if action == "create":
            item.container_id = provider.create_reel(
                account.provider_id,
                token,
                "https://media.invalid/mock-only/" + sha + ".mp4",
                caption,
            )
            item.state = "processing"
        elif action == "poll":
            state = provider.processing(item.container_id, token)
            item.state = {
                "FINISHED": "ready",
                "IN_PROGRESS": "processing",
                "ERROR": "failed",
                "EXPIRED": "failed",
                "PUBLISHED": "uncertain",
            }[state]
        else:
            item.remote_media_id = provider.publish(
                account.provider_id, item.container_id, token
            )
            item.state = "simulated_published"
    except InstagramError as exc:
        item.state = "uncertain" if exc.uncertain else "failed"
        item.error_code = exc.code
    audit(
        db, actor, "reel_" + item.state, item.id, {"mode": "mock", "published": False}
    )
    db.commit()
    return item


def reconcile(db, identifier, actor, transport=None):
    """Read-only reconciliation protocol rehearsal, NOT an official Meta endpoint.

    A future real adapter must prove exact operation/container/account correlation.
    An unknown/not-found result never permits reposting. No POST, guesses by title
    or first matching media, and no automatic inference of human approval.
    """
    import httpx
    from .provider import identifier as remote_id
    from .service import runtime

    runtime()
    item = db.scalar(
        select(ReelOperation).where(ReelOperation.id == identifier).with_for_update()
    )
    if not item or item.mode != "mock":
        raise InstagramError("mock_operation_required")
    if item.state == "simulated_published":
        return item
    if item.state not in ("uncertain", "creating", "submitting"):
        raise InstagramError("reconciliation_not_required")
    if transport is None:
        transport = httpx.MockTransport(
            lambda request: httpx.Response(200, json={"outcome": "unknown"})
        )
    if not isinstance(transport, httpx.MockTransport):
        raise InstagramError("live_transport_disabled")
    # Fail closed if account authorization/rights/media/approval changed.
    account, _, _ = credential(db, SCOPES)
    publication = db.get(Publication, item.publication_id)
    _, rights, sha, _ = validate_publication(db, publication)
    expected = digest(
        [publication_hash(publication), sha, account.id, account.generation, rights.id]
    )
    if item.fingerprint != expected:
        raise InstagramError("proposal_requires_new_approval")
    try:
        with httpx.Client(transport=transport, timeout=10, trust_env=False) as c:
            response = c.get("https://reconciliation.invalid/mock-only/" + item.id)
            response.raise_for_status()
            if len(response.content) > 8192:
                raise InstagramError("invalid_reconciliation_receipt")
            receipt = response.json()
        if not isinstance(receipt, dict):
            raise InstagramError("invalid_reconciliation_receipt")
        if receipt.get("outcome") == "published":
            if not item.container_id or any(
                receipt.get(k) != v
                for k, v in {
                    "fingerprint": item.fingerprint,
                    "container_id": item.container_id,
                    "account_id": item.account_id,
                    "account_generation": item.account_generation,
                }.items()
            ):
                raise InstagramError("reconciliation_correlation_mismatch")
            item.remote_media_id = remote_id(receipt.get("media_id"))
            item.state = "simulated_published"
            item.error_code = None
        elif receipt.get("outcome") not in ("unknown", "not_found"):
            raise InstagramError("invalid_reconciliation_receipt")
        else:
            item.state = "uncertain"
    except (httpx.HTTPError, ValueError) as exc:
        if isinstance(exc, InstagramError):
            raise
        raise InstagramError("reconciliation_unavailable") from None
    audit(
        db,
        actor,
        "reel_reconciled_mock",
        item.id,
        {
            "state": item.state,
            "published": False,
            "protocol": "mock_receipt_not_meta_endpoint",
        },
    )
    db.commit()
    return item
