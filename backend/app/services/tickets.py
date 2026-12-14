from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.exceptions import AppProblemError
from app.models import Comment, Ticket, User
from app.schemas import (
    CommentResponse,
    PrioritySlaCount,
    SlaSummaryResponse,
    TicketCreateRequest,
    TicketListResponse,
    TicketResponse,
)
from app.services.sla import (
    ACTIVE_STATUSES,
    SLA_POLICY_HOURS,
    calculate_sla_due_at,
    ensure_utc,
    evaluate_ticket_sla,
)

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "open": {"in_progress", "resolved", "closed"},
    "in_progress": {"open", "resolved", "closed"},
    "resolved": {"closed", "in_progress"},
    "closed": {"open"},
}


def serialize_comment(comment: Comment) -> CommentResponse:
    return CommentResponse(
        id=comment.id,
        ticket_id=comment.ticket_id,
        author_id=comment.author_id,
        author_name=comment.author.full_name,
        author_role=comment.author.role,
        body=comment.body,
        created_at=ensure_utc(comment.created_at),
    )


def serialize_ticket(
    ticket: Ticket,
    *,
    include_comments: bool = False,
    now: datetime | None = None,
) -> TicketResponse:
    eval_result = evaluate_ticket_sla(
        status=ticket.status,
        sla_hours=ticket.sla_hours,
        sla_due_at=ticket.sla_due_at,
        resolved_at=ticket.resolved_at,
        updated_at=ticket.updated_at,
        now=now,
    )
    comments = [serialize_comment(c) for c in ticket.comments] if include_comments else []
    return TicketResponse(
        id=ticket.id,
        title=ticket.title,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,  # type: ignore[arg-type]
        status=ticket.status,  # type: ignore[arg-type]
        created_by_id=ticket.created_by_id,
        created_by_name=ticket.created_by.full_name,
        assigned_to_id=ticket.assigned_to_id,
        sla_hours=ticket.sla_hours,
        sla_due_at=ensure_utc(ticket.sla_due_at),
        resolved_at=ensure_utc(ticket.resolved_at) if ticket.resolved_at else None,
        is_overdue=eval_result.is_overdue,
        sla_status=eval_result.sla_status,  # type: ignore[arg-type]
        remaining_minutes=eval_result.remaining_minutes,
        created_at=ensure_utc(ticket.created_at),
        updated_at=ensure_utc(ticket.updated_at),
        comments=comments,
    )


def _get_accessible_ticket(db: Session, current_user: User, ticket_id: int) -> Ticket:
    stmt = (
        select(Ticket)
        .options(
            selectinload(Ticket.created_by),
            selectinload(Ticket.comments).selectinload(Comment.author),
        )
        .where(Ticket.id == ticket_id)
    )
    ticket = db.scalar(stmt)
    if ticket is None:
        raise AppProblemError(
            status_code=404,
            title="Ticket Not Found",
            detail=f"Ticket {ticket_id} does not exist.",
            error_type="https://example.local/problems/not-found",
        )
    if current_user.role != "agent" and ticket.created_by_id != current_user.id:
        raise AppProblemError(
            status_code=403,
            title="Forbidden",
            detail="You do not have permission to access this ticket.",
            error_type="https://example.local/problems/forbidden",
        )
    return ticket


