"""functional and incident reports: optional signing manager

Revision ID: 0047_report_signer
Revises: 0046_risk_category_lowercase
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0047_report_signer"
down_revision: str | None = "0046_risk_category_lowercase"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = ("functional_report_entries", "incident_reports")


def upgrade() -> None:
    for table in _TABLES:
        op.add_column(table, sa.Column("signer_id", sa.Uuid(), nullable=True))
        op.create_foreign_key(f"fk_{table}_signer", table, "users", ["signer_id"], ["id"])


def downgrade() -> None:
    for table in _TABLES:
        op.drop_constraint(f"fk_{table}_signer", table, type_="foreignkey")
        op.drop_column(table, "signer_id")
