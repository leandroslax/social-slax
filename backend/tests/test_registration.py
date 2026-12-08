import hashlib,json
from datetime import timedelta
from pathlib import Path
from sqlalchemy import select,func
import pytest
from app.config import settings,base_settings
from app.db import RootSessionLocal
from app.models import User,now
from app.accounts18.models import Identity,Registration,Workspace,Membership
from app.accounts18 import mail,registration,provisioning

@pytest.fixture
def public(admin,monkeypatch):
 provisioning.root_identity()
 monkeypatch.setattr(base_settings(),'accounts_enabled',True)
 monkeypatch.setattr(base_settings(),'public_signup_enabled',True)
 monkeypatch.setattr(mail,'configured',lambda:True)
 messages=[]
 monkeypatch.setattr(mail,'send_confirmation',lambda email,name,token:messages.append({'email':email,'name':name,'token':token}))
 return admin,messages

def signup(client,email='new@example.com'):
 return client.post('/api/auth/register',json={'name':'Pessoa de teste','email':email,'password':'synthetic-secure-password'})
def confirm(client,token):return client.post('/api/auth/confirm-email',json={'token':token})

def test_registration_requires_email_and_creates_no_profile_before_confirmation(public):
 client,messages=public;r=signup(client)
 assert r.status_code==202,r.text
 assert len(messages)==1 and messages[0]['email']=='new@example.com'
 assert messages[0]['token'] not in r.text
 with RootSessionLocal() as db:
  row=db.scalar(select(Registration));assert row.password_hash.startswith('$argon2id$')
  assert row.token_hash==hashlib.sha256(messages[0]['token'].encode()).hexdigest()
  assert row.state=='pending' and row.confirmed_at is None
  assert db.scalar(select(func.count()).select_from(Identity))==1
  assert db.scalar(select(func.count()).select_from(Workspace))==1
 assert client.post('/api/auth/login',json={'email':'new@example.com','password':'synthetic-secure-password'}).status_code==401

def test_confirmation_is_atomic_idempotent_and_not_a_login(public):
 client,messages=public;signup(client);token=messages[0]['token'];r=confirm(client,token)
 assert r.status_code==200 and r.json()['status']=='provisioning'
 assert not r.headers.get('set-cookie')
 assert confirm(client,token).json()['status']=='provisioning'
 with RootSessionLocal() as db:
  row=db.scalar(select(Registration));person=db.get(Identity,row.identity_id);workspace=db.get(Workspace,row.workspace_id)
  assert person.email_verified_at and not person.active
  assert workspace.kind=='private' and not workspace.active and workspace.owner_id==person.id
  assert db.get(Membership,(workspace.id,person.id)).role=='owner'
  assert db.scalar(select(func.count()).select_from(Workspace))==2
 assert client.post('/api/auth/login',json={'email':'new@example.com','password':'synthetic-secure-password'}).status_code==401

def test_invalid_and_expired_tokens_never_activate(public):
 client,messages=public;signup(client)
 assert confirm(client,'x'*64).status_code==400
 with RootSessionLocal() as db:row=db.scalar(select(Registration));row.expires_at=now()-timedelta(seconds=1);db.commit()
 assert confirm(client,messages[0]['token']).status_code==400
 with RootSessionLocal() as db:assert db.scalar(select(func.count()).select_from(Identity))==1

def test_resend_invalidates_old_confirmation(public):
 client,messages=public;signup(client);old=messages[0]['token']
 with RootSessionLocal() as db:row=db.scalar(select(Registration));row.sent_at=now()-timedelta(minutes=2);db.commit()
 assert client.post('/api/auth/resend-confirmation',json={'email':'new@example.com'}).status_code==202
 assert len(messages)==2 and messages[1]['token']!=old
 assert confirm(client,old).status_code==400
 assert confirm(client,messages[1]['token']).status_code==200

def test_send_failure_does_not_activate_or_claim_success(public,monkeypatch):
 client,_=public
 def fail(*a):raise mail.MailUnavailable()
 monkeypatch.setattr(mail,'send_confirmation',fail)
 r=signup(client);assert r.status_code==503 and 'não foi ativado' in r.json()['detail']
 with RootSessionLocal() as db:
  assert db.scalar(select(func.count()).select_from(Identity))==1
  assert db.scalar(select(Registration)).error_code=='mail_send_failed'

def test_existing_email_has_generic_response_and_cannot_be_overwritten(public):
 client,messages=public
 with RootSessionLocal() as db:before=db.scalar(select(Identity)).password_hash
 r=signup(client,'admin@example.com');assert r.status_code==202 and not messages
 with RootSessionLocal() as db:assert db.scalar(select(Identity)).password_hash==before

def test_profile_capacity_is_reserved_after_confirmation(public,monkeypatch):
 client,messages=public;monkeypatch.setattr(base_settings(),'registration_profile_limit',1)
 signup(client,'a@example.com');assert confirm(client,messages[-1]['token']).status_code==200
 signup(client,'b@example.com');assert confirm(client,messages[-1]['token']).status_code==409
 with RootSessionLocal() as db:assert db.scalar(select(func.count()).select_from(Identity))==2

def test_weak_password_and_wrong_origin_are_rejected(public):
 client,_=public
 assert client.post('/api/auth/register',json={'name':'Pessoa','email':'new@example.com','password':'short'}).status_code==422
 assert client.post('/api/auth/register',headers={'Origin':'https://evil.example'},json={'name':'Pessoa','email':'new@example.com','password':'synthetic-secure-password'}).status_code==403

def test_mail_uses_token_fragment_and_escapes_html(monkeypatch):
 recorded=[]
 monkeypatch.setattr(mail,'configuration',lambda:{'host':'smtp.hostinger.com','port':465,'username':'social@slax.com.br','password':'synthetic-only'})
 class SMTP:
  def __init__(self,*a,**k):pass
  def __enter__(self):return self
  def __exit__(self,*a):pass
  def login(self,*a):pass
  def send_message(self,message):recorded.append(message)
 monkeypatch.setattr(mail.smtplib,'SMTP_SSL',SMTP)
 mail.send_confirmation('new@example.com','<script>name</script>','t'*64)
 message=recorded[0];body=message.get_body(preferencelist=('plain',)).get_content()
 assert '\n\n' in body
 assert '#confirmar-cadastro='+'t'*64 in body and '?token=' not in body
 html=message.get_body(preferencelist=('html',)).get_content();assert '<script>name</script>' not in html and '&lt;script&gt;' in html
 assert message['From']=='Social SLAX <social@slax.com.br>'


def test_password_is_hashed_exactly_as_entered(public):
 client,messages=public;value='  synthetic-password-with-spaces  '
 r=client.post('/api/auth/register',json={'name':'Pessoa','email':'spaces@example.com','password':value});assert r.status_code==202
 from app.security import passwords
 with RootSessionLocal() as db:
  row=db.scalar(select(Registration).where(Registration.email=='spaces@example.com'))
  assert passwords.verify(value,row.password_hash) and not passwords.verify(value.strip(),row.password_hash)
