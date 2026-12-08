"""Incremental professional evolution; synthetic authorized inputs, no paid/real API calls."""

import hashlib
import uuid
from datetime import timedelta
from pathlib import Path
import httpx
import pytest
from test_accounts18 import accounts as accounts
from sqlalchemy import select
from app.config import settings
from app.db import SessionLocal
from app.models import User, now
from app.intelligence.models import Article, Source, Trend
from app.reshare48.models import ReshareSource
from app.editorialpro import service, media, youtube
from app.editorialpro.models import (
    Job,
    Discovery,
    Observation,
)


@pytest.fixture
def pro(admin, monkeypatch, tmp_path):
    cfg = settings()
    monkeypatch.setattr(cfg, "pro_evolution_enabled", True)
    monkeypatch.setattr(cfg, "media_root", str(tmp_path / "media"))
    monkeypatch.setattr(cfg, "reshare_root", str(tmp_path / "media/reshare"))
    return admin


def topic(pro, **kwargs):
    r = pro.post(
        "/api/pro/topics",
        json={
            "name": "GTA VI",
            "keywords": ["GTA VI", "GTA 6"],
            "related": ["Rockstar"],
            "exclusions": ["fraude"],
            "languages": ["pt"],
            "regions": ["BR"],
            **kwargs,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def own_source():
    with SessionLocal() as db:
        uid = db.scalar(select(User.id))
        sid = str(uuid.uuid4())
        p = Path(settings().reshare_root) / sid / "source.mp4"
        p.parent.mkdir(parents=True)
        p.write_bytes(b"synthetic-video-not-for-render")
        row = ReshareSource(
            id=sid,
            title="Jogo original autorizado",
            author="Equipe de teste",
            path=str(p),
            sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
            rights_class="own",
            rights_status="confirmed",
            duration=70,
            width=1080,
            height=1920,
            mode="real",
            created_by=uid,
        )
        db.add(row)
        db.commit()
        return sid


def transcript(pro, sid):
    r = pro.post(
        "/api/pro/sources/" + sid + "/transcript",
        json={
            "segments": [
                {
                    "start": i,
                    "end": i + 5,
                    "text": "Informação sintética completa sobre gameplay.",
                }
                for i in range(0, 65, 5)
            ],
            "attestation": "Sou autor da mídia e autorizo a edição deste arquivo de teste.",
            "platforms": ["reels", "shorts"],
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_flag_auth_and_csrf(admin, monkeypatch):
    assert admin.get("/api/pro/status").json()["available"] is False
    assert admin.get("/api/pro/topics").status_code == 409
    monkeypatch.setattr(settings(), "pro_evolution_enabled", True)
    assert (
        admin.post(
            "/api/pro/topics",
            json={"name": "GTA", "keywords": ["GTA"]},
            headers={"Origin": "https://bad.invalid"},
        ).status_code
        == 403
    )
    admin.cookies.clear()
    assert admin.get("/api/pro/topics").status_code == 401


def test_topic_rss_search_score_dedupe_and_pause(pro):
    identifier = topic(pro)
    with SessionLocal() as db:
        source = Source(
            name="Fonte sintética",
            feed_url="https://example.com/feed",
            publisher_group="Grupo sintético",
            region="Brasil",
            rights_notes="Apenas metadados sintéticos de teste",
        )
        db.add(source)
        trend = Trend(title="GTA VI", category="Games", region="Brasil")
        db.add(trend)
        db.flush()
        for title, url in [
            ("GTA VI recebe notícia da Rockstar", "a"),
            ("GTA VI fraude não incluir", "b"),
        ]:
            db.add(
                Article(
                    source_id=source.id,
                    trend_id=trend.id,
                    url="https://example.com/" + url,
                    title=title,
                    excerpt="Conteúdo sintético de teste.",
                    published_at=now(),
                    retrieved_at=now(),
                    content_hash=url * 64,
                )
            )
        db.commit()
    r = pro.post(
        "/api/pro/topics/" + identifier + "/research", json={"key": "rss-query-0001"}
    )
    assert r.status_code == 202, r.text
    assert r.json()["state"] == "succeeded"
    r = pro.post(
        "/api/pro/topics/" + identifier + "/research", json={"key": "rss-query-0002"}
    )
    assert r.json()["state"] == "succeeded"
    rows = pro.get("/api/pro/topics/" + identifier + "/discoveries").json()
    assert len(rows) == 1
    assert (
        rows[0]["score"]["components"]["growth"] is None
        and rows[0]["score"]["components"]["engagement"] is None
    )
    assert (
        rows[0]["metadata"]["metrics"]["views"] is None
        and rows[0]["score"]["prediction"] is False
    )
    assert (
        pro.post(
            "/api/pro/topics/" + identifier + "/research",
            json={"key": "rss-query-0001", "query": "mudou"},
        ).status_code
        == 409
    )
    assert (
        pro.put(
            "/api/pro/topics/" + identifier,
            json={"name": "GTA VI", "keywords": ["GTA VI"], "enabled": False},
        ).status_code
        == 200
    )
    assert (
        pro.post(
            "/api/pro/topics/" + identifier + "/research",
            json={"key": "rss-query-0003"},
        ).status_code
        == 409
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://youtube.com/watch?v=abcdefghijk",
        "https://youtube.com.evil.invalid/watch?v=abcdefghijk",
        "https://127.0.0.1/watch?v=abcdefghijk",
        "https://user@youtube.com/watch?v=abcdefghijk",
        "https://youtube.com:444/watch?v=abcdefghijk",
        "https://youtube.com/watch?v=abc&v=def",
        "https://youtube.com/watch?v=abcdefghijk#fragment",
    ],
)
def test_youtube_urls_fail_closed(url):
    with pytest.raises(youtube.BoundaryError):
        youtube.video_id(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://youtu.be/abcdefghijk",
        "https://www.youtube.com/watch?v=abcdefghijk",
        "https://youtube.com/live/abcdefghijk",
        "https://youtube.com/shorts/abcdefghijk",
    ],
)
def test_youtube_urls_supported(url):
    assert youtube.video_id(url) == "abcdefghijk"


def test_official_reader_contract_missing_metrics_and_credentials(pro, monkeypatch):
    seen = []
    reserve = []

    def handler(request):
        assert (
            request.url.host == "www.googleapis.com"
            and request.headers["X-Goog-Api-Key"] == "synthetic-api-key"
        )
        assert "key=" not in str(request.url)
        seen.append(request.url.path)
        if request.url.path.endswith("/search"):
            assert (
                request.url.params["type"] == "video"
                and request.url.params["eventType"] == "live"
            )
            return httpx.Response(
                200, json={"items": [{"id": {"videoId": "abcdefghijk"}}]}
            )
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "abcdefghijk",
                        "snippet": {
                            "title": "GTA VI",
                            "channelId": "channel",
                            "liveBroadcastContent": "live",
                        },
                        "contentDetails": {"duration": "PT1H2M3S"},
                        "statistics": {"viewCount": "10"},
                    }
                ]
            },
        )

    rows = youtube.YouTubeReader(
        "synthetic-api-key", reserve.append, httpx.MockTransport(handler)
    ).search("GTA VI", {"kind": "live"})
    assert reserve == ["search", "videos"]
    assert rows[0]["kind"] == "live" and rows[0]["duration"] == 3723
    assert (
        rows[0]["metrics"] == {"views": 10, "likes": None, "comments": None}
        and rows[0]["media_access"] == "authorized_upload_required"
    )
    identifier = topic(pro)
    r = pro.post(
        "/api/pro/topics/" + identifier + "/research",
        json={
            "key": "youtube-blocked-1",
            "provider": "youtube",
            "url": "https://youtu.be/abcdefghijk",
        },
    )
    assert (
        r.json()["state"] == "blocked"
        and r.json()["search_calls"] == 0
        and r.json()["error"] == "youtube_read_not_authorized"
    )


