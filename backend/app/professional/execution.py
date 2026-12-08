"""Durable submit/poll/cancel service. All real calls require financial admission."""

import base64
import hashlib
from datetime import timezone, timedelta
from ..models import now, uid, Audit
from ..intelligence.fetch import fetch, validate_url
from ..config import settings
from ..platform.models import Asset
from .models import FinancialGrant, ProviderLicense
from .clients import LiveClient, ProviderFailure, credential, quote
from .finance import reserve, FinanceError
from .storage import save_bytes


def validate_license(db, provider):
    license = db.get(ProviderLicense, provider)
    if not license:
        raise FinanceError("provider_commercial_license_required")
    expiration = (
        license.expires_at.replace(tzinfo=timezone.utc)
        if license.expires_at.tzinfo is None
        else license.expires_at
    )
    if (
        not license.commercial_use
        or expiration <= now()
        or not db.get(Asset, license.proof_asset_id)
    ):
        raise FinanceError("provider_commercial_license_required")
    from .storage import path_for

    proof = db.get(Asset, license.proof_asset_id)
    try:
        if (
            proof.kind != "proof"
            or hashlib.sha256(path_for(proof.filename).read_bytes()).hexdigest()
            != proof.sha256
        ):
            raise ValueError()
    except (ValueError, TypeError):
        raise FinanceError("provider_license_proof_invalid") from None


def submit(db, grant_id, req, transport=None):
    # Validate capability, credentials, voice and image before reserving/spending.
    if not settings().pro_paid_enabled:
        raise FinanceError("paid_execution_disabled")
    grant_record = db.get(FinancialGrant, grant_id)
    if not grant_record:
        raise FinanceError("grant_not_found")
    from ..audiovisual.models import AudiovisualPlan
    from ..audiovisual.contracts import ScenePlan

    authorized_plan = ScenePlan.model_validate(
        db.get(AudiovisualPlan, grant_record.plan_id).content
    )
    if req.kind in ("voice", "script") and req.prompt != " ".join(
        scene.narration for scene in authorized_plan.scenes
    ):
        raise FinanceError("paid_prompt_outside_authorized_plan")
    if req.kind in ("image", "video") and req.prompt not in {
        scene.visual_brief for scene in authorized_plan.scenes
    }:
        raise FinanceError("paid_prompt_outside_authorized_plan")
    amount = quote(req)
    validate_license(db, req.provider)
    if transport is None:
        credential(req.provider)
    if req.provider == "elevenlabs":
        import re

        if not re.fullmatch(r"[a-zA-Z0-9_-]{8,80}", settings().pro_elevenlabs_voice_id):
            raise ProviderFailure("voice_not_configured")
    image = None
    if req.kind == "video":
        # Only operator-verified managed images, never arbitrary remote input URLs.
        from ..platform.service import rights_for
        from .storage import path_for

        asset = db.get(Asset, req.image_asset or "")
        if not asset or asset.kind != "image":
            raise ProviderFailure("licensed_image_required")
        rights_for(db, asset.id, "production")
        path = path_for(asset.filename)
        if hashlib.sha256(path.read_bytes()).hexdigest() != asset.sha256:
            raise ProviderFailure("media_hash_mismatch")
        if path.suffix.lower() not in (".png", ".jpg"):
            raise ProviderFailure("licensed_image_required")
        image = (
            "data:image/"
            + ("png" if path.suffix == ".png" else "jpeg")
            + ";base64,"
            + base64.b64encode(path.read_bytes()).decode()
        )
    item, fresh = reserve(
        db,
        grant_id,
        req.key,
        req.provider,
        req.kind,
        req.model_dump(exclude={"key"})
        | {
            "configured_voice_id": settings().pro_elevenlabs_voice_id
            if req.kind == "voice"
            else None,
            "editorial_model": settings().pro_openai_model
            if req.kind == "script"
            else None,
        },
        amount,
    )
    if not fresh:
        return item
    try:
        result = LiveClient(req.provider, transport).submit(req, image)
        item.state = result.pop("state")
        item.remote_id = result.pop("remote_id", None)
        if "audio" in result:
            raw = result.pop("audio")
            identifier = uid()
            name, sha, metadata = save_bytes(raw, identifier, "audio")
            grant = db.get(FinancialGrant, grant_id)
            db.add(
                Asset(
                    id=identifier,
                    created_by=grant.created_by,
                    origin="ai",
                    kind="audio",
                    filename=name,
                    sha256=sha,
                    title="Narração PT-BR",
                    metadata_json=metadata,
                )
            )
            result["audio_asset_id"] = identifier
        item.result = result
        item.updated_at = now()
        db.commit()
    except Exception as error:
        # Even invalid 200 response or disk failure may have incurred charges.
        item.state = "uncertain"
        item.error = (
            str(error)
            if isinstance(error, (ProviderFailure, FinanceError))
            else "post_submission_processing_failed"
        )
        item.updated_at = now()
        db.commit()
    return item


