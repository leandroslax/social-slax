import hmac
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

import anyio.to_thread
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import settings
from .db import database, engine
from .models import Audit, Brief, EditorialSettings, LoginSession, User
from .schemas import Bootstrap, BriefEdit, BriefInput, ChangePassword, Login, Preferences, Review, UserCreate, UserOut
from .security import COOKIE, cache, current_user, digest, dummy_hash, issue_session, limited, passwords, roles
from .intelligence.router import router as radar_router
from .studio.router import router as studio_router
from .audiovisual.router import router as audiovisual_router
from .professional.router import router as professional_router
from .platform.router import router as platform_router
from .instagram.router import router as instagram_router
from .instagram.api import router as instagram_technical_router
from .editorial.router import router as editorial_router
from .instagram.provider import InstagramError
from .production35.router import router as production35_router
from .platform.editorial_router import router as editorial35_router
from .production35.scripts import ProductionError
from .videoapi.router import router as videoapi_router
from .videoapi.errors import VideoAPIError
from .social.router import router as social_router
from .social.errors import SocialError
from .flow41.router import router as flow41_router
from .youtube.router import router as youtube_router
from .youtube.errors import YouTubeError
from .viral47.router import router as viral47_router
from .ai.router import router as ai_router
from .instagram_graph.router import router as instagram_graph_router
from .longcuts.router import router as longcuts_router
from .public_download.router import router as public_download_router
from .ops.router import router as ops_router
from .analytics.router import router as analytics_router
from .feeds.router import router as feeds_router
from .connections.router import router as connections_router
from .localjobs.router import router as localjobs_router
from .agents.router import router as agents_router
from .viral47.errors import ViralError
from .reshare48.router import router as reshare48_router
from .reshare48.errors import ReshareError
from .intelligence.fetch import FetchError
from .professional.finance import FinanceError
from .professional.clients import ProviderFailure
from .audiovisual.compositor import RenderError

@asynccontextmanager
async def lifespan(app):
    # Bound concurrent Argon2 work and database threads to the API memory budget.
    anyio.to_thread.current_default_thread_limiter().total_tokens = 4
    yield


app = FastAPI(title='SLAX Social', version='0.5.17', docs_url=None, redoc_url=None,
              openapi_url=None, lifespan=lifespan)
app.include_router(radar_router)
app.include_router(studio_router)
app.include_router(audiovisual_router)
app.include_router(professional_router)
app.include_router(platform_router)
app.include_router(instagram_router)
app.include_router(instagram_technical_router)
app.include_router(editorial_router)
app.include_router(production35_router)
app.include_router(editorial35_router)
app.include_router(videoapi_router)
app.include_router(social_router)
app.include_router(flow41_router)
app.include_router(youtube_router)
app.include_router(viral47_router)
app.include_router(ai_router)
app.include_router(instagram_graph_router)
app.include_router(longcuts_router)
app.include_router(public_download_router)
app.include_router(ops_router)
app.include_router(analytics_router)
app.include_router(feeds_router)
app.include_router(connections_router)
app.include_router(localjobs_router)
app.include_router(agents_router)
app.include_router(reshare48_router)


@app.exception_handler(ReshareError)
async def reshare_error(request, exc):
    return JSONResponse({"detail": str(exc), "published": False}, status_code=409)


@app.exception_handler(ViralError)
async def viral_error(request, exc):
    return JSONResponse({"detail": str(exc), "published": False}, status_code=409)


@app.exception_handler(YouTubeError)
async def youtube_error(request, exc):
    return JSONResponse({"detail": str(exc), "published": False, "real": False}, status_code=409)


@app.exception_handler(SocialError)
async def social_error(request, exc):
    return JSONResponse({"detail": str(exc), "published": False, "paid_calls": 0}, status_code=409)


@app.exception_handler(VideoAPIError)
async def videoapi_error(request, exc):
    return JSONResponse({"detail": str(exc), "paid_calls": 0, "publish_enabled": False}, status_code=409)


@app.exception_handler(ProductionError)
async def production35_error(request, exc):
    return JSONResponse({"detail": str(exc), "publish_enabled": False}, status_code=409)


@app.exception_handler(InstagramError)
async def instagram_error(request, exc):
    return JSONResponse({"detail": exc.code, "published": False}, status_code=409)


@app.exception_handler(FetchError)
async def fetch_error(request, exc):
    return JSONResponse({'detail': exc.code}, status_code=422)


@app.exception_handler(FinanceError)
async def finance_error(request, exc):
    return JSONResponse({'detail': str(exc)}, status_code=409)


@app.exception_handler(ProviderFailure)
async def provider_error(request, exc):
    return JSONResponse({'detail': str(exc)}, status_code=503)


