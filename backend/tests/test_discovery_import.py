from datetime import timedelta
import pytest
from sqlalchemy import select,func
from app.config import settings
from app.db import SessionLocal
from app.models import User,now
from app.editorialpro.models import Topic,Discovery,Observation
from app.editorialpro.youtube import metadata
from app.viral47.models import ViralCandidate,ViralObservation,ViralRights


def sample(admin,monkeypatch,expired=False,origin="youtube_api"):
    monkeypatch.setattr(settings(),"pro_evolution_enabled",True)
    with SessionLocal() as db:
        user=db.scalar(select(User))
        topic=Topic(name="Ciência",config={},created_by=user.id);db.add(topic);db.flush()
        data=metadata({"id":"abcdefghijk","snippet":{"title":"Uma descoberta científica","channelTitle":"Autor","thumbnails":{"high":{"url":"https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg"}}},"statistics":{"viewCount":"100"}})
        data["origin"]=origin
        row=Discovery(topic_id=topic.id,provider="youtube",external_id="abcdefghijk",metadata_json=data,expires_at=now()+timedelta(days=-1 if expired else 1));db.add(row);db.flush()
        db.add(Observation(discovery_id=row.id,metrics={"views":100,"likes":None}));db.commit();return row.id


def test_import_preserves_provenance_missing_metrics_and_rights(admin,monkeypatch):
    identifier=sample(admin,monkeypatch)
    first=admin.post(f"/api/viral47/discoveries/{identifier}/import",json={})
    assert first.status_code==201,first.text
    body=first.json();assert body["mode"]=="api" and body["platform"]=="youtube"
    assert body["origin"]=="third_party" and body["thumbnail_url"].startswith("https://i.ytimg.com/")
    second=admin.post(f"/api/viral47/discoveries/{identifier}/import",json={})
    assert second.json()["id"]==body["id"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ViralCandidate))==1
        assert db.scalar(select(func.count()).select_from(ViralObservation))==1
        observation=db.scalar(select(ViralObservation));assert observation.likes is None and observation.shares is None
        assert db.scalar(select(func.count()).select_from(ViralRights))==0
    detail=admin.get('/api/viral47/candidates/'+body['id']).json();assert detail['rights']==[]


@pytest.mark.parametrize("expired,origin",[(True,"youtube_api"),(False,"manual")])
def test_import_rejects_expired_or_nonofficial(admin,monkeypatch,expired,origin):
    identifier=sample(admin,monkeypatch,expired,origin)
    assert admin.post(f"/api/viral47/discoveries/{identifier}/import",json={}).status_code==409
    with SessionLocal() as db:assert db.scalar(select(func.count()).select_from(ViralCandidate))==0


@pytest.mark.parametrize("url",["https://evil.example/cover.jpg","http://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg","https://i.ytimg.com@evil.example/vi/abcdefghijk/a.jpg","https://i.ytimg.com/vi/otherid1234/hqdefault.jpg"])
def test_thumbnail_rejects_external_or_wrong_video(url):
    assert metadata({"id":"abcdefghijk","snippet":{"thumbnails":{"high":{"url":url}}}})["thumbnail_url"] is None


def test_youtube_manual_link_canonicalizes(admin):
    r=admin.post('/api/viral47/candidates',json={"url":"https://youtu.be/abcdefghijk?si=tracking"})
    assert r.status_code==201
    assert r.json()['url']=='https://www.youtube.com/watch?v=abcdefghijk'
    assert r.json()['thumbnail_url'] is None
