"""
Integration tests for the proposal document (#1894): a proposal submitted as a
`context-studio-proposal` document, decided, and exported again comes back with
every operation's decision, edits and replacement, by identifier.
"""

import copy
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.chat.interchange_tools import build_interchange_tools
from adapters.web.proposals_routes import router as proposals_router
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposal_document import (
    ProposalDocumentError,
    export_document,
    import_document,
    read_document,
)
from domain.versioning.proposals import (
    OperationStatus,
    ProposalSource,
    RejectionReason,
)
from tests.integration.interchange.test_bundle import (  # noqa: F401 - fixtures
    BUNDLE,
    importer,
    load_bundle,
    read_bundle,
    repo,
    service,
    session_factory,
)

REVISION = {"repo": "example/spec", "commit": "abc123", "spec_version": "1.2.0"}

DOCUMENT = {
    "format": "context-studio-proposal",
    "version": 1,
    "taxonomy": "house",
    "title": "Gardens",
    "rationale": "Gardens are places too.",
    "base_revision": REVISION,
    "operations": [
        {
            "seq": 1,
            "op": "create",
            "kind": "predicate",
            "fields": {"identifier": "next_to", "title": "next to"},
        },
        {
            "seq": 2,
            "op": "create",
            "kind": "class",
            "fields": {
                "identifier": "house_garden",
                "scheme": "house_kinds",
                "parent": "house_place",
                "title": "Garden",
            },
            "rationale": "An outdoor place",
        },
        {
            "seq": 3,
            "op": "create",
            "kind": "attribute",
            "fields": {
                "class": "house_garden",
                "identifier": "area",
                "title": "Area",
                "datatype": "number",
                "default": 10,
            },
        },
        {
            "seq": 4,
            "op": "create",
            "kind": "property",
            "fields": {
                "identifier": "house_garden_next_to_room",
                "title": "garden next to room",
                "predicate": "next_to",
                "domain": "house_garden",
                "range": "house_room",
                "cardinality": {"max_per_source": 3},
            },
        },
        {
            "seq": 5,
            "op": "update",
            "kind": "property",
            "target": "house_activity_is_a_activity",
            "fields": {"description": "From general to specific."},
        },
        {
            "seq": 6,
            "op": "update",
            "kind": "attribute",
            "target": "house_activity.house_estimate_minutes",
            "fields": {"description": "How long it takes"},
        },
        {
            "seq": 7,
            "op": "update",
            "kind": "scheme",
            "target": "house_kinds",
            "fields": {"description": "What a node is."},
        },
        {
            "seq": 8,
            "op": "move",
            "kind": "class",
            "target": "house_room",
            "fields": {"parent": "house_garden"},
        },
    ],
}

DELETE = {
    "seq": 9,
    "op": "delete",
    "kind": "class",
    "target": "house_room",
    "replacement": "house_garden",
    "rationale": "Rooms are gardens now",
}


@pytest.fixture()
def house(importer):  # noqa: F811 - fixture
    load_bundle(importer, copy.deepcopy(BUNDLE))
    return importer._proposals


@pytest.fixture()
def mappings(importer):  # noqa: F811 - fixture
    return importer._mappings


def _by_seq(document):
    return {entry["seq"]: entry for entry in document["operations"]}