@pytest.mark.parametrize("status", [401, 403, 429, 500])
def test_youtube_failure_redaction(status):
    reader = youtube.YouTubeReader(
        "never-log-this-key",
        lambda _: None,
        httpx.MockTransport(
            lambda _: httpx.Response(status, text="raw secret details")
        ),
    )
    with pytest.raises(youtube.BoundaryError) as err:
        reader.search("GTA", {})
    assert "secret" not in str(err.value) and "never-log" not in str(err.value)


def test_brand_versions_logo_and_concurrency(pro):
    r = pro.post("/api/pro/brands", json={})
    assert r.status_code == 201, r.text
    brand = r.json()
    edit = {**brand["config"], "revision": brand["revision"], "name": "R4DAR Games"}
    assert pro.put("/api/pro/brands/" + brand["id"], json=edit).status_code == 200
    assert pro.put("/api/pro/brands/" + brand["id"], json=edit).status_code == 409
    versions = pro.get("/api/pro/brands/" + brand["id"] + "/versions").json()
    assert len(versions) == 2 and versions[-1]["config"]["name"] == "R4DAR"
    logo = Path("app/reshare48/assets/watermark.png")
    if not logo.exists():
        logo = Path("backend/app/reshare48/assets/watermark.png")
    r = pro.post(
        "/api/pro/brands/" + brand["id"] + "/logo",
        files={"file": ("logo.png", logo.read_bytes(), "image/png")},
    )
    assert r.status_code == 200, r.text
    assert pro.get("/api/pro/brands/" + brand["id"] + "/logo").status_code == 200
    assert (
        pro.post(
            "/api/pro/brands/" + brand["id"] + "/logo",
            files={"file": ("logo.svg", b"<script>bad</script>", "image/svg+xml")},
        ).status_code
        == 422
    )


