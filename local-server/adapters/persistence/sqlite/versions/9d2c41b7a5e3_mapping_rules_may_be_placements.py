"""mapping rules may be placements

Revision ID: 9d2c41b7a5e3
Revises: 6eea03ea0e88
Create Date: 2026-12-21 13:00:00.000000

Hand-written: autogenerate does not compare CHECK constraints. The kind CHECK on
mapping_rules gains 'placement' (a rule that puts one element on each host of a
relationship type, #2018).
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "9d2c41b7a5e3"
down_revision = "6eea03ea0e88"
branch_labels = None
depends_on = None

KINDS_BEFORE = "'element', 'identity', 'containment', 'fold', 'relationship', 'derived'"
KINDS_NOW = "'element', 'identity', 'containment', 'placement', 'fold', 'relationship', 'derived'"


def _set_kinds(kinds: str) -> None:
    with op.batch_alter_table("mapping_rules", schema=None) as batch_op:
        batch_op.drop_constraint("check_mapping_rule_kind", type_="check")
        batch_op.create_check_constraint("check_mapping_rule_kind", sa.text(f"kind IN ({kinds})"))


def upgrade() -> None:
    _set_kinds(KINDS_NOW)


def downgrade() -> None:
    placements = (
        op.get_bind()
        .exec_driver_sql("SELECT COUNT(*) FROM mapping_rules WHERE kind = 'placement'")
        .scalar()
    )
    if placements:
        raise RuntimeError(
            f"{placements} placement rule(s) cannot be kept by the older schema: "
            "delete them before downgrading"
        )
    _set_kinds(KINDS_BEFORE)
