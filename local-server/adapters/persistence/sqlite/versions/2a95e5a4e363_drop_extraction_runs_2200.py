"""drop extraction_runs (#2200)

Revision ID: 2a95e5a4e363
Revises: 9d2c41b7a5e3
Create Date: 2026-12-21 12:29:17.994974

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "2a95e5a4e363"
down_revision = "9d2c41b7a5e3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Hand-written (autogenerate can't see rows): nothing has written an
    # extraction_runs row since the two-pass extraction was removed (#2182), but a
    # batch_runs row of type 'extraction' with no extraction_runs row to join would
    # fail to load as any BatchRun subclass, so remove such rows with the table.
    op.execute(
        "UPDATE change_events SET batch_run_id = NULL WHERE batch_run_id IN"
        " (SELECT id FROM batch_runs WHERE run_type = 'extraction')"
    )
    op.execute("DELETE FROM batch_runs WHERE run_type = 'extraction'")
    op.drop_table("extraction_runs")


def downgrade() -> None:
    # Recreates the empty table; the batch_runs rows and change event links the
    # upgrade removed are not restored (nothing wrote them).
    op.create_table(
        "extraction_runs",
        sa.Column("id", sa.VARCHAR(length=36), nullable=False),
        sa.Column("source_document_uri", sa.TEXT(), nullable=True),
        sa.Column("source_text_hash", sa.VARCHAR(length=64), nullable=False),
        sa.Column("pipeline_config_ref", sa.VARCHAR(length=100), nullable=False),
        sa.Column("model", sa.VARCHAR(length=100), nullable=False),
        sa.Column("temperature", sa.FLOAT(), nullable=False),
        sa.Column("tokens_used", sa.INTEGER(), nullable=False),
        sa.Column("duration_ms", sa.INTEGER(), nullable=False),
        sa.Column("triples_extracted", sa.INTEGER(), nullable=False),
        sa.Column("triples_committed", sa.INTEGER(), nullable=False),
        sa.CheckConstraint("duration_ms >= 0", name=op.f("check_duration_non_negative")),
        sa.CheckConstraint("temperature <= 2.0", name=op.f("check_temperature_max")),
        sa.CheckConstraint("temperature >= 0.0", name=op.f("check_temperature_min")),
        sa.CheckConstraint("tokens_used >= 0", name=op.f("check_tokens_non_negative")),
        sa.CheckConstraint(
            "triples_committed <= triples_extracted",
            name=op.f("check_triples_committed_le_extracted"),
        ),
        sa.CheckConstraint(
            "triples_committed >= 0", name=op.f("check_triples_committed_non_negative")
        ),
        sa.CheckConstraint(
            "triples_extracted >= 0", name=op.f("check_triples_extracted_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["id"],
            ["batch_runs.id"],
            name=op.f("fk_extraction_runs_id_batch_runs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_extraction_runs")),
    )