def test_a_document_round_trips_with_decisions_edits_and_replacement(house, repo):  # noqa: F811
    document = copy.deepcopy(DOCUMENT)
    proposal = import_document(document, house, repo, ProposalSource.MCP)
    ops = {o.seq: o for o in proposal.operations}

    house.apply(
        proposal.id,
        [ops[s].id for s in (1, 2, 3, 4, 5, 7)],
        edits={ops[5].id: {"description": "General to specific, edited."}},
    )
    house.reject(
        proposal.id,
        [ops[6].id, ops[8].id],
        note="Not now",
        reason_code=RejectionReason.KEEP_CURRENT,
    )
    decided = house.get(proposal.id)
    exported = export_document(decided, repo, house.decisions_of(proposal.id))

    assert exported["format"] == "context-studio-proposal" and exported["version"] == 1
    assert (exported["taxonomy"], exported["title"], exported["base_revision"]) == (
        "house",
        "Gardens",
        REVISION,
    )
    assert exported["proposal_id"] == proposal.id and exported["status"] == "done"
    assert exported["skipped"] == []
    entries = _by_seq(exported)
    # Every operation comes back as proposed, by identifier, with no internal id.
    for original in document["operations"]:
        entry = entries[original["seq"]]
        for key in ("op", "kind", "target", "rationale"):
            assert entry.get(key) == original.get(key), (original["seq"], key)
    assert entries[2]["fields"] == document["operations"][1]["fields"]
    assert entries[3]["fields"]["class"] == "house_garden"
    assert entries[3]["fields"]["default"] == "10"
    assert entries[4]["fields"]["domain"] == "house_garden"
    assert entries[4]["fields"]["predicate"] == "next_to"
    assert entries[4]["fields"]["cardinality"] == {"max_per_source": 3}
    assert entries[8]["fields"] == {"parent": "house_garden"}

    for seq in (1, 2, 3, 4, 7):
        decision = entries[seq]["decision"]
        assert decision["status"] == "applied" and decision["edits"] is None
        assert decision["decided_at"] and decision["decided_by"] == "user"
    assert [entries[s]["decision"]["result"] for s in (1, 2, 3, 4)] == [
        "next_to",
        "house_garden",
        "house_garden.area",
        "house_garden_next_to_room",
    ]
    assert entries[5]["decision"]["edits"] == {"description": "General to specific, edited."}
    for seq in (6, 8):
        decision = entries[seq]["decision"]
        assert (decision["status"], decision["reason"], decision["reason_code"]) == (
            "rejected",
            "Not now",
            "keep_current",
        )
    assert "house_garden" in str(exported) and repo.get_class(
        decided.operations[1].result_entity_id
    )
    assert not any(o.id in str(exported["operations"]) for o in decided.operations)


def test_a_delete_keeps_its_replacement_and_target_once_applied(house, repo):  # noqa: F811
    document = copy.deepcopy(DOCUMENT)
    document["operations"] = [document["operations"][1], copy.deepcopy(DELETE)]
    proposal = import_document(document, house, repo, ProposalSource.MCP)

    house.apply(proposal.id, [o.id for o in proposal.operations])
    decided = house.get(proposal.id)
    assert all(o.status is OperationStatus.APPLIED for o in decided.operations)
    exported = export_document(decided, repo, house.decisions_of(proposal.id))

    delete = _by_seq(exported)[9]
    assert (delete["target"], delete["replacement"]) == ("house_room", "house_garden")
    assert delete["decision"]["status"] == "applied"


def test_an_exported_document_imports_again(house, repo):  # noqa: F811
    proposal = import_document(copy.deepcopy(DOCUMENT), house, repo, ProposalSource.MCP)
    exported = export_document(proposal, repo)

    again = import_document(exported, house, repo, ProposalSource.MCP, dry_run=True)

    assert [(o.seq, o.op, o.kind, o.target_id) for o in again.operations] == [
        (o.seq, o.op, o.kind, o.target_id) for o in proposal.operations
    ]


def test_names_that_resolve_to_nothing_are_listed_and_nothing_is_stored(house, repo):  # noqa: F811
    document = copy.deepcopy(DOCUMENT)
    document["operations"][3]["fields"]["range"] = "house_cellar"
    document["operations"][4]["target"] = "house_nothing"
    document["operations"][5]["fields"]["class_id"] = "x"

    with pytest.raises(ProposalDocumentError) as raised:
        import_document(document, house, repo, ProposalSource.MCP)

    problems = raised.value.problems
    assert len(problems) == 3
    assert "house_cellar" in problems[0] and "house_nothing" in problems[1]
    assert "unknown field 'class_id'" in problems[2]
    assert all(p.title != "Gardens" for p in house.list_proposals())


