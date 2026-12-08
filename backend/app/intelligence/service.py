import hashlib
import json
import re
from collections import Counter
from datetime import timedelta, timezone

from sqlalchemy import select

from ..models import Audit, Brief, now
from .feeds import category_for, normalized, region_for, words
from .models import Analysis, Article, Source, Trend

SEEDS = [
    {
        "id": "ufsc",
        "name": "Notícias da UFSC",
        "feed_url": "https://noticias.ufsc.br/feed/",
        "publisher_group": "Universidade Federal de Santa Catarina",
        "region": "Santa Catarina",
    },
    {
        "id": "governo-sc",
        "name": "Agência de Notícias do Governo de SC",
        "feed_url": "https://noticias.sc.gov.br/feed/",
        "publisher_group": "Governo de Santa Catarina",
        "region": "Santa Catarina",
    },
    {
        "id": "agencia-brasil",
        "name": "Agência Brasil — EBC",
        "feed_url": "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml",
        "publisher_group": "Empresa Brasil de Comunicação",
        "region": "Brasil",
    },
]
RIGHTS = "RSS público: uso interno de título e trecho curto com atribuição e link. Não autoriza republicação de texto integral, imagens ou material de terceiros."


def utc(dt):
    return dt.replace(tzinfo=timezone.utc) if dt and dt.tzinfo is None else dt


def evidence(db, trend_id):
    return list(
        db.execute(
            select(Article, Source)
            .join(Source, Source.id == Article.source_id)
            .where(Article.trend_id == trend_id)
            .order_by(Article.id)
        ).all()
    )


def fingerprint(rows):
    return hashlib.sha256(
        json.dumps(
            [(a.id, a.content_hash, s.publisher_group) for a, s in rows], sort_keys=True
        ).encode()
    ).hexdigest()


def independent_groups(rows):
    # Identical syndicated excerpts never count twice as independent corroboration.
    seen, groups = set(), set()
    for article, source in rows:
        if article.content_hash not in seen:
            groups.add(normalized(source.publisher_group.strip()))
            seen.add(article.content_hash)
    return groups


def assess(db, trend):
    rows = evidence(db, trend.id)
    current = fingerprint(rows)
    flags = []
    for i, (a, _) in enumerate(rows):
        for b, _ in rows[i + 1 :]:
            wa, wb = (
                words(re.sub(r"\d+", "", a.title)),
                words(re.sub(r"\d+", "", b.title)),
            )
            similarity = len(wa & wb) / max(1, len(wa | wb))
            na, nb = set(re.findall(r"\d+", a.title)), set(re.findall(r"\d+", b.title))
            if similarity >= 0.88 and na and nb and na != nb:
                flags.append(
                    "Possível divergência numérica nos títulos; pode refletir atualização ou contextos diferentes."
                )
    trend.flags = list(dict.fromkeys(flags))
    if trend.review_fingerprint != current:
        trend.reviewed_by = None
        trend.review_fingerprint = None
        trend.verification = (
            "contradictory"
            if flags
            else "partial"
            if len(independent_groups(rows)) >= 2
            else "unverified"
        )
        trend.verification_notes = "Triagem automática de trechos RSS; não constitui garantia de veracidade. Confira o contexto nas fontes originais."
    return rows


def ingest(db, source, items):
    counts = {"created": 0, "duplicates": 0, "updated": 0, "stale": 0}
    for item in items:
        if item["published_at"] and utc(item["published_at"]) < now() - timedelta(
            days=7
        ):
            counts["stale"] += 1
            continue
        existing = db.scalar(select(Article).where(Article.url == item["url"]))
        if existing:
            counts["duplicates"] += 1
            if (
                existing.source_id == source.id
                and existing.content_hash != item["content_hash"]
            ):
                db.add(
                    Audit(
                        action="radar.article_updated",
                        target_id=existing.id,
                        details={
                            "source_id": source.id,
                            "url": existing.url,
                            "previous_hash": existing.content_hash,
                            "new_hash": item["content_hash"],
                            "previous_title": existing.title,
                            "previous_excerpt": existing.excerpt,
                            "new_title": item["title"],
                            "new_excerpt": item["excerpt"],
                        },
                    )
                )
                for key, value in item.items():
                    setattr(existing, key, value)
                existing.retrieved_at = now()
                db.flush()
                assess(db, db.get(Trend, existing.trend_id))
                counts["updated"] += 1
            continue
        if db.scalar(
            select(Article.id).where(
                Article.source_id == source.id,
                Article.content_hash == item["content_hash"],
            )
        ):
            counts["duplicates"] += 1
            continue
        candidate = None
        item_words = words(item["title"])
        for trend in db.scalars(
            select(Trend)
            .where(Trend.last_seen >= now() - timedelta(hours=72))
            .limit(600)
        ):
            other_words = words(trend.title)
            if (
                len(item_words & other_words) >= 4
                and len(item_words & other_words)
                / max(1, len(item_words | other_words))
                >= 0.62
            ):
                candidate = trend
                break
        if not candidate:
            candidate = Trend(
                title=item["title"],
                region=region_for(item["title"] + item["excerpt"], source.region),
                category=category_for(item["title"] + item["excerpt"]),
            )
            db.add(candidate)
            db.flush()
        candidate.last_seen = now()
        db.add(Article(**item, source_id=source.id, trend_id=candidate.id))
        db.flush()
        assess(db, candidate)
        counts["created"] += 1
    return counts


