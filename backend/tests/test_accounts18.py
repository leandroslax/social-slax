"""Real independent SQLite databases, central auth, session binding and invitation RBAC."""

import uuid
from datetime import timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from app.main import app
from app.config import settings
from app.db import Base, RootSessionLocal
from app.models import User, EditorialSettings, Brief, now
from app import security
from app.accounts18.models import (
    Identity,
    Workspace,
    Membership,
    AccountSession,
    Invitation,
)
from app.accounts18.context import current_workspace
from app.accounts18 import service


@pytest.fixture
def accounts(admin, monkeypatch, tmp_path):
    with RootSessionLocal() as db:
        legacy = db.scalar(select(User))
        rootid = legacy.id
        rootws = str(uuid.uuid4())
        raphid = str(uuid.uuid4())
        raphws = str(uuid.uuid4())
        sharedws = str(uuid.uuid4())
        db.add_all(
            [
                Identity(
                    id=rootid,
                    email=legacy.email,
                    name=legacy.name,
                    password_hash=legacy.password_hash,
                    default_workspace_id=rootws,
                ),
                Identity(
                    id=raphid,
                    email="raphael@example.com",
                    name="Raphael",
                    password_hash=security.passwords.hash("synthetic-raphael-password"),
                    default_workspace_id=raphws,
                ),
            ]
        )
        db.flush()
        for wid, name, kind, owner, isroot in [
            (rootws, "Root privado", "private", rootid, True),
            (raphws, "Raphael privado", "private", raphid, False),
            (sharedws, "Rede compartilhada", "shared", rootid, False),
        ]:
            data = (
                {"root": True}
                if isroot
                else {
                    "database_url": "sqlite:///" + str(tmp_path / (wid + ".db")),
                    "redis_url": "redis://accounts18-" + wid + ":6379/0",
                    "media_root": str(tmp_path / wid),
                }
            )
            if not isroot:
                e = create_engine(data["database_url"])
                Base.metadata.create_all(e)
                from sqlalchemy.orm import Session

                with Session(e) as leaf:
                    leaf.add(EditorialSettings(id=1, brand_name=name))
                    leaf.commit()
                e.dispose()
            db.add(
                Workspace(id=wid, name=name, kind=kind, owner_id=owner, runtime=data)
            )
            db.flush()
            db.add(Membership(workspace_id=wid, identity_id=owner, role="owner"))
        db.commit()
        for wid, pid in [(raphws, raphid), (sharedws, rootid)]:
            service.materialize(db.get(Identity, pid), db.get(Workspace, wid), "owner")
    monkeypatch.setattr(settings(), "accounts_enabled", True)
    a = TestClient(app, headers={"Origin": "http://testserver", "X-Slax-Request": "1"})
    b = TestClient(app, headers={"Origin": "http://testserver", "X-Slax-Request": "1"})
    assert (
        a.post(
            "/api/auth/login",
            json={"email": "admin@example.com", "password": "a-long-test-password"},
        ).status_code
        == 200
    )
    assert (
        b.post(
            "/api/auth/login",
            json={
                "email": "raphael@example.com",
                "password": "synthetic-raphael-password",
            },
        ).status_code
        == 200
    )
    a.headers["X-Slax-Workspace"] = rootws
    b.headers["X-Slax-Workspace"] = raphws
    yield a, b, rootws, raphws, sharedws, rootid, raphid
    a.close()
    b.close()