@pytest.mark.parametrize(
    "change, message",
    [
        ({"format": "dr-reflection-plan/1"}, "format"),
        ({"version": 2}, "version"),
        ({"taxonomy": "nowhere"}, "no taxonomy 'nowhere'"),
        ({"base_revision": {"branch": "main"}}, "base_revision"),
    ],
)
def test_the_header_is_checked(house, repo, change, message):  # noqa: F811
    document = copy.deepcopy(DOCUMENT) | change

    with pytest.raises(ProposalDocumentError, match=message):
        read_document(document, repo)


def test_a_kind_the_document_does_not_carry_is_refused(house, repo):  # noqa: F811
    document = copy.deepcopy(DOCUMENT)
    document["operations"] = [
        {"seq": 1, "op": "create", "kind": "individual", "fields": {"title": "Lawn"}}
    ]

    with pytest.raises(ProposalDocumentError, match="not carried by a proposal document"):
        read_document(document, repo)


def test_proposal_service_problems_come_through(house, repo):  # noqa: F811
    document = copy.deepcopy(DOCUMENT)
    document["operations"] = [
        {"seq": 1, "op": "create", "kind": "class", "fields": {"scheme": "house_kinds"}}
    ]

    with pytest.raises(ProposalValidationError):
        import_document(document, house, repo, ProposalSource.MCP)


def _document(*operations):
    return copy.deepcopy(DOCUMENT) | {"operations": [copy.deepcopy(o) for o in operations]}


def _apply_all(house, document, repo):  # noqa: F811
    proposal = import_document(document, house, repo, ProposalSource.MCP)
    house.apply(proposal.id, [o.id for o in proposal.operations])
    return house.get(proposal.id)


def test_an_applied_create_keeps_its_name_after_a_later_delete(house, repo):  # noqa: F811
    created = _apply_all(house, _document(DOCUMENT["operations"][1]), repo)
    delete = {"seq": 1, "op": "delete", "kind": "class", "target": "house_garden"}
    _apply_all(house, _document(delete), repo)
    assert repo.get_class(created.operations[0].result_entity_id) is None

    exported = export_document(created, repo, house.decisions_of(created.id))

    assert exported["skipped"] == []
    assert _by_seq(exported)[2]["decision"]["result"] == "house_garden"


def test_an_attribute_deleted_with_its_class_is_named(house, repo):  # noqa: F811
    _apply_all(house, _document(*DOCUMENT["operations"][1:3]), repo)
    deletes = _apply_all(
        house,
        _document(
            {"seq": 1, "op": "delete", "kind": "class", "target": "house_garden"},
            {"seq": 2, "op": "delete", "kind": "attribute", "target": "house_garden.area"},
        ),
        repo,
    )

    exported = export_document(deletes, repo, house.decisions_of(deletes.id))

    assert exported["skipped"] == []
    assert _by_seq(exported)[2]["target"] == "house_garden.area"


def test_a_relationship_type_without_ends_can_be_named(house, repo):  # noqa: F811
    create = {
        "seq": 1,
        "op": "create",
        "kind": "property",
        "fields": {"identifier": "house_depends_on", "title": "depends on"},
    }
    _apply_all(house, _document(create), repo)
    update = {
        "seq": 1,
        "op": "update",
        "kind": "property",
        "target": "house_depends_on",
        "fields": {"description": "Needs it first."},
    }

    _, drafts, _ = read_document(_document(update), repo)

    assert drafts[0].target_id == repo.get_property_definition_by_identifier("house_depends_on").id


def test_a_target_created_earlier_in_the_document_says_so(house, repo):  # noqa: F811
    move = {"seq": 3, "op": "move", "kind": "class", "target": "house_garden"}
    move["fields"] = {"parent": "house_room"}

    with pytest.raises(ProposalDocumentError, match="created earlier in the document"):
        read_document(_document(DOCUMENT["operations"][1], move), repo)


def _class(seq, identifier, distinguish_from=None):
    fields = {"identifier": identifier, "scheme": "house_kinds", "title": identifier}
    if distinguish_from is not None:
        fields["distinguish_from"] = distinguish_from
    return {"seq": seq, "op": "create", "kind": "class", "fields": fields}


