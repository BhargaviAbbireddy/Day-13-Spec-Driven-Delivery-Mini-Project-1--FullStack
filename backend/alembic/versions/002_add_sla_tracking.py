"""Add SLA tracking columns to tickets

Revision ID: 002_add_sla_tracking
Revises: 001_initial_schema
Create Date: 2026-12-14 09:00:00.000000
"""

from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.services.sla import calculate_sla_due_at

revision: str = "002_add_sla_tracking"
down_revision: Union[str, Sequence[str], None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("tickets") as batch_op:
        batch_op.add_column(sa.Column("sla_hours", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("sla_due_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True))

    conn = op.get_bind()
    rows = conn.execute(
        sa.text("SELECT id, priority, status, created_at, updated_at FROM tickets")
    ).fetchall()

    for row in rows:
        created_at = row.created_at
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        sla_hours, sla_due_at = calculate_sla_due_at(created_at, row.priority)
        resolved_at = None
        if row.status in ("resolved", "closed"):
            updated_at = row.updated_at
            if isinstance(updated_at, str):
                updated_at = datetime.fromisoformat(updated_at)
            resolved_at = updated_at
        conn.execute(
            sa.text(
                "UPDATE tickets SET sla_hours = :sla_hours, sla_due_at = :sla_due_at, "
                "resolved_at = :resolved_at WHERE id = :id"
            ),
            {
                "sla_hours": sla_hours,
                "sla_due_at": sla_due_at,
                "resolved_at": resolved_at,
                "id": row.id,
            },
        )

    with op.batch_alter_table("tickets") as batch_op:
        batch_op.alter_column("sla_hours", existing_type=sa.Integer(), nullable=False)
        batch_op.alter_column("sla_due_at", existing_type=sa.DateTime(timezone=True), nullable=False)
        batch_op.create_index("ix_tickets_sla_due_at", ["sla_due_at"])


def downgrade() -> None:
    with op.batch_alter_table("tickets") as batch_op:
        batch_op.drop_index("ix_tickets_sla_due_at")
        batch_op.drop_column("resolved_at")
        batch_op.drop_column("sla_due_at")
        batch_op.drop_column("sla_hours")