def trend_dict(db, trend, national=False):
    rows = evidence(db, trend.id)
    dates = [utc(a.published_at) for a, _ in rows if a.published_at]
    latest = max(dates) if dates else None
    age_hours = max(0, (now() - latest).total_seconds() / 3600) if latest else None
    freshness = round(max(0, 35 * (1 - age_hours / 72))) if age_hours is not None else 0
    groups = len(independent_groups(rows))
    local = (
        40
        if trend.region == "Florianópolis"
        else 25
        if trend.region == "Santa Catarina"
        else 5
    )
    urgency_signal = any(
        term in normalized(trend.title)
        for term in ("alerta", "emergencia", "interdita", "evacuacao")
    )
    urgency = 10 if national and urgency_signal else 0
    if national:
        local = 25 if trend.region == "Brasil" else 20
    recurrence = min(25, max(0, groups - 1) * 10 + max(0, len(rows) - 1) * 3)
    topic = category_for(trend.title + " " + " ".join(a.excerpt for a, _ in rows[:5]))
    return {
        "id": trend.id,
        "title": trend.title,
        "category": topic,
        "region": trend.region,
        "verification": trend.verification,
        "verification_notes": trend.verification_notes,
        "human_reviewed": bool(trend.reviewed_by),
        "flags": trend.flags,
        "editorial_score": min(100, local + freshness + recurrence + urgency),
        "score_components": {
            "regional_priority": local,
            "recency": freshness,
            "recurrence": recurrence,
            "urgency": urgency,
        },
        "ranking_scope": "national" if national else "regional",
        "urgency_signal": urgency_signal,
        "urgency_note": "Sinal textual para triagem humana; não comprova emergência nem popularidade.",
        "engagement_metrics": None,
        "article_count": len(rows),
        "publisher_groups": groups,
        "published_at": latest,
        "first_seen": utc(trend.first_seen),
        "last_seen": utc(trend.last_seen),
        "brief_id": trend.brief_id,
        "fingerprint": fingerprint(rows),
        "origin": "observed_rss",
        "keywords": [
            w
            for w, _ in Counter(w for a, _ in rows for w in words(a.title)).most_common(
                8
            )
        ],
    }


def article_dict(article, source):
    return {
        "id": article.id,
        "title": article.title,
        "excerpt": article.excerpt,
        "url": article.url,
        "source": source.name,
        "source_id": source.id,
        "publisher_group": source.publisher_group,
        "feed_url": source.feed_url,
        "published_at": utc(article.published_at),
        "retrieved_at": utc(article.retrieved_at),
        "date_warning": article.date_warning,
        "evidence_type": "rss_excerpt",
        "full_article_retrieved": False,
    }


def analysis_dict(row):
    result = {
        key: getattr(row, key)
        for key in (
            "id",
            "state",
            "result",
            "evidence_ids",
            "model",
            "prompt_tokens",
            "completion_tokens",
            "duration_ms",
            "error",
            "created_at",
            "evidence_fingerprint",
        )
    }
    result["created_at"] = utc(row.created_at)
    return result


def convert(db, trend, actor_id, analysis_id=None):
    rows = evidence(db, trend.id)
    analysis = db.get(Analysis, analysis_id) if analysis_id else None
    if analysis and (
        analysis.trend_id != trend.id
        or analysis.state != "succeeded"
        or analysis.evidence_fingerprint != fingerprint(rows)
    ):
        raise ValueError("analysis_stale")
    if analysis_id and not analysis:
        raise ValueError("analysis_missing")
    if trend.brief_id:
        return db.get(Brief, trend.brief_id)
    if not rows:
        raise ValueError("evidence_missing")
    title = analysis.result["suggested_titles"][0] if analysis else trend.title
    summary = (
        ("SUGESTÃO DE IA — requer revisão humana.\n" + analysis.result["summary"])
        if analysis
        else rows[0][0].excerpt
    )
    summary += "\n\nOrigem: trechos de RSS. Consulte as matérias completas e confirme os fatos antes de aprovar."
    brief = Brief(
        title=title[:180],
        summary=summary,
        category=trend_dict(db, trend)["category"],
        sources=list(dict.fromkeys(a.url for a, _ in rows)),
        created_by=actor_id,
        risk="sensitive",
        status="draft",
    )
    db.add(brief)
    db.flush()
    trend.brief_id = brief.id
    db.add(
        Audit(
            actor_id=actor_id,
            action="radar.converted",
            target_id=trend.id,
            details={
                "brief_id": brief.id,
                "analysis_id": analysis_id,
                "fingerprint": fingerprint(rows),
            },
        )
    )
    return brief


def diversify_editorial(rows):
    """Keep overall #1, then best of each other topic; retain every item unchanged.

    The caller supplies the existing editorial ranking, not engagement statistics.
    Repeated topics return in subsequent rounds; no category is hidden or penalized.
    """
    remaining = list(rows)
    selected = []
    while remaining:
        seen, deferred = set(), []
        for item in remaining:
            category = item["category"]
            if category in seen:
                deferred.append(item)
            else:
                selected.append(item)
                seen.add(category)
        remaining = deferred
    return selected
