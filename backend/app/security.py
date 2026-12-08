import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import redis
from fastapi import Depends, HTTPException, Request, Response
from pwdlib import PasswordHash
from sqlalchemy import delete
from sqlalchemy.orm import Session

from .config import settings
from .db import database
from .models import LoginSession, User

passwords = PasswordHash.recommended()
dummy_hash = passwords.hash(secrets.token_urlsafe(32))


class WorkspaceCache:
    def __init__(self):
        self.clients = {}

    def client(self):
        url = settings().redis_url
        if url not in self.clients:
            self.clients[url] = redis.Redis.from_url(
                url, socket_connect_timeout=2, socket_timeout=2
            )
        return self.clients[url]

    def __getattr__(self, name):
        return getattr(self.client(), name)


cache = WorkspaceCache()
COOKIE = "slax_session"


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def limited(key, limit, seconds):
    try:
        # Transaction ensures the counter always has a TTL, even after client failure.
        with cache.pipeline(transaction=True) as pipe:
            pipe.incr("rate:" + key)
            pipe.expire("rate:" + key, seconds, nx=True)
            count, _ = pipe.execute()
        if count > limit:
            raise HTTPException(
                429,
                "Muitas tentativas. Aguarde alguns minutos.",
                headers={"Retry-After": str(seconds)},
            )
    except redis.RedisError:
        raise HTTPException(
            503, "Proteção de acesso temporariamente indisponível."
        ) from None


def current_user(request: Request, db: Session = Depends(database)):
    if settings().accounts_enabled:
        from .accounts18.context import current_workspace

        context = current_workspace.get()
        if not context:
            raise HTTPException(401, "Entre para continuar.")
        user = db.get(User, context.identity_id)
        expected = "admin" if context.role == "owner" else context.role
        if not user or not user.active or user.role != expected:
            raise HTTPException(
                403, "O acesso ao ambiente foi revogado ou está indisponível."
            )
        return user
    token = request.cookies.get(COOKIE, "")
    session = db.get(LoginSession, digest(token)) if token else None
    if not session:
        raise HTTPException(401, "Entre para continuar.")
    expiration = (
        session.expires_at.replace(tzinfo=timezone.utc)
        if session.expires_at.tzinfo is None
        else session.expires_at
    )
    user = db.get(User, session.user_id)
    if expiration <= datetime.now(timezone.utc) or not user or not user.active:
        raise HTTPException(401, "Sessão expirada. Entre novamente.")
    return user


def roles(*allowed):
    def check(user: User = Depends(current_user)):
        if user.role not in allowed:
            raise HTTPException(403, "Seu perfil não permite esta ação.")
        return user

    return check


def issue_session(db, user, response: Response):
    token = secrets.token_urlsafe(48)
    db.execute(
        delete(LoginSession).where(LoginSession.expires_at < datetime.now(timezone.utc))
    )
    db.add(
        LoginSession(
            token_hash=digest(token),
            user_id=user.id,
            expires_at=datetime.now(timezone.utc)
            + timedelta(hours=settings().session_hours),
        )
    )
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=settings().environment != "test",
        samesite="strict",
        max_age=settings().session_hours * 3600,
        path="/",
    )
