"""functional and incident reports: several signers from any institution user

Revision ID: 0048_report_signers
Revises: 0047_report_signer
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0048_report_signers"
down_revision: str | None = "0047_report_signer"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = ("functional_report_entries", "incident_reports")


def upgrade() -> None:
    for table in _TABLES:
        op.add_column(
            table,
            sa.Column("signer_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        )
        op.execute(
            f"UPDATE {table} SET signer_ids = json_build_array(signer_id::text) "
            "WHERE signer_id IS NOT NULL"
        )
        op.alter_column(table, "signer_ids", server_default=None)
        op.drop_constraint(f"fk_{table}_signer", table, type_="foreignkey")
        op.drop_column(table, "signer_id")


def downgrade() -> None:
    for table in _TABLES:
        op.add_column(table, sa.Column("signer_id", sa.Uuid(), nullable=True))
        op.execute(
            f"UPDATE {table} SET signer_id = (signer_ids->>0)::uuid "
            "WHERE json_array_length(signer_ids) > 0"
        )
        op.create_foreign_key(f"fk_{table}_signer", table, "users", ["signer_id"], ["id"])
        op.drop_column(table, "signer_ids")
