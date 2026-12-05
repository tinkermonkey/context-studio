"""
Integration test for migration 412af152b12e (#2029): a relationship type with
no DR reference whose domain and range are both dr_spec classes gets the one
its triple names; every other type is left as it is, and a second run changes
nothing.
"""

import json
import os
import sqlite3
import sys

from alembic.command import downgrade, upgrade
from alembic.config import Config

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

ALEMBIC_INI = os.path.join(
    os.path.dirname(__file__), "../../adapters/persistence/sqlite/alembic.ini"
)
REVISION = "412af152b12e"
PREVIOUS_REVISION = "ab50a1454661"
DR = "documentation_robotics"


def _ref(identifier, metadata=None):
    return {"source": DR, "identifier": identifier, "uri": None, "metadata": metadata}


WIKIDATA_REF = {"source": "wikidata", "identifier": "Q1", "uri": None, "metadata": None}
TAKEN = "technology.node.uses.technology.device"


def _config(db_path: str) -> Config:
    config = Config(ALEMBIC_INI)
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    return config


def _entity(conn, entity_id, node_type, refs, **columns):
    values = {
        "id": entity_id,
        "node_type": node_type,
        "title": entity_id,
        "identifier": entity_id,
        "external_references": json.dumps(refs),
        "lexical_senses": "[]",
        "data_properties": "[]",
        "created_at": "2026-01-01",
        "last_modified": "2026-01-01",
        "version": 1,
        "status": "draft",
        "is_indexed": 1,
        **columns,
    }
    names = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    conn.execute(f"INSERT INTO ontology_entities ({names}) VALUES ({marks})", list(values.values()))


def _predicate(conn, predicate_id, taxonomy_id, identifier):
    conn.execute(
        "INSERT INTO predicates (id, taxonomy_id, identifier, title, external_references, "
        "status, version, created_at, last_modified, transitive, symmetric, reflexive, "
        "functional) VALUES (?, ?, ?, ?, '[]', 'draft', 1, '2026-01-01', '2026-01-01', "
        "0, 0, 0, 0)",
        (predicate_id, taxonomy_id, identifier, identifier),
    )


def _type(conn, type_id, refs, domain, range_, predicate):
    _entity(
        conn,
        type_id,
        "property_definition",
        refs,
        domain_class_id=domain,
        range_class_id=range_,
        predicate_id=predicate,
    )


def _seed(db: str) -> None:
    with sqlite3.connect(db) as conn:
        _entity(conn, "dr", "taxonomy", [], identifier="dr_spec")
        _entity(conn, "house", "taxonomy", [])
        _entity(conn, "dr-scheme", "concept_scheme", [], taxonomy_id="dr")
        _entity(conn, "house-scheme", "concept_scheme", [], taxonomy_id="house")
        for class_id, node in (("node", "technology.node"), ("device", "technology.device")):
            _entity(
                conn,
                class_id,
                "class",
                [_ref(node)],
                taxonomy_id="dr",
                concept_scheme_id="dr-scheme",
            )
        _entity(conn, "room", "class", [], taxonomy_id="house", concept_scheme_id="house-scheme")
        _predicate(conn, "composes", "dr", "composes")
        _predicate(conn, "uses", "dr", "uses")
        _predicate(conn, "near", "house", "near")
        # Repaired: both ends on the DR spec, no DR reference (another reference is kept).
        _type(conn, "node-composes-node", [WIKIDATA_REF], "node", "node", "composes")
        # Kept: already has one.
        _type(
            conn,
            "node-uses-device",
            [_ref(TAKEN, {"strength": "medium"})],
            "node",
            "device",
            "uses",
        )
        # Kept: another type holds the triple.
        _type(conn, "duplicate", [], "node", "device", "uses")
        # Kept: one end outside the DR spec, or neither.
        _type(conn, "node-near-room", [], "node", "room", "near")
        _type(conn, "room-near-room", [], "room", "room", "near")


def _refs(db: str) -> dict[str, list[dict]]:
    with sqlite3.connect(db) as conn:
        rows = conn.execute(
            "SELECT id, external_references FROM ontology_entities "
            "WHERE node_type = 'property_definition'"
        ).fetchall()
    return {entity_id: json.loads(raw) for entity_id, raw in rows}


def test_upgrade_gives_dr_spec_types_their_reference(tmp_path):
    db = str(tmp_path / "local.db")
    config = _config(db)
    upgrade(config, PREVIOUS_REVISION)
    _seed(db)

    upgrade(config, REVISION)

    assert _refs(db) == {
        "node-composes-node": [WIKIDATA_REF, _ref("technology.node.composes.technology.node")],
        "node-uses-device": [_ref(TAKEN, {"strength": "medium"})],
        "duplicate": [],
        "node-near-room": [],
        "room-near-room": [],
    }


def test_a_second_run_changes_nothing(tmp_path):
    db = str(tmp_path / "local.db")
    config = _config(db)
    upgrade(config, PREVIOUS_REVISION)
    _seed(db)
    upgrade(config, REVISION)
    after = _refs(db)

    downgrade(config, PREVIOUS_REVISION)  # a no-op: the references stay
    upgrade(config, REVISION)

    assert _refs(db) == after
