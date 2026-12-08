from datetime import timezone
from urllib.parse import parse_qs
import re
from sqlalchemy import select
from ..intelligence.fetch import validate_url
from ..professional.finance import FinanceError, digest
from .models import RightsRecord, MetricSnapshot

PLATFORMS = ("instagram", "facebook", "tiktok", "youtube", "x")
HOSTS = {
    "instagram": {"instagram.com", "www.instagram.com"},
    "facebook": {"facebook.com", "www.facebook.com", "fb.watch"},
    "tiktok": {"www.tiktok.com", "tiktok.com", "vt.tiktok.com"},
    "youtube": {"youtube.com", "www.youtube.com", "youtu.be"},
    "x": {"x.com", "www.x.com", "twitter.com", "www.twitter.com"},
}


def official_url(platform, url):
    parsed, host = validate_url(url)
    query = parse_qs(parsed.query)
    youtube_video = (
        platform == "youtube"
        and set(query) == {"v"}
        and len(query["v"]) == 1
        and re.fullmatch(r"[A-Za-z0-9_-]{11}", query["v"][0])
    )
    if (
        platform not in HOSTS
        or host not in HOSTS[platform]
        or (parsed.query and not youtube_video)
    ):
        raise FinanceError("invalid_platform_url")
    return url


def utc(value):
    return (
        value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value
    )


def rights_for(db, asset_id, network, use=None):
    from .rights import authorized

    use = use or ("production" if network == "production" else "republication")
    records = db.scalars(
        select(RightsRecord)
        .where(RightsRecord.asset_id == asset_id, RightsRecord.state == "validated")
        .order_by(RightsRecord.created_at.desc())
    )
    for record in records:
        if authorized(db, record, network, use):
            return record
    raise FinanceError("compatible_rights_required")


def publication_hash(item):
    return digest(
        [
            item.asset_id,
            item.platform,
            item.revision,
            item.title,
            item.caption,
            item.credits,
            item.sources,
        ]
    )


def metric_out(db, asset):
    rows = list(
        db.scalars(
            select(MetricSnapshot)
            .where(MetricSnapshot.asset_id == asset.id)
            .order_by(MetricSnapshot.observed_at.desc())
            .limit(2)
        )
    )
    fields = ["views", "likes", "comments", "shares"]
    current = rows[0].metrics if rows else {}
    velocity = None
    if (
        len(rows) == 2
        and current.get("views") is not None
        and rows[1].metrics.get("views") is not None
    ):
        hours = (
            utc(rows[0].observed_at) - utc(rows[1].observed_at)
        ).total_seconds() / 3600
        difference = current["views"] - rows[1].metrics["views"]
        if hours >= 1 / 60 and difference >= 0:
            velocity = round(difference / hours, 2)
    return {
        "metrics": {f: current.get(f) for f in fields},
        "views_per_hour": velocity,
        "potential": "Crescimento observado"
        if velocity is not None
        else "Dados insuficientes",
        "metric_origin": rows[0].input_method if rows else "unavailable",
        "observed_at": rows[0].observed_at if rows else None,
        "metric_provenance": rows[0].provenance if rows else None,
    }
