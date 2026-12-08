"""Phase 4.1 aggregation: pipeline, overview and honest metrics."""

from sqlalchemy import select

from app.db import SessionLocal
from app.intelligence.models import Article, Source, Trend
from app.models import User
from test_automation37 import enabled, prepare_video, create  # noqa: F401


def test_pipeline_reports_seventeen_steps(enabled, monkeypatch):
    identifier, _ = prepare_video(enabled, monkeypatch)
    body = enabled.get(f"/api/editorial41/pipeline/{identifier}").json()
    assert len(body["steps"]) == 17
    keys = [step["key"] for step in body["steps"]]
    assert keys[0] == "collect_trends" and keys[-1] == "record_metrics"
    states = {step["key"]: step["state"] for step in body["steps"]}
    assert states["generate_script"] == "done"
    assert states["approve_script"] == "done"
    assert states["approve_video"] in ("blocked", "current")
    assert body["approvals"]["script"]["valid"] is True
    assert body["approvals"]["video"]["valid"] is False
    assert body["published"] is False
    assert body["real_publication_enabled"] is False
    assert body["paid_calls"] == 0


def test_pipeline_gate_explains_blockers(enabled, monkeypatch):
    identifier, _ = prepare_video(enabled, monkeypatch)
    body = enabled.get(f"/api/editorial41/pipeline/{identifier}/gate").json()
    assert body["blocked"] is True
    assert body["published"] is False
    assert body["approvals"]["video"]["valid"] is False
    assert "Publicação real desabilitada" in body["reason"]


def test_pipeline_unknown_run_returns_404(enabled):
    assert enabled.get("/api/editorial41/pipeline/unknown-run").status_code == 404


def test_overview_counts_runs_of_the_day(enabled):
    create(enabled, "flow41-overview-key")
    body = enabled.get("/api/editorial41/overview").json()
    assert body["runs"]["total"] == 1
    assert body["awaiting"]["script"] == 0
    assert body["metrics"]["engagement_available"] is False
    assert body["real_publication_enabled"] is False


def test_metrics_are_explicit_about_absence(enabled):
    body = enabled.get("/api/editorial41/metrics").json()
    assert body["metrics"]["available"] is False
    assert body["metrics"]["totals"] == {
        "views": None,
        "likes": None,
        "comments": None,
        "shares": None,
    }
    assert "APIs oficiais" in body["metrics"]["note"]


def test_viewer_cannot_read_pipeline_but_reads_overview(enabled):
    identifier = create(enabled, "flow41-viewer-key")
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert enabled.get("/api/editorial41/overview").status_code == 200
    assert enabled.get(f"/api/editorial41/pipeline/{identifier}").status_code == 403


def seed_radar(db):
    local = Source(
        name="Fonte local", feed_url="https://a.invalid/feed", publisher_group="G1",
        region="Florianópolis", rights_notes="sintética",
    )
    national = Source(
        name="Fonte nacional", feed_url="https://b.invalid/feed", publisher_group="G2",
        region="Brasil", rights_notes="sintética",
    )
    db.add_all([local, national])
    db.flush()
    one = Trend(title="Notícia local", category="Geral", region="Florianópolis", verification="confirmed")
    two = Trend(title="Notícia nacional", category="Tecnologia", region="Brasil", verification="confirmed")
    db.add_all([one, two])
    db.flush()
    db.add_all([
        Article(source_id=local.id, trend_id=one.id, url="https://a.invalid/1",
                title="Notícia local", excerpt="Excerto sintético local para teste.", content_hash="a" * 64),
        Article(source_id=national.id, trend_id=two.id, url="https://b.invalid/1",
                title="Notícia nacional", excerpt="Excerto sintético nacional para teste.", content_hash="b" * 64),
    ])
    db.commit()
    return local, national, one, two


def test_radar_filters_by_city_source_and_score(enabled):
    with SessionLocal() as db:
        local, _, _, _ = seed_radar(db)
        local_id = local.id

    city = enabled.get("/api/radar/trends?city=Florianópolis").json()
    assert city["total"] == 1 and city["items"][0]["region"] == "Florianópolis"

    by_source = enabled.get(f"/api/radar/trends?source_id={local_id}").json()
    assert by_source["total"] == 1

    impossible = enabled.get("/api/radar/trends?min_score=100").json()
    assert all(item["editorial_score"] >= 100 for item in impossible["items"])

    national = enabled.get("/api/radar/trends?state=Brasil").json()
    assert national["total"] == 2


def test_radar_reports_viral_metrics_as_unavailable(enabled):
    with SessionLocal() as db:
        seed_radar(db)
    body = enabled.get("/api/radar/trends?viral=true&days=1").json()
    assert body["metrics_availability"]["viral_potential"] == "unavailable"
    assert all(item["viral_potential"] is None for item in body["items"])
    assert body["filters_applied"]["viral"] is True
