from datetime import datetime, timedelta, timezone

import pytest

from app.services.sla import calculate_sla_due_at, evaluate_ticket_sla


def test_weekday_critical_sla_4_hours() -> None:
    # Monday 2026-12-14 10:00 UTC -> same day 14:00 UTC
    created = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
    hours, due = calculate_sla_due_at(created, "critical")
    assert hours == 4
    assert due == datetime(2026, 12, 14, 14, 0, tzinfo=timezone.utc)


def test_weekday_high_medium_low_sla_targets() -> None:
    # Monday 2026-12-14 09:30 UTC
    created = datetime(2026, 12, 14, 9, 30, tzinfo=timezone.utc)

    h_hours, h_due = calculate_sla_due_at(created, "high")
    assert h_hours == 24
    assert h_due == datetime(2026, 12, 15, 9, 30, tzinfo=timezone.utc)  # Tue

    m_hours, m_due = calculate_sla_due_at(created, "medium")
    assert m_hours == 72
    assert m_due == datetime(2026, 12, 17, 9, 30, tzinfo=timezone.utc)  # Thu

    l_hours, l_due = calculate_sla_due_at(created, "low")
    assert l_hours == 120
    # 5 weekdays from Mon 09:30 skips Sat/Sun -> next Mon 09:30
    assert l_due == datetime(2026, 12, 21, 9, 30, tzinfo=timezone.utc)


def test_friday_evening_critical_rolls_over_weekend() -> None:
    # Friday 2026-12-11 22:30 UTC -> 1.5h Friday + 2.5h Monday = Mon 02:30 UTC
    created = datetime(2026, 12, 11, 22, 30, tzinfo=timezone.utc)
    hours, due = calculate_sla_due_at(created, "critical")
    assert hours == 4
    assert due == datetime(2026, 12, 14, 2, 30, tzinfo=timezone.utc)


def test_weekend_creation_starts_monday_midnight() -> None:
    # Saturday 2026-12-12 11:15 UTC -> clock starts Monday 00:00 UTC -> Tue 00:00 UTC
    created_sat = datetime(2026, 12, 12, 11, 15, tzinfo=timezone.utc)
    _, due_sat = calculate_sla_due_at(created_sat, "high")
    assert due_sat == datetime(2026, 12, 15, 0, 0, tzinfo=timezone.utc)

    # Sunday 2026-12-13 18:00 UTC -> clock starts Monday 00:00 UTC -> Mon 04:00 UTC
    created_sun = datetime(2026, 12, 13, 18, 0, tzinfo=timezone.utc)
    _, due_sun = calculate_sla_due_at(created_sun, "critical")
    assert due_sun == datetime(2026, 12, 14, 4, 0, tzinfo=timezone.utc)


def test_invalid_priority_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Unsupported ticket priority"):
        calculate_sla_due_at(datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc), "urgent")


def test_evaluate_active_ticket_on_track_at_risk_and_overdue() -> None:
    due = datetime(2026, 12, 14, 14, 0, tzinfo=timezone.utc)

    # 2h remaining of 4h (50%) -> on_track
    ev_track = evaluate_ticket_sla(
        status="open",
        sla_hours=4,
        sla_due_at=due,
        resolved_at=None,
        now=due - timedelta(hours=2),
    )
    assert ev_track.is_overdue is False
    assert ev_track.sla_status == "on_track"
    assert ev_track.remaining_minutes == 120

    # 45m remaining of 4h (<= 60m = 25%) -> at_risk
    ev_risk = evaluate_ticket_sla(
        status="in_progress",
        sla_hours=4,
        sla_due_at=due,
        resolved_at=None,
        now=due - timedelta(minutes=45),
    )
    assert ev_risk.is_overdue is False
    assert ev_risk.sla_status == "at_risk"
    assert ev_risk.remaining_minutes == 45

    # Exactly at due timestamp -> not overdue yet
    ev_exact = evaluate_ticket_sla(
        status="open",
        sla_hours=4,
        sla_due_at=due,
        resolved_at=None,
        now=due,
    )
    assert ev_exact.is_overdue is False

    # 30 seconds past due -> overdue
    ev_late = evaluate_ticket_sla(
        status="open",
        sla_hours=4,
        sla_due_at=due,
        resolved_at=None,
        now=due + timedelta(seconds=30),
    )
    assert ev_late.is_overdue is True
    assert ev_late.sla_status == "overdue"
    assert ev_late.remaining_minutes == -1


def test_evaluate_resolved_ticket_clears_overdue_and_tracks_met_or_missed() -> None:
    due = datetime(2026, 12, 14, 14, 0, tzinfo=timezone.utc)

    ev_met = evaluate_ticket_sla(
        status="resolved",
        sla_hours=4,
        sla_due_at=due,
        resolved_at=due - timedelta(minutes=30),
        now=due + timedelta(days=2),
    )
    assert ev_met.is_overdue is False
    assert ev_met.sla_status == "met"

    ev_missed = evaluate_ticket_sla(
        status="closed",
        sla_hours=4,
        sla_due_at=due,
        resolved_at=due + timedelta(minutes=20),
        now=due + timedelta(days=2),
    )
    assert ev_missed.is_overdue is False
    assert ev_missed.sla_status == "missed"
