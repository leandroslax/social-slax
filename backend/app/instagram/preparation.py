"""Instagram-first preparation. No live OAuth, token ingestion, network or publishing.

Reported account properties never become provider-verified permissions. All live
capabilities stay false even if somebody adds credentials to the environment.
"""

from dataclasses import dataclass
from typing import Protocol
from ..platform.service import publication_hash, rights_for
from ..platform.models import Asset
from ..professional.finance import FinanceError, digest
from ..professional.models import VideoVersion
from ..audiovisual.models import AudiovisualPlan
from ..professional.finance import current_plan
from sqlalchemy import select


@dataclass(frozen=True)
class ConnectionPlan:
    platform: str = "instagram"
    login_strategy: str = "instagram_login_proposed"
    connected: bool = False
    connect_enabled: bool = False
    publish_enabled: bool = False
    status: str = "blocked_meta_developer_registration"


class FutureTokenVault(Protocol):
    """Future boundary, NOT a token store implementation. Never return tokens to UI."""

    def revoke_account(self, account_id: str) -> None: ...
    def has_valid_credential(self, account_id: str) -> bool: ...


def preparation():
    return {
        **ConnectionPlan().__dict__,
        "phase": "technical_mock_only",
        "account": None,
        "permissions": [],
        "owner_reported_context": {
            "account_type": "BUSINESS",
            "category": "Empresa de mídia/notícias",
            "verification": "reported_by_owner_not_verified_by_api",
            "developer_registration": "temporarily_security_blocked",
        },
        "missing_dependencies": [
            "meta_developer_registration",
            "app_id",
            "app_secret",
            "access_token",
            "app_permissions_and_review",
            "meta_contract_revalidation_and_live_transport",
        ],
        "proposed_scopes": {
            "read_own_account": ["instagram_business_basic"],
            "future_explicit_publishing": [
                "instagram_business_basic",
                "instagram_business_content_publish",
            ],
        },
        "scopes_granted": [],
        "metrics": None,
        "capabilities": {
            "read_own_media": False,
            "read_insights": False,
            "discover_arbitrary_public_videos": False,
            "publish": False,
            "oauth": False,
        },
        "requirements": "Conta Empresa informada pelo proprietário. Cadastro Meta temporariamente bloqueado; App ID, App Secret e tokens indisponíveis. Conexão e publicação permanecem desligadas.",
        "future_callback_path": "/api/instagram/oauth/callback",
        "callback_registered_or_active": False,
        "callback_route_implemented_for_mocks": True,
        "media_delivery_configured": False,
        "other_platforms": "out_of_scope_initial_integration",
    }


def connection_status(platform):
    if platform == "instagram":
        return preparation() | {"initial_integration": True}
    return {
        "platform": platform,
        "connected": False,
        "account": None,
        "permissions": [],
        "status": "out_of_scope_initial_integration",
        "connect_enabled": False,
        "initial_integration": False,
        "requirements": "Fora da integração inicial. Registros editoriais anteriores são preservados; nenhum conector ativo.",
    }


def preflight(db, publication):
    """Read-only local readiness. Never grants permission or creates remote work."""
    blockers = [
        "instagram_connection_unavailable",
        "live_transport_and_media_delivery_disabled",
        "external_execution_not_authorized",
    ]
    warnings = []
    if publication.platform != "instagram":
        blockers.append("platform_out_of_initial_scope")
    editorial = (
        publication.state in ("approved", "scheduled")
        and bool(publication.approved_by)
        and publication.approved_hash == publication_hash(publication)
    )
    if not editorial:
        blockers.append("current_editorial_approval_required")
    rights = False
    try:
        rights_for(db, publication.asset_id, "instagram")
        rights = True
    except FinanceError:
        blockers.append("current_instagram_rights_required")
    asset = db.get(Asset, publication.asset_id)
    media = None
    if not asset or asset.kind != "video" or not asset.filename or not asset.sha256:
        blockers.append("managed_video_required")
    else:
        warnings.append("media_integrity_requires_final_probe")
        metadata = asset.metadata_json
        media = {
            k: metadata.get(k)
            for k in [
                "width",
                "height",
                "duration",
                "codec",
                "audio_codec",
                "audio_sample_rate",
                "fps",
            ]
        }
        if (media["width"], media["height"]) != (1080, 1920):
            blockers.append("local_vertical_export_profile_required")
        duration = media["duration"]
        if (
            isinstance(duration, bool)
            or not isinstance(duration, (float, int))
            or not 3 <= duration <= 60
        ):
            blockers.append("local_duration_profile_3_to_60s_required")
        if media["codec"] != "h264":
            warnings.append("video_codec_requires_final_probe")
        if any(media[k] is None for k in ["audio_codec", "audio_sample_rate", "fps"]):
            warnings.append("audio_and_frame_rate_require_final_probe")
        if asset.origin == "ai":
            version = db.scalar(
                select(VideoVersion).where(VideoVersion.artifact_id == asset.id)
            )
            if (
                not version
                or version.state != "approved"
                or version.sha256 != asset.sha256
            ):
                blockers.append("current_video_version_approval_required")
            else:
                try:
                    current_plan(db, db.get(AudiovisualPlan, version.plan_id))
                except (FinanceError, ValueError):
                    blockers.append("source_or_script_requires_new_review")
    # An immutable proposal fingerprint, NOT a remote idempotency guarantee.
    fingerprint = digest(
        {
            "publication": publication_hash(publication),
            "media_sha256": asset.sha256 if asset else None,
            "destination_account_id": None,
        }
    )
    return {
        "publication_id": publication.id,
        "platform": publication.platform,
        "local_editorial_approved": editorial,
        "compatible_rights_recorded": rights,
        "media_metadata": media,
        "media_integrity_verified": False,
        "blockers": blockers,
        "warnings": warnings,
        "proposal_fingerprint": fingerprint,
        "remote_account_verified": False,
        "remote_calls": 0,
        "eligible_for_external_execution": False,
        "published": False,
        "database_writes_performed": False,
    }
