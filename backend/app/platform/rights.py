"""Human rights review bound to evidence bytes and declared uses, using existing audit.

No legal truth verdict is automated. Legacy approvals lacking a bound review are
preserved but cannot authorize new usage until a fresh authorization is reviewed.
"""

import hashlib
from sqlalchemy import select
from ..models import Audit, now
from ..professional.finance import FinanceError, digest
from ..professional.storage import path_for
from .models import Asset

USES = ("republication", "production", "reference")


def utc(value):
    from datetime import timezone

    return (
        value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value
    )


def requested_uses(db, record):
    event = db.scalar(
        select(Audit)
        .where(
            Audit.target_id == record.id, Audit.action == "platform.rights_registered"
        )
        .order_by(Audit.created_at.desc(), Audit.id.desc())
    )
    return event.details.get("uses", []) if event else []


def media_identity(asset):
    return digest(
        [
            asset.id,
            asset.origin,
            asset.kind,
            asset.filename,
            asset.sha256,
            asset.creator,
            asset.original_url,
            asset.platform,
            asset.published_at.isoformat() if asset.published_at else None,
            asset.metadata_json.get("ownership_declaration"),
        ]
    )


def binding(record, uses, proof_sha):
    return digest(
        {
            "asset_id": record.asset_id,
            "holder": record.holder,
            "granted_by": record.granted_by,
            "granted_at": utc(record.granted_at).isoformat(),
            "expires_at": utc(record.expires_at).isoformat()
            if record.expires_at
            else None,
            "networks": sorted(set(record.networks)),
            "uses": sorted(set(uses)),
            "scope": record.scope,
            "reference": record.confirmation_reference,
            "proof_asset_id": record.proof_asset_id,
            "proof_sha256": proof_sha,
        }
    )


def proof_for(db, record):
    proof = db.get(Asset, record.proof_asset_id)
    if not proof or proof.kind != "proof" or not proof.filename or not proof.sha256:
        raise FinanceError("rights_evidence_required")
    try:
        path = path_for(proof.filename)
        with path.open("rb") as file:
            actual = hashlib.file_digest(file, "sha256").hexdigest()
        if actual != proof.sha256:
            raise ValueError()
    except (ValueError, OSError):
        raise FinanceError("rights_evidence_integrity_failed") from None
    return proof


def complete(record):
    return (
        all(
            isinstance(v, str) and len(v.strip()) >= 3
            for v in (record.holder, record.granted_by, record.confirmation_reference)
        )
        and bool(record.granted_at)
        and len(record.scope.strip()) >= 20
        and bool(record.networks)
    )


def approval_details(db, record, uses):
    if not complete(record) or utc(record.granted_at) > now():
        raise FinanceError("complete_authorization_identity_and_scope_required")
    if record.expires_at and utc(record.expires_at) <= now():
        raise FinanceError("authorization_expired")
    if not uses or not set(uses) <= set(USES):
        raise FinanceError("authorized_use_required")
    declared = requested_uses(db, record)
    if not set(uses) <= set(declared):
        raise FinanceError("use_not_in_registered_authorization")
    proof = proof_for(db, record)
    return {
        "uses": sorted(set(uses)),
        "proof_sha256": proof.sha256,
        "authorization_hash": binding(record, uses, proof.sha256),
        "evidence_reviewed": True,
        "media_identity": media_identity(db.get(Asset, record.asset_id)),
    }


def review_out(db, record, verify_bytes=False):
    declared = requested_uses(db, record)
    proof = db.get(Asset, record.proof_asset_id)
    proof_ok = bool(proof and proof.kind == "proof" and proof.filename and proof.sha256)
    reason = None
    if not complete(record):
        reason = "incomplete_authorization"
    elif utc(record.granted_at) > now():
        reason = "authorization_not_yet_valid"
    elif record.expires_at and utc(record.expires_at) <= now():
        reason = "authorization_expired"
    elif not declared:
        reason = "legacy_scope_requires_new_authorization"
    elif not proof_ok:
        reason = "rights_evidence_required"
    if verify_bytes and proof_ok:
        try:
            proof_for(db, record)
        except FinanceError:
            reason = "rights_evidence_integrity_failed"
            proof_ok = False
    approval = db.scalar(
        select(Audit)
        .where(Audit.target_id == record.id, Audit.action == "platform.rights_validate")
        .order_by(Audit.created_at.desc(), Audit.id.desc())
    )
    uses = approval.details.get("uses", []) if approval else []
    bound = bool(
        complete(record)
        and approval
        and approval.actor_id
        and record.reviewer_id == approval.actor_id
        and proof_ok
        and approval.details.get("evidence_reviewed")
        and approval.details.get("media_identity")
        == media_identity(db.get(Asset, record.asset_id))
        and approval.details.get("authorization_hash")
        == binding(record, uses, proof.sha256)
    )
    effective = record.state == "validated" and reason is None and bound
    return {
        "id": record.id,
        "state": "expired"
        if record.expires_at and utc(record.expires_at) <= now()
        else record.state,
        "networks": record.networks,
        "expires_at": record.expires_at,
        "declared_uses": declared,
        "approved_uses": uses,
        "approval_ready": record.state == "in_review" and reason is None,
        "effective": effective,
        "blocking_reason": reason
        or (
            "review_binding_changed"
            if record.state == "validated" and not bound
            else None
            if effective
            else "human_evidence_review_required"
        ),
        "bound_human_review": bound,
        "proof_available": proof_ok,
        "proof_bytes_checked": verify_bytes,
    }


def authorized(db, record, network, use):
    if network not in record.networks:
        return False
    result = review_out(db, record, verify_bytes=True)
    return result["effective"] and use in result["approved_uses"]