def test_transcript_hash_rights_candidates_and_metadata(pro):
    sid = own_source()
    tid = transcript(pro, sid)
    rows = pro.post("/api/pro/transcripts/" + tid + "/clips", json={}).json()
    assert rows and all(c["end"] - c["start"] <= 60 for c in rows)
    assert len({(c["start"], c["end"]) for c in rows}) == len(rows)
    for c in rows:
        assert c["text"].endswith(".") and c["score"]["components"]["retention"] is None
    data = pro.get("/api/pro/clips/" + rows[0]["id"] + "/metadata").json()
    assert data["engine"] == "local-extractive-not-ai" and data["best_time"] is None
    assert (
        pro.get(
            "/api/pro/clips/" + rows[0]["id"] + "/metadata?platform=tiktok"
        ).status_code
        == 409
    )
    assert (
        pro.post(
            "/api/pro/sources/" + sid + "/transcribe", json={"key": "blocked-asr-1"}
        ).status_code
        == 409
    )
    with SessionLocal() as db:
        source = db.get(ReshareSource, sid)
        source.rights_status = "refused"
        db.commit()
    assert (
        pro.post("/api/pro/transcripts/" + tid + "/clips", json={}).status_code == 409
    )


def test_render_review_export_idempotency_and_cancel(pro, monkeypatch):
    sid = own_source()
    tid = transcript(pro, sid)
    clips = pro.post("/api/pro/transcripts/" + tid + "/clips", json={}).json()
    brand = pro.post("/api/pro/brands", json={}).json()

    def fake(path, transcript, brand, start, end, folder, preview, checkpoint):
        checkpoint()
        (folder / "video.mp4").write_bytes(b"synthetic-not-real-media")
        return {
            "engine": "test-double",
            "review": "pending",
            "published": False,
            "preview": preview,
        }

    monkeypatch.setattr(media, "render", fake)
    payload = {"brand_id": brand["id"], "preview": False, "key": "render-unique-1"}
    r = pro.post("/api/pro/clips/" + clips[0]["id"] + "/render", json=payload)
    assert r.status_code == 202, r.text
    job = r.json()
    assert job["state"] == "succeeded", job
    assert (
        pro.post("/api/pro/clips/" + clips[0]["id"] + "/render", json=payload).json()[
            "id"
        ]
        == job["id"]
    )
    assert (
        pro.get("/api/pro/jobs/" + job["id"] + "/media?download=true").status_code
        == 409
    )
    assert (
        pro.post(
            "/api/pro/jobs/" + job["id"] + "/approve",
            json={
                "watched": True,
                "notes": "Revisão sintética de permissão e direitos, sem publicação.",
            },
        ).json()["result"]["review"]
        == "approved"
    )
    assert (
        pro.get("/api/pro/jobs/" + job["id"] + "/media?download=true").status_code
        == 200
    )
    assert (
        pro.post(
            "/api/pro/jobs/" + job["id"] + "/reject",
            json={"notes": "Rejeição sintética por teste de revogação da aprovação."},
        ).json()["result"]["review"]
        == "rejected"
    )
    assert (
        pro.get("/api/pro/jobs/" + job["id"] + "/media?download=true").status_code
        == 409
    )
    with SessionLocal() as db:
        uid = db.scalar(select(User.id))
        queued = service.enqueue(
            db,
            db.get(User, uid),
            "research",
            "queued-cancel-1",
            {"topic_id": topic(pro), "search": {}},
        )
        qid = queued.id
    assert (
        pro.post("/api/pro/jobs/" + qid + "/cancel", json={}).json()["state"]
        == "cancelled"
    )
    assert service.run_job(qid)["ignored"] is True