def create_ticket(
    db: Session,
    current_user: User,
    payload: TicketCreateRequest,
    *,
    now: datetime | None = None,
) -> TicketResponse:
    created_at = ensure_utc(now or datetime.now(timezone.utc))
    sla_hours, sla_due_at = calculate_sla_due_at(created_at, payload.priority)

    ticket = Ticket(
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category.strip(),
        priority=payload.priority,
        status="open",
        created_by_id=current_user.id,
        sla_hours=sla_hours,
        sla_due_at=sla_due_at,
        created_at=created_at,
        updated_at=created_at,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    reloaded = _get_accessible_ticket(db, current_user, ticket.id)
    return serialize_ticket(reloaded, include_comments=True, now=created_at)


def list_tickets(
    db: Session,
    current_user: User,
    *,
    status: str | None = None,
    priority: str | None = None,
    overdue: bool | None = None,
    page: int = 1,
    page_size: int = 20,
    now: datetime | None = None,
) -> TicketListResponse:
    stmt = select(Ticket).options(selectinload(Ticket.created_by))
    if current_user.role != "agent":
        stmt = stmt.where(Ticket.created_by_id == current_user.id)
    if status:
        stmt = stmt.where(Ticket.status == status)
    if priority:
        stmt = stmt.where(Ticket.priority == priority)

    stmt = stmt.order_by(Ticket.created_at.desc(), Ticket.id.desc())
    tickets = list(db.scalars(stmt).all())

    eval_now = ensure_utc(now or datetime.now(timezone.utc))
    serialized = [serialize_ticket(t, include_comments=False, now=eval_now) for t in tickets]

    if overdue is not None:
        serialized = [item for item in serialized if item.is_overdue is overdue]

    total = len(serialized)
    offset = (page - 1) * page_size
    paged_items = serialized[offset : offset + page_size]

    return TicketListResponse(
        items=paged_items,
        total=total,
        page=page,
        page_size=page_size,
    )


def get_ticket_detail(
    db: Session,
    current_user: User,
    ticket_id: int,
    *,
    now: datetime | None = None,
) -> TicketResponse:
    ticket = _get_accessible_ticket(db, current_user, ticket_id)
    return serialize_ticket(ticket, include_comments=True, now=now)


def update_ticket_status(
    db: Session,
    current_user: User,
    ticket_id: int,
    new_status: str,
    *,
    now: datetime | None = None,
) -> TicketResponse:
    if current_user.role != "agent":
        raise AppProblemError(
            status_code=403,
            title="Forbidden",
            detail="Only support agents can change ticket status.",
            error_type="https://example.local/problems/forbidden",
        )

    ticket = _get_accessible_ticket(db, current_user, ticket_id)
    if new_status != ticket.status:
        allowed = ALLOWED_TRANSITIONS.get(ticket.status, set())
        if new_status not in allowed:
            raise AppProblemError(
                status_code=422,
                title="Invalid Status Transition",
                detail=f"Cannot transition ticket from '{ticket.status}' to '{new_status}'.",
                error_type="https://example.local/problems/invalid-transition",
            )

    action_now = ensure_utc(now or datetime.now(timezone.utc))
    ticket.status = new_status
    ticket.updated_at = action_now

    if new_status in ("resolved", "closed"):
        if ticket.resolved_at is None:
            ticket.resolved_at = action_now
    else:
        ticket.resolved_at = None

    db.commit()
    db.refresh(ticket)
    reloaded = _get_accessible_ticket(db, current_user, ticket.id)
    return serialize_ticket(reloaded, include_comments=True, now=action_now)


def add_comment(
    db: Session,
    current_user: User,
    ticket_id: int,
    body: str,
    *,
    now: datetime | None = None,
) -> CommentResponse:
    ticket = _get_accessible_ticket(db, current_user, ticket_id)
    action_now = ensure_utc(now or datetime.now(timezone.utc))
    comment = Comment(
        ticket_id=ticket.id,
        author_id=current_user.id,
        body=body.strip(),
        created_at=action_now,
    )
    ticket.updated_at = action_now
    db.add(comment)
    db.commit()
    db.refresh(comment)
    # Load author relation cleanly
    comment.author = current_user
    return serialize_comment(comment)


def get_sla_summary(
    db: Session,
    current_user: User,
    *,
    now: datetime | None = None,
) -> SlaSummaryResponse:
    stmt = select(Ticket)
    if current_user.role != "agent":
        stmt = stmt.where(Ticket.created_by_id == current_user.id)

    tickets = list(db.scalars(stmt).all())
    eval_now = ensure_utc(now or datetime.now(timezone.utc))

    total_tickets = len(tickets)
    active_tickets = 0
    overdue_count = 0
    at_risk_count = 0
    on_track_count = 0
    met_count = 0
    missed_count = 0

    priority_buckets: dict[str, dict[str, int]] = {
        p: {"total": 0, "active": 0, "overdue": 0}
        for p in ("critical", "high", "medium", "low")
    }

    for ticket in tickets:
        ev = evaluate_ticket_sla(
            status=ticket.status,
            sla_hours=ticket.sla_hours,
            sla_due_at=ticket.sla_due_at,
            resolved_at=ticket.resolved_at,
            updated_at=ticket.updated_at,
            now=eval_now,
        )
        bucket = priority_buckets[ticket.priority]
        bucket["total"] += 1

        if ticket.status in ACTIVE_STATUSES:
            active_tickets += 1
            bucket["active"] += 1

        if ev.sla_status == "overdue":
            overdue_count += 1
            bucket["overdue"] += 1
        elif ev.sla_status == "at_risk":
            at_risk_count += 1
        elif ev.sla_status == "on_track":
            on_track_count += 1
        elif ev.sla_status == "met":
            met_count += 1
        elif ev.sla_status == "missed":
            missed_count += 1

    breached_total = overdue_count + missed_count
    compliance_rate_pct = (
        round(((total_tickets - breached_total) / total_tickets) * 100, 1)
        if total_tickets > 0
        else 100.0
    )

    by_priority = [
        PrioritySlaCount(
            priority=p,  # type: ignore[arg-type]
            sla_hours=SLA_POLICY_HOURS[p],
            total=priority_buckets[p]["total"],
            active=priority_buckets[p]["active"],
            overdue=priority_buckets[p]["overdue"],
        )
        for p in ("critical", "high", "medium", "low")
    ]

    return SlaSummaryResponse(
        total_tickets=total_tickets,
        active_tickets=active_tickets,
        overdue_count=overdue_count,
        at_risk_count=at_risk_count,
        on_track_count=on_track_count,
        met_count=met_count,
        missed_count=missed_count,
        compliance_rate_pct=compliance_rate_pct,
        by_priority=by_priority,
    )
