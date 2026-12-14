from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import (
    CommentCreateRequest,
    CommentResponse,
    PriorityType,
    SlaSummaryResponse,
    StatusType,
    TicketCreateRequest,
    TicketListResponse,
    TicketResponse,
    TicketStatusUpdateRequest,
)
from app.security import get_current_user, require_agent
from app.services import tickets as ticket_service

router = APIRouter(prefix="/api/v1/tickets", tags=["tickets"])


@router.get("/sla-summary", response_model=SlaSummaryResponse)
def get_sla_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SlaSummaryResponse:
    """Return role-scoped SLA dashboard counts and compliance metrics."""
    return ticket_service.get_sla_summary(db, current_user)


@router.get("", response_model=TicketListResponse)
def list_tickets(
    status_filter: StatusType | None = Query(default=None, alias="status"),
    priority: PriorityType | None = Query(default=None),
    overdue: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TicketListResponse:
    return ticket_service.list_tickets(
        db,
        current_user,
        status=status_filter,
        priority=priority,
        overdue=overdue,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TicketResponse:
    return ticket_service.create_ticket(db, current_user, payload)


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TicketResponse:
    return ticket_service.get_ticket_detail(db, current_user, ticket_id)


@router.patch("/{ticket_id}/status", response_model=TicketResponse)
def update_status(
    ticket_id: int,
    payload: TicketStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
) -> TicketResponse:
    return ticket_service.update_ticket_status(db, current_user, ticket_id, payload.status)


@router.post("/{ticket_id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
def create_comment(
    ticket_id: int,
    payload: CommentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CommentResponse:
    return ticket_service.add_comment(db, current_user, ticket_id, payload.body)
