import hashlib,secrets,time
from pathlib import Path
from datetime import timedelta
from uuid import uuid4
from fastapi import APIRouter,HTTPException,Request
from pydantic import BaseModel,Field,EmailStr,ConfigDict,field_validator
from sqlalchemy import select,func,or_
from sqlalchemy.exc import IntegrityError
from ..config import base_settings
from ..db import RootSessionLocal
from ..models import now,EditorialSettings
from ..security import limited,passwords
from .models import Identity,Workspace,Membership,Registration
from .service import utc,event
from . import mail
router=APIRouter(prefix='/api/auth',tags=['public-registration'])
GENERIC={'message':'Confira seu e-mail para confirmar o cadastro. Se já tiver uma conta, entre normalmente.','email_confirmation_required':True}
class Signup(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:str=Field(min_length=2,max_length=100)
    email:EmailStr
    password:str=Field(min_length=12,max_length=256)
    @field_validator('name')
    @classmethod
    def clean_name(cls,value):
        value=value.strip()
        if len(value)<2:raise ValueError('Informe seu nome.')
        return value
class Resend(BaseModel):
    model_config=ConfigDict(extra='forbid')
    email:EmailStr
class Confirm(BaseModel):
    model_config=ConfigDict(extra='forbid')
    token:str=Field(min_length=40,max_length=100,pattern=r'^[A-Za-z0-9_-]+$')

def opened():
    c=base_settings()
    if not (c.accounts_enabled and c.public_signup_enabled and mail.configured()):return False
    if c.environment=='test':return True
    try:return time.time()-Path('/run/signup-provisioner/status.json').stat().st_mtime<90
    except OSError:return False
def require_open():
    if not opened():raise HTTPException(409,'Cadastro temporariamente indisponível.')
def rate(request,email):
    limited('signup:ip:'+hashlib.sha256(request.client.host.encode()).hexdigest(),5,3600)
    limited('signup:email:'+hashlib.sha256(email.encode()).hexdigest(),3,3600)
    limited('signup:global',100,86400)
def digest(token):return hashlib.sha256(token.encode()).hexdigest()
def state(row):
    return {'status':'active' if row.state=='active' else 'provisioning' if row.confirmed_at and row.state=='provisioning' else 'unavailable' if row.state=='failed' else 'awaiting_confirmation'}

@router.get('/registration')
def status():return {'enabled':opened(),'email_confirmation_required':True,'individual_by_default':True,'minimum_password_length':12}
@router.post('/register',status_code=202)
def register(data:Signup,request:Request):
    require_open();email=str(data.email).lower();rate(request,email)
    with RootSessionLocal() as db:
        if db.scalar(select(Identity).where(Identity.email==email)):return GENERIC
        row=db.scalar(select(Registration).where(Registration.email==email).with_for_update())
        if row and row.confirmed_at:return GENERIC
        if row and row.sent_at and utc(row.sent_at)>now()-timedelta(seconds=60):return GENERIC
        token=secrets.token_urlsafe(48)
        if row is None:
            row=Registration(email=email,name=data.name,password_hash=passwords.hash(data.password),token_hash=digest(token),expires_at=now()+timedelta(hours=24));db.add(row)
        else:
            row.name=data.name;row.password_hash=passwords.hash(data.password);row.token_hash=digest(token);row.expires_at=now()+timedelta(hours=24);row.state='pending';row.error_code=''
        try:db.commit()
        except IntegrityError:db.rollback();return GENERIC
        try:mail.send_confirmation(email,row.name,token)
        except mail.MailUnavailable:
            row.error_code='mail_send_failed';db.commit();raise HTTPException(503,'Não foi possível enviar a confirmação. O cadastro não foi ativado; tente novamente.') from None
        row.sent_at=now();event(db,'registration.email_sent',details={'registration_id':row.id});db.commit();return GENERIC
@router.post('/resend-confirmation',status_code=202)
def resend(data:Resend,request:Request):
    require_open();email=str(data.email).lower();rate(request,email)
    with RootSessionLocal() as db:
        row=db.scalar(select(Registration).where(Registration.email==email).with_for_update())
        if not row or row.confirmed_at or row.sent_at and utc(row.sent_at)>now()-timedelta(seconds=60):return GENERIC
        token=secrets.token_urlsafe(48);row.token_hash=digest(token);row.expires_at=now()+timedelta(hours=24);db.commit()
        try:mail.send_confirmation(email,row.name,token)
        except mail.MailUnavailable:raise HTTPException(503,'Não foi possível reenviar a confirmação. Tente novamente.') from None
        row.sent_at=now();db.commit();return GENERIC
@router.post('/confirm-email')
def confirm(data:Confirm,request:Request):
    require_open();limited('signup:confirm:'+hashlib.sha256(request.client.host.encode()).hexdigest(),30,900)
    with RootSessionLocal() as db:
        row=db.scalar(select(Registration).where(Registration.token_hash==digest(data.token)).with_for_update())
        if not row or utc(row.expires_at)<=now():raise HTTPException(400,'Link inválido ou expirado. Solicite outro e-mail de confirmação.')
        if row.confirmed_at:return state(row)
        # Serialize capacity reservations without provisioning any resource before email verification.
        db.scalar(select(EditorialSettings).where(EditorialSettings.id==1).with_for_update())
        workspaces=list(db.scalars(select(Workspace)))
        occupied=sum(1 for w in workspaces if not w.runtime.get('root') and (w.active or w.runtime.get('provisioning')))
        if occupied>=base_settings().registration_profile_limit:raise HTTPException(409,'A capacidade inicial de perfis foi atingida. Contate o suporte para liberar seu cadastro.')
        if db.scalar(select(Identity).where(Identity.email==row.email)):raise HTTPException(409,'Este cadastro já foi confirmado. Entre na sua conta.')
        wid=str(uuid4());person=Identity(email=row.email,name=row.name,password_hash=row.password_hash,active=False,email_verified_at=now(),default_workspace_id=wid)
        db.add(person);db.flush();db.add(Workspace(id=wid,name='Perfil de '+row.name[:85],kind='private',owner_id=person.id,runtime={'provisioning':True},active=False));db.flush();db.add(Membership(workspace_id=wid,identity_id=person.id,role='owner',active=False))
        row.confirmed_at=now();row.state='provisioning';row.identity_id=person.id;row.workspace_id=wid;row.error_code='';event(db,'registration.email_confirmed',wid,person.id);db.commit();return state(row)
@router.post('/confirmation-status')
def confirmation_status(data:Confirm,request:Request):
    require_open();limited('signup:poll:'+digest(data.token),30,60)
    with RootSessionLocal() as db:
        row=db.scalar(select(Registration).where(Registration.token_hash==digest(data.token)))
        if not row or utc(row.expires_at)<=now():raise HTTPException(400,'Link inválido ou expirado. Tente entrar ou solicite outro e-mail.')
        return state(row)
