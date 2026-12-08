from datetime import timedelta
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Literal
from sqlalchemy import select, delete
from ..config import base_settings
from ..db import RootSessionLocal
from ..models import User, now
from ..security import current_user, limited, digest, COOKIE
from .context import current_workspace
from .models import Identity, Workspace, Membership, AccountSession, Invitation
from . import service

router = APIRouter(prefix="/api/workspaces", tags=["private-and-shared-workspaces"])


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Switch(Contract):
    workspace_id: UUID


class Invite(Contract):
    email: EmailStr
    role: Literal["admin", "editor", "viewer"] = "editor"


class Sharing(Contract):
    enabled: bool


class Role(Contract):
    role: Literal["admin", "editor", "viewer"]


def context():
    if not base_settings().accounts_enabled or not current_workspace.get():
        raise HTTPException(404, "Recurso indisponível.")
    return current_workspace.get()


def owner(db):
    c = context()
    person, w, m = service.membership(db, c.identity_id, c.id)
    if m.role != "owner" or w.kind != "shared":
        raise HTTPException(
            403,
            "Somente o proprietário de um espaço compartilhado pode gerenciar acessos.",
        )
    return person, w


@router.get("")
def listing(user: User = Depends(current_user)):
    if not base_settings().accounts_enabled:
        return {"enabled": False, "active_id": None, "items": [], "invitations": []}
    c = context()
    with RootSessionLocal() as db:
        rows = db.execute(
            select(Workspace, Membership)
            .join(Membership, Membership.workspace_id == Workspace.id)
            .where(
                Membership.identity_id == c.identity_id,
                Membership.active.is_(True),
                Workspace.active.is_(True),
            )
        ).all()
        person = db.get(Identity, c.identity_id)
        invites = db.execute(
            select(Invitation, Workspace)
            .join(Workspace, Workspace.id == Invitation.workspace_id)
            .where(
                Invitation.email == person.email,
                Invitation.state == "pending",
                Invitation.expires_at > now(),
                Workspace.active.is_(True),
            )
        ).all()
        return {
            "enabled": True,
            "active_id": c.id,
            "items": [
                {"id": w.id, "name": w.name, "kind": w.kind, "role": m.role}
                for w, m in rows
            ],
            "invitations": [
                {"id": i.id, "name": w.name, "role": i.role, "expires_at": i.expires_at}
                for i, w in invites
            ],
        }


@router.post("/switch")
def switch(
    data: Switch,
    request: Request,
    response: Response,
    user: User = Depends(current_user),
):
    c = context()
    with RootSessionLocal() as db:
        person, w, m = service.membership(db, c.identity_id, str(data.workspace_id))
        service.local_user(service.runtime(w, person, m.role))
        db.execute(
            delete(AccountSession).where(
                AccountSession.token_hash == digest(request.cookies.get(COOKIE, ""))
            )
        )
        from ..models import LoginSession

        db.execute(
            delete(LoginSession).where(
                LoginSession.token_hash == digest(request.cookies.get(COOKIE, ""))
            )
        )
        service.issue(db, person, w.id, response)
        service.event(db, "workspace.switched", w.id, person.id)
        db.commit()
    return {"active_id": w.id}


@router.get("/members")
def members(user: User = Depends(current_user)):
    c = context()
    with RootSessionLocal() as db:
        service.membership(db, c.identity_id, c.id)
        rows = db.execute(
            select(Identity, Membership)
            .join(Membership, Membership.identity_id == Identity.id)
            .where(Membership.workspace_id == c.id, Membership.active.is_(True))
        ).all()
        return {
            "kind": c.kind,
            "can_manage": c.role == "owner" and c.kind == "shared",
            "can_share": c.role == "owner",
            "items": [
                {"id": p.id, "name": p.name, "email": p.email, "role": m.role}
                for p, m in rows
            ],
        }


@router.post("/invitations", status_code=201)
def invite(data: Invite, user: User = Depends(current_user)):
    limited("workspace-invite:" + user.id, 20, 3600)
    with RootSessionLocal() as db:
        person, w = owner(db)
        email = str(data.email).lower()
        if email == person.email:
            raise HTTPException(409, "Você já é o proprietário.")
        existing = db.scalar(
            select(Invitation).where(
                Invitation.workspace_id == w.id,
                Invitation.email == email,
                Invitation.state == "pending",
                Invitation.expires_at > now(),
            )
        )
        if existing:
            return {
                "id": existing.id,
                "state": "pending",
                "notification": "in_app_only",
            }
        item = Invitation(
            workspace_id=w.id,
            email=email,
            role=data.role,
            created_by=person.id,
            expires_at=now() + timedelta(days=7),
        )
        db.add(item)
        db.flush()
        service.event(
            db,
            "workspace.invited",
            w.id,
            person.id,
            {"invitation_id": item.id, "role": data.role},
        )
        db.commit()
        return {"id": item.id, "state": "pending", "notification": "in_app_only"}


