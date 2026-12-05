"""give dr spec relationship types created without one their dr reference

Applying a proposal's property create between DR spec classes left the new
relationship type without its documentation_robotics reference when the create
gave none (#2029), so DR's spec export skipped it and clients that look a type
up by its DR id (the mapping exchange) couldn't find it. Applying now adds the
reference its triple names; this gives the types already applied that way the
same one: "{domain spec node}.{predicate}.{range spec node}", for each property
definition with no DR reference whose domain and range are both dr_spec classes.

Data only: autogenerate finds no schema change.

Revision ID: 412af152b12e
Revises: ab50a1454661
Create Date: 2026-12-05 08:06:34.155287

"""

import json
from typing import Any

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "412af152b12e"
down_revision = "ab50a1454661"
branch_labels = None
depends_on = None

DR_SOURCE = "documentation_robotics"
DR_TAXONOMY_IDENTIFIER = "dr_spec"

entities_table = sa.table(
    "ontology_entities",
    sa.column("id", sa.String),
    sa.column("external_references", sa.JSON),
)


def _json_list(value: Any) -> list[dict[str, Any]]:
    """A stored JSON list column as a Python list (tolerates raw strings and NULL)."""
    if isinstance(value, str):
        value = json.loads(value)
    return list(value or [])


def _dr_identifier(refs: list[dict[str, Any]]) -> str | None:
    for ref in refs:
        if ref.get("source") == DR_SOURCE and isinstance(ref.get("identifier"), str):
            return ref["identifier"]
    return None


def upgrade() -> None:
    conn = op.get_bind()
    taxonomy_id = conn.execute(
        sa.text(
            "SELECT id FROM ontology_entities WHERE node_type = 'taxonomy' AND identifier = :t"
        ),
        {"t": DR_TAXONOMY_IDENTIFIER},
    ).scalar()
    if taxonomy_id is None:
        return
    spec_nodes = {}
    for class_id, raw_refs in conn.execute(
        sa.text(
            "SELECT id, external_references FROM ontology_entities "
            "WHERE node_type = 'class' AND taxonomy_id = :t"
        ),
        {"t": taxonomy_id},
    ):
        node = _dr_identifier(_json_list(raw_refs))
        if node is not None:
            spec_nodes[class_id] = node
    rows = conn.execute(
        sa.text(
            "SELECT p.id, p.external_references, p.domain_class_id, p.range_class_id, "
            "pr.identifier FROM ontology_entities p "
            "JOIN predicates pr ON pr.id = p.predicate_id "
            "WHERE p.node_type = 'property_definition'"
        )
    ).fetchall()
    taken = {_dr_identifier(_json_list(refs)) for _, refs, *_ in rows}
    for prop_id, raw_refs, domain_id, range_id, predicate in rows:
        refs = _json_list(raw_refs)
        source, destination = spec_nodes.get(domain_id), spec_nodes.get(range_id)
        if _dr_identifier(refs) is not None or source is None or destination is None:
            continue
        relationship_id = f"{source}.{predicate}.{destination}"
        if relationship_id in taken:
            continue  # another type holds it; left for a reviewer
        taken.add(relationship_id)
        refs.append(
            {"source": DR_SOURCE, "identifier": relationship_id, "uri": None, "metadata": None}
        )
        conn.execute(
            entities_table.update()
            .where(entities_table.c.id == prop_id)
            .values(external_references=refs)
        )


def downgrade() -> None:
    # No-op: the reference names the type's own triple, which applying now
    # always records; there is nothing to restore.
    pass
