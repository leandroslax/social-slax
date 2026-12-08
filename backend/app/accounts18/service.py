"""Central authentication; business sessions/storage/brokers are workspace-scoped."""

import secrets
from datetime import timedelta, timezone
from pathlib import Path
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from ..config import base_settings
from ..db import RootSessionLocal, SessionLocal
from ..models import User, LoginSession, now
from .models import (
    Identity,
    Workspace,
    Membership,
    AccountSession,
    AccountEvent,
)
from .context import current_workspace, WorkspaceContext


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def event(db, action, workspace=None, identity=None, details=None):
    db.add(
        AccountEvent(
            action=action,
            workspace_id=workspace,
            identity_id=identity,
            details=details or {},
        )
    )


def runtime(workspace, identity, role):
    cfg = base_settings()
    if workspace.runtime.get("root") is True:
        return WorkspaceContext(
            workspace.id, workspace.name, workspace.kind, identity.id, role, cfg
        )
    data = workspace.runtime
    if cfg.environment == "test" and str(data.get("database_url", "")).startswith(
        "sqlite:///"
    ):
        clone = cfg.model_copy(
            update={
                "database_url": data["database_url"],
                "redis_url": data["redis_url"],
                "media_root": data["media_root"],
                **{
                    k: data["media_root"] + v
                    for k, v in {
                        "pro_media_root": "/professional",
                        "av35_root": "/production35",
                        "av_generation_root": "/audiovisual-test",
                        "videoapi_root": "/videoapi",
                        "reshare_root": "/reshare",
                    }.items()
                },
            }
        )
    else:
        expected = "/data/workspaces/" + workspace.id
        secret = "/run/secrets/accounts18/" + workspace.id
        if data.get("media_root") != expected or data.get("secret_dir") != secret:
            raise HTTPException(503, "Ambiente não configurado corretamente.")
        ident = 'accounts18_' + workspace.id.replace('-', '')
        if data.get('db_host') != 'accounts18-' + workspace.id + '-db' or data.get('redis_host') != 'accounts18-' + workspace.id + '-redis' or data.get('db_name') != ident or data.get('db_user') != ident:
            raise HTTPException(503, "Destino de ambiente inválido.")
        clone = cfg.model_copy(
            update={
                "database_url": "",
                "db_host": data["db_host"],
                "db_user": data["db_user"],
                "db_name": data["db_name"],
                "postgres_password_file": secret + "/app_password",
                "redis_password_file": secret + "/redis_password",
                "redis_host": data["redis_host"],
                "redis_url": "redis://:"
                + __import__("urllib.parse", fromlist=["quote"]).quote(
                    Path(secret + "/redis_password").read_text().strip(), safe=""
                )
                + "@"
                + data["redis_host"]
                + ":6379/0",
                "media_root": expected,
                "pro_secret_dir": secret + "/providers",
                "instagram_vault_key_file": secret + "/instagram_keys",
                "youtube_vault_key_file": secret + "/youtube_keys",
                "social_vault_key_file": secret + "/social_keys",
                **{
                    k: expected + v
                    for k, v in {
                        "pro_media_root": "/professional",
                        "av35_root": "/production35",
                        "av_generation_root": "/audiovisual-test",
                        "videoapi_root": "/videoapi",
                        "reshare_root": "/reshare",
                    }.items()
                },
                "pro_youtube_read_enabled": False,
                "pro_asr_authorized": False,
                "av_qwen_enabled": False,
                "av_qwen_real_authorized": False,
                "pro_paid_enabled": False,
            }
        )
    # A private owner's external subscription is not delegated to other workspaces.
    clone = clone.model_copy(
        update={
            "editor_alibaba_enabled": False,
            "editor_alibaba_authorized": False,
            "editor_alibaba_budget_micro_usd": 0,
            "editor_alibaba_key_file": "",
            "editor_opencode_authorized": False,
            "editor_opencode_socket": "",
            "editor_opencode_model": "",
        }
    )
    return WorkspaceContext(
        workspace.id, workspace.name, workspace.kind, identity.id, role, clone
    )


def membership(db, identity_id, workspace_id):
    user = db.get(Identity, identity_id)
    w = db.get(Workspace, workspace_id)
    m = db.get(Membership, (workspace_id, identity_id))
    if not user or not user.active or not w or not w.active or not m or not m.active:
        raise HTTPException(404, "Ambiente não disponível.")
    return user, w, m


