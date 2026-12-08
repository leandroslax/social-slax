"""Reserve BEFORE network; never automatically replay a possibly charged POST.

PostgreSQL account row serializes admission globally. Uncertain/submitting work
holds both the reservation and the single execution slot until reconciliation.
"""

import hashlib
import json
from datetime import timezone, timedelta
from sqlalchemy import select, func
from ..config import settings
from ..models import now, Audit
from ..audiovisual.models import AudiovisualPlan
from ..studio.models import Production, Script
from ..studio.service import source_verified
from ..intelligence.service import evidence, fingerprint
from .models import Account, FinancialGrant, PaidOperation, SpendingPeriod


class FinanceError(ValueError):
    pass


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    ).hexdigest()


def current_plan(db, plan):
    db.expire_all()
    production = db.get(Production, plan.production_id)
    if (
        production.script_id != plan.script_id
        or fingerprint(evidence(db, production.trend_id)) != plan.source_fingerprint
    ):
        raise FinanceError("stale_evidence_or_script")
    from ..audiovisual.contracts import ScenePlan

    contract = ScenePlan.model_validate(plan.content)
    known = {article.id for article, _ in evidence(db, production.trend_id)}
    if any(
        not set(scene.evidence_ids) <= known
        or any(not set(claim.evidence_ids) <= known for claim in scene.claims)
        for scene in contract.scenes
    ):
        raise FinanceError("unknown_evidence")
    script = db.get(Script, plan.script_id)
    if not script or " ".join(
        s.narration for s in contract.scenes
    ) != script.content.get("narration"):
        raise FinanceError("plan_script_mismatch")
    if not source_verified(db, production):
        raise FinanceError("human_source_review_required")


def reserve(db, grant_id, key, provider, operation, payload, amount):
    account = db.scalar(select(Account).where(Account.id == 1).with_for_update())
    if not settings().pro_paid_enabled or not account or not account.enabled:
        raise FinanceError("paid_execution_disabled")
    grant = db.scalar(
        select(FinancialGrant).where(FinancialGrant.id == grant_id).with_for_update()
    )
    if not grant:
        raise FinanceError("grant_not_found")
    prior = db.scalar(
        select(PaidOperation).where(
            PaidOperation.grant_id == grant.id, PaidOperation.request_key == key
        )
    )
    request_hash = digest([provider, operation, payload, amount])
    if prior:
        if prior.request_hash != request_hash:
            raise FinanceError("idempotency_conflict")
        return prior, False
    expiration = (
        grant.expires_at.replace(tzinfo=timezone.utc)
        if grant.expires_at.tzinfo is None
        else grant.expires_at
    )
    if (
        grant.state != "authorized"
        or expiration <= now()
        or provider not in grant.providers
    ):
        raise FinanceError("financial_authorization_required")
    plan = db.get(AudiovisualPlan, grant.plan_id)
    current_plan(db, plan)
    if (
        digest(plan.content) != grant.plan_hash
        or plan.source_fingerprint != grant.source_fingerprint
    ):
        raise FinanceError("authorization_plan_changed")
    if (
        isinstance(amount, bool)
        or not isinstance(amount, int)
        or not 0 < amount <= 10_000_000
    ):
        raise FinanceError("invalid_reservation")
    if (
        grant.calls >= grant.max_calls
        or grant.reserved + grant.consumed + amount > grant.cap
    ):
        raise FinanceError("grant_budget_exceeded")
    if db.scalar(
        select(func.count())
        .select_from(PaidOperation)
        .where(
            PaidOperation.state.in_(
                ["submitting", "pending", "uncertain", "cancel_pending"]
            )
        )
    ):
        raise FinanceError("concurrency_limit")
    date = now().strftime("%Y-%m-%d")
    month = date[:7]
    for key_, limit in [(date, account.daily_limit), (month, account.monthly_limit)]:
        period = db.get(SpendingPeriod, key_)
        if not period:
            period = SpendingPeriod(key=key_, reserved=0, consumed=0)
            db.add(period)
            db.flush()
        if period.reserved + period.consumed + amount > limit:
            raise FinanceError("period_budget_exceeded")
        period.reserved += amount
    grant.calls += 1
    grant.reserved += amount
    item = PaidOperation(
        grant_id=grant.id,
        request_key=key,
        request_hash=request_hash,
        provider=provider,
        operation=operation,
        estimate=amount,
        reserved=amount,
        day=date,
        month=month,
        state="submitting",
    )
    db.add(item)
    db.flush()
    db.add(
        Audit(
            actor_id=grant.created_by,
            action="professional.reserve",
            target_id=item.id,
            details={"estimate_micro_usd": amount, "provider": provider},
        )
    )
    # Crash after this commit must never cause a second POST with this key.
    db.commit()
    return item, True


def reconcile(db, identifier, actual, actor, reference):
    db.scalar(select(Account).where(Account.id == 1).with_for_update())
    item = db.scalar(
        select(PaidOperation).where(PaidOperation.id == identifier).with_for_update()
    )
    if not item or item.state in ("submitting", "pending", "cancel_pending"):
        raise FinanceError("operation_not_reconcilable")
    if item.state == "uncertain" and item.error is None:
        stamp = (
            item.created_at.replace(tzinfo=timezone.utc)
            if item.created_at.tzinfo is None
            else item.created_at
        )
        if now() - stamp < timedelta(minutes=10):
            raise FinanceError("submission_may_still_be_inflight")
    if (
        isinstance(actual, bool)
        or not isinstance(actual, int)
        or not 0 <= actual <= 100_000_000
        or len(reference.strip()) < 10
    ):
        raise FinanceError("billing_evidence_required")
    if item.actual is not None:
        if item.actual != actual:
            raise FinanceError("reconciliation_conflict")
        return item
    grant = db.get(FinancialGrant, item.grant_id)
    grant.reserved -= item.reserved
    grant.consumed += actual
    for key in [item.day, item.month]:
        period = db.get(SpendingPeriod, key)
        period.reserved -= item.reserved
        period.consumed += actual
    item.actual = actual
    item.reserved = 0
    item.state = "reconciled"
    item.updated_at = now()
    # If billing exceeds estimate, immediately stop further admissions.
    account = db.get(Account, 1)
    if actual > item.estimate:
        account.enabled = False
    db.add(
        Audit(
            actor_id=actor,
            action="professional.reconcile",
            target_id=item.id,
            details={"actual_micro_usd": actual, "billing_reference": reference},
        )
    )
    db.commit()
    return item
