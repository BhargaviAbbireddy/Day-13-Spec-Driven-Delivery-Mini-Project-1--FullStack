from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Ticket, User


def test_unauthenticated_requests_return_401_problem_details(client: TestClient) -> None:
    resp = client.get("/api/v1/tickets")
    assert resp.status_code == 401
    assert resp.headers["content-type"].startswith("application/problem+json")
    body = resp.json()
    assert body["status"] == 401
    assert "detail" in body

    summary_resp = client.get("/api/v1/tickets/sla-summary")
    assert summary_resp.status_code == 401


def test_register_and_login_flow(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "full_name": "New User",
            "password": "Password123!",
            "role": "employee",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["role"] == "employee"
    assert reg.json()["access_token"]

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "newuser@example.com"


def test_create_ticket_computes_sla_fields(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    resp = client.post(
        "/api/v1/tickets",
        headers=auth_headers["emp1"],
        json={
            "title": "Database cluster latency spike",
            "description": "Primary Postgres replica lag exceeds 10 seconds.",
            "category": "Infrastructure",
            "priority": "critical",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["sla_hours"] == 4
    assert data["sla_due_at"]
    assert data["is_overdue"] is False
    assert data["sla_status"] == "on_track"
    assert data["resolved_at"] is None


def test_invalid_priority_returns_422_problem_details(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    resp = client.post(
        "/api/v1/tickets",
        headers=auth_headers["emp1"],
        json={
            "title": "Valid Title",
            "description": "Valid description length here",
            "category": "Network",
            "priority": "super_urgent",
        },
    )
    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith("application/problem+json")
    assert resp.json()["title"] == "Validation Error"


def test_overdue_filter_and_role_scoped_sla_summary(
    client: TestClient,
    db_session: Session,
    users: dict[str, User],
    auth_headers: dict[str, dict[str, str]],
) -> None:
    now = datetime.now(timezone.utc)

    # emp1 has 1 overdue critical ticket and 1 on-track medium ticket
    t_emp1_overdue = Ticket(
        title="Emp1 Overdue VPN",
        description="VPN dropped for remote team",
        category="Network",
        priority="critical",
        status="open",
        created_by_id=users["emp1"].id,
        sla_hours=4,
        sla_due_at=now - timedelta(hours=2),
        created_at=now - timedelta(hours=6),
        updated_at=now - timedelta(hours=6),
    )
    t_emp1_ok = Ticket(
        title="Emp1 On Track IDE",
        description="IDE license renewal request",
        category="Software",
        priority="medium",
        status="open",
        created_by_id=users["emp1"].id,
        sla_hours=72,
        sla_due_at=now + timedelta(hours=48),
        created_at=now - timedelta(hours=2),
        updated_at=now - timedelta(hours=2),
    )
    # emp2 has 1 overdue high ticket
    t_emp2_overdue = Ticket(
        title="Emp2 Overdue Payroll SSO",
        description="SSO fails on finance portal",
        category="Access",
        priority="high",
        status="in_progress",
        created_by_id=users["emp2"].id,
        sla_hours=24,
        sla_due_at=now - timedelta(hours=4),
        created_at=now - timedelta(hours=28),
        updated_at=now - timedelta(hours=28),
    )
    db_session.add_all([t_emp1_overdue, t_emp1_ok, t_emp2_overdue])
    db_session.commit()

    # Employee 1 cannot view Employee 2's ticket (403)
    forbidden = client.get(
        f"/api/v1/tickets/{t_emp2_overdue.id}",
        headers=auth_headers["emp1"],
    )
    assert forbidden.status_code == 403

    # Employee 1 summary only counts emp1's 2 tickets (1 overdue, 1 on_track)
    emp1_summary = client.get("/api/v1/tickets/sla-summary", headers=auth_headers["emp1"]).json()
    assert emp1_summary["total_tickets"] == 2
    assert emp1_summary["overdue_count"] == 1
    assert emp1_summary["on_track_count"] == 1

    # Agent summary counts all 3 tickets (2 overdue, 1 on_track)
    agent_summary = client.get("/api/v1/tickets/sla-summary", headers=auth_headers["agent"]).json()
    assert agent_summary["total_tickets"] == 3
    assert agent_summary["overdue_count"] == 2
    assert agent_summary["on_track_count"] == 1
    assert agent_summary["compliance_rate_pct"] == 33.3

    # Agent filter overdue=true returns exactly 2 overdue tickets
    overdue_list = client.get("/api/v1/tickets?overdue=true", headers=auth_headers["agent"]).json()
    assert overdue_list["total"] == 2
    assert all(item["is_overdue"] is True for item in overdue_list["items"])

    # Agent resolves emp1 overdue ticket -> sets resolved_at, clears is_overdue, marks missed
    resolved = client.patch(
        f"/api/v1/tickets/{t_emp1_overdue.id}/status",
        headers=auth_headers["agent"],
        json={"status": "resolved"},
    )
    assert resolved.status_code == 200
    resolved_body = resolved.json()
    assert resolved_body["is_overdue"] is False
    assert resolved_body["sla_status"] == "missed"
    assert resolved_body["resolved_at"] is not None


def test_employee_cannot_transition_status_but_can_comment(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    created = client.post(
        "/api/v1/tickets",
        headers=auth_headers["emp1"],
        json={
            "title": "Laptop battery swelling",
            "description": "Battery trackpad is lifting up on workstation.",
            "category": "Hardware",
            "priority": "high",
        },
    ).json()

    # Employee blocked from changing status (403)
    emp_patch = client.patch(
        f"/api/v1/tickets/{created['id']}/status",
        headers=auth_headers["emp1"],
        json={"status": "resolved"},
    )
    assert emp_patch.status_code == 403

    # Employee can comment on own ticket (201)
    comment_resp = client.post(
        f"/api/v1/tickets/{created['id']}/comments",
        headers=auth_headers["emp1"],
        json={"body": "Dropping laptop off at IT desk at 2 PM."},
    )
    assert comment_resp.status_code == 201
    assert comment_resp.json()["author_name"] == "Employee One"


def test_health_auth_edge_cases_and_invalid_transition(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    me = client.get("/api/v1/auth/me", headers=auth_headers["agent"])
    assert me.status_code == 200
    assert me.json()["role"] == "agent"

    # Duplicate email returns 409 Problem Details
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "emp1@example.com",
            "full_name": "Dup",
            "password": "Password123!",
            "role": "employee",
        },
    )
    assert dup.status_code == 409

    # Bad login returns 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "emp1@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Invalid transition: closed -> resolved is disallowed (only closed -> open)
    t = client.post(
        "/api/v1/tickets",
        headers=auth_headers["emp1"],
        json={
            "title": "Monitor flicker",
            "description": "External HDMI display flickers intermittently.",
            "category": "Hardware",
            "priority": "low",
        },
    ).json()
    closed = client.patch(
        f"/api/v1/tickets/{t['id']}/status",
        headers=auth_headers["agent"],
        json={"status": "closed"},
    )
    assert closed.status_code == 200

    bad_transition = client.patch(
        f"/api/v1/tickets/{t['id']}/status",
        headers=auth_headers["agent"],
        json={"status": "resolved"},
    )
    assert bad_transition.status_code == 422
    assert bad_transition.json()["title"] == "Invalid Status Transition"

    # Filter status=closed, priority=low, overdue=false
    filtered = client.get(
        "/api/v1/tickets?status=closed&priority=low&overdue=false",
        headers=auth_headers["emp1"],
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
