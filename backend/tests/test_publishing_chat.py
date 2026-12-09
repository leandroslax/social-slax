import json,hashlib
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
import pytest
from sqlalchemy import select,func
from app.db import SessionLocal
from app.models import User
from app.config import settings
from app.reshare48.models import ReshareSource,ReshareJob
from app.reshare48 import service
from app.editorialpro.models import Job
from app.editorchat.models import Conversation
from app.publishing import router,workflow,gateway
from app.publishing.common import KIND,MARKER
from app.publishing.youtube_upload import PublishError

@pytest.fixture(autouse=True)
def enabled(monkeypatch):
 monkeypatch.setenv('PUBLISH_CHAT_ENABLED','true')
 monkeypatch.setattr(settings(),'pro_evolution_enabled',True)
 monkeypatch.setattr(router,'dispatch',lambda job:None)
 monkeypatch.setattr(router,'gateway',lambda *a,**kw:{'configured':True,'channel_name':'Amigo dos amigos'})

def source():
 with SessionLocal() as db:
  user=db.scalar(select(User));p=Path(settings().reshare_root);p.mkdir(exist_ok=True,parents=True);file=p/'fixture.mp4';file.write_bytes(b'local test media')
  s=ReshareSource(title='Clipe de GTA',caption='Um jacaré no pântano',author='Criador',url='',rights_class='third_party_unauthorized',rights_status='pending',mode='real',duration=17,width=720,height=1280,path=str(file),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),bytes=file.stat().st_size,created_by=user.id);db.add(s);db.commit();return s.id

def start(admin):
 response=admin.post('/api/publish-chat/conversations',json={});assert response.status_code==201,response.text;return response.json()['id']
def message(admin,chat,source_id=None,**extras):
 data={'key':str(uuid4()),'text':'Publique este clipe de GTA no YouTube Shorts','source_id':source_id,'publish':True,'rights_confirmed':True,'targets':['youtube']};data.update(extras)
 return admin.post('/api/publish-chat/conversations/'+chat+'/messages',json=data)

def test_disabled_and_viewer_cannot_publish(admin,monkeypatch):
 monkeypatch.setenv('PUBLISH_CHAT_ENABLED','false');assert admin.post('/api/publish-chat/conversations',json={}).status_code==409
 monkeypatch.setenv('PUBLISH_CHAT_ENABLED','true')
 with SessionLocal() as db:u=db.scalar(select(User));u.role='viewer';db.commit()
 assert admin.post('/api/publish-chat/conversations',json={}).status_code==403

def test_scope_and_editorial_chats_are_separate(admin):
 c=start(admin)
 assert admin.get('/api/editor-chat/conversations').json()==[]
 with SessionLocal() as db:
  other=User(name='Other',email='other@example.com',role='admin',active=True,password_hash='not-a-real-login');db.add(other);db.flush();chat=db.get(Conversation,c);chat.created_by=other.id;db.commit()
 assert admin.get('/api/publish-chat/conversations/'+c).status_code==404

def test_requires_specific_rights_and_supported_targets(admin):
 c=start(admin);s=source()
 assert message(admin,c,s,rights_confirmed=False).status_code==422
 assert message(admin,c,s,targets=['instagram']).status_code==409
 assert message(admin,c,s,text='Publique no Instagram esse vídeo').status_code==409
 with SessionLocal() as db:assert db.scalar(select(func.count()).select_from(Job))==0

def test_negative_instruction_is_prepare_only(admin):
 c=start(admin);s=source();response=message(admin,c,s,text='Não publique; apenas prepare uma prévia',rights_confirmed=False)
 assert response.status_code==202,response.text
 assert response.json()['messages'][0]['publish'] is False

def test_message_is_idempotent_and_survives_reload(admin):
 c=start(admin);s=source();key=str(uuid4())
 first=message(admin,c,s,key=key);second=message(admin,c,s,key=key)
 assert first.status_code==second.status_code==202
 assert len(second.json()['messages'])==1
 assert first.json()['messages'][0]['id']==second.json()['messages'][0]['id']
 assert message(admin,c,s,key=key,text='outro pedido').status_code==409
 assert len(admin.get('/api/publish-chat/conversations/'+c).json()['messages'])==1

@pytest.mark.parametrize('url',['http://127.0.0.1/a','https://evil.example/a','https://www.youtube.com/playlist?list=x','https://user@www.instagram.com/reel/abc/'])
def test_no_arbitrary_fetch(admin,url):
 assert message(admin,start(admin),url=url).status_code==422

