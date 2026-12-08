from types import SimpleNamespace
import socket
import pytest
from app.reshare48 import linkdownload as link, linkproxy as proxy, linkrunner as runner
from app.editorialpro.youtube import BoundaryError
from app.config import settings
from app.db import SessionLocal
from app.models import User
from app.reshare48.models import ReshareSource
from app.reshare48 import service
from sqlalchemy import select

@pytest.mark.parametrize("url", ["https://127.0.0.1/a", "https://youtube.com.evil.test/watch?v=abcdefghijk", "https://user@www.youtube.com/watch?v=abcdefghijk", "https://www.youtube.com:443/watch?v=abcdefghijk", "https://www.facebook.com/reel/123", "https://www.youtube.com/playlist?list=x"])
def test_input_rejects_non_video_or_unsafe(url):
    with pytest.raises(BoundaryError): link.canonical(url)

@pytest.mark.parametrize("host", ["127.0.0.1", "169.254.169.254", "metadata.google.internal", "youtube.com.evil.test", "localhost", "googleapis.com"])
def test_proxy_host_restriction(host):
    assert not proxy.allowed(host)

@pytest.mark.parametrize("address", ["127.0.0.1", "169.254.169.254", "10.0.0.1", "::1", "fd00::1", "100.64.0.1"])
def test_proxy_dns_blocks_private_and_rebinding(monkeypatch,address):
    monkeypatch.setattr(socket,"getaddrinfo",lambda *a,**k:[(socket.AF_INET,socket.SOCK_STREAM,6,"",("8.8.8.8",443)),(socket.AF_INET,socket.SOCK_STREAM,6,"",(address,443))])
    with pytest.raises(ValueError): proxy.addresses("www.youtube.com")

@pytest.mark.parametrize("meta", [{"duration":181},{"duration":float('nan')},{"duration":10,"is_live":True},{"duration":10,"availability":"private"},{"duration":10,"age_limit":18}])
def test_media_gate(meta): assert runner.match(meta)

def test_public_short_and_error_redaction():
    assert runner.match({"duration":62,"availability":"public"}) is None
    assert runner.error_code("Sign in to confirm you’re not a bot https://sensitive.invalid/token") == "platform_access_restricted"

def test_disabled_default_and_auth(admin,client,monkeypatch):
    monkeypatch.delenv("LINK_DOWNLOAD_ENABLED",raising=False)
    assert admin.post('/api/reshare48/sources/url',json={"url":"https://youtu.be/abcdefghijk"}).status_code==409
    client.cookies.clear()
    assert client.post('/api/reshare48/sources/url',json={"url":"https://youtu.be/abcdefghijk"}).status_code==401

def test_enqueue_idempotency_no_network(admin,monkeypatch):
    monkeypatch.setenv("LINK_DOWNLOAD_ENABLED","true")
    monkeypatch.setattr(settings(),"pro_evolution_enabled",True)
    monkeypatch.setattr(__import__('app.editorialpro.router',fromlist=['dispatch']),"dispatch",lambda row:None)
    a=admin.post('/api/reshare48/sources/url',json={"url":"https://youtu.be/abcdefghijk"})
    b=admin.post('/api/reshare48/sources/url',json={"url":"https://www.youtube.com/shorts/abcdefghijk"})
    assert a.status_code==b.status_code==202
    assert a.json()['id']==b.json()['id']
    rows=admin.get('/api/reshare48/link-downloads').json()['downloads']
    assert len(rows)==1 and rows[0]['state']=='queued'

def test_import_retains_pending_rights_and_original_url(admin,monkeypatch,tmp_path):
    monkeypatch.setenv("LINK_DOWNLOAD_ENABLED","true")
    def download(url,folder,checkpoint):
        (folder/'video.mp4').write_bytes(b'synthetic-test-only')
        return {"title":"Original", "author":"Criador"}
    monkeypatch.setattr(link,"download",download)
    monkeypatch.setattr(service,"probe",lambda p:(62,1080,1920))
    with SessionLocal() as db:
        user=db.scalar(select(User))
        job=SimpleNamespace(id='test-job',created_by=user.id,payload={"url":"https://youtu.be/abcdefghijk"})
        result=link.execute(db,job,lambda:None)
        source=db.get(ReshareSource,result['source_id'])
        assert source.rights_status=='pending' and source.rights_class=='third_party_unauthorized'
        assert source.url=='https://www.youtube.com/watch?v=abcdefghijk'
        assert source.author=='Criador' and not service.rights_ok(source)[0]
        assert not list(Path(settings().reshare_root).glob('.link-*'))
        assert link.execute(db,job,lambda:None)['reused']

from pathlib import Path

def test_failed_download_creates_no_source(admin,monkeypatch):
    monkeypatch.setenv("LINK_DOWNLOAD_ENABLED","true")
    def fail(*args): raise BoundaryError("platform_access_restricted")
    monkeypatch.setattr(link,"download",fail)
    with SessionLocal() as db:
        user=db.scalar(select(User))
        job=SimpleNamespace(id='test-job',created_by=user.id,payload={"url":"https://youtu.be/abcdefghijk"})
        with pytest.raises(BoundaryError): link.execute(db,job,lambda:None)
        assert db.scalar(select(ReshareSource)) is None
        assert not list(Path(settings().reshare_root).glob('.link-*'))


def test_missing_duration_is_verified_after_transfer():
    assert runner.match({"availability":"public"}) is None
    assert runner.match({"availability":"private"})
    assert runner.match({"age_limit":18})


def test_actual_duration_over_limit_never_imported(admin,monkeypatch):
    monkeypatch.setenv("LINK_DOWNLOAD_ENABLED","true")
    def fake(url,folder,checkpoint):
        (folder/'video.mp4').write_bytes(b'test')
        return {"title":"Original", "author":"Creator"}
    monkeypatch.setattr(link,"download",fake)
    monkeypatch.setattr(service,"probe",lambda p:(181,1080,1920))
    with SessionLocal() as db:
        user=db.scalar(select(User))
        job=SimpleNamespace(id='test-job',created_by=user.id,payload={"url":"https://www.instagram.com/reel/DgTt8OZgRdf/"})
        with pytest.raises(BoundaryError,match='duration_limit_180_seconds'):link.execute(db,job,lambda:None)
        assert db.scalar(select(ReshareSource)) is None