def test_leases_recovery_policy_and_no_spending(pro, monkeypatch):
    identifier = topic(pro)
    brand = pro.post("/api/pro/brands", json={}).json()
    path = "/api/pro/brands/" + brand["id"] + "/policy"
    assert (
        pro.put(
            path,
            json={
                "mode": "controlled_autonomous",
                "paused": False,
                "steps": ["research"],
                "reason": "Autorização de teste limitada à pesquisa.",
            },
        ).status_code
        == 422
    )
    assert (
        pro.put(
            path,
            json={
                "mode": "controlled_autonomous",
                "paused": False,
                "steps": ["research"],
                "expires_at": (now() + timedelta(days=1)).isoformat(),
                "reason": "Autorização de teste limitada à pesquisa.",
            },
        ).json()["publication_enabled"]
        is False
    )
    with SessionLocal() as db:
        uid = db.scalar(select(User.id))
        row = Job(
            kind="research",
            key="recover-job-1",
            payload={"topic_id": identifier, "search": {"provider": "rss"}},
            created_by=uid,
            state="running",
            attempts=1,
            lease=now() - timedelta(seconds=1),
        )
        db.add(row)
        db.commit()
        jid = row.id
    from app.worker import celery

    monkeypatch.setattr(celery, "send_task", lambda *a, **kw: None)
    service.tick()
    with SessionLocal() as db:
        assert db.get(Job, jid).state == "queued"
    from app import security

    security.cache.set("pro:single-worker", "someone-else", ex=90)
    assert service.run_job(jid) == {"deferred": True}


def test_captions_escape_and_time_offset():
    ass, srt = media.captions(
        [{"start": 5, "end": 10, "text": r"Olá {\\p1} mundo."}],
        5,
        10,
        {"font": "DejaVu Sans", "subtitle_size": 54},
    )
    assert "0:00:00.00,0:00:05.00" in ass and "{" not in ass and "\\p1" not in ass
    assert "00:00:00,000 --> 00:00:05,000" in srt


# Reuse the established real-separate-SQLite fixture, without changing its scope.


def test_new_endpoints_preserve_private_workspaces(accounts, monkeypatch):  # noqa: F811 - shared pytest fixture
    a, b, aw, bw, sw, aid, bid = accounts
    monkeypatch.setattr(settings(), "pro_evolution_enabled", True)
    ta = topic(a)
    tb = topic(b)
    assert [t["id"] for t in a.get("/api/pro/topics").json()] == [ta]
    assert [t["id"] for t in b.get("/api/pro/topics").json()] == [tb]
    assert (
        b.post(
            "/api/pro/topics/" + ta + "/research", json={"key": "foreign-topic-query"}
        ).status_code
        == 404
    )
    brand = a.post("/api/pro/brands", json={}).json()
    assert b.get("/api/pro/brands").json() == []
    assert b.get("/api/pro/brands/" + brand["id"] + "/versions").status_code == 404
    assert b.get("/api/pro/brands/" + brand["id"] + "/logo").status_code == 404


