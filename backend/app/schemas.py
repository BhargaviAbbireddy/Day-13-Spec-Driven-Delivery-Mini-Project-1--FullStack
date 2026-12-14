from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

RoleType = Literal["employee", "agent"]
PriorityType = Literal["critical", "high", "medium", "low"]
StatusType = Literal["open", "in_progress", "resolved", "closed"]
SlaStatusType = Literal["on_track", "at_risk", "overdue", "met", "missed"]


class UserRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: RoleType = "employee"


class UserLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: RoleType
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class CommentCreateRequest(BaseModel):
    body: str = Field(..., min_length=2, max_length=2000)


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_id: int
    author_name: str
    author_role: str
    body: str
    created_at: datetime


class TicketCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=4000)
    category: str = Field(..., min_length=2, max_length=64)
    priority: PriorityType


class TicketStatusUpdateRequest(BaseModel):
    status: StatusType


class TicketResponse(BaseModel):
    id: int
    title: str
    description: str
    category: str
    priority: PriorityType
    status: StatusType
    created_by_id: int
    created_by_name: str
    assigned_to_id: Optional[int]
    sla_hours: int
    sla_due_at: datetime
    resolved_at: Optional[datetime]
    is_overdue: bool
    sla_status: SlaStatusType
    remaining_minutes: int
    created_at: datetime
    updated_at: datetime
    comments: list[CommentResponse] = []


class TicketListResponse(BaseModel):
    items: list[TicketResponse]
    total: int
    page: int
    page_size: int


class PrioritySlaCount(BaseModel):
    priority: PriorityType
    sla_hours: int
    total: int
    active: int
    overdue: int


class SlaSummaryResponse(BaseModel):
    total_tickets: int
    active_tickets: int
    overdue_count: int
    at_risk_count: int
    on_track_count: int
    met_count: int
    missed_count: int
    compliance_rate_pct: float
    by_priority: list[PrioritySlaCount]
