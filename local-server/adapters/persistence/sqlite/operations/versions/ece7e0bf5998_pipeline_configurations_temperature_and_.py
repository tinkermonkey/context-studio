"""pipeline configurations temperature and max_tokens optional

Revision ID: ece7e0bf5998
Revises: a71fda8a0259
Create Date: 2026-11-14 09:49:57.537862

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "ece7e0bf5998"
down_revision = "a71fda8a0259"
branch_labels = None
depends_on = None


def _set_nullable(temperature: bool, max_tokens: bool) -> None:
    # SQLite has no ALTER COLUMN: batch mode rebuilds the table.
    with op.batch_alter_table("pipeline_configurations") as batch_op:
        batch_op.alter_column("temperature", existing_type=sa.FLOAT(), nullable=temperature)
        batch_op.alter_column("max_tokens", existing_type=sa.INTEGER(), nullable=max_tokens)


def upgrade() -> None:
    _set_nullable(temperature=True, max_tokens=True)


def downgrade() -> None:
    # Fails if any row has NULL: give those rows a value first (there is no default to fill with).
    _set_nullable(temperature=False, max_tokens=False)