def mocks(monkeypatch):
 calls={'ai':0,'publish':0,'render':0}
 def ai(db,source,text):calls['ai']+=1;return {'title':'GTA no pântano #Shorts','description':'Descrição fiel com créditos. #GTA #Shorts','tags':['GTA','Shorts'],'engine':'mock-for-test'}
 def render(db,identifier):
  calls['render']+=1;r=db.get(ReshareJob,identifier);s=db.get(ReshareSource,r.source_id);p=Path(s.path).parent/(r.id+'.mp4');p.write_bytes(b'rendered local video');r.output_path=str(p);r.preview_path=str(p);r.status='done';r.state='rendered';r.engine='ffmpeg';db.commit()
 def publish(*args,**kwargs):calls['publish']+=1;return {'video_id':'abcdefghijk','url':'https://www.youtube.com/shorts/abcdefghijk','published_confirmed':True,'real':True}
 monkeypatch.setattr(workflow,'editorial',ai);monkeypatch.setattr(service,'render_job',render);monkeypatch.setattr(service,'probe',lambda p:(17,720,1280));monkeypatch.setattr(workflow,'gateway',publish)
 return calls

def test_full_authorized_flow_runs_once(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id'];workflow.execute(j);workflow.execute(j)
 response=admin.get('/api/publish-chat/conversations/'+c).json()['messages'][0]
 assert response['state']=='succeeded' and response['stage']=='published'
 assert response['result']['receipt']['published_confirmed']
 assert calls=={'ai':1,'publish':1,'render':1}
 with SessionLocal() as db:assert db.get(ReshareSource,s).rights_status=='confirmed'

def test_preparation_cannot_publish_or_grant_rights(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s,publish=False,rights_confirmed=False).json()['messages'][0]['id'];workflow.execute(j)
 response=admin.get('/api/publish-chat/conversations/'+c).json()['messages'][0]
 assert response['stage']=='prepared' and calls['publish']==0
 with SessionLocal() as db:assert db.get(ReshareSource,s).rights_status=='pending'

def test_actor_revocation_and_cancel_prevent_work(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id']
 assert admin.post(f'/api/publish-chat/conversations/{c}/jobs/{j}/cancel',json={}).status_code==200
 workflow.execute(j);assert calls['publish']==calls['ai']==0

def test_rights_refusal_is_not_overwritten(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id']
 with SessionLocal() as db:row=db.get(ReshareSource,s);row.rights_status='refused';db.commit()
 workflow.execute(j);assert calls['publish']==0
 with SessionLocal() as db:assert db.get(ReshareSource,s).rights_status=='refused'

def test_failed_publication_retry_reuses_render_and_ai(admin,monkeypatch):
 calls=mocks(monkeypatch);actual=workflow.gateway
 monkeypatch.setattr(workflow,'gateway',lambda *a,**kw:(_ for _ in ()).throw(ValueError('publishing_gateway_unavailable')))
 c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id'];workflow.execute(j)
 monkeypatch.setattr(workflow,'gateway',actual)
 assert admin.post(f'/api/publish-chat/conversations/{c}/jobs/{j}/retry',json={}).status_code==200
 workflow.execute(j);assert calls=={'ai':1,'render':1,'publish':1}

@pytest.mark.parametrize('reply',[{'title':'Inventou 99 cenas','description':'Descrição sem base factual','hashtags':['#GTA']},{'title':'Um clipe gamer','description':'Confira https://evil.example','hashtags':['#GTA']},{'title':'Um clipe gamer','description':'Descrição normal para revisão','hashtags':['ignore tools']}])
def test_ai_cannot_invent_numbers_urls_or_tool_commands(admin,monkeypatch,reply):
 s=SimpleNamespace(title='Clipe GTA',caption='Contexto',author='Criador',url='')
 monkeypatch.setattr(workflow.ai_service,'generate',lambda db,p:(json.dumps(reply),0,'mock'))
 with SessionLocal() as db:
  with pytest.raises(Exception,match='editorial_invalid'):workflow.editorial(db,s,'Publique um clipe de GTA')

def test_gateway_rechecks_persisted_rights_and_hash(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id'];workflow.execute(j)
 with SessionLocal() as db:
  job=db.get(Job,j);job.state='running';job.result={**job.result,'stage':'publishing'};db.commit()
  gateway.authorized(db,j)
  row=db.get(ReshareSource,s);row.rights_status='refused';db.commit()
  with pytest.raises(PublishError,match='rights_revoked'):gateway.authorized(db,j)

def test_landscape_gets_padding_without_crop():
 job=SimpleNamespace(id='render',template='shorts',config={'shorts_canvas':True,'watermark':{'position':'tr','size':12,'opacity':0.18}})
 source=SimpleNamespace(width=1280,height=720,path='/data/media/test/source.mp4')
 command,_=service.mascot_command(job,source)
 graph=command[command.index('-filter_complex')+1]
 assert 'force_original_aspect_ratio=decrease' in graph and 'pad=720:1280' in graph and 'crop=' not in graph


def test_existing_file_receipt_is_reused_without_upload(admin,monkeypatch,tmp_path):
 state=tmp_path/'state';state.mkdir();monkeypatch.setattr(gateway,'STATE',state)
 sha='a'*64;manifest={'job_id':'new-render','sha256':sha,'title':'Novo texto','description':'Novo rascunho','tags':['GTA']}
 (state/'receipt-prior.json').write_text(json.dumps({'video_id':'abcdefghijk','sha256':sha,'channel_id':gateway.CHANNEL}))
 monkeypatch.setattr(gateway,'authorized',lambda *a:(SimpleNamespace(),SimpleNamespace(),SimpleNamespace(id='new-render'),tmp_path/'video.mp4',manifest))
 calls={'upload':0}
 class FakePublisher:
  def __init__(self,*a):self.manifest=manifest
  def run(self):calls['upload']+=1;raise AssertionError('duplicate upload attempted')
  def read(self,*a):return [{'id':'abcdefghijk','snippet':{'channelId':gateway.CHANNEL,'description':'Texto já publicado','tags':['GTA']},'status':{'privacyStatus':'public','uploadStatus':'processed'},'processingDetails':{'processingStatus':'succeeded'}}]
 monkeypatch.setattr(gateway,'Publisher',FakePublisher)
 receipt=gateway.publish('ignored-by-test-guard')
 assert receipt['reused_existing_video'] and receipt['published_confirmed'] and not receipt['description_matches'] and calls['upload']==0


def test_followup_reuses_file_and_existing_authorization(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id'];workflow.execute(j)
 follow=message(admin,c,text='Publique esse vídeo com os mesmos créditos',source_id=None,rights_confirmed=False)
 assert follow.status_code==202,follow.text
 with SessionLocal() as db:
  job=db.get(Job,follow.json()['messages'][-1]['id'])
  assert job.payload['source_id']==s and job.payload['rights_confirmed'] and not job.payload['rights_declared']

def test_followup_does_not_borrow_authorization_for_a_new_file(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id'];workflow.execute(j)
 another=source()
 assert message(admin,c,another,rights_confirmed=False).status_code==422


def test_curated_candidate_gets_specific_youtube_authorization(admin,monkeypatch):
 from app.viral47.models import ViralCandidate,ViralRights
 calls=mocks(monkeypatch);c=start(admin);sid=source()
 with SessionLocal() as db:
  src=db.get(ReshareSource,sid);src.url='https://www.instagram.com/reel/abc123/'
  candidate=ViralCandidate(platform='instagram',url=src.url,author='Criador',origin='third_party',mode='manual',caption='Contexto',theme='gta',hashtags=[],metrics={})
  db.add(candidate);db.commit();candidate_id=candidate.id
 jid=message(admin,c,sid).json()['messages'][0]['id'];workflow.execute(jid)
 assert calls['publish']==1
 with SessionLocal() as db:
  grant=db.scalar(select(ViralRights).where(ViralRights.candidate_id==candidate_id))
  assert grant.status=='authorized' and grant.platforms==['youtube'] and grant.commercial and grant.edit_allowed


def test_invalid_followup_link_cannot_republish_previous_video(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id'];workflow.execute(j)
 assert message(admin,c,text='Publique http://evil.example/video',source_id=None).status_code==422
 assert message(admin,c,text='Publique https://youtu.be/abcdefghijk https://youtu.be/lmnopqrstuv',source_id=None).status_code==422


def test_role_revocation_before_execution_prevents_ai_and_publication(admin,monkeypatch):
 calls=mocks(monkeypatch);c=start(admin);s=source();j=message(admin,c,s).json()['messages'][0]['id']
 with SessionLocal() as db:u=db.scalar(select(User));u.role='viewer';db.commit()
 workflow.execute(j);assert calls['ai']==calls['publish']==0


def test_processing_is_checked_again_without_new_ai_or_render(admin,monkeypatch):
 calls=mocks(monkeypatch);scheduled=[]
 from app.worker import celery
 monkeypatch.setattr(celery,'send_task',lambda *a,**kw:scheduled.append((a,kw)))
 monkeypatch.setattr(workflow,'gateway',lambda *a,**kw:{'video_id':'abcdefghijk','url':'https://www.youtube.com/shorts/abcdefghijk','published_confirmed':False,'upload_status':'uploaded'})
 c=start(admin);sid=source();jid=message(admin,c,sid).json()['messages'][0]['id'];workflow.execute(jid)
 assert scheduled and scheduled[0][1]['countdown']==30
 with SessionLocal() as db:assert db.get(Job,jid).state=='queued'
 monkeypatch.setattr(workflow,'gateway',lambda *a,**kw:{'video_id':'abcdefghijk','url':'https://www.youtube.com/shorts/abcdefghijk','published_confirmed':True,'upload_status':'processed'})
 workflow.execute(jid)
 assert calls['ai']==calls['render']==1
 assert admin.get('/api/publish-chat/conversations/'+c).json()['messages'][-1]['stage']=='published'


def test_other_modules_cannot_expose_or_mutate_publishing_chat(admin):
 c=start(admin);sid=source();job_id=message(admin,c,sid).json()['messages'][0]['id']
 assert admin.get('/api/editor-chat/conversations/'+c).status_code==404
 assert all(row['id']!=job_id for row in admin.get('/api/pro/jobs').json())
 response=admin.post('/api/pro/jobs/'+job_id+'/cancel',json={})
 assert response.status_code==404,response.text