SIBLINGS = (
    _class(1, "house_shed"),
    _class(2, "house_barn", [{"class": "house_shed", "when": "it holds tools"}]),
    {
        "seq": 3,
        "op": "update",
        "kind": "class",
        "target": "house_shed",
        "fields": {"distinguish_from": [{"class": "house_barn", "when": "it holds animals"}]},
    },
)


def test_two_new_classes_name_each_other_and_export_by_identifier(house, repo):  # noqa: F811
    """#1989: create, create naming the first, update the first naming the second."""
    proposal = _apply_all(house, _document(*SIBLINGS), repo)

    assert {o.status for o in proposal.operations} == {OperationStatus.APPLIED}
    shed = repo.get_by_identifier("house_shed")
    barn = repo.get_by_identifier("house_barn")
    assert shed.distinguish_from == [{"class_id": barn.id, "when": "it holds animals"}]
    assert barn.distinguish_from == [{"class_id": shed.id, "when": "it holds tools"}]

    exported = export_document(proposal, repo, house.decisions_of(proposal.id))

    assert exported["skipped"] == []
    by_seq = _by_seq(exported)
    assert by_seq[2]["fields"]["distinguish_from"] == [
        {"class": "house_shed", "when": "it holds tools"}
    ]
    assert by_seq[3]["target"] == "house_shed"
    assert by_seq[3]["fields"]["distinguish_from"] == [
        {"class": "house_barn", "when": "it holds animals"}
    ]


def test_an_exported_pair_imports_again(house, repo):  # noqa: F811
    proposal = import_document(_document(*SIBLINGS), house, repo, ProposalSource.MCP)
    exported = export_document(proposal, repo, house.decisions_of(proposal.id))

    _, drafts, _ = read_document(exported, repo)

    assert [(d.op, d.target_id, d.fields) for d in drafts] == [
        (o.op, o.target_id, o.fields) for o in proposal.operations
    ]


def test_an_entry_naming_a_class_deleted_since_still_exports(house, repo):  # noqa: F811
    """A deleted class has no name: its entry says class null, the operation still exports."""
    entry = {"class": "house_room", "when": "it is indoors"}
    created = _apply_all(house, _document(_class(1, "house_yard", [entry])), repo)
    _apply_all(
        house, _document({"seq": 1, "op": "delete", "kind": "class", "target": "house_room"}), repo
    )

    exported = export_document(created, repo, house.decisions_of(created.id))

    assert exported["skipped"] == []
    assert _by_seq(exported)[1]["fields"]["distinguish_from"] == [
        {"class": None, "when": "it is indoors"}
    ]


def test_distinguish_from_names_a_class_of_the_taxonomy(house, repo):  # noqa: F811
    entry = {"class": "house_room", "when": "it is indoors"}

    _, drafts, _ = read_document(_document(_class(1, "house_yard", [entry])), repo)

    room = repo.get_by_identifier("house_room")
    assert drafts[0].fields["distinguish_from"] == [{"class_id": room.id, "when": "it is indoors"}]


@pytest.mark.parametrize(
    "entries, message",
    [
        ([{"class": "house_nowhere", "when": "never"}], "'house_nowhere' is no class"),
        ([{"class_id": "house_room", "when": "x"}], 'list of {"class", "when"}'),
        ({"class": "house_room"}, 'list of {"class", "when"}'),
    ],
)
def test_distinguish_from_entries_are_checked(house, repo, entries, message):  # noqa: F811
    with pytest.raises(ProposalDocumentError, match=message):
        read_document(_document(_class(1, "house_yard", entries)), repo)


def test_an_update_of_a_new_class_changes_only_distinguish_from(house, repo):  # noqa: F811
    update = {"seq": 2, "op": "update", "kind": "class", "target": "house_shed"}
    update["fields"] = {"title": "Shed"}

    with pytest.raises(ProposalValidationError):
        import_document(_document(SIBLINGS[0], update), house, repo, ProposalSource.MCP)


def test_cardinality_is_checked_like_any_field(house, repo):  # noqa: F811
    move = {
        "seq": 1,
        "op": "move",
        "kind": "property",
        "target": "house_activity_is_a_activity",
        "fields": {"cardinality": {"max_per_source": 1}},
    }

    with pytest.raises(ProposalDocumentError, match="unknown field cardinality.max_per_source"):
        read_document(_document(move), repo)


