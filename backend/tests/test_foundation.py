from datetime import datetime, timedelta, timezone

import redis
from sqlalchemy import select

from app import security
from app.db import SessionLocal
from app.models import Audit, LoginSession, User

PAUTA = {'title': 'Uma pauta de tecnologia', 'summary': 'Contexto editorial.', 'category': 'Tecnologia',
         'sources': ['https://example.com/noticia'], 'risk': 'low'}


def test_authentication_and_single_use_bootstrap(admin):
    assert admin.get('/api/auth/me').json()['role'] == 'admin'
    assert admin.get('/api/auth/bootstrap').json() == {'required': False}
    assert admin.post('/api/auth/bootstrap', json={'name': 'Intruso', 'email': 'other@example.com',
        'password': 'another-long-password', 'token': 'x' * 48}).status_code == 409
    cookie = admin.cookies.get('slax_session')
    with SessionLocal() as db:
        assert db.scalar(select(User)).password_hash.startswith('$argon2')
        assert db.scalar(select(LoginSession)).token_hash != cookie
    assert admin.post('/api/auth/logout', json={}).status_code == 204
    assert admin.get('/api/auth/me').status_code == 401
    assert admin.post('/api/auth/login', json={'email': 'admin@example.com', 'password': 'wrong'}).status_code == 401
    assert admin.post('/api/auth/login', json={'email': 'ADMIN@example.com', 'password': 'a-long-test-password'}).status_code == 200


def test_csrf_and_unauthenticated_access(client):
    assert client.get('/api/briefs').status_code == 401
    for origin in ['https://evil.example', 'null', '']:
        assert client.post('/api/auth/login', json={'email': 'x@example.com', 'password': 'x'}, headers={'Origin': origin}).status_code == 403
    assert client.post('/api/auth/login', json={'email': 'x@example.com', 'password': 'x'}, headers={'X-Slax-Request': ''}).status_code == 403


def test_editorial_workflow_and_stale_update(admin):
    item = admin.post('/api/briefs', json=PAUTA).json()
    path = '/api/briefs/' + item['id']
    assert admin.post(path + '/review', json={'action': 'approve', 'version': 1}).status_code == 409
    item = admin.post(path + '/review', json={'action': 'submit', 'version': 1}).json()
    assert item['status'] == 'in_review'
    assert admin.post(path + '/review', json={'action': 'approve', 'version': 2}).status_code == 422
    item = admin.post(path + '/review', json={'action': 'approve', 'version': 2, 'verified': True,
        'verification_notes': 'Fatos conferidos na fonte original.'}).json()
    assert item['status'] == 'approved' and item['verified_by']
    assert admin.put(path, json={**PAUTA, 'version': 1}).status_code == 409
    item = admin.put(path, json={**PAUTA, 'version': 3, 'title': 'Pauta com fatos atualizados'}).json()
    assert item['status'] == 'draft' and item['verified_by'] is None
    assert admin.get('/api/dashboard').json()['briefs'] == {'draft': 1}
    actions = [e['action'] for e in admin.get('/api/audit').json()['items']]
    assert 'brief.approve' in actions and 'brief.edited' in actions


def test_sources_are_required_and_urls_validated(admin):
    assert admin.post('/api/briefs', json={**PAUTA, 'sources': ['javascript:alert(1)']}).status_code == 422
    item = admin.post('/api/briefs', json={**PAUTA, 'sources': [], 'risk': 'sensitive'}).json()
    path = '/api/briefs/' + item['id'] + '/review'
    admin.post(path, json={'action': 'submit', 'version': 1})
    assert admin.post(path, json={'action': 'approve', 'version': 2, 'verified': True,
        'verification_notes': 'Conferência sem fontes não é suficiente.'}).status_code == 422


def test_rbac(admin):
    assert admin.post('/api/users', json={'name': 'Leitor', 'email': 'reader@example.com',
        'password': 'a-reader-password', 'role': 'viewer'}).status_code == 201
    assert admin.post('/api/users', json={'name': 'Editor', 'email': 'editor@example.com',
        'password': 'an-editor-password', 'role': 'editor'}).status_code == 201
    admin.post('/api/auth/logout', json={})
    admin.post('/api/auth/login', json={'email': 'reader@example.com', 'password': 'a-reader-password'})
    assert admin.get('/api/dashboard').status_code == 200
    assert admin.post('/api/briefs', json=PAUTA).status_code == 403
    assert admin.get('/api/audit').status_code == 403
    assert admin.get('/api/users').status_code == 403
    admin.post('/api/auth/logout', json={})
    admin.post('/api/auth/login', json={'email': 'editor@example.com', 'password': 'an-editor-password'})
    item = admin.post('/api/briefs', json=PAUTA).json()
    path = '/api/briefs/' + item['id'] + '/review'
    assert admin.post(path, json={'action': 'submit', 'version': 1}).status_code == 200
    assert admin.post(path, json={'action': 'approve', 'version': 2, 'verified': True,
        'verification_notes': 'Fontes conferidas manualmente.'}).status_code == 403


def test_password_change_revokes_other_sessions(admin):
    old_cookie = admin.cookies.get('slax_session')
    assert admin.post('/api/auth/password', json={'current_password': 'wrong', 'new_password': 'a-new-long-password'}).status_code == 400
    assert admin.post('/api/auth/password', json={'current_password': 'a-long-test-password', 'new_password': 'a-new-long-password'}).status_code == 204
    assert admin.cookies.get('slax_session') != old_cookie
    with SessionLocal() as db:
        assert len(list(db.scalars(select(LoginSession)))) == 1
    assert admin.get('/api/auth/me').status_code == 200


def test_rate_limit_and_fail_closed(client, monkeypatch):
    for _ in range(8):
        assert client.post('/api/auth/login', json={'email': 'missing@example.com', 'password': 'wrong'}).status_code == 401
    assert client.post('/api/auth/login', json={'email': 'missing@example.com', 'password': 'wrong'}).status_code == 429
    def broken(*args, **kwargs):
        raise redis.ConnectionError()
    monkeypatch.setattr(security.cache, 'pipeline', broken)
    assert client.post('/api/auth/login', json={'email': 'another@example.com', 'password': 'wrong'}).status_code == 503


def test_expired_sessions(admin):
    with SessionLocal() as db:
        session = db.scalar(select(LoginSession))
        session.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    assert admin.get('/api/auth/me').status_code == 401


def test_production_cookie_flags(admin, monkeypatch):
    monkeypatch.setattr(security.settings(), 'environment', 'production')
    response = admin.post('/api/auth/login', json={'email': 'admin@example.com', 'password': 'a-long-test-password'})
    cookie = response.headers['set-cookie'].lower()
    assert 'httponly' in cookie and 'secure' in cookie and 'samesite=strict' in cookie
    assert 'max-age=43200' in cookie


def test_settings_and_paid_automation_locked(admin):
    result = admin.put('/api/settings', json={'brand_name': 'Minha Marca', 'editorial_tone': 'Objetivo e acessível',
        'categories': ['Brasil', 'Ciência']}).json()
    assert result['brand_name'] == 'Minha Marca'
    assert result['autonomous'] is False and result['paid_providers_enabled'] is False
    assert admin.get('/api/dashboard').json()['capabilities']['publish'] is False
    assert admin.post('/api/publish', json={}).status_code == 404
    with SessionLocal() as db:
        assert db.scalar(select(Audit).where(Audit.action == 'settings.updated'))
