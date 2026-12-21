"""drop extraction_results (#2239)

Revision ID: d905eabca768
Revises: 2a95e5a4e363
Create Date: 2026-12-21 15:08:11.199842

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision = "d905eabca768"
down_revision = "2a95e5a4e363"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nothing has read or written extraction_results since the four-layer extraction
    # API was removed (#2201). The indexes are dropped by name first so the migration
    # names each one (tests/unit/test_migration_index_operations.py wants if_exists).
    op.drop_index("idx_created_at", table_name="extraction_results", if_exists=True)
    op.drop_index(
        "ix_extraction_results_created_at", table_name="extraction_results", if_exists=True
    )
    op.drop_table("extraction_results")


def downgrade() -> None:
    # Recreates the empty table and its indexes; the rows the upgrade dropped are not
    # restored (nothing wrote them).
    op.create_table(
        "extraction_results",
        sa.Column("id", sa.VARCHAR(length=36), nullable=False),
        sa.Column("text", sa.TEXT(), nullable=False),
        sa.Column(
            "extracted_entities", sqlite.JSON(), server_default=sa.text("'[]'"), nullable=False
        ),
        sa.Column("layers_executed", sqlite.JSON(), server_default=sa.text("'[]'"), nullable=False),
        sa.Column("total_duration_ms", sa.INTEGER(), server_default=sa.text("'0'"), nullable=False),
        sa.Column(
            "created_at",
            sa.DATETIME(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_extraction_results")),
    )
    op.create_index(
        "ix_extraction_results_created_at",
        "extraction_results",
        ["created_at"],
        unique=False,
        if_not_exists=True,
    )
    op.create_index(
        "idx_created_at", "extraction_results", ["created_at"], unique=False, if_not_exists=True
    )