# ---------------------------------------------------------------- REST routes


@pytest.fixture()
def client(house, repo, mappings):  # noqa: F811
    app = FastAPI()
    app.include_router(proposals_router)
    app.state.proposal_service = house
    app.state.ontology_repo = repo
    app.state.mapping_repo = mappings
    return TestClient(app)


def test_the_routes_import_and_export_a_document(client, house, repo, mappings):  # noqa: F811
    document = copy.deepcopy(DOCUMENT)
    created = client.post("/api/proposals/document", json=document, params={"source": "mcp"})
    assert created.status_code == 201, created.text
    proposal_id = created.json()["id"]
    assert created.json()["source"] == "mcp"

    exported = client.get(f"/api/proposals/{proposal_id}/document")

    assert exported.status_code == 200
    assert exported.json() == export_document(
        house.get(proposal_id), repo, house.decisions_of(proposal_id), mappings
    )
    assert [o["target"] for o in exported.json()["operations"] if "target" in o] == [
        o["target"] for o in document["operations"] if "target" in o
    ]


def test_the_import_route_dry_runs_and_lists_problems(client, house):  # noqa: F811
    before = len(house.list_proposals())
    dry = client.post(
        "/api/proposals/document", json=copy.deepcopy(DOCUMENT), params={"dry_run": True}
    )
    assert dry.status_code == 200, dry.text
    assert len(house.list_proposals()) == before

    document = copy.deepcopy(DOCUMENT)
    document["operations"][4]["target"] = "house_nothing"
    refused = client.post("/api/proposals/document", json=document)

    assert refused.status_code == 422
    errors = refused.json()["detail"]["errors"]
    assert [e["code"] for e in errors] == ["invalid_document"]
    assert "house_nothing" in errors[0]["message"]


def test_the_import_route_refuses_bundle_as_source(client):
    refused = client.post(
        "/api/proposals/document", json=copy.deepcopy(DOCUMENT), params={"source": "bundle"}
    )

    assert refused.status_code == 422


def test_the_export_route_404s_an_unknown_proposal(client):
    assert client.get("/api/proposals/nothing/document").status_code == 404


# ---------------------------------------------------------------- chat (MCP) tools


def _tool(house, repo, mappings, name):  # noqa: F811
    tools = {t.name: t for t in build_interchange_tools(house, repo, ProposalSource.MCP, mappings)}
    return tools[name]


def _payload(outcome):
    return json.loads(outcome.content.split("\n\nPages in Context Studio:\n")[0])


def test_the_chat_tools_submit_a_document_and_read_it_back(house, repo, mappings):  # noqa: F811
    submitted = _tool(house, repo, mappings, "submit_proposal_document").run(
        {"document": copy.deepcopy(DOCUMENT)}
    )
    stored = _payload(submitted)
    assert stored["stored"] is True, submitted.content
    proposal = house.get(stored["id"])
    assert proposal.source is ProposalSource.MCP

    read = _tool(house, repo, mappings, "get_proposal_document").run({"proposal_id": proposal.id})

    assert _payload(read) == export_document(
        proposal, repo, house.decisions_of(proposal.id), mappings
    )


def test_the_submit_tool_lists_every_problem(house, repo, mappings):  # noqa: F811
    document = copy.deepcopy(DOCUMENT)
    document["operations"][4]["target"] = "house_nothing"
    document["operations"][3]["fields"]["range"] = "house_cellar"

    outcome = _tool(house, repo, mappings, "submit_proposal_document").run({"document": document})

    payload = _payload(outcome)
    assert payload["stored"] is False and len(payload["problems"]) == 2
    assert "submit_proposal_document" in payload["next"]
    assert outcome.summary.startswith("Document not proposed")


# ---------------------------------------------------------------- mappings (#1871's fixes)

C4_BUNDLE = Path(__file__).parent.parent / "fixtures" / "bundles" / "c4.bundle.json"

