"""Atomic *simulated* reservations. No money, invoices, or paid provider access."""

from zoneinfo import ZoneInfo
from sqlalchemy import select, update, func
from ..models import Audit, now
from ..studio.models import Production
from .models import (
    SimulationBudgetDay,
    SimulationReservation,
    AudiovisualPlan,
    SimulationBudgetMonth,
)


class BudgetRejected(ValueError):
    pass


def reserve(
    db,
    run,
    production_id,
    amount,
    video_limit,
    daily_limit,
    request_key="pipeline",
    monthly_limit=None,
):
    if not isinstance(amount, int) or amount < 0 or min(video_limit, daily_limit) < 0:
        raise BudgetRejected("invalid_simulated_amount")
    db.scalar(
        select(Production).where(Production.id == production_id).with_for_update()
    )
    plan = db.get(AudiovisualPlan, run.plan_id)
    if not plan or plan.production_id != production_id:
        raise BudgetRejected("reservation_video_mismatch")
    day = now().astimezone(ZoneInfo("America/Sao_Paulo")).date().isoformat()
    dialect = db.bind.dialect.name
    if dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    elif dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    else:
        raise BudgetRejected("unsupported_budget_database")
    month = day[:7] if monthly_limit is not None else None
    if month:
        if monthly_limit < 0:
            raise BudgetRejected("invalid_monthly_limit")
        db.execute(
            insert(SimulationBudgetMonth)
            .values(month=month, reserved=0, consumed=0)
            .on_conflict_do_nothing(index_elements=["month"])
        )
        db.scalar(
            select(SimulationBudgetMonth)
            .where(SimulationBudgetMonth.month == month)
            .with_for_update()
        )
    db.execute(
        insert(SimulationBudgetDay)
        .values(day=day, reserved=0, consumed=0)
        .on_conflict_do_nothing(index_elements=["day"])
    )
    # Same order for reservations: production -> day -> reservation; reconciliation locks day -> reservation.
    db.scalar(
        select(SimulationBudgetDay)
        .where(SimulationBudgetDay.day == day)
        .with_for_update()
    )
    previous = db.scalar(
        select(SimulationReservation).where(
            SimulationReservation.run_id == run.id,
            SimulationReservation.request_key == request_key,
        )
    )
    if previous:
        return previous
    usage = db.scalar(
        select(func.coalesce(func.sum(SimulationReservation.amount), 0)).where(
            SimulationReservation.production_id == production_id,
            SimulationReservation.state == "reserved",
        )
    )
    consumed = db.scalar(
        select(func.coalesce(func.sum(SimulationReservation.consumed), 0)).where(
            SimulationReservation.production_id == production_id,
            SimulationReservation.state == "settled",
        )
    )
    if usage + consumed + amount > video_limit:
        raise BudgetRejected("simulated_video_budget_exceeded")
    if month:
        changed = db.execute(
            update(SimulationBudgetMonth)
            .where(
                SimulationBudgetMonth.month == month,
                SimulationBudgetMonth.reserved + SimulationBudgetMonth.consumed + amount
                <= monthly_limit,
            )
            .values(reserved=SimulationBudgetMonth.reserved + amount)
        )
        if changed.rowcount != 1:
            raise BudgetRejected("simulated_monthly_budget_exceeded")
    result = db.execute(
        update(SimulationBudgetDay)
        .where(
            SimulationBudgetDay.day == day,
            SimulationBudgetDay.reserved + SimulationBudgetDay.consumed + amount
            <= daily_limit,
        )
        .values(reserved=SimulationBudgetDay.reserved + amount)
    )
    if result.rowcount != 1:
        raise BudgetRejected("simulated_daily_budget_exceeded")
    reservation = SimulationReservation(
        run_id=run.id,
        production_id=production_id,
        day=day,
        amount=amount,
        month=month,
        consumed=0,
        request_key=request_key,
    )
    db.add(reservation)
    db.flush()
    db.add(
        Audit(
            actor_id=run.requested_by,
            action="audiovisual.simulated_budget_reserved",
            target_id=run.id,
            details={"simulated_micro_usd": amount, "real_billed_micro_usd": 0},
        )
    )
    return reservation


def reconcile(db, run_id, consumed=None):
    reservations = list(
        db.scalars(
            select(SimulationReservation)
            .where(SimulationReservation.run_id == run_id)
            .order_by(SimulationReservation.day)
        )
    )
    for item in reservations:
        if item.month:
            db.scalar(
                select(SimulationBudgetMonth)
                .where(SimulationBudgetMonth.month == item.month)
                .with_for_update()
            )
        db.scalar(
            select(SimulationBudgetDay)
            .where(SimulationBudgetDay.day == item.day)
            .with_for_update()
        )
        db.refresh(item, with_for_update=True)
        if item.state != "reserved":
            continue
        actual = (
            item.amount if consumed is not None and consumed == -1 else (consumed or 0)
        )
        if not 0 <= actual <= item.amount:
            raise BudgetRejected("simulated_cost_exceeds_reservation")
        db.execute(
            update(SimulationBudgetDay)
            .where(SimulationBudgetDay.day == item.day)
            .values(
                reserved=SimulationBudgetDay.reserved - item.amount,
                consumed=SimulationBudgetDay.consumed + actual,
            )
        )
        if item.month:
            db.execute(
                update(SimulationBudgetMonth)
                .where(SimulationBudgetMonth.month == item.month)
                .values(
                    reserved=SimulationBudgetMonth.reserved - item.amount,
                    consumed=SimulationBudgetMonth.consumed + actual,
                )
            )
        item.consumed = actual
        item.state = "settled" if consumed is not None else "released"
        db.add(
            Audit(
                actor_id=None,
                action="audiovisual.simulated_budget_reconciled",
                target_id=run_id,
                details={
                    "state": item.state,
                    "simulated_micro_usd": actual,
                    "real_billed_micro_usd": 0,
                },
            )
        )
