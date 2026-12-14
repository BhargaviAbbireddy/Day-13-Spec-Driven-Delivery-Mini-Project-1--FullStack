from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

SLA_POLICY_HOURS: dict[str, int] = {
    "critical": 4,
    "high": 24,
    "medium": 72,
    "low": 120,
}

ACTIVE_STATUSES = frozenset({"open", "in_progress"})
COMPLETED_STATUSES = frozenset({"resolved", "closed"})


@dataclass(frozen=True)
class SlaEvaluation:
    """Computed SLA status for a ticket at a given point in time."""

    is_overdue: bool
    sla_status: str
    remaining_minutes: int


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive or offset datetimes to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def calculate_sla_due_at(created_at: datetime, priority: str) -> tuple[int, datetime]:
    """Return (sla_hours, sla_due_at_utc) skipping Saturday and Sunday.

    Weekends (weekday >= 5) pause the SLA clock. If created on Saturday or
    Sunday, the clock begins at the next Monday 00:00:00 UTC.
    """
    normalized_priority = priority.lower()
    if normalized_priority not in SLA_POLICY_HOURS:
        raise ValueError(f"Unsupported ticket priority: {priority}")

    sla_hours = SLA_POLICY_HOURS[normalized_priority]
    remaining = timedelta(hours=sla_hours)
    cursor = ensure_utc(created_at)

    while remaining > timedelta(0):
        if cursor.weekday() >= 5:
            days_until_monday = 7 - cursor.weekday()
            cursor = (cursor + timedelta(days=days_until_monday)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            continue

        next_midnight = (cursor + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        available = next_midnight - cursor
        if remaining <= available:
            cursor = cursor + remaining
            remaining = timedelta(0)
        else:
            remaining -= available
            cursor = next_midnight

    return sla_hours, cursor


def evaluate_ticket_sla(
    *,
    status: str,
    sla_hours: int,
    sla_due_at: datetime,
    resolved_at: datetime | None,
    updated_at: datetime | None = None,
    now: datetime | None = None,
) -> SlaEvaluation:
    """Evaluate overdue state, SLA badge status, and remaining minutes."""
    now_utc = ensure_utc(now or datetime.now(timezone.utc))
    due_utc = ensure_utc(sla_due_at)

    if status in COMPLETED_STATUSES:
        completion_time = ensure_utc(resolved_at or updated_at or now_utc)
        remaining_minutes = int((due_utc - completion_time).total_seconds() // 60)
        sla_status = "met" if completion_time <= due_utc else "missed"
        return SlaEvaluation(
            is_overdue=False,
            sla_status=sla_status,
            remaining_minutes=remaining_minutes,
        )

    delta_seconds = (due_utc - now_utc).total_seconds()
    remaining_minutes = int(delta_seconds // 60)
    is_overdue = now_utc > due_utc

    if is_overdue:
        sla_status = "overdue"
    else:
        at_risk_window = timedelta(minutes=int(sla_hours * 60 * 0.25))
        if (due_utc - now_utc) <= at_risk_window:
            sla_status = "at_risk"
        else:
            sla_status = "on_track"

    return SlaEvaluation(
        is_overdue=is_overdue,
        sla_status=sla_status,
        remaining_minutes=remaining_minutes,
    )