MAPPING_DOCUMENT = {
    "format": "context-studio-proposal",
    "version": 1,
    "taxonomy": "house",
    "title": "Read houses as C4",
    "operations": [
        {
            "seq": 1,
            "op": "create",
            "kind": "mapping",
            "fields": {"identifier": "house_c4", "title": "House as C4", "target": "c4"},
        },
        {
            "seq": 2,
            "op": "create",
            "kind": "mapping_rule",
            "fields": {
                "mapping": "house_c4",
                "kind": "element",
                "params": {"source_class": "house_room", "target_class": "c4:c4_container"},
            },
        },
        {
            "seq": 3,
            "op": "create",
            "kind": "mapping_rule",
            "fields": {
                "mapping": "house_c4",
                "kind": "element",
                "identifier": "places",
                "params": {"source_class": "house_place", "target_class": "c4:c4_software_system"},
            },
        },
    ],
}


@pytest.fixture()
def mapped(house, importer, repo, mappings):  # noqa: F811
    load_bundle(importer, read_bundle(C4_BUNDLE))
    proposal = import_document(
        copy.deepcopy(MAPPING_DOCUMENT),
        house,
        repo,
        ProposalSource.MCP,
        mappings=mappings,
    )
    house.apply(proposal.id, [o.id for o in proposal.operations])
    return house.get(proposal.id)


def test_mapping_operations_round_trip_by_name(mapped, house, repo, mappings):  # noqa: F811
    assert all(o.status is OperationStatus.APPLIED for o in mapped.operations)

    exported = export_document(mapped, repo, house.decisions_of(mapped.id), mappings)

    assert exported["skipped"] == []
    entries = _by_seq(exported)
    for original in MAPPING_DOCUMENT["operations"]:
        assert entries[original["seq"]]["fields"][
            "params" if original["kind"] == "mapping_rule" else "target"
        ] == (original["fields"]["params" if original["kind"] == "mapping_rule" else "target"])
    assert entries[2]["fields"]["mapping"] == "house_c4"
    assert [entries[s]["decision"]["result"] for s in (1, 2, 3)] == [
        "house_c4",
        "house_c4/element#1",
        "house_c4/places",
    ]


def test_a_rule_fix_names_rules_either_way(mapped, house, repo, mappings):  # noqa: F811
    fix = {
        "format": "context-studio-proposal",
        "version": 1,
        "taxonomy": "house",
        "title": "Fix the rules",
        "operations": [
            {
                "seq": 1,
                "op": "update",
                "kind": "mapping_rule",
                "target": "house_c4/element#1",
                "fields": {
                    "params": {"source_class": "house_room", "target_class": "c4:c4_component"}
                },
            },
            {"seq": 2, "op": "delete", "kind": "mapping_rule", "target": "house_c4/places"},
        ],
    }
    proposal = import_document(
        copy.deepcopy(fix), house, repo, ProposalSource.MCP, mappings=mappings
    )
    house.apply(proposal.id, [o.id for o in proposal.operations])

    exported = export_document(
        house.get(proposal.id), repo, house.decisions_of(proposal.id), mappings
    )

    entries = _by_seq(exported)
    assert exported["skipped"] == []
    assert [entries[s]["target"] for s in (1, 2)] == ["house_c4/element#1", "house_c4/places"]
    assert entries[1]["fields"] == fix["operations"][0]["fields"]
    assert all(entries[s]["decision"]["status"] == "applied" for s in (1, 2))


def test_a_rule_naming_a_missing_target(house, importer, repo, mappings):  # noqa: F811
    load_bundle(importer, read_bundle(C4_BUNDLE))
    document = copy.deepcopy(MAPPING_DOCUMENT)
    document["operations"][1]["fields"]["params"]["target_class"] = "c4:c4_nothing"

    with pytest.raises(ProposalDocumentError, match="c4:c4_nothing"):
        read_document(document, repo, mappings)


def test_mapping_operations_need_the_mapping_repository(house, repo):  # noqa: F811
    with pytest.raises(ProposalDocumentError, match="no mappings"):
        read_document(copy.deepcopy(MAPPING_DOCUMENT), repo)
