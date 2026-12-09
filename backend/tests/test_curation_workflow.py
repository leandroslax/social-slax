import pytest
from types import SimpleNamespace
from sqlalchemy import select
from app.config import settings
from app.db import SessionLocal
from app.models import User
from app.viral47.links import video_link
from app.viral47.errors import ViralError
from app.viral47.models import ViralCandidate
from app.reshare48.service import import_upload
from starlette.datastructures import UploadFile
from io import BytesIO
from test_viral47 import seed, candidate

@pytest.mark.parametrize('url,platform',[
 ('https://www.instagram.com/reel/AbC123/?utm_source=test#x','instagram'),
 ('https://www.tiktok.com/@autor/video/123456789?lang=pt','tiktok'),
 ('https://vm.tiktok.com/Zabc123/','tiktok'),
 ('https://m.facebook.com/reel/1234567/?tracking=1','facebook'),
 ('https://www.facebook.com/watch/?v=1234567&tracking=1','facebook'),
 ('https://fb.watch/AbC12/','facebook')])
def test_manual_platform_and_deduplication(admin,url,platform):
 r=admin.post('/api/viral47/candidates',json={'url':url,'author':'@autor','caption':'Contexto informado manualmente'})
 assert r.status_code==201 and r.json()['platform']==platform
 again=admin.post('/api/viral47/candidates',json={'url':r.json()['url']})
 assert again.status_code==201 and again.json()['id']==r.json()['id']
 assert r.json()['mode']=='manual' and r.json()['metrics']=={}
 assert r.json()['analysis']['components']['growth']['available'] is False

@pytest.mark.parametrize('url',['http://www.instagram.com/reel/abc/','https://127.0.0.1/reel/abc/','https://www.instagram.com.evil.invalid/reel/abc/','https://user:secret@www.instagram.com/reel/abc/','https://www.instagram.com:443/reel/abc/','https://www.instagram.com/accounts/login/','https://www.facebook.com/watch/?v=1&v=2','https://www.tiktok.com/@x/video/1\n'])
def test_unsupported_links_rejected_without_fetch(url):
 with pytest.raises(ViralError):video_link(url)

def test_mock_link_blocked_in_production(monkeypatch):
 monkeypatch.setattr(settings(),'environment','production')
 with pytest.raises(ViralError):video_link('https://mock.invalid/instagram/reel/x')

def test_status_no_automated_discovery(admin):
 r=admin.get('/api/viral47/discovery-status');assert r.status_code==200
 assert {p['platform'] for p in r.json()['platforms']}=={'youtube','tiktok','instagram','facebook'}
 assert all(p['automated_search'] is False for p in r.json()['platforms'])

@pytest.mark.parametrize('missing',['commercial','edit_allowed','platforms'])
def test_rights_scope_required(admin,missing):
 seed(admin);target=candidate(admin,'demo-001')
 data={'holder':'Titular','authorizer':'Autor','license_type':'autorização escrita','evidence':'Evidência sintética para teste de escopo','platforms':['instagram'],'commercial':True,'edit_allowed':True,'status':'authorized'}
 data[missing]=[] if missing=='platforms' else False
 assert admin.post('/api/viral47/candidates/'+target['id']+'/rights',json=data).status_code==201
 rows=admin.post('/api/viral47/candidates/'+target['id']+'/recommendations',json={}).json()['recommendations']
 row=next(r for r in rows if r['platform']=='instagram')
 assert row['rights_ok'] is False
 assert admin.post('/api/viral47/recommendations/'+row['id']+'/approve',json={}).status_code==409

def test_rights_revocation_blocks_queue(admin):
 seed(admin);target=candidate(admin,'demo-001')
 data={'holder':'Titular','authorizer':'Autor','license_type':'autorização escrita','evidence':'Evidência sintética para teste de revogação','platforms':['instagram'],'commercial':True,'edit_allowed':True,'status':'authorized'}
 admin.post('/api/viral47/candidates/'+target['id']+'/rights',json=data)
 row=next(r for r in admin.post('/api/viral47/candidates/'+target['id']+'/recommendations',json={}).json()['recommendations'] if r['platform']=='instagram')
 assert admin.post('/api/viral47/recommendations/'+row['id']+'/approve',json={}).status_code==200
 admin.post('/api/viral47/candidates/'+target['id']+'/rights',json={**data,'status':'revoked'})
 assert admin.post('/api/viral47/recommendations/'+row['id']+'/queue',json={}).status_code==409

def test_upload_preserves_original_reference(admin,monkeypatch):
 from app.reshare48 import service
 monkeypatch.setattr(service,'has_ffmpeg',lambda:False)
 monkeypatch.setattr(service,'probe',lambda p:(5.0,1080,1920))
 data=SimpleNamespace(title='Vídeo de teste',author='Autor original',license='',evidence='',rights_class='third_party_unauthorized',theme='cultura',caption='Contexto observado',original_url='https://www.instagram.com/reel/Teste123/?utm_source=test')
 with SessionLocal() as db:
  user=db.scalar(select(User));source=import_upload(db,user,UploadFile(filename='test.mp4',file=BytesIO(b'fixture only')),data)
  assert source.url=='https://www.instagram.com/reel/Teste123/' and source.caption==data.caption
  assert source.rights_status=='pending'


def test_linked_radar_revocation_blocks_final_download(admin, tmp_path):
    from app.reshare48.models import ReshareSource, ReshareJob
    seed(admin)
    target=candidate(admin,'demo-001')
    data={'holder':'Titular','authorizer':'Autor','license_type':'autorização escrita','evidence':'Evidência sintética de autorização para o teste','platforms':['instagram'],'commercial':True,'edit_allowed':True,'status':'authorized'}
    admin.post('/api/viral47/candidates/'+target['id']+'/rights',json=data)
    folder=__import__('pathlib').Path(settings().reshare_root);folder.mkdir(parents=True,exist_ok=True)
    output=folder/'synthetic-rights-fixture.mp4';output.write_bytes(b'not a real video, rights gate fixture only')
    with SessionLocal() as db:
        user=db.scalar(select(User))
        source=ReshareSource(title='Fixture',url=target['url'],rights_class='authorized',rights_status='confirmed',evidence=data['evidence'],created_by=user.id)
        db.add(source);db.flush()
        job=ReshareJob(source_id=source.id,template='reels',status='done',state='approved',engine='ffmpeg',output_path=str(output),created_by=user.id)
        db.add(job);db.commit();identifier=job.id
    assert admin.get('/api/reshare48/jobs/'+identifier+'/download').status_code==200
    admin.post('/api/viral47/candidates/'+target['id']+'/rights',json={**data,'status':'revoked'})
    assert admin.get('/api/reshare48/jobs/'+identifier+'/download').status_code==409


def test_upload_endpoint_keeps_original_link_and_context(admin, monkeypatch):
    from app.reshare48 import service
    monkeypatch.setattr(service,'has_ffmpeg',lambda:False)
    monkeypatch.setattr(service,'probe',lambda p:(5.0,1080,1920))
    response=admin.post('/api/reshare48/sources',files={'file':('synthetic.mp4',b'fixture only','video/mp4')},data={'title':'Vídeo de teste','author':'Autor','original_url':'https://www.tiktok.com/@autor/video/12345?tracking=1','caption':'Contexto conferido','rights_class':'third_party_unauthorized'})
    assert response.status_code==201,response.text
    assert response.json()['url']=='https://www.tiktok.com/@autor/video/12345/'
    assert response.json()['caption']=='Contexto conferido' and response.json()['rights_status']=='pending'