@app.exception_handler(RenderError)
async def render_error(request, exc):
    return JSONResponse({'detail': str(exc)}, status_code=422)
logger = logging.getLogger('slax.api')


@app.middleware('http')
async def guard(request: Request, call_next):
    start = time.monotonic()
    if request.method not in ('GET', 'HEAD', 'OPTIONS'):
        if request.headers.get('origin') != settings().origin or request.headers.get('x-slax-request') != '1':
            return JSONResponse({'detail': 'Origem da requisição não autorizada.'}, status_code=403)
        content_type = request.headers.get('content-type', '')
        is_upload = (
            request.url.path == '/api/platform/assets/upload' and request.method == 'POST' and content_type == 'application/octet-stream'
        ) or (
            (request.url.path in ('/api/reshare48/sources','/api/longcuts/videos','/api/longcuts/import') or request.url.path.startswith('/api/local-jobs/') or request.url.path.startswith('/api/connections/cookies/') or __import__('re').fullmatch(r'/api/pro/brands/[0-9a-fA-F-]{36}/logo',request.url.path)) and request.method == 'POST' and content_type.startswith('multipart/form-data')
        )
        if not is_upload and not request.headers.get('content-type', '').startswith('application/json'):
            return JSONResponse({'detail': 'Utilize JSON.'}, status_code=415)
    response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer' if request.url.path.startswith('/api/instagram/oauth') else 'same-origin'
    logger.info('%s %s %s %.3fs', request.method, request.url.path, response.status_code, time.monotonic() - start)
    return response


def audit(db, user, action, target=None, details=None):
    db.add(Audit(actor_id=user.id if user else None, action=action, target_id=target, details=details or {}))


def brief_dict(item):
    return {column.name: getattr(item, column.name) for column in Brief.__table__.columns}


@app.get('/api/health/live')
def live():
    return {'status': 'ok', 'version': app.version}


@app.get('/api/health/ready')
def ready():
    try:
        with __import__('app.db',fromlist=['SessionLocal']).SessionLocal() as connection:
            connection.execute(text('SELECT 1'))
        cache.ping()
        return {'status': 'ok'}
    except Exception:
        return JSONResponse({'status': 'unavailable'}, status_code=503)


@app.get('/api/auth/bootstrap')
def bootstrap_status(db: Session = Depends(database)):
    if settings().accounts_enabled:return {'required':False}
    return {'required': db.scalar(select(func.count()).select_from(User)) == 0}


@app.post('/api/auth/bootstrap', response_model=UserOut, status_code=201)
def bootstrap(data: Bootstrap, request: Request, response: Response, db: Session = Depends(database)):
    if settings().accounts_enabled:raise HTTPException(403,'Cadastro de ambientes disponível somente por provisionamento autorizado.')
    limited('bootstrap:' + request.client.host, 5, 900)
    # A migration creates this singleton. PostgreSQL serializes concurrent first-user requests.
    db.scalar(select(EditorialSettings).where(EditorialSettings.id == 1).with_for_update())
    if db.scalar(select(func.count()).select_from(User)):
        raise HTTPException(409, 'O administrador inicial já foi criado.')
    try:
        expected = Path(settings().bootstrap_token_file).read_text().strip()
    except OSError:
        raise HTTPException(503, 'Primeiro acesso não configurado.') from None
    if len(expected) != 64 or not hmac.compare_digest(digest(data.token), expected):
        raise HTTPException(403, 'Código de primeiro acesso inválido.')
    user = User(email=str(data.email).lower(), name=data.name, role='admin', password_hash=passwords.hash(data.password))
    db.add(user)
    db.flush()
    audit(db, user, 'auth.bootstrap', user.id)
    issue_session(db, user, response)
    db.commit()
    return user


@app.post('/api/auth/login', response_model=UserOut)
def login(data: Login, request: Request, response: Response, db: Session = Depends(database)):
    if settings().accounts_enabled:
        from .accounts18.service import login as account_login
        return account_login(data,request,response)
    email = str(data.email).lower()
    limited('login-ip:' + request.client.host, 30, 900)
    limited('login-account:' + digest(email), settings().login_account_limit, 900)
    user = db.scalar(select(User).where(User.email == email))
    valid = passwords.verify(data.password, user.password_hash if user else dummy_hash)
    if not valid or not user or not user.active:
        audit(db, user, 'auth.login_failed')
        db.commit()
        raise HTTPException(401, 'E-mail ou senha inválidos.')
    audit(db, user, 'auth.login', user.id)
    issue_session(db, user, response)
    db.commit()
    return user


@app.get('/api/auth/me', response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@app.post('/api/auth/logout', status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(database), user: User = Depends(current_user)):
    if settings().accounts_enabled:
        from .accounts18.service import logout as account_logout
        return account_logout(request,response)
    db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(request.cookies[COOKIE])))
    audit(db, user, 'auth.logout')
    db.commit()
    response.delete_cookie(COOKIE, path='/')


