import secrets
from datetime import timedelta
from sqlalchemy import select, update
from ..models import now, User, LoginSession, Audit, EditorialSettings
from ..security import digest
from ..config import settings
from ..platform.service import utc
from .models import OAuthAttempt, InstagramAccount
from .provider import InstagramError, BASIC, mock_provider
from .vault import TokenVault


def mock_enabled():
    return (
        settings().environment in ("test", "development")
        and settings().instagram_mode == "mock"
    )


def runtime():
    if not mock_enabled():
        raise InstagramError("real_connection_disabled_missing_meta_approval")
    return mock_provider(), TokenVault.from_file(settings().instagram_vault_key_file)


def audit(db, actor, action, target=None, details=None):
    db.add(
        Audit(
            actor_id=actor,
            action="instagram." + action,
            target_id=target,
            details=details or {},
        )
    )


def serialize_writes(db):
    # Singleton already created by phase 1; shared lock orders connect/disconnect/refresh.
    db.scalar(
        select(EditorialSettings).where(EditorialSettings.id == 1).with_for_update()
    )


def account(db, lock=False):
    query = select(InstagramAccount).where(InstagramAccount.slot == 1)
    return db.scalar(query.with_for_update() if lock else query)


def status(db):
    item = account(db)
    state = item.state if item else "disconnected"
    if item and item.token_ciphertext and utc(item.expires_at) <= now():
        state = "expired"
    if not mock_enabled():
        state = "blocked"
    return {
        "mode": "mock" if mock_enabled() else "disabled",
        "state": state,
        "connected": False,
        "simulated_connected": state == "connected_mock",
        "account": {
            "id": item.id,
            "username": item.username,
            "verified_by": "mock_only",
        }
        if item and item.token_ciphertext and mock_enabled()
        else None,
        "permissions": item.scopes
        if item and item.token_ciphertext and mock_enabled()
        else [],
        "expires_at": item.expires_at if item and item.token_ciphertext else None,
        "real_connection_enabled": False,
        "publish_enabled": False,
        "mock_actions_enabled": mock_enabled(),
    }


def begin(db, user, session_token):
    runtime()  # fail closed if vault absent/insecure; no state or key generated implicitly
    serialize_writes(db)
    db.execute(
        update(OAuthAttempt)
        .where(OAuthAttempt.actor_id == user.id)
        .values(consumed=True, invalidated=True)
    )
    state, binding = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    db.add(
        OAuthAttempt(
            state_hash=digest(state),
            binding_hash=digest(binding),
            session_hash=digest(session_token),
            actor_id=user.id,
            expires_at=now() + timedelta(minutes=10),
        )
    )
    audit(db, user.id, "oauth_started", details={"mode": "mock"})
    db.commit()
    return state, binding


def finish(db, state, binding, code, denied=False):
    provider, vault = runtime()
    serialize_writes(db)
    attempt = db.get(OAuthAttempt, digest(state))
    session = db.get(LoginSession, attempt.session_hash) if attempt else None
    actor = db.get(User, attempt.actor_id) if attempt else None
    valid = (
        attempt
        and not attempt.consumed
        and not attempt.invalidated
        and utc(attempt.expires_at) > now()
        and secrets.compare_digest(attempt.binding_hash, digest(binding))
        and session
        and session.user_id == attempt.actor_id
        and utc(session.expires_at) > now()
        and actor
        and actor.active
        and actor.role == "admin"
    )
    if not valid:
        raise InstagramError("invalid_expired_or_replayed_state")
    claimed = db.execute(
        update(OAuthAttempt)
        .where(
            OAuthAttempt.state_hash == attempt.state_hash,
            OAuthAttempt.consumed.is_(False),
        )
        .values(consumed=True)
    ).rowcount
    if claimed != 1:
        raise InstagramError("invalid_expired_or_replayed_state")
    db.commit()  # state single-use survives provider timeout/crash
    try:
        if denied:
            raise InstagramError("consent_denied")
        if not code or len(code) > 2048:
            raise InstagramError("invalid_authorization_code")
        token = provider.exchange(
            code, "mock-app", "mock-secret-not-real", "http://mock.invalid/callback"
        )
        if not token.get("expires_in"):
            raise InstagramError("invalid_token_expiry")
        identity, scopes = (
            provider.identity(token["access_token"]),
            provider.permissions(token["access_token"]),
        )
        if BASIC not in scopes:
            raise InstagramError("basic_permission_required")
        serialize_writes(db)
        db.refresh(attempt)
        if attempt.invalidated:
            raise InstagramError("oauth_attempt_superseded")
        db.refresh(actor)
        current_session = db.scalar(
            select(LoginSession)
            .where(LoginSession.token_hash == attempt.session_hash)
            .execution_options(populate_existing=True)
        )
        if (
            not actor.active
            or actor.role != "admin"
            or not current_session
            or utc(current_session.expires_at) <= now()
        ):
            raise InstagramError("session_revoked_during_authorization")
        item = account(db, True)
        if not item:
            item = InstagramAccount(
                provider_id=identity["id"],
                username=identity["username"],
                expires_at=now(),
                updated_by=actor.id,
            )
            db.add(item)
            db.flush()
        item.generation += 1
        item.provider_id, item.username, item.scopes = (
            identity["id"],
            identity["username"],
            scopes,
        )
        item.token_ciphertext = vault.seal(
            token["access_token"], item.id, item.generation
        )
        item.expires_at = now() + timedelta(seconds=token["expires_in"])
        item.issued_at, item.updated_by, item.state = now(), actor.id, "connected_mock"
        audit(
            db, actor.id, "connected_mock", item.id, {"scopes": scopes, "mode": "mock"}
        )
        db.commit()
        return "connected_mock"
    except InstagramError as exc:
        audit(db, actor.id, "oauth_failed", details={"code": exc.code, "mode": "mock"})
        db.commit()
        raise