def test_auto_research_requires_live_policy_and_revocation_cancels(pro, monkeypatch):
    brand = pro.post("/api/pro/brands", json={}).json()
    topic(pro, brand_id=brand["id"])
    path = "/api/pro/brands/" + brand["id"] + "/policy"
    grant = {
        "mode": "manual",
        "paused": False,
        "steps": ["research"],
        "expires_at": (now() + timedelta(days=1)).isoformat(),
        "reason": "Autorização limitada à pesquisa para teste de política.",
    }
    assert pro.put(path, json=grant).status_code == 200
    from app.worker import celery

    monkeypatch.setattr(celery, "send_task", lambda *a, **kw: None)
    service.tick()
    assert not pro.get("/api/pro/jobs").json()
    grant["mode"] = "semiautomatic"
    pro.put(path, json=grant)
    service.tick()
    jobs = pro.get("/api/pro/jobs").json()
    assert len(jobs) == 1
    grant["paused"] = True
    pro.put(path, json=grant)
    assert pro.get("/api/pro/jobs").json()[0]["state"] == "cancelled"
    assert service.run_job(jobs[0]["id"])["ignored"] is True


def test_official_api_quota_reservation_and_expired_metadata_removal(
    pro, monkeypatch, tmp_path
):
    monkeypatch.setattr(settings(), "pro_youtube_read_enabled", True)
    monkeypatch.setattr(settings(), "pro_secret_dir", str(tmp_path))
    monkeypatch.setattr(settings(), "pro_youtube_search_daily", 1)
    key = tmp_path / "youtube_data_api_key"
    key.write_text("synthetic-protected-api-key")
    key.chmod(0o600)

    def handler(req):
        if req.url.path.endswith("/search"):
            return httpx.Response(
                200, json={"items": [{"id": {"videoId": "abcdefghijk"}}]}
            )
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "abcdefghijk",
                        "snippet": {
                            "title": "GTA VI notícia sintética",
                            "publishedAt": now().isoformat(),
                        },
                        "contentDetails": {"duration": "PT2M"},
                        "statistics": {"viewCount": "123"},
                    }
                ]
            },
        )

    original = youtube.YouTubeReader
    monkeypatch.setattr(
        service,
        "YouTubeReader",
        lambda key, reserve: original(key, reserve, httpx.MockTransport(handler)),
    )
    identifier = topic(pro)
    first = pro.post(
        "/api/pro/topics/" + identifier + "/research",
        json={"provider": "youtube", "key": "quota-search-1"},
    ).json()
    assert (
        first["state"] == "succeeded"
        and first["search_calls"] == 1
        and first["api_units"] == 1
    )
    second = pro.post(
        "/api/pro/topics/" + identifier + "/research",
        json={"provider": "youtube", "key": "quota-search-2"},
    ).json()
    assert second["error"] == "youtube_search_quota_limit"
    items = pro.get("/api/pro/topics/" + identifier + "/discoveries").json()
    assert items[0]["score"]["score"] is None
    with SessionLocal() as db:
        discovery = db.get(Discovery, items[0]["id"])
        discovery.expires_at = now() - timedelta(seconds=1)
        db.commit()
    assert pro.get("/api/pro/topics/" + identifier + "/discoveries").json() == []
    from app.worker import celery

    monkeypatch.setattr(celery, "send_task", lambda *a, **kw: None)
    service.tick()
    with SessionLocal() as db:
        assert (
            db.scalar(select(Discovery)) is None
            and db.scalar(select(Observation)) is None
        )


def test_automatic_clip_selection_requires_verified_platform_profile(pro):
    sid = own_source()
    tid = transcript(pro, sid)
    response = pro.post(
        "/api/pro/transcripts/" + tid + "/clips",
        json={"automatic": True, "platform": "shorts"},
    )
    assert response.status_code == 200 and len(response.json()) == 1
    clip = response.json()[0]
    assert 0 < clip["end"] - clip["start"] <= 60
    assert (
        pro.post(
            "/api/pro/transcripts/" + tid + "/clips",
            json={"automatic": True, "platform": "tiktok"},
        ).status_code
        == 409
    )