@app.post('/api/auth/password', status_code=204)
def change_password(data: ChangePassword, request: Request, response: Response,
                    user: User = Depends(current_user), db: Session = Depends(database)):
    if settings().accounts_enabled:
        from .accounts18.service import change_password as account_password
        return account_password(data,request,response)
    limited('password:' + user.id, 5, 900)
    if not passwords.verify(data.current_password, user.password_hash):
        raise HTTPException(400, 'Senha atual incorreta.')
    user.password_hash = passwords.hash(data.new_password)
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    issue_session(db, user, response)
    audit(db, user, 'auth.password_changed')
    db.commit()


@app.get('/api/dashboard')
def dashboard(user: User = Depends(current_user), db: Session = Depends(database)):
    counts = dict(db.execute(select(Brief.status, func.count()).group_by(Brief.status)).all())
    return {'briefs': counts, 'total': sum(counts.values()), 'published': 0, 'connected_accounts': 0,
            'autonomous': False, 'phase': 3, 'timezone': 'America/Sao_Paulo',
            'recent': [brief_dict(b) for b in db.scalars(select(Brief).order_by(Brief.updated_at.desc()).limit(5))],
            'services': {'database': 'ok', 'redis': 'ok' if cache.ping() else 'unavailable'},
            'capabilities': {'research': True, 'video': True, 'publish': False, 'analytics': False}}


