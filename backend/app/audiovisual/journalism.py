"""Trace claims to supplied excerpts without claiming automatic truth verification."""

import re
from datetime import datetime, timedelta, timezone
from ..intelligence.feeds import normalized, words


def assess(plan, sources, source_state="unverified", reference_time=None):
    reference_time = reference_time or datetime.now(timezone.utc)
    by_id = {s["id"]: s for s in sources}
    findings = []
    for scene in plan.scenes:
        claims = scene.claims or [
            {
                "text": scene.narration,
                "kind": "fact",
                "evidence_ids": scene.evidence_ids,
            }
        ]
        for item in claims:
            claim = item.model_dump() if hasattr(item, "model_dump") else item
            selected = [by_id[i] for i in claim["evidence_ids"] if i in by_id]
            excerpt = " ".join(
                s.get("title", "") + " " + s.get("excerpt", "") for s in selected
            )
            issues = []
            if not selected or len(selected) != len(claim["evidence_ids"]):
                issues.append("missing_evidence")
            text = normalized(claim["text"])
            numbers = set(re.findall(r"\b\d+(?:[.,:]\d+)*\b", text))
            if not numbers <= set(
                re.findall(r"\b\d+(?:[.,:]\d+)*\b", normalized(excerpt))
            ):
                issues.append("unsupported_numbers")
            terms = words(claim["text"])
            coverage = len(terms & words(excerpt)) / max(1, len(terms))
            if coverage < 0.45:
                issues.append("insufficient_excerpt_support")
            kind = claim["kind"]
            if (
                any(p in text for p in ("na minha opiniao", "acredito que", "eu acho"))
                and kind == "fact"
            ):
                issues.append("possible_opinion_labeled_fact")
            for source in selected:
                value = source.get("published_at")
                if value:
                    try:
                        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
                        if date.tzinfo is None:
                            date = date.replace(tzinfo=timezone.utc)
                        if date < reference_time - timedelta(hours=72):
                            issues.append("possibly_outdated")
                        if date > reference_time + timedelta(minutes=10):
                            issues.append("invalid_future_publication")
                    except (TypeError, ValueError):
                        issues.append("invalid_publication_date")
            # Related excerpts with differing numbers warrant review; they may be updates,
            # not necessarily false statements. No automatic truth verdict is produced.
            numbered = [
                (
                    words(s.get("title", "") + " " + s.get("excerpt", "")),
                    set(re.findall(r"\b\d+(?:[.,:]\d+)*\b", s.get("excerpt", ""))),
                )
                for s in selected
            ]
            if any(
                len(a[0] & b[0]) >= 3 and a[1] and b[1] and a[1] != b[1]
                for i, a in enumerate(numbered)
                for b in numbered[i + 1 :]
            ):
                issues.append("possible_numeric_inconsistency")
            if source_state == "contradictory":
                issues.append("contradictory_sources")
            if source_state != "confirmed":
                issues.append("human_source_review_required")
            findings.append(
                {
                    "scene_id": scene.id,
                    "text": claim["text"],
                    "kind": kind,
                    "evidence_ids": claim["evidence_ids"],
                    "evidence_urls": [s["url"] for s in selected],
                    "lexical_coverage": round(coverage, 2),
                    "issues": list(dict.fromkeys(issues)),
                    "status": "requires_review" if issues else "linked_to_excerpts",
                }
            )
    return {
        "claims": findings,
        "human_review_required": True,
        "guarantee_of_truth": False,
        "contradictory": source_state == "contradictory",
        "status": "requires_review"
        if any(c["issues"] for c in findings)
        else "linked_to_excerpts",
    }