def resolve(token):
    from ..security import digest

    if not token:
        return None
    key = digest(token)
    with RootSessionLocal() as db:
        session = db.get(AccountSession, key)
        if not session:
            # Adopt only authentic legacy root sessions, never arbitrary client workspace IDs.
            legacy = db.get(LoginSession, key)
            person = db.get(Identity, legacy.user_id) if legacy else None
            if not legacy or utc(legacy.expires_at) <= now() or not person:
                return None
            try:
                person, w, m = membership(db, person.id, person.default_workspace_id)
            except HTTPException:
                return None
            if not w.runtime.get("root"):
                return None
            session = AccountSession(
                token_hash=key,
                identity_id=person.id,
                workspace_id=w.id,
                expires_at=legacy.expires_at,
            )
            db.add(session)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                session = db.get(AccountSession, key)
        if not session or utc(session.expires_at) <= now():
            return None
        try:
            person, w, m = membership(db, session.identity_id, session.workspace_id)
        except HTTPException:
            return None
        return runtime(w, person, m.role)


def issue(db, person, workspace_id, response):
    from ..security import digest, COOKIE

    token = secrets.token_urlsafe(48)
    db.add(
        AccountSession(
            token_hash=digest(token),
            identity_id=person.id,
            workspace_id=workspace_id,
            expires_at=now() + timedelta(hours=base_settings().session_hours),
        )
    )
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=base_settings().environment != "test",
        samesite="strict",
        max_age=base_settings().session_hours * 3600,
        path="/",
    )


def local_user(context):
    mark = current_workspace.set(context)
    try:
        with SessionLocal() as db:
            user = db.get(User, context.identity_id)
            if (
                not user
                or not user.active
                or user.role != ("admin" if context.role == "owner" else context.role)
            ):
                raise HTTPException(403, "Acesso ao ambiente indisponível.")
            return {
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "role": user.role,
                "active": user.active,
            }
    finally:
        current_workspace.reset(mark)


def login(data, request, response):
    from ..security import passwords, dummy_hash, limited

    email = str(data.email).lower()
    limited("login-ip:" + request.client.host, 30, 900)
    limited(
        "login-account:" + __import__("hashlib").sha256(email.encode()).hexdigest(),
        base_settings().login_account_limit,
        900,
    )
    with RootSessionLocal() as db:
        person = db.scalar(select(Identity).where(Identity.email == email))
        primary=db.get(Workspace,person.default_workspace_id) if person else None
        legacy = db.get(User, person.id) if person and primary and primary.runtime.get("root") else None
        stored = (
            legacy.password_hash
            if legacy
            else person.password_hash
            if person
            else dummy_hash
        )
        valid = passwords.verify(data.password, stored)
        if not valid or not person or not person.active or base_settings().public_signup_enabled and person.email_verified_at is None or legacy and not legacy.active:
            event(db, "auth.login_failed")
            db.commit()
            raise HTTPException(401, "E-mail ou senha inválidos.")
        person, w, m = membership(db, person.id, person.default_workspace_id)
        if legacy:
            person.password_hash = legacy.password_hash
        result = local_user(runtime(w, person, m.role))
        issue(db, person, w.id, response)
        event(db, "auth.login", w.id, person.id)
        db.commit()
        return result


def logout(request, response):
    from ..security import COOKIE, digest

    key = digest(request.cookies.get(COOKIE, ""))
    context = current_workspace.get()
    with RootSessionLocal() as db:
        db.execute(delete(AccountSession).where(AccountSession.token_hash == key))
        db.execute(delete(LoginSession).where(LoginSession.token_hash == key))
        event(db, "auth.logout", context.id, context.identity_id)
        db.commit()
    response.delete_cookie(COOKIE, path="/")


def change_password(data, request, response):
    from ..security import passwords, limited

    context = current_workspace.get()
    limited("password:" + context.identity_id, 5, 900)
    with RootSessionLocal() as db:
        person = db.get(Identity, context.identity_id)
        if not passwords.verify(data.current_password, person.password_hash):
            raise HTTPException(400, "Senha atual incorreta.")
        person.password_hash = passwords.hash(data.new_password)
        primary=db.get(Workspace,person.default_workspace_id)
        legacy = db.get(User, person.id) if primary and primary.runtime.get("root") else None
        if legacy:
            legacy.password_hash = person.password_hash
        db.execute(
            delete(AccountSession).where(AccountSession.identity_id == person.id)
        )
        db.execute(delete(LoginSession).where(LoginSession.user_id == person.id))
        issue(db, person, context.id, response)
        event(db, "auth.password_changed", context.id, person.id)
        db.commit()


def materialize(person, w, role, active=True):
    context = runtime(w, person, role)
    mark = current_workspace.set(context)
    try:
        with SessionLocal() as db:
            user = db.get(User, person.id)
            if not user:
                user = User(
                    id=person.id,
                    email=person.email,
                    name=person.name,
                    password_hash="!central-auth-only",
                    role="admin" if role == "owner" else role,
                    active=active,
                )
                db.add(user)
            else:
                user.role = "admin" if role == "owner" else role
                user.active = active
            db.commit()
    finally:
        current_workspace.reset(mark)
