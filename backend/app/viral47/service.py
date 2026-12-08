"""Viral score, rights registry and cross-platform republish advice.

All discovery is mock/manual in this phase: no Instagram API call exists.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Audit, now
from .errors import ViralError
from .links import video_link
from .models import ViralCandidate, ViralObservation, ViralRecommendation, ViralRights

PLATFORMS = ("instagram", "tiktok", "youtube", "facebook", "x")
EDITORIAL_THEMES = {
    "tecnologia", "brasil", "ciência", "cultura", "política",
    "economia", "esportes", "entretenimento", "curiosidades",
}
CURIOSITY_WORDS = (
    "surpreendente", "inédito", "mistério", "viral", "polêmica",
    "chocante", "curioso", "descobriu", "revelou",
)


def _audit(db, user, action, target, details=None):
    db.add(Audit(actor_id=user.id if user else None, action=action, target_id=target, details=details or {}))


def weights():
    cfg = settings()
    return {
        "growth": cfg.viral_w_growth,
        "engagement": cfg.viral_w_engagement,
        "debate": cfg.viral_w_debate,
        "adaptation": cfg.viral_w_adaptation,
        "novelty": cfg.viral_w_novelty,
        "curiosity": cfg.viral_w_curiosity,
        "audience": cfg.viral_w_audience,
    }


def observations(db, candidate_id):
    return list(
        db.scalars(
            select(ViralObservation)
            .where(ViralObservation.candidate_id == candidate_id)
            .order_by(ViralObservation.observed_at)
        )
    )


def _aware(value):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _component(score, weight, explanation, available=True):
    return {
        "score": round(score, 1) if available and score is not None else None,
        "weight": weight,
        "available": available,
        "explanation": explanation,
    }


def score(db, candidate):
    rows = observations(db, candidate.id)
    parts = {}
    w = weights()

    views = [r for r in rows if r.views]
    if len(views) >= 3 and views[0].views > 0:
        hours = max(0.5, (_aware(views[-1].observed_at) - _aware(views[0].observed_at)).total_seconds() / 3600)
        growth_pct = ((views[-1].views - views[0].views) / views[0].views) * 100
        value = max(0.0, min(100.0, (growth_pct / hours) * 2))
        parts["growth"] = _component(value, w["growth"], f"{growth_pct:.1f}% em {hours:.1f}h")
    else:
        parts["growth"] = _component(None, w["growth"], "Dados insuficientes: menos de 3 observações", False)

    last = rows[-1] if rows else None
    if last and last.views and last.views > 0 and last.likes is not None:
        interactions = (last.likes or 0) + (last.comments or 0) + (last.shares or 0)
        rate = interactions / last.views * 100
        parts["engagement"] = _component(min(100.0, rate * 10), w["engagement"], f"{rate:.2f}% de interação")
    else:
        parts["engagement"] = _component(None, w["engagement"], "Dados insuficientes: sem alcance/interações", False)

    if last and last.views and last.views > 0 and last.comments is not None:
        per_k = last.comments / last.views * 1000
        parts["debate"] = _component(min(100.0, per_k * 2), w["debate"], f"{per_k:.1f} comentários/1k views")
    else:
        parts["debate"] = _component(None, w["debate"], "Dados insuficientes: sem comentários", False)

    parts["adaptation"] = _component(
        90 if (candidate.theme or "").lower() in EDITORIAL_THEMES else 70,
        w["adaptation"],
        "Formato vertical e tema com potencial multiplataforma",
    )
    age_hours = max(0.0, (now() - _aware(candidate.collected_at)).total_seconds() / 3600)
    parts["novelty"] = _component(max(0.0, 100 - age_hours * 1.4), w["novelty"], f"{age_hours:.1f}h desde a coleta")

    caption = (candidate.caption or "").lower()
    hits = sum(1 for word in CURIOSITY_WORDS if word in caption)
    question = 20 if "?" in caption else 0
    parts["curiosity"] = _component(min(100.0, 45 + hits * 15 + question), w["curiosity"], "Heurística de curiosidade (texto)")

    theme = (candidate.theme or "").lower()
    parts["audience"] = _component(100 if theme in EDITORIAL_THEMES else 45, w["audience"], f"Tema: {theme or 'não informado'}")

    available = [p for p in parts.values() if p["available"]]
    total_weight = sum(p["weight"] for p in available)
    confidence = total_weight / max(1, sum(w.values()))
    if total_weight:
        value = sum(p["score"] * p["weight"] for p in available) / total_weight
    else:
        value = 0.0
    insufficient = confidence < 0.5
    if insufficient:
        band = "insufficient_data"
        label = "Dados insuficientes"
    elif value >= 85:
        band, label = "max", "Prioridade máxima"
    elif value >= 70:
        band, label = "high", "Alta prioridade"
    elif value >= 50:
        band, label = "monitor", "Monitoramento"
    else:
        band, label = "low", "Baixa prioridade"
    return {
        "candidate_id": candidate.id,
        "score": round(value, 1),
        "band": band,
        "label": label,
        "confidence": round(confidence, 2),
        "components": parts,
        "insufficient": insufficient,
        "disclaimer": "Pontuação heurística sobre a amostra observada; não mede viralização global.",
    }


def serialize(candidate, fit=None):
    return {
        "id": candidate.id,
        "platform": candidate.platform,
        "url": candidate.url,
        "author": candidate.author,
        "caption": candidate.caption,
        "hashtags": candidate.hashtags,
        "audio": {"name": candidate.audio_name, "creator": candidate.audio_creator},
        "theme": candidate.theme,
        "origin": candidate.origin,
        "mode": candidate.mode,
        "metrics": candidate.metrics,
        "thumbnail_url": (candidate.metrics or {}).get("thumbnail_url"),
        "title": (candidate.metrics or {}).get("title") or candidate.caption[:160],
        "collected_at": candidate.collected_at.isoformat(),
        "score": fit or score_cached(candidate, None),
    }


def score_cached(candidate, db):
    # Serialization without a session returns the last stored metrics only.
    return {"score": candidate.metrics.get("viral_score"), "band": candidate.metrics.get("viral_band")}


def add_candidate(db, user, data):
    canonical, platform = video_link(data.url)
    existing = db.scalar(select(ViralCandidate).where(ViralCandidate.url == canonical))
    if existing:
        return existing
    candidate = ViralCandidate(
        platform=platform,
        url=canonical,
        author=data.author,
        caption=data.caption,
        hashtags=data.hashtags,
        audio_name=data.audio_name,
        audio_creator=data.audio_creator,
        theme=data.theme,
        origin=data.origin,
        mode="manual",
        metrics={},
        created_by=user.id,
    )
    db.add(candidate)
    db.flush()
    _audit(db, user, "viral.candidate_added", candidate.id, {"url": candidate.url})
    db.commit()
    return candidate


def analyze(db, user, candidate):
    result = score(db, candidate)
    candidate.metrics = {
        **(candidate.metrics or {}),
        "viral_score": result["score"],
        "viral_band": result["band"],
        "confidence": result["confidence"],
        "analyzed_at": now().isoformat(),
    }
    _audit(db, user, "viral.analyzed", candidate.id, {"score": result["score"]})
    db.commit()
    return result


def add_observation(db, user, candidate, data):
    row = ViralObservation(
        candidate_id=candidate.id,
        views=data.views,
        likes=data.likes,
        comments=data.comments,
        shares=data.shares,
        source="mock",
    )
    db.add(row)
    db.commit()
    return row


def rights_for(db, candidate_id):
    return list(
        db.scalars(select(ViralRights).where(ViralRights.candidate_id == candidate_id))
    )


def rights_ok(db, candidate, platform):
    if candidate.origin in ("own", "manual_own"):
        return True, "Conteúdo próprio"
    rows = rights_for(db, candidate.id)
    if not rows:
        return False, "Autorização não registrada"
    row = max(rows, key=lambda r: (_aware(r.updated_at), r.id))
    if row.status != "authorized":
        return False, "Autorização revogada, recusada ou pendente"
    if row.valid_until and _aware(row.valid_until) <= now():
        return False, "Autorização vencida"
    if platform not in row.platforms or not row.edit_allowed or not row.commercial:
        return False, "Autorização não cobre plataforma, edição e uso comercial"
    if not row.holder.strip() or not row.authorizer.strip() or len(row.evidence.strip()) < 10:
        return False, "Evidência de autorização incompleta"
    return True, "Autorização registrada e válida para o uso pretendido"


def register_rights(db, user, candidate, data):
    row = ViralRights(
        candidate_id=candidate.id,
        holder=data.holder,
        authorizer=data.authorizer,
        license_type=data.license_type,
        evidence=data.evidence,
        valid_until=data.valid_until,
        platforms=data.platforms,
        commercial=data.commercial,
        edit_allowed=data.edit_allowed,
        status=data.status,
        updated_by=user.id,
    )
    db.add(row)
    db.flush()
    _audit(db, user, f"viral.rights_{data.status}", row.id, {"candidate": candidate.id})
    db.commit()
    return row


def build_recommendations(db, user, candidate):
    fit = score(db, candidate)
    base_title = (candidate.caption or candidate.theme or "Conteúdo")[:90]
    rows = []
    for platform in PLATFORMS:
        ok, reason = rights_ok(db, candidate, platform)
        spec = {
            "instagram": ("Reels 9:16", "até 60 s", ["#reels", "#viral"]),
            "tiktok": ("Vídeo 9:16", "15–34 s", ["#fyp", "#tiktok"]),
            "youtube": ("Shorts 9:16", "até 60 s", ["#shorts", "#youtube"]),
            "facebook": ("Reels 9:16", "até 90 s", ["#facebook", "#reels"]),
            "x": ("Vídeo vertical", "até 140 s", ["#x", "#viral"]),
        }[platform]
        existing = db.scalar(
            select(ViralRecommendation).where(
                ViralRecommendation.candidate_id == candidate.id,
                ViralRecommendation.platform == platform,
            )
        )
        row = existing or ViralRecommendation(candidate_id=candidate.id, platform=platform)
        row.rationale = (
            f"Score {fit['score']} ({fit['label']}); {reason}."
            if not fit["insufficient"]
            else f"Dados insuficientes para justificar republicação em {platform}."
        )
        row.format, row.duration = spec[0], spec[1]
        row.title = base_title
        row.caption = f"{base_title}\n\nCréditos: {candidate.author} — {candidate.url}"
        row.hashtags = spec[2]
        row.state = "suggested"
        if not existing:
            db.add(row)
        db.flush()
        rows.append(row)
    _audit(db, user, "viral.recommendations_built", candidate.id, {"count": len(rows)})
    db.commit()
    return rows


def serialize_recommendation(db, row, candidate):
    ok, reason = rights_ok(db, candidate, row.platform)
    return {
        "id": row.id,
        "platform": row.platform,
        "rationale": row.rationale,
        "format": row.format,
        "duration": row.duration,
        "title": row.title,
        "caption": row.caption,
        "hashtags": row.hashtags,
        "state": row.state,
        "rights_ok": ok,
        "rights_reason": reason,
        "integration": "mock",
        "real_publish_enabled": False,
        "best_time": None,
    }


def approve(db, user, row, candidate):
    ok, reason = rights_ok(db, candidate, row.platform)
    if not ok:
        raise ViralError("rights_required_before_approval")
    row.state = "approved"
    row.approved_by = user.id
    row.approved_at = now()
    _audit(db, user, "viral.recommendation_approved", row.id, {"platform": row.platform})
    db.commit()
    return row


def queue(db, user, row):
    if row.state != "approved":
        raise ViralError("approval_required_before_queue")
    candidate = db.get(ViralCandidate, row.candidate_id)
    if candidate is None or not rights_ok(db, candidate, row.platform)[0]:
        raise ViralError("rights_required_before_queue")
    row.state = "queued"
    _audit(db, user, "viral.recommendation_queued", row.id, {"platform": row.platform})
    db.commit()
    return row


MOCK_SEED = [
    {
        "url": "https://mock.invalid/instagram/reel/demo-001",
        "author": "@perfil_teste_1",
        "caption": "Você não vai acreditar no que aconteceu no litoral de SC! 😱",
        "hashtags": ["#viral", "#santacatarina"],
        "audio_name": "Beat Verão 2026",
        "audio_creator": "DJ Teste",
        "theme": "curiosidades",
        "origin": "third_party",
        "views": [1000, 4000, 9000, 15000],
        "likes": 900, "comments": 120, "shares": 80,
    },
    {
        "url": "https://mock.invalid/instagram/reel/demo-002",
        "author": "@perfil_teste_2",
        "caption": "Tecnologia brasileira promete mudar o transporte público.",
        "hashtags": ["#tecnologia", "#brasil"],
        "audio_name": "Beat Verão 2026",
        "audio_creator": "DJ Teste",
        "theme": "tecnologia",
        "origin": "third_party",
        "views": [500, 900, 1200, 1400],
        "likes": 80, "comments": 9, "shares": 4,
    },
    {
        "url": "https://mock.invalid/instagram/reel/demo-003",
        "author": "@r4dar",
        "caption": "Bastidores da redação: como escolhemos uma pauta.",
        "hashtags": ["#r4dar", "#jornalismo"],
        "audio_name": "",
        "audio_creator": "",
        "theme": "brasil",
        "origin": "own",
        "views": [],
        "likes": None, "comments": None, "shares": None,
    },
]


def seed(db, user):
    created = []
    for item in MOCK_SEED:
        existing = db.scalar(select(ViralCandidate).where(ViralCandidate.url == item["url"]))
        if existing:
            created.append(existing)
            continue
        candidate = ViralCandidate(
            platform=data.platform,
            url=item["url"],
            author=item["author"],
            caption=item["caption"],
            hashtags=item["hashtags"],
            audio_name=item["audio_name"],
            audio_creator=item["audio_creator"],
            theme=item["theme"],
            origin=item["origin"],
            mode="mock",
            metrics={},
            created_by=user.id,
        )
        db.add(candidate)
        db.flush()
        base = now() - timedelta(hours=30)
        for index, views in enumerate(item["views"]):
            last = index == len(item["views"]) - 1
            db.add(
                ViralObservation(
                    candidate_id=candidate.id,
                    observed_at=base + timedelta(hours=8 * index),
                    views=views,
                    likes=item["likes"] if last else None,
                    comments=item["comments"] if last else None,
                    shares=item["shares"] if last else None,
                    source="mock",
                )
            )
        created.append(candidate)
    _audit(db, user, "viral.seed_mock", None, {"count": len(created)})
    db.commit()
    return created


def audio_ranking(db):
    rows = list(db.scalars(select(ViralCandidate)))
    buckets = {}
    for row in rows:
        name = (row.audio_name or "").strip()
        if not name:
            continue
        bucket = buckets.setdefault(
            name,
            {"name": name, "creator": row.audio_creator, "occurrences": 0, "themes": [], "references": []},
        )
        bucket["occurrences"] += 1
        if row.theme and row.theme not in bucket["themes"]:
            bucket["themes"].append(row.theme)
        bucket["references"].append(row.url)
    return {
        "audios": sorted(buckets.values(), key=lambda item: -item["occurrences"]),
        "note": "Popularidade medida apenas na amostra observada; não é ranking global de plataforma.",
        "rights": "Uso de áudio protegido exige licença/autorização própria.",
    }


def theme_ranking(db):
    rows = list(db.scalars(select(ViralCandidate)))
    buckets = {}
    for row in rows:
        theme = (row.theme or "não informado").strip()
        bucket = buckets.setdefault(theme, {"theme": theme, "count": 0, "candidates": []})
        bucket["count"] += 1
        bucket["candidates"].append(row.id)
    return {"themes": sorted(buckets.values(), key=lambda item: -item["count"])}