def postbrief(client, title):
    r = client.post(
        "/api/briefs",
        json={
            "title": title,
            "category": "Tecnologia",
            "summary": "Synthetic private content",
            "sources": [],
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def switch(c, w):
    r = c.post("/api/workspaces/switch", json={"workspace_id": w})
    assert r.status_code == 200, r.text
    c.headers["X-Slax-Workspace"] = w


def test_private_databases_users_settings_ids_and_cookies_isolated(accounts):
    a, b, aw, bw, sw, aid, bid = accounts
    pa = postbrief(a, "Private owner content")
    pb = postbrief(b, "Private Raphael content")
    assert (
        a.get("/api/briefs").json()["total"]
        == b.get("/api/briefs").json()["total"]
        == 1
    )
    assert a.get("/api/briefs").json()["items"][0]["id"] == pa
    assert b.get("/api/briefs").json()["items"][0]["id"] == pb
    assert [u["id"] for u in a.get("/api/users").json()] == [aid]
    assert [u["id"] for u in b.get("/api/users").json()] == [bid]
    assert (
        b.put(
            "/api/briefs/" + pa,
            json={
                "title": "Unauthorized modified title",
                "category": "Geral",
                "sources": [],
                "version": 1,
            },
        ).status_code
        == 404
    )
    assert (
        a.get("/api/settings").json()["brand_name"]
        != b.get("/api/settings").json()["brand_name"]
    )
    assert (
        b.post("/api/workspaces/switch", json={"workspace_id": aw}).status_code == 404
    )
    b.headers["X-Slax-Workspace"] = aw
    assert (
        b.post(
            "/api/briefs",
            json={
                "title": "Forged workspace write",
                "category": "Geral",
                "sources": [],
            },
        ).status_code
        == 409
    )
    assert b.get("/api/briefs").status_code == 409
    b.headers["X-Slax-Workspace"] = bw
    assert b.get("/api/briefs").json()["items"][0]["id"] == pb
    assert (
        a.post(
            "/api/workspaces/invitations", json={"email": "raphael@example.com"}
        ).status_code
        == 403
    )


def test_shared_invitation_acceptance_roles_and_revocation(accounts):
    a, b, aw, bw, sw, aid, bid = accounts
    private_a = postbrief(a, "Owner private untouched")
    private_b = postbrief(b, "Raphael private untouched")
    switch(a, sw)
    invite = a.post(
        "/api/workspaces/invitations",
        json={"email": "raphael@example.com", "role": "admin"},
    )
    assert invite.status_code == 201
    inv = invite.json()["id"]
    assert (
        b.post("/api/workspaces/switch", json={"workspace_id": sw}).status_code == 404
    )
    assert (
        a.post("/api/workspaces/invitations/" + inv + "/accept", json={}).status_code
        == 404
    )
    assert len(b.get("/api/workspaces").json()["invitations"]) == 1
    assert (
        b.post("/api/workspaces/invitations/" + inv + "/accept", json={}).status_code
        == 200
    )
    switch(b, sw)
    shared = postbrief(b, "Shared single network draft")
    assert a.get("/api/briefs").json()["items"][0]["id"] == shared
    assert len(a.get("/api/users").json()) == 2
    assert (
        b.post(
            "/api/workspaces/invitations", json={"email": "unknown@example.com"}
        ).status_code
        == 403
    )
    assert (
        a.post(
            "/api/workspaces/members/" + bid + "/role", json={"role": "viewer"}
        ).status_code
        == 200
    )
    assert (
        b.post(
            "/api/briefs",
            json={
                "title": "Viewer write forbidden",
                "category": "Geral",
                "sources": [],
            },
        ).status_code
        == 403
    )
    assert (
        a.post("/api/workspaces/members/" + aid + "/revoke", json={}).status_code == 409
    )
    assert (
        a.post("/api/workspaces/members/" + bid + "/revoke", json={}).status_code == 200
    )
    assert b.get("/api/briefs").status_code == 401
    b.cookies.clear()
    assert (
        b.post(
            "/api/auth/login",
            json={
                "email": "raphael@example.com",
                "password": "synthetic-raphael-password",
            },
        ).status_code
        == 200
    )
    b.headers["X-Slax-Workspace"] = bw
    assert b.get("/api/briefs").json()["items"][0]["id"] == private_b
    switch(a, aw)
    assert a.get("/api/briefs").json()["items"][0]["id"] == private_a


def test_csrf_expiry_invitation_replay_and_no_global_account_creation(accounts):
    a, b, aw, bw, sw, aid, bid = accounts
    switch(a, sw)
    assert (
        a.post(
            "/api/workspaces/invitations",
            json={"email": "raphael@example.com"},
            headers={"Origin": "https://evil.invalid"},
        ).status_code
        == 403
    )
    r = a.post(
        "/api/workspaces/invitations",
        json={"email": "raphael@example.com", "role": "editor"},
    )
    iid = r.json()["id"]
    assert (
        a.post(
            "/api/workspaces/invitations",
            json={"email": "raphael@example.com", "role": "admin"},
        ).json()["id"]
        == iid
    )
    with RootSessionLocal() as db:
        db.get(Invitation, iid).expires_at = now() - timedelta(seconds=1)
        db.commit()
    assert (
        b.post("/api/workspaces/invitations/" + iid + "/accept", json={}).status_code
        == 409
    )
    assert (
        a.post(
            "/api/users",
            json={
                "email": "external@example.com",
                "name": "Unsafe shared identity",
                "password": "a-long-test-password",
                "role": "admin",
            },
        ).status_code
        == 409
    )
    assert b.get("/api/workspaces/events").status_code == 200
    assert all(
        e["action"] == "auth.login" for e in b.get("/api/workspaces/events").json()
    )


def test_media_settings_broker_and_context_reset(accounts):
    a, b, aw, bw, sw, aid, bid = accounts
    from app.accounts18.dispatch import WorkspaceDispatcher
    from unittest.mock import Mock
    from celery import Celery

    with RootSessionLocal() as db:
        ca = service.runtime(db.get(Workspace, bw), db.get(Identity, bid), "owner")
        cb = service.runtime(db.get(Workspace, sw), db.get(Identity, aid), "owner")
    assert (
        ca.config.media_root != cb.config.media_root
        and ca.config.redis_url != cb.config.redis_url
    )
    original = Celery("test", broker="redis://root:6379/0")
    original.send_task = Mock()
    proxy = WorkspaceDispatcher(original)
    sender = Mock()
    proxy.senders[bw] = sender
    mark = current_workspace.set(ca)
    try:
        proxy.send_task("slax.health")
    finally:
        current_workspace.reset(mark)
    sender.send_task.assert_called_once()
    original.send_task.assert_not_called()
    assert current_workspace.get() is None


def test_production_runtime_scopes_all_vaults_and_provider_settings(accounts, monkeypatch):
    from pathlib import Path
    _, _, _, wid, _, _, pid = accounts
    monkeypatch.setattr(settings(), "environment", "production")
    original = Path.read_text

    def secret(path, *args, **kwargs):
        if str(path) == "/run/secrets/accounts18/" + wid + "/redis_password":
            return "synthetic-private-redis-password"
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", secret)
    with RootSessionLocal() as db:
        w = db.get(Workspace, wid)
        w.runtime = {
            "media_root": "/data/workspaces/" + wid,
            "secret_dir": "/run/secrets/accounts18/" + wid,
            "db_host": "accounts18-" + wid + "-db", "db_name": "accounts18_" + wid.replace("-", ""),
            "db_user": "accounts18_" + wid.replace("-", ""), "redis_host": "accounts18-" + wid + "-redis",
        }
        cfg = service.runtime(w, db.get(Identity, pid), "owner").config
        for key in ["instagram_vault_key_file", "youtube_vault_key_file", "social_vault_key_file", "pro_secret_dir", "postgres_password_file", "redis_password_file"]:
            assert getattr(cfg, key).startswith("/run/secrets/accounts18/" + wid + "/")
        assert cfg.media_root == "/data/workspaces/" + wid
        assert cfg.redis_host == "accounts18-" + wid + "-redis"
        w.runtime = {**w.runtime, "db_host": "accounts18-unrelated-db"}
        import pytest
        from fastapi import HTTPException
        with pytest.raises(HTTPException): service.runtime(w, db.get(Identity, pid), "owner")
        assert not cfg.pro_paid_enabled and not cfg.av_qwen_real_authorized
        assert cfg.database_url == ""


def test_three_people_manage_one_shared_social_connection(accounts, tmp_path):
    from sqlalchemy.orm import Session
    from app.social.models import SocialConnection
    a, b, aw, bw, sw, aid, bid = accounts
    cid, cw = str(uuid.uuid4()), str(uuid.uuid4())
    url = 'sqlite:///' + str(tmp_path / 'third-private.db')
    e = create_engine(url)
    Base.metadata.create_all(e)
    with Session(e) as leaf:
        leaf.add(EditorialSettings(id=1, brand_name='Terceira pessoa privada'))
        leaf.commit()
    e.dispose()
    with RootSessionLocal() as db:
        person = Identity(id=cid, email='third@example.com', name='Terceira pessoa', password_hash=security.passwords.hash('third-synthetic-password'), default_workspace_id=cw)
        db.add(person);db.flush()
        w = Workspace(id=cw, name='Terceiro privado', kind='private', owner_id=cid, runtime={'database_url':url,'redis_url':'redis://accounts18-third:6379/0','media_root':str(tmp_path/'third-media')})
        db.add(w);db.flush();db.add(Membership(workspace_id=cw, identity_id=cid, role='owner'));db.commit()
        service.materialize(person,w,'owner')
    c = TestClient(app,headers={'Origin':'http://testserver','X-Slax-Request':'1'})
    assert c.post('/api/auth/login',json={'email':'third@example.com','password':'third-synthetic-password'}).status_code == 200
    c.headers['X-Slax-Workspace']=cw
    switch(a,sw)
    for client,email in [(b,'raphael@example.com'),(c,'third@example.com')]:
        invite=a.post('/api/workspaces/invitations',json={'email':email,'role':'admin'}).json()['id']
        assert client.post('/api/workspaces/invitations/'+invite+'/accept',json={}).status_code == 200
        switch(client,sw)
    # Synthetic connection exists once in the shared database; never call any provider.
    with RootSessionLocal() as db:
        mark=current_workspace.set(service.runtime(db.get(Workspace,sw),db.get(Identity,aid),'owner'))
        try:
            from app.db import SessionLocal
            with SessionLocal() as leaf:
                leaf.add(SocialConnection(platform='instagram',account_label='Conta sintética compartilhada',status='not_configured'))
                leaf.commit()
        finally:current_workspace.reset(mark)
    for client in [a,b,c]:
        rows=client.get('/api/social/connections').json()['connections']
        assert next(row for row in rows if row['platform']=='instagram')['account']=='Conta sintética compartilhada'
        assert len(client.get('/api/users').json())==3
    switch(c,cw)
    assert all(row['account']!='Conta sintética compartilhada' for row in c.get('/api/social/connections').json()['connections'])
    assert [u['id'] for u in c.get('/api/users').json()]==[cid]
    c.close()


def test_existing_owner_session_is_adopted_without_changing_private_scope(accounts, admin):
    _, _, aw, _, _, aid, _ = accounts
    response = admin.get('/api/workspaces')
    assert response.status_code == 200
    assert response.json()['active_id'] == aw
    assert admin.get('/api/auth/me').json()['id'] == aid
    token = admin.cookies.get(security.COOKIE)
    with RootSessionLocal() as db:
        central = db.get(AccountSession, security.digest(token))
        assert central and central.identity_id == aid and central.workspace_id == aw


def test_share_existing_profile_is_opt_in_and_invitee_keeps_private_login(accounts):
    a,b,aw,bw,sw,aid,bid=accounts
    assert a.get('/api/workspaces/members').json()['kind']=='private'
    assert a.post('/api/workspaces/sharing',json={'enabled':True}).status_code==200
    invitation=a.post('/api/workspaces/invitations',json={'email':'raphael@example.com','role':'admin'})
    assert invitation.status_code==201,invitation.text
    accepted=b.post('/api/workspaces/invitations/'+invitation.json()['id']+'/accept',json={})
    assert accepted.status_code==200,accepted.text
    # Materialization in root's shared profile must not replace the person's private password.
    b.post('/api/auth/logout',json={})
    login=b.post('/api/auth/login',json={'email':'raphael@example.com','password':'synthetic-raphael-password'})
    assert login.status_code==200,login.text
    b.headers['X-Slax-Workspace']=bw
    assert b.get('/api/workspaces').json()['active_id']==bw
    switch(b,aw)
    assert b.get('/api/users').status_code==200
    assert b.post('/api/workspaces/sharing',json={'enabled':False}).status_code==403
    assert a.post('/api/workspaces/sharing',json={'enabled':False}).status_code==409
    assert a.post('/api/workspaces/members/'+bid+'/revoke',json={}).status_code==200
    assert a.post('/api/workspaces/sharing',json={'enabled':False}).status_code==200
    login=b.post('/api/auth/login',json={'email':'raphael@example.com','password':'synthetic-raphael-password'})
    assert login.status_code==200,login.text


def test_private_profile_never_inherits_owner_publisher_or_ai(accounts,monkeypatch):
    a,b,aw,bw,sw,aid,bid=accounts
    monkeypatch.setenv('PUBLISH_CHAT_ENABLED','true')
    status=b.get('/api/publish-chat/status')
    assert status.status_code==200,status.text
    body=status.json();assert not body['youtube']['configured'] and not body['youtube']['channel_id'] and body['youtube']['channel_name']==''
    assert not body['ai']['alibaba_authorized'] and not body['ai']['alibaba_available']
