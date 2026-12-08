"""Bounded relational editorial memory, using existing scripts and fingerprints."""

import hashlib
from sqlalchemy import select
from ..intelligence.feeds import normalized, words
from ..studio.models import Script


def inspect(db, production, script, limit=200):
    current = " ".join(normalized(script.content["narration"]).split())
    digest = hashlib.sha256(current.encode()).hexdigest()
    titles = words(script.content["title"])
    current_urls = {s["url"] for s in script.source_snapshot}
    related = []
    for old in db.scalars(
        select(Script)
        .where(Script.id != script.id)
        .order_by(Script.created_at.desc())
        .limit(min(limit, 300))
    ):
        old_text = " ".join(normalized(old.content["narration"]).split())
        old_urls = {s["url"] for s in old.source_snapshot}
        common = titles & words(old.content["title"])
        similarity = len(common) / max(1, len(titles | words(old.content["title"])))
        if hashlib.sha256(old_text.encode()).hexdigest() == digest:
            relation = "repeated_script"
        elif old.production_id == production.id or current_urls & old_urls:
            previous = " ".join(s.get("excerpt", "") for s in old.source_snapshot)
            present = " ".join(s.get("excerpt", "") for s in script.source_snapshot)
            if old.source_fingerprint == script.source_fingerprint or normalized(
                previous
            ) == normalized(present):
                relation = "repeated_news"
            else:
                relation = "possible_relevant_update"
        elif similarity >= 0.5 and len(common) >= 2:
            relation = "related_subject"
        else:
            continue
        related.append(
            {
                "script_id": old.id,
                "production_id": old.production_id,
                "relationship": relation,
                "same_evidence_fingerprint": old.source_fingerprint
                == script.source_fingerprint,
                "shared_urls": sorted(current_urls & old_urls),
                "title_similarity": round(similarity, 2),
            }
        )
    return {
        "script_fingerprint": digest,
        "related": related,
        "window_limit": min(limit, 300),
        "requires_review": bool(related),
        "duplicates": [
            r
            for r in related
            if r["relationship"] in ("repeated_script", "repeated_news")
        ],
        "updates": [
            r for r in related if r["relationship"] == "possible_relevant_update"
        ],
        "disclaimer": "Atualização relevante é hipótese por mudança de evidências; exige avaliação editorial.",
        "history_deleted": False,
    }