@app.get('/api/briefs')
def briefs(status: str | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
           user: User = Depends(current_user), db: Session = Depends(database)):
    query = select(Brief)
    if status:
        query = query.where(Brief.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    return {'items': [brief_dict(b) for b in db.scalars(query.order_by(Brief.updated_at.desc()).offset(offset).limit(limit))], 'total': total}


@app.post('/api/briefs', status_code=201)
def create_brief(data: BriefInput, user: User = Depends(roles('admin', 'editor')), db: Session = Depends(database)):
    values = data.model_dump(mode='json')
    item = Brief(**values, created_by=user.id)
    db.add(item)
    db.flush()
    audit(db, user, 'brief.created', item.id)
    db.commit()
    return brief_dict(item)


def locked_brief(db, brief_id, version):
    item = db.scalar(select(Brief).where(Brief.id == brief_id).with_for_update())
    if not item:
        raise HTTPException(404, 'Pauta não encontrada.')
    if item.version != version:
        raise HTTPException(409, 'A pauta mudou. Atualize a página antes de continuar.')
    return item


@app.put('/api/briefs/{brief_id}')
def edit_brief(brief_id: str, data: BriefEdit, user: User = Depends(roles('admin', 'editor')), db: Session = Depends(database)):
    item = locked_brief(db, brief_id, data.version)
    for key, value in data.model_dump(mode='json', exclude={'version'}).items():
        setattr(item, key, value)
    item.status = 'draft'
    item.verification_notes = ''
    item.verified_by = None
    item.reviewed_by = None
    item.version += 1
    audit(db, user, 'brief.edited', item.id)
    db.commit()
    return brief_dict(item)


@app.post('/api/briefs/{brief_id}/review')
def review_brief(brief_id: str, data: Review, user: User = Depends(roles('admin', 'editor')), db: Session = Depends(database)):
    item = locked_brief(db, brief_id, data.version)
    previous = item.status
    if data.action == 'submit':
        if previous != 'draft':
            raise HTTPException(409, 'Somente rascunhos podem seguir para revisão.')
        item.status = 'in_review'
    elif data.action in ('approve', 'reject'):
        if user.role != 'admin':
            raise HTTPException(403, 'A decisão editorial exige um administrador.')
        if previous != 'in_review':
            raise HTTPException(409, 'Encaminhe a pauta para revisão primeiro.')
        if data.action == 'approve':
            if not data.verified or len(data.verification_notes.strip()) < 10 or not item.sources:
                raise HTTPException(422, 'Informe fontes, registre a checagem e confirme a verificação humana.')
            item.verified_by = user.id
        item.verification_notes = data.verification_notes
        item.reviewed_by = user.id
        item.status = 'approved' if data.action == 'approve' else 'rejected'
    else:
        item.status = 'draft'
        item.verified_by = None
        item.reviewed_by = None
        item.verification_notes = ''
    item.version += 1
    audit(db, user, 'brief.' + data.action, item.id, {'from': previous, 'to': item.status, 'risk': item.risk})
    db.commit()
    return brief_dict(item)


@app.get('/api/settings')
def get_settings(user: User = Depends(current_user), db: Session = Depends(database)):
    item = db.get(EditorialSettings, 1)
    return {'brand_name': item.brand_name, 'editorial_tone': item.editorial_tone, 'categories': item.categories,
            'timezone': item.timezone, 'autonomous': False, 'paid_providers_enabled': False}


@app.put('/api/settings')
def update_settings(data: Preferences, user: User = Depends(roles('admin')), db: Session = Depends(database)):
    categories = list(dict.fromkeys(c.strip() for c in data.categories))
    if any(not c or len(c) > 60 for c in categories):
        raise HTTPException(422, 'Cada categoria deve conter entre 1 e 60 caracteres.')
    item = db.get(EditorialSettings, 1)
    item.brand_name, item.editorial_tone, item.categories = data.brand_name, data.editorial_tone, categories
    audit(db, user, 'settings.updated')
    db.commit()
    return get_settings(user, db)


@app.get('/api/users', response_model=list[UserOut])
def users(user: User = Depends(roles('admin')), db: Session = Depends(database)):
    if settings().accounts_enabled:
        from .accounts18.context import current_workspace
        from .accounts18.models import Membership
        from .db import RootSessionLocal
        with RootSessionLocal() as control:
            allowed=list(control.scalars(select(Membership.identity_id).where(Membership.workspace_id==current_workspace.get().id,Membership.active.is_(True))))
        return list(db.scalars(select(User).where(User.id.in_(allowed)).order_by(User.created_at)))
    return list(db.scalars(select(User).order_by(User.created_at)))


@app.post('/api/users', response_model=UserOut, status_code=201)
def create_user(data: UserCreate, user: User = Depends(roles('admin')), db: Session = Depends(database)):
    if settings().accounts_enabled:raise HTTPException(409,'Use convites em um espaço compartilhado. Contas privadas são provisionadas separadamente.')
    item = User(email=str(data.email).lower(), name=data.name, role=data.role, password_hash=passwords.hash(data.password))
    db.add(item)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Este e-mail já está cadastrado.') from None
    audit(db, user, 'user.created', item.id, {'role': item.role})
    db.commit()
    return item


@app.get('/api/audit')
def events(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
           user: User = Depends(roles('admin')), db: Session = Depends(database)):
    rows = db.execute(select(Audit, User.name).outerjoin(User, Audit.actor_id == User.id)
                      .order_by(Audit.created_at.desc()).offset(offset).limit(limit)).all()
    return {'items': [{'id': e.id, 'action': e.action, 'target_id': e.target_id, 'details': e.details,
                       'created_at': e.created_at, 'actor': name or 'Sistema'} for e, name in rows],
            'total': db.scalar(select(func.count()).select_from(Audit))}

from .automation37.router import router as automation37_router
app.include_router(automation37_router)


from .accounts18.router import router as account18_router
app.include_router(account18_router)

@app.middleware('http')
async def account18_scope(request, call_next):
    from .config import base_settings
    if not base_settings().accounts_enabled:
        return await call_next(request)
    from .accounts18 import service as accounts
    from .accounts18.context import current_workspace
    import anyio
    path=request.url.path
    try:
        context=None if path in ('/api/auth/login','/api/auth/bootstrap','/api/auth/register','/api/auth/registration','/api/auth/confirm-email','/api/auth/confirmation-status','/api/auth/resend-confirmation','/api/health/live','/api/health/ready') else await anyio.to_thread.run_sync(accounts.resolve,request.cookies.get(COOKIE,''))
    except Exception:
        return JSONResponse({'detail':'Autenticação temporariamente indisponível.'},status_code=503)
    exempt=path in ('/api/auth/login','/api/auth/bootstrap','/api/auth/register','/api/auth/registration','/api/auth/confirm-email','/api/auth/confirmation-status','/api/auth/resend-confirmation','/api/health/live','/api/health/ready','/api/workspaces')
    supplied=request.headers.get('X-Slax-Workspace')
    if context and not exempt and (supplied and supplied!=context.id or request.method in ('POST','PUT','PATCH','DELETE') and not supplied):
        return JSONResponse({'detail':'O ambiente mudou. Atualize a página antes de continuar.','code':'workspace_context_changed'},status_code=409)
    mark=current_workspace.set(context)
    try:return await call_next(request)
    finally:current_workspace.reset(mark)


from .editorialpro.router import router as editorialpro_router
app.include_router(editorialpro_router)

from .editorchat.router import router as editorchat_router
app.include_router(editorchat_router)

from .editorchat.video import router as videochat_router
app.include_router(videochat_router)

from .editorchat.agents import router as editorial_agents_router
app.include_router(editorial_agents_router)

from .publishing.router import router as publishing_chat_router
app.include_router(publishing_chat_router)

from .accounts18.registration import router as registration_router
app.include_router(registration_router)
