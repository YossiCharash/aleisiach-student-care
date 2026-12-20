"""network managers: a manager may be granted access to other institutions

Revision ID: 0049_network_managers
Revises: 0048_report_signers
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0049_network_managers"
down_revision: str | None = "0048_report_signers"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "network_access_grants",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column(
            "institution_id",
            sa.Uuid(),
            sa.ForeignKey("institutions.id"),
            primary_key=True,
        ),
        sa.Column("granted_by", sa.Uuid(), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_network_access_grants_institution_id", "network_access_grants", ["institution_id"]
    )
    op.add_column("user_sessions", sa.Column("active_institution_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_user_sessions_active_institution",
        "user_sessions",
        "institutions",
        ["active_institution_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_user_sessions_active_institution", "user_sessions", type_="foreignkey")
    op.drop_column("user_sessions", "active_institution_id")
    op.drop_index("ix_network_access_grants_institution_id", "network_access_grants")
    op.drop_table("network_access_grants")