def credential(db, required=()):
    provider, vault = runtime()
    item = account(db, True)
    if (
        not item
        or item.state != "connected_mock"
        or item.mode != "mock"
        or not item.token_ciphertext
    ):
        raise InstagramError("connection_required")
    if utc(item.expires_at) <= now():
        raise InstagramError("token_expired_reauthorization_required")
    if not set(required).issubset(item.scopes):
        raise InstagramError("required_permissions_missing")
    token = vault.open(item.token_ciphertext, item.id, item.generation)
    try:
        current_scopes = provider.permissions(token)
        if not {BASIC, *required}.issubset(current_scopes):
            raise InstagramError("required_permissions_missing")
        if provider.identity(token)["id"] != item.provider_id:
            raise InstagramError("account_identity_changed")
    except InstagramError as exc:
        if exc.code in (
            "authentication_failed",
            "permissions_denied",
            "required_permissions_missing",
            "account_identity_changed",
        ):
            item.state, item.token_ciphertext, item.scopes = (
                "reauthorization_required",
                None,
                [],
            )
            item.generation += 1
            audit(db, None, "credential_invalidated", item.id, {"code": exc.code})
            db.commit()
        raise
    return item, provider, token


def refresh(db, actor):
    serialize_writes(db)
    item, provider, token = credential(db, (BASIC,))
    if now() - utc(item.issued_at) < timedelta(hours=24):
        raise InstagramError("token_refresh_not_yet_due")
    try:
        result = provider.refresh(token)
        if not result.get("expires_in"):
            raise InstagramError("invalid_token_expiry")
        scopes = provider.permissions(result["access_token"])
        if BASIC not in scopes:
            raise InstagramError("basic_permission_required")
        identity = provider.identity(result["access_token"])
        if identity["id"] != item.provider_id:
            raise InstagramError("account_identity_changed")
        _, vault = runtime()
        item.token_ciphertext = vault.seal(
            result["access_token"], item.id, item.generation
        )
        item.expires_at, item.issued_at, item.scopes = (
            now() + timedelta(seconds=result["expires_in"]),
            now(),
            scopes,
        )
        audit(db, actor, "token_refreshed_mock", item.id)
        db.commit()
    except InstagramError as exc:
        if exc.code in (
            "authentication_failed",
            "permissions_denied",
            "basic_permission_required",
            "account_identity_changed",
        ):
            item.state, item.token_ciphertext, item.scopes = (
                "reauthorization_required",
                None,
                [],
            )
            item.generation += 1
        audit(db, actor, "refresh_failed", item.id, {"code": exc.code})
        db.commit()
        raise


def disconnect(db, actor):
    serialize_writes(db)
    item = account(db, True)
    revoked = False
    if item:
        try:
            if item.token_ciphertext and mock_enabled():
                provider, vault = runtime()
                provider.revoke(
                    vault.open(item.token_ciphertext, item.id, item.generation)
                )
                revoked = True
        except InstagramError:
            pass  # Local purge must succeed even if upstream/key unavailable.
        item.state = (
            "disconnected"
            if revoked or not item.token_ciphertext
            else "disconnected_revocation_pending"
        )
        item.token_ciphertext, item.scopes = None, []
        item.generation += 1
        audit(db, actor, "disconnected", item.id, {"upstream_revoked_mock": revoked})
    db.execute(update(OAuthAttempt).values(consumed=True, invalidated=True))
    db.commit()
    return {
        "connected": False,
        "local_credentials_removed": True,
        "remote_revocation_confirmed": False,
        "mock_revocation_confirmed": revoked,
        "publish_enabled": False,
    }
