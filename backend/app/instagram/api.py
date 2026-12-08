"""Mock-only technical routes; no live activation switch or credential input."""

from typing import Literal
from urllib.parse import urlencode
from fastapi import APIRouter, Depends, Request, Response, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..config import settings
from ..db import database
from ..models import User
from ..security import roles, current_user, limited, COOKIE
from ..audiovisual.contracts import Contract
from . import service, reels
from .models import ReelOperation
from .provider import InstagramError, BASIC

router = APIRouter(prefix="/api/instagram", tags=["instagram-mock-only"])
FLOW_COOKIE = "slax_ig_flow"


@router.get("/connection")
def status(user: User = Depends(current_user), db: Session = Depends(database)):
    return service.status(db)


@router.post("/oauth/start")
def start(
    request: Request,
    response: Response,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    limited("ig-oauth:" + user.id, 10, 900)
    state, binding = service.begin(db, user, request.cookies.get(COOKIE, ""))
    response.set_cookie(
        FLOW_COOKIE,
        binding,
        httponly=True,
        secure=settings().environment != "test",
        samesite="lax",
        max_age=600,
        path="/api/instagram",
    )
    return {
        "mode": "mock",
        "authorization_url": "/api/instagram/mock/authorize?"
        + urlencode({"state": state}),
        "real_connection_enabled": False,
    }


@router.get("/mock/authorize")
def mock_authorize(
    state: str = Query(min_length=20, max_length=100),
    user: User = Depends(roles("admin")),
):
    service.runtime()
    return RedirectResponse(
        "/api/instagram/oauth/callback?"
        + urlencode({"state": state, "code": "mock-code-only"}),
        status_code=303,
    )


@router.get("/oauth/callback")
def callback(
    request: Request,
    state: str = Query(min_length=20, max_length=100),
    code: str = Query(default="", max_length=2048),
    error: str = Query(default="", max_length=200),
    db: Session = Depends(database),
):
    # Dedicated Lax flow cookie binds to the still-live server-side login session.
    # The regular Strict session cookie need not be sent on an external redirect.
    try:
        result = service.finish(
            db, state, request.cookies.get(FLOW_COOKIE, ""), code, bool(error)
        )
    except InstagramError as exc:
        result = exc.code
    response = RedirectResponse("/?instagram=" + result, status_code=303)
    response.delete_cookie(FLOW_COOKIE, path="/api/instagram")
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.post("/refresh")
def refresh(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    limited("ig-refresh:" + user.id, 5, 3600)
    service.refresh(db, user.id)
    return service.status(db)


@router.post("/disconnect")
def disconnect(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    return service.disconnect(db, user.id)


@router.get("/radar")
def radar(user: User = Depends(current_user), db: Session = Depends(database)):
    # Only owned media connector is prepared. No public scraping or assumed metrics.
    if not service.mock_enabled():
        return {
            "mode": "blocked",
            "items": [],
            "third_party_discovery": False,
            "metrics": None,
            "reason": "official_connection_unavailable",
        }
    _, provider, token = service.credential(db, (BASIC,))
    rows = provider.own_media(token)
    return {
        "mode": "mock",
        "items": [
            {
                "origin": "own_mock",
                "provider_id": r.get("id"),
                "author": r.get("username"),
                "link": r.get("permalink"),
                "metrics": None,
                "republication_authorized": False,
            }
            for r in rows
        ],
        "third_party_discovery": False,
        "metrics": None,
    }


class Prepare(Contract):
    publication_id: str = Field(max_length=36)


class Action(Contract):
    action: Literal["create", "poll", "publish", "cancel", "reconcile"]
    explicit_approval: bool = False


@router.get("/reels")
def history(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        reels.output(r)
        for r in db.scalars(
            select(ReelOperation).order_by(ReelOperation.created_at.desc()).limit(100)
        )
    ]


@router.post("/reels")
def prepare(
    data: Prepare,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("ig-prepare:" + user.id, 10, 900)
    return reels.output(reels.prepare(db, data.publication_id, user.id))


@router.post("/reels/{identifier}/action")
def action(
    identifier: str,
    data: Action,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    limited("ig-reel-step:" + user.id, 30, 900)
    if len(identifier) > 36:
        raise HTTPException(422, "Identificador inválido.")
    return reels.output(
        reels.reconcile(db, identifier, user.id)
        if data.action == "reconcile"
        else reels.step(db, identifier, data.action, user.id, data.explicit_approval)
    )


class SuggestionRequest(Contract):
    authorize_simulation: bool = False


@router.post("/assets/{identifier}/suggestions")
def suggestions(
    identifier: str,
    data: SuggestionRequest,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    from ..platform.models import Asset

    if not service.mock_enabled() or not data.authorize_simulation:
        raise InstagramError("suggestions_require_explicit_isolated_simulation")
    limited("ig-suggestions:" + user.id, 10, 3600)
    asset = db.get(Asset, identifier)
    if not asset or asset.kind != "video":
        raise HTTPException(404, "Vídeo não encontrado.")
    service.audit(
        db,
        user.id,
        "metadata_suggestions_mock",
        asset.id,
        {"paid_calls": 0, "saved_as_editorial_text": False},
    )
    db.commit()
    return {
        "mode": "mock",
        "ai_generated": False,
        "paid_calls": 0,
        "requires_human_review": True,
        "title": "[SIMULAÇÃO] " + asset.title[:280],
        "description": asset.description[:1000],
        "hashtags": ["#Simulacao"],
        "saved": False,
    }
