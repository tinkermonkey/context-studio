"""
The viewer's C4 rules (documentation_robotics_viewer
src/apps/embedded/data/c4/c4Rules.ts, 2026-11-28) as mapping rules.

Entity ids stand in for the ids Context Studio gives DR's spec entities: a
source class is its spec id ("security.actor"), a source predicate "p:<name>",
a relationship type "<source> <predicate> <target>", a source attribute
"<class>#<attribute>". Target ids are "c4.<kind>", "c4:uses" and
"c4.<kind>#<attribute>".
"""

from __future__ import annotations

from typing import Any

TECH = "c4.container#technology"
SHAPE = "c4.container#shape"
COMPONENT_TECH = "c4.component#technology"
USES = "c4:uses"


def _element(
    source: str, target: str, when: dict | None = None, set_: list | None = None
) -> dict[str, Any]:
    params: dict[str, Any] = {"source_class": source, "target_class": f"c4.{target}"}
    if when:
        params["when"] = when
    if set_:
        params["set"] = set_
    return params


ELEMENT: list[dict[str, Any]] = [
    _element("product.persona", "person"),
    _element("business.businessrole", "person"),
    _element("business.businessactor", "person"),
    _element("security.actor", "person", {"attribute": "security.actor#type", "in": ["human"]}),
    _element(
        "security.actor",
        "external-system",
        {"attribute": "security.actor#type", "not_in": ["human"]},
    ),
    _element(
        "motivation.stakeholder",
        "external-system",
        {"attribute": "motivation.stakeholder#type", "in": ["system", "external"]},
    ),
    _element(
        "application.applicationcomponent",
        "external-system",
        {"attribute": "application.applicationcomponent#type", "in": ["external"]},
    ),
    _element(
        "ux.uxapplication",
        "container",
        set_=[{"attribute": TECH, "from": "ux.uxapplication#channel", "suffix": " app"}],
    ),
    _element(
        "data-store.database",
        "container",
        set_=[
            {"attribute": SHAPE, "value": "datastore"},
            {"attribute": TECH, "from": "data-store.database#engine"},
        ],
    ),
    _element("application.applicationcomponent", "component"),
    _element("application.applicationservice", "component"),
    _element("application.applicationfunction", "component"),
    _element("application.applicationprocess", "component"),
]

IDENTITY: list[dict[str, Any]] = [{"predicate": "p:references", "target_class": "c4.person"}]


def _contains(source: str, predicate: str, target: str, mode: str) -> dict[str, Any]:
    return {
        "relationship_type": f"{source} {predicate} {target}",
        "parent": "source",
        "mode": mode,
    }


CONTAINMENT: list[dict[str, Any]] = [
    _contains(
        "application.applicationcomponent", "composes", "application.applicationcomponent", "strict"
    ),
    _contains(
        "application.applicationcomponent",
        "assigned-to",
        "application.applicationfunction",
        "shared",
    ),
    _contains(
        "application.applicationcomponent",
        "assigned-to",
        "application.applicationprocess",
        "shared",
    ),
    _contains(
        "application.applicationcomponent", "realizes", "application.applicationservice", "shared"
    ),
    _contains(
        "application.applicationfunction", "realizes", "application.applicationservice", "shared"
    ),
    _contains(
        "application.applicationprocess", "realizes", "application.applicationservice", "shared"
    ),
]

FOLD: list[dict[str, Any]] = [
    {
        "predicate": "p:serves",
        "folded": "source",
        "classes": ["technology.systemsoftware"],
        "set": [{"attribute": COMPONENT_TECH, "from_name": True}],
    },
    *(
        {"predicate": f"p:{p}", "folded": "source"}
        for p in ("tests", "covers", "monitors", "references", "maps-to", "depends-on")
    ),
    *(
        {"predicate": f"p:{p}", "folded": "target"}
        for p in ("realizes", "satisfies", "accesses", "requires", "composes", "aggregates")
    ),
]

RELATIONSHIP: list[dict[str, Any]] = [
    *(
        {"predicate": f"p:{p}", "target_relation": USES, "direction": "keep"}
        for p in (
            "uses",
            "depends-on",
            "accesses",
            "requires",
            "references",
            "triggers",
            "flows-to",
            "navigates-to",
        )
    ),
    {"predicate": "p:serves", "target_relation": USES, "direction": "flip", "label": "uses"},
]

DERIVED: list[tuple[str, dict[str, Any]]] = [
    (
        "person-uses-what-realizes-their-feature",
        {
            "via_classes": ["product.feature"],
            "from": {"predicate": "p:serves", "via_end": "source", "target_classes": ["c4.person"]},
            "to": {
                "predicate": "p:realizes",
                "via_end": "target",
                "target_classes": ["c4.container", "c4.component"],
            },
            "target_relation": USES,
            "label": "uses",
        },
    ),
    (
        "reads-and-writes-the-database-of-a-collection",
        {
            "via_classes": ["data-store.collection"],
            "from": {
                "predicate": "p:accesses",
                "via_end": "target",
                "target_classes": ["c4.container", "c4.component"],
            },
            "to": {
                "predicate": "p:composes",
                "via_end": "target",
                "target_classes": ["c4.container"],
            },
            "target_relation": USES,
            "label": "reads/writes",
        },
    ),
    (
        "depends-on-the-external-system-behind-a-requirement",
        {
            "via_classes": ["motivation.requirement", "motivation.constraint"],
            "from": {
                "predicate": "p:satisfies",
                "via_end": "target",
                "target_classes": ["c4.container", "c4.component"],
            },
            "to": {
                "predicate": "p:associated-with",
                "via_end": "target",
                "target_classes": ["c4.external-system"],
            },
            "target_relation": USES,
            "label": "depends on",
        },
    ),
]

SETTINGS = {"merge_by_name": ["c4.person", "c4.external-system"], "fold_depth": 2}


def all_rules() -> list[tuple[str, str | None, dict[str, Any]]]:
    """Every rule as (kind, identifier, params), in each kind's order."""
    rules: list[tuple[str, str | None, dict[str, Any]]] = []
    rules += [("element", None, p) for p in ELEMENT]
    rules += [("identity", None, p) for p in IDENTITY]
    rules += [("containment", None, p) for p in CONTAINMENT]
    rules += [("fold", None, p) for p in FOLD]
    rules += [("relationship", None, p) for p in RELATIONSHIP]
    rules += [("derived", identifier, p) for identifier, p in DERIVED]
    return rules
