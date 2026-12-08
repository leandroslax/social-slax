"""Explicit synthetic bound approvals for isolated fixture records, never real consent."""

from app.models import Audit
from app.platform.models import Asset
from app.platform.rights import binding, media_identity


def bound_fixture(db, record, actor, uses):
    db.flush()
    proof = db.get(Asset, record.proof_asset_id)
    assert proof and proof.sha256
    db.add(
        Audit(
            actor_id=actor,
            action="platform.rights_registered",
            target_id=record.id,
            details={"uses": uses, "fixture": True},
        )
    )
    db.add(
        Audit(
            actor_id=actor,
            action="platform.rights_validate",
            target_id=record.id,
            details={
                "uses": uses,
                "proof_sha256": proof.sha256,
                "authorization_hash": binding(record, uses, proof.sha256),
                "evidence_reviewed": True,
                "media_identity": media_identity(db.get(Asset, record.asset_id)),
                "fixture": True,
            },
        )
    )
    db.flush()
