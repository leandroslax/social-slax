"""Import server-collected public metadata, never client-supplied metrics or rights."""
from datetime import timezone
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from ..models import now
from ..editorialpro.models import Discovery, Topic, Observation
from ..editorialpro.service import require
from ..editorialpro.youtube import video_id, thumbnail
from .links import video_link
from .models import ViralCandidate, ViralObservation
from .service import _audit, _aware


def import_youtube(db, user, identifier):
    require()
    discovery = db.get(Discovery, identifier)
    if not discovery or discovery.provider != "youtube":
        raise HTTPException(404, "Descoberta oficial YouTube não encontrada.")
    if not discovery.expires_at or _aware(discovery.expires_at) <= now():
        raise HTTPException(409, "Descoberta expirada; pesquise novamente.")
    topic = db.get(Topic, discovery.topic_id)
    if not topic or not topic.enabled:
        raise HTTPException(409, "Assunto desativado.")
    meta = discovery.metadata_json
    canonical, platform = video_link(meta.get("url", ""))
    if platform != "youtube" or meta.get("origin") != "youtube_api" or video_id(canonical) != discovery.external_id:
        raise HTTPException(409, "Origem oficial incompatível.")
    candidate = db.scalar(select(ViralCandidate).where(ViralCandidate.url == canonical).with_for_update())
    if not candidate:
        try:
            with db.begin_nested():
                candidate = ViralCandidate(url=canonical, platform="youtube", author=str(meta.get("author", ""))[:120],
                    caption=str(meta.get("excerpt", ""))[:2200], theme=topic.name[:80], origin="third_party",
                    mode="api", metrics={}, created_by=user.id, collected_at=discovery.observed_at)
                db.add(candidate)
                db.flush()
        except IntegrityError:
            candidate = db.scalar(select(ViralCandidate).where(ViralCandidate.url == canonical).with_for_update())
            if not candidate:
                raise
    # A manual ownership declaration cannot turn a discovered third-party video into an owned one.
    candidate.origin = "third_party"
    candidate.mode = "api"
    cover = thumbnail({"id": discovery.external_id, "snippet": {"thumbnails": {"high": {"url": meta.get("thumbnail_url")}}}})
    previous = candidate.metrics or {}
    incoming_at = _aware(discovery.observed_at).isoformat()
    if not previous.get("observed_at") or previous["observed_at"] <= incoming_at:
        candidate.metrics = {**previous, "title": str(meta.get("title", ""))[:300], "thumbnail_url": cover,
            "provider": "youtube_api", "observed_at": incoming_at, "published_at": meta.get("published_at"),
            "discovery_id": discovery.id, "rights": "not_granted"}
    samples = list(db.scalars(select(Observation).where(Observation.discovery_id == discovery.id).order_by(Observation.observed_at).limit(200)))
    for sample in samples:
        exists = db.scalar(select(ViralObservation.id).where(ViralObservation.candidate_id == candidate.id,
            ViralObservation.source == "youtube", ViralObservation.observed_at == sample.observed_at))
        if exists:
            continue
        metrics = sample.metrics or {}
        def count(key):
            value = metrics.get(key)
            return value if type(value) is int and 0 <= value <= 2147483647 else None
        db.add(ViralObservation(candidate_id=candidate.id, observed_at=sample.observed_at,
            views=count("views"), likes=count("likes"), comments=count("comments"), shares=None, source="youtube"))
    _audit(db, user, "viral.official_discovery_imported", candidate.id, {"discovery_id": discovery.id, "provider": "youtube"})
    db.commit()
    return candidate