def test_render_checkpoint_stops_when_rights_are_revoked(pro, monkeypatch):
    sid = own_source()
    tid = transcript(pro, sid)
    clip = pro.post("/api/pro/transcripts/" + tid + "/clips", json={}).json()[0]
    brand = pro.post("/api/pro/brands", json={}).json()

    def revoked(path, transcript, brand, start, end, folder, preview, checkpoint):
        with SessionLocal() as db:
            row = db.get(ReshareSource, sid)
            row.rights_status = "refused"
            db.commit()
        checkpoint()
        raise AssertionError("Cancelled render must not continue")

    monkeypatch.setattr(media, "render", revoked)
    r = pro.post(
        "/api/pro/clips/" + clip["id"] + "/render",
        json={
            "brand_id": brand["id"],
            "key": "render-revoked-rights",
            "preview": False,
        },
    )
    assert (
        r.json()["state"] == "failed"
        and r.json()["error"] == "media_authorization_revoked"
    )


def test_legacy_upload_never_falls_back_to_shared_temporary_storage(pro, monkeypatch):
    from app.reshare48 import service as legacy
    from app.reshare48.errors import ReshareError

    def unavailable(*a, **kw):
        raise OSError("read-only workspace")

    monkeypatch.setattr(legacy.tempfile, "NamedTemporaryFile", unavailable)
    with pytest.raises(ReshareError, match="workspace_media_storage_unavailable"):
        legacy._root()


def test_concurrent_enqueue_returns_one_durable_job(pro):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier, get_ident
    from sqlalchemy import event
    from app.db import engine

    barrier = Barrier(2)
    seen = set()
    with SessionLocal() as db:
        uid = db.scalar(select(User.id))

    def synchronize(conn, cursor, statement, parameters, context, executemany):
        if (
            "pro_jobs" in statement
            and statement.lstrip().upper().startswith("SELECT")
            and "concurrent-enqueue-test" in str(parameters)
            and get_ident() not in seen
        ):
            seen.add(get_ident())
            barrier.wait(timeout=10)

    event.listen(engine, "after_cursor_execute", synchronize)

    def enqueue_once():
        with SessionLocal() as db:
            return service.enqueue(
                db,
                db.get(User, uid),
                "research",
                "concurrent-enqueue-test",
                {"synthetic": True},
            ).id

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(enqueue_once)
            b = pool.submit(enqueue_once)
            assert a.result(timeout=15) == b.result(timeout=15)
    finally:
        event.remove(engine, "after_cursor_execute", synchronize)
    with SessionLocal() as db:
        assert (
            len(
                list(
                    db.scalars(select(Job).where(Job.key == "concurrent-enqueue-test"))
                )
            )
            == 1
        )


def test_third_party_keyword_alone_is_not_usable_evidence(pro):
    sid = own_source()
    with SessionLocal() as db:
        source = db.get(ReshareSource, sid)
        source.rights_class = "authorized"
        source.evidence = "AUTORIZADO"
        db.commit()
    payload = {
        "segments": [
            {"start": 0, "end": 5, "text": "Transcrição fornecida pelo detentor."}
        ],
        "attestation": "Revisão administrativa solicitada para teste de autorização.",
        "platforms": ["reels"],
    }
    assert (
        pro.post("/api/pro/sources/" + sid + "/transcript", json=payload).status_code
        == 422
    )
    with SessionLocal() as db:
        source = db.get(ReshareSource, sid)
        source.evidence = (
            "Declaração assinada: https://example.com/autorizacao-verificavel"
        )
        db.commit()
    assert (
        pro.post("/api/pro/sources/" + sid + "/transcript", json=payload).status_code
        == 201
    )


def test_production_requires_separate_release_authorization(admin, monkeypatch):
    cfg = settings()
    monkeypatch.setattr(cfg, "environment", "production")
    monkeypatch.setattr(cfg, "pro_evolution_enabled", True)
    monkeypatch.setattr(cfg, "pro_production_authorized", False)
    assert admin.get("/api/pro/status").json()["available"] is False
    assert admin.get("/api/pro/topics").status_code == 409
    monkeypatch.setattr(cfg, "pro_production_authorized", True)
    status = admin.get("/api/pro/status").json()
    assert status["available"] is True
    assert status["mode"] == "production-controlled"
    assert status["publication_enabled"] is False
    assert status["paid_enabled"] is False
    assert status["youtube_read_authorized"] is False
    assert status["asr_authorized"] is False
    assert admin.get("/api/pro/topics").status_code == 200
    monkeypatch.setattr(cfg, "pro_evolution_enabled", False)
    assert service.tick() == {"disabled": True}