@router.post("/invitations/{identifier}/accept")
def accept(identifier: UUID, user: User = Depends(current_user)):
    c = context()
    with RootSessionLocal() as db:
        person = db.get(Identity, c.identity_id)
        item = db.scalar(
            select(Invitation).where(Invitation.id == str(identifier)).with_for_update()
        )
        if not item or item.email != person.email:
            raise HTTPException(404, "Convite não disponível.")
        if item.state == "accepted" and item.accepted_by == person.id:
            return {"state": "accepted"}
        if item.state != "pending" or service.utc(item.expires_at) <= now():
            raise HTTPException(409, "Convite expirado ou revogado.")
        w = db.get(Workspace, item.workspace_id)
        if not w or not w.active or w.kind != "shared":
            raise HTTPException(409, "Espaço indisponível.")
        service.membership(db, item.created_by, w.id)
        service.materialize(person, w, item.role)
        m = db.get(Membership, (w.id, person.id))
        if not m:
            m = Membership(workspace_id=w.id, identity_id=person.id, role=item.role)
            db.add(m)
        else:
            m.active = True
            m.role = item.role
        item.state = "accepted"
        item.accepted_by = person.id
        service.event(
            db, "workspace.invitation_accepted", w.id, person.id, {"role": item.role}
        )
        db.commit()
        return {"state": "accepted", "workspace_id": w.id}


@router.post("/invitations/{identifier}/revoke")
def revoke_invitation(identifier: UUID, user: User = Depends(current_user)):
    with RootSessionLocal() as db:
        person, w = owner(db)
        item = db.scalar(select(Invitation).where(Invitation.id == str(identifier)).with_for_update())
        if not item or item.workspace_id != w.id:
            raise HTTPException(404, "Convite não disponível.")
        if item.state != "pending":
            raise HTTPException(409, "Convite já encerrado.")
        item.state = "revoked"
        service.event(
            db,
            "workspace.invitation_revoked",
            w.id,
            person.id,
            {"invitation_id": item.id},
        )
        db.commit()
        return {"state": "revoked"}


@router.post("/members/{identifier}/role")
def role(identifier: UUID, data: Role, user: User = Depends(current_user)):
    with RootSessionLocal() as db:
        person, w = owner(db)
        target = db.get(Identity, str(identifier))
        m = db.get(Membership, (w.id, str(identifier)))
        if not target or not m or not m.active or m.role == "owner":
            raise HTTPException(409, "Acesso não pode ser alterado.")
        service.materialize(target, w, data.role)
        m.role = data.role
        service.event(
            db,
            "workspace.role_changed",
            w.id,
            person.id,
            {"target_id": target.id, "role": data.role},
        )
        db.commit()
        return {"role": data.role}


@router.post("/members/{identifier}/revoke")
def revoke(identifier: UUID, user: User = Depends(current_user)):
    with RootSessionLocal() as db:
        person, w = owner(db)
        target = db.get(Identity, str(identifier))
        m = db.get(Membership, (w.id, str(identifier)))
        if not target or not m or m.role == "owner":
            raise HTTPException(409, "Proprietário não pode ser removido.")
        service.materialize(target, w, m.role, active=False)
        m.active = False
        db.execute(
            delete(AccountSession).where(
                AccountSession.identity_id == target.id,
                AccountSession.workspace_id == w.id,
            )
        )
        service.event(
            db, "workspace.access_revoked", w.id, person.id, {"target_id": target.id}
        )
        db.commit()
        return {"active": False}


@router.get("/invitations")
def sent(user: User = Depends(current_user)):
    with RootSessionLocal() as db:
        _, w = owner(db)
        return [
            {
                "id": i.id,
                "email": i.email,
                "role": i.role,
                "state": i.state,
                "expires_at": i.expires_at,
            }
            for i in db.scalars(
                select(Invitation)
                .where(Invitation.workspace_id == w.id)
                .order_by(Invitation.created_at.desc())
                .limit(100)
            )
        ]


@router.get("/events")
def own_events(user: User = Depends(current_user)):
    from .models import AccountEvent

    c = context()
    if c.role not in ("owner", "admin"):
        raise HTTPException(403, "Permissão insuficiente.")
    with RootSessionLocal() as db:
        return [
            {"action": e.action, "details": e.details, "created_at": e.created_at}
            for e in db.scalars(
                select(AccountEvent)
                .where(AccountEvent.workspace_id == c.id)
                .order_by(AccountEvent.created_at.desc())
                .limit(100)
            )
        ]


@router.post('/sharing')
def sharing(data:Sharing,user:User=Depends(current_user)):
    c=context()
    with RootSessionLocal() as db:
        person,w,m=service.membership(db,c.identity_id,c.id)
        if m.role!='owner' or w.owner_id!=person.id:raise HTTPException(403,'Somente o proprietário pode compartilhar este perfil.')
        if not data.enabled:
            others=list(db.scalars(select(Membership).where(Membership.workspace_id==w.id,Membership.identity_id!=person.id,Membership.active.is_(True))))
            pending=list(db.scalars(select(Invitation).where(Invitation.workspace_id==w.id,Invitation.state=='pending',Invitation.expires_at>now())))
            if others or pending:raise HTTPException(409,'Revogue os acessos e convites pendentes antes de voltar ao modo individual.')
        w.kind='shared' if data.enabled else 'private'
        service.event(db,'workspace.sharing_enabled' if data.enabled else 'workspace.sharing_disabled',w.id,person.id)
        db.commit();return {'kind':w.kind}
