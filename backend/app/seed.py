"""Synthetic demo database seed script (no real PII)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Comment, Ticket, User
from app.security import hash_password
from app.services.sla import calculate_sla_due_at


def _next_or_prev_weekday_anchor(base: datetime, hours_ago: int) -> datetime:
    """Create a realistic timestamp hours_ago in UTC."""
    return base - timedelta(hours=hours_ago)


def seed_database(db: Session) -> None:
    """Populate synthetic users and tickets spanning all SLA states if empty."""
    existing_user = db.scalar(select(User).limit(1))
    if existing_user is not None:
        print("Database already seeded; skipping.")
        return

    now = datetime.now(timezone.utc)

    employee = User(
        email="employee@example.com",
        full_name="Alex Rivera",
        role="employee",
        hashed_password=hash_password("Employee123!"),
        created_at=now - timedelta(days=10),
    )
    employee2 = User(
        email="employee2@example.com",
        full_name="Priya Nair",
        role="employee",
        hashed_password=hash_password("Employee123!"),
        created_at=now - timedelta(days=9),
    )
    agent = User(
        email="agent@example.com",
        full_name="Jordan Chen",
        role="agent",
        hashed_password=hash_password("Agent123!"),
        created_at=now - timedelta(days=15),
    )

    db.add_all([employee, employee2, agent])
    db.flush()

    def make_ticket(
        *,
        title: str,
        description: str,
        category: str,
        priority: str,
        status: str,
        owner: User,
        created_at: datetime,
        due_override: datetime | None = None,
        resolved_at: datetime | None = None,
        assigned_to: User | None = None,
    ) -> Ticket:
        sla_hours, computed_due = calculate_sla_due_at(created_at, priority)
        return Ticket(
            title=title,
            description=description,
            category=category,
            priority=priority,
            status=status,
            created_by_id=owner.id,
            assigned_to_id=assigned_to.id if assigned_to else None,
            sla_hours=sla_hours,
            sla_due_at=due_override or computed_due,
            resolved_at=resolved_at,
            created_at=created_at,
            updated_at=resolved_at or created_at,
        )

    t1_created = _next_or_prev_weekday_anchor(now, 10)
    t1 = make_ticket(
        title="VPN outage blocking remote engineering access",
        description="Corporate VPN fails with TLS handshake timeout across East region.",
        category="Network",
        priority="critical",
        status="in_progress",
        owner=employee,
        created_at=t1_created,
        due_override=now - timedelta(hours=3),
        assigned_to=agent,
    )

    t2_created = _next_or_prev_weekday_anchor(now, 40)
    t2 = make_ticket(
        title="Payroll portal SSO redirect loop",
        description="Clicking Sign In with SSO loops back to login page for finance staff.",
        category="Access",
        priority="high",
        status="open",
        owner=employee2,
        created_at=t2_created,
        due_override=now - timedelta(hours=6),
    )

    t3_created = now - timedelta(hours=3, minutes=15)
    t3 = make_ticket(
        title="Staging database connection pool exhausted",
        description="QA environment throws TimeoutError when running integration suite.",
        category="Infrastructure",
        priority="critical",
        status="open",
        owner=employee,
        created_at=t3_created,
        due_override=now + timedelta(minutes=45),
    )

    t4_created = now - timedelta(hours=4)
    t4 = make_ticket(
        title="Request license upgrade for JetBrains IntelliJ",
        description="Need annual seat renewal before Friday sprint planning.",
        category="Software",
        priority="medium",
        status="open",
        owner=employee,
        created_at=t4_created,
    )

    t5_created = now - timedelta(hours=2)
    t5 = make_ticket(
        title="Monitor arm installation at Desk 4B",
        description="Ergonomic dual-monitor mount requested for new workspace.",
        category="Hardware",
        priority="low",
        status="in_progress",
        owner=employee2,
        created_at=t5_created,
        assigned_to=agent,
    )

    t6_created = now - timedelta(days=3)
    t6_due = t6_created + timedelta(hours=24)
    t6 = make_ticket(
        title="Reset MFA device for laptop replacement",
        description="Replaced company laptop and need Okta MFA token reset.",
        category="Access",
        priority="high",
        status="resolved",
        owner=employee,
        created_at=t6_created,
        due_override=t6_due,
        resolved_at=t6_created + timedelta(hours=5),
        assigned_to=agent,
    )

    t7_created = now - timedelta(days=5)
    t7_due = t7_created + timedelta(hours=4)
    t7 = make_ticket(
        title="Legacy build runner disk full alert",
        description="Artifact cache consumed 100% disk on runner-02.",
        category="Infrastructure",
        priority="critical",
        status="closed",
        owner=employee2,
        created_at=t7_created,
        due_override=t7_due,
        resolved_at=t7_created + timedelta(hours=7),
        assigned_to=agent,
    )

    db.add_all([t1, t2, t3, t4, t5, t6, t7])
    db.flush()

    db.add_all([
        Comment(
            ticket_id=t1.id,
            author_id=agent.id,
            body="Investigating edge gateway certificate rotation; escalation opened with NetOps.",
            created_at=now - timedelta(hours=2),
        ),
        Comment(
            ticket_id=t6.id,
            author_id=agent.id,
            body="MFA enrollment cleared and verified login with user.",
            created_at=t6_created + timedelta(hours=5),
        ),
    ])
    db.commit()
    print("Seeded 3 demo users and 7 synthetic tickets across SLA states.")


if __name__ == "__main__":
    session = SessionLocal()
    try:
        seed_database(session)
    finally:
        session.close()
