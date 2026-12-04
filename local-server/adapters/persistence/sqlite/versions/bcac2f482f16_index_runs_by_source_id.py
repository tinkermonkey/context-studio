"""index runs by source id

Revision ID: bcac2f482f16
Revises: 5f7026c3dd71
Create Date: 2026-12-04 12:26:17.546705

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "bcac2f482f16"
down_revision = "5f7026c3dd71"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Autogenerate cannot see an expression index (SQLite cannot reflect one),
    # so this operation is written out; the model declares the same index
    op.create_index(
        "idx_pipeline_runs_source_id",
        "pipeline_runs",
        [sa.text("json_extract(input_summary, '$.source_id')")],
        unique=False,
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index("idx_pipeline_runs_source_id", table_name="pipeline_runs", if_exists=True)
