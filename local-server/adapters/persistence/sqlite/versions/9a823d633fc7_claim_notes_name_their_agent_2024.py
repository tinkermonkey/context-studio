"""claim notes name their agent (#2024)

An agent's note (an advocate's concern, or a client's own observation) names the
agent on the note, which every claim split from it shares. The column is null on
every existing note: until now a note was a maintainer's or a reviewer's.

Revision ID: 9a823d633fc7
Revises: 187b7cbc97f7
Create Date: 2026-12-07 20:47:25.046189

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "9a823d633fc7"
down_revision = "187b7cbc97f7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("claim_notes", schema=None) as batch_op:
        batch_op.add_column(sa.Column("agent", sa.String(length=255), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("claim_notes", schema=None) as batch_op:
        batch_op.drop_column("agent")