def poll(db, item, transport=None):
    if (
        item.state not in ("pending", "cancel_pending")
        or not item.remote_id
        or item.provider != "runway"
    ):
        raise FinanceError("operation_not_pollable")
    if item.polls >= 30 or (
        now()
        - (
            item.created_at.replace(tzinfo=timezone.utc)
            if item.created_at.tzinfo is None
            else item.created_at
        )
    ) > timedelta(minutes=10):
        item.state = "uncertain"
        item.error = "poll_limit_reached"
        db.commit()
        return item
    item.polls += 1
    db.flush()
    try:
        result = LiveClient("runway", transport).poll(item.remote_id)
        status = result.get("status")
        if status == "SUCCEEDED":
            urls = result.get("output")
            if not isinstance(urls, list) or len(urls) != 1:
                raise ProviderFailure("invalid_output")
            url = urls[0]
            _, host = validate_url(url)
            allowed = {
                h.strip() for h in settings().pro_download_hosts.split(",") if h.strip()
            }
            if host not in allowed:
                raise ProviderFailure("output_host_requires_review")
            # DNS pinned, no proxies, private IPs or cross-host redirects; size bounded.
            doc = fetch(url, max_bytes=32_000_000, expected_host=host)
            if doc.status != 200:
                raise ProviderFailure("output_download_failed")
            identifier = uid()
            if item.operation == "video":
                name, sha, metadata = save_bytes(doc.body, identifier, "video")
            else:
                name, sha, metadata = save_bytes(doc.body, identifier, "proof")
                if metadata["extension"] not in ("png", "jpg"):
                    raise ProviderFailure("invalid_image_output")
            grant = db.get(FinancialGrant, item.grant_id)
            db.add(
                Asset(
                    id=identifier,
                    created_by=grant.created_by,
                    origin="ai",
                    kind="video" if item.operation == "video" else "image",
                    filename=name,
                    sha256=sha,
                    title="Ilustração gerada por IA",
                    metadata_json=metadata,
                )
            )
            item.result = {
                "asset_id": identifier,
                "sha256": hashlib.sha256(doc.body).hexdigest(),
                "illustration": True,
                "rights_review_required": True,
            }
            item.state = "completed"
        elif status in ("FAILED", "CANCELED"):
            item.state = "failed" if status == "FAILED" else "cancelled"
        elif status not in ("PENDING", "RUNNING", "THROTTLED"):
            raise ProviderFailure("invalid_remote_state")
        item.updated_at = now()
        db.commit()
    except Exception:
        # Keep remote ID and reservations; operator may retry bounded GET, never POST.
        item.error = "poll_or_download_failed"
        item.updated_at = now()
        db.commit()
    return item


def cancel(db, item, actor, transport=None):
    item.cancel_requested = True
    db.add(
        Audit(
            actor_id=actor,
            action="professional.cancel_requested",
            target_id=item.id,
            details={"refund_guaranteed": False},
        )
    )
    if item.state == "pending" and item.remote_id:
        item.state = "cancel_pending"
        db.commit()
        try:
            LiveClient(item.provider, transport).cancel(item.remote_id)
            item.state = "cancelled"
        except ProviderFailure:
            item.error = "remote_cancel_unconfirmed"
    elif item.state == "submitting":
        item.state = "uncertain"
    db.commit()
    return item
