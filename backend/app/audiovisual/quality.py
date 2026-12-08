"""Fail-closed preflight separates structural mock success from editorial readiness."""


def inspect(plan, evidence_ids, sources_verified=False, measurements=None):
    issues = []
    known = set(evidence_ids)
    if not sources_verified:
        issues.append("sources_not_human_verified")
    visual_scenes = 0
    for scene in plan.scenes:
        if not set(scene.evidence_ids) <= known:
            issues.append("unknown_evidence")
        visuals = [a for a in scene.assets if a.kind in ("image", "video", "animation")]
        if visuals:
            visual_scenes += 1
        if not visuals:
            issues.append("missing_relevant_visuals")
        for asset in scene.assets:
            if not set(asset.evidence_ids) <= known:
                issues.append("unknown_asset_evidence")
            if asset.rights.simulated:
                issues.append("simulated_media")
            if (
                not asset.rights.commercial_use
                or not asset.rights.verified_by
                or not asset.rights.permission_reference
            ):
                issues.append("unverified_usage_rights")
            if not asset.relevance_reviewed:
                issues.append("visual_relevance_not_reviewed")
        if len(scene.narration.split()) / (scene.end - scene.start) > 3.5:
            issues.append("speech_too_dense")
    if visual_scenes < len(plan.scenes):
        issues.append("insufficient_visual_coverage")
    if not visual_scenes:
        issues.append("text_only_composition")
    # An edit decision list cannot assert that actual media passed technical QC.
    if not measurements:
        issues.append("actual_media_not_measured")
    else:
        if measurements.get("width") != 1080 or measurements.get("height") != 1920:
            issues.append("invalid_resolution")
        if abs(measurements.get("duration_seconds", 0) - plan.duration_seconds) > 0.5:
            issues.append("invalid_duration")
        if not measurements.get("audio_present") or not measurements.get(
            "captions_synchronized"
        ):
            issues.append("audio_or_caption_failure")
    return {
        "status": "blocked" if issues else "ready_for_human_review",
        "issues": list(dict.fromkeys(issues)),
        "human_approval_required": True,
        "auto_approval": False,
        "publish_enabled": False,
        "scope": "preflight_only" if not measurements else "provided_measurements",
    }
