"""
Unit tests for the cross-context rule in scripts/check_domain_imports.py (#1633).
"""

import ast
import os
import subprocess
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest

from scripts.check_domain_imports import (
    DEFERRED_IMPORTS,
    CrossContextChecker,
    check_domain_imports,
    find_deferred_import_violations,
)

CONTEXTS = {"pipelines", "versioning", "ontology", "extraction", "interchange"}


def violations(source: str, own_context: str = "pipelines") -> list[str]:
    checker = CrossContextChecker(own_context, CONTEXTS)
    checker.visit(ast.parse(source))
    return [message for _, message in checker.violations]


class TestAllowed:
    @pytest.mark.parametrize(
        "source",
        [
            "from domain.versioning.proposals import OperationDraft",
            "from domain.versioning.ports import ChangeProposalRepository",
            "from domain.versioning.exceptions import ProposalNotFoundError",
            # The service class itself, received through the constructor
            "from domain.versioning.proposal_service import ProposalService\n"
            "def run(service: ProposalService):\n    return service.get('p')",
            # A context's own service and private names are its own business
            "from domain.pipelines._internal import _helper\n"
            "from domain.pipelines.thing_service import ThingService\nThingService()",
        ],
    )
    def test_passes(self, source):
        assert violations(source) == []


class TestRefused:
    def test_a_value_object_through_the_service_module(self):
        found = violations("from domain.versioning.proposal_service import OperationDraft")

        assert len(found) == 1
        assert "OperationDraft" in found[0]

    def test_a_private_name(self):
        found = violations("from domain.versioning.proposals import _reason")

        assert found == ["from domain.versioning.proposals import _reason: a private name"]

    def test_a_private_module(self):
        assert violations("from domain.ontology._cache import thing")
        assert violations("import domain.ontology._cache")

    def test_constructing_another_contexts_service(self):
        found = violations(
            "from domain.versioning.proposal_service import ProposalService\n"
            "service = ProposalService(repo)"
        )

        assert len(found) == 1
        assert "constructs another context's service" in found[0]

    def test_constructing_it_through_its_module(self):
        found = violations("from domain.ontology import services\nservices.OntologyService(repo)")

        assert len(found) == 1


class TestServicesModules:
    """services.py is a service module too, the form most contexts use (review of #1693)."""

    def test_a_function_through_a_services_module_is_refused(self):
        found = violations(
            "from domain.interchange.services import set_batch_run_context",
            own_context="extraction",
        )

        assert len(found) == 1
        assert "set_batch_run_context" in found[0]

    def test_a_constant_through_a_services_module_is_refused(self):
        assert violations("from domain.ontology.services import STRUCTURE_FIELDS")

    def test_the_service_class_from_a_services_module_is_allowed(self):
        assert violations("from domain.ontology.services import OntologyService") == []

    def test_the_known_exception_is_allowed_only_where_it_is_known(self):
        source = (
            "from domain.interchange.services import"
            " get_current_batch_run_id, set_batch_run_context"
        )
        assert violations(source, own_context="versioning") == []
        assert len(violations(source, own_context="pipelines")) == 2


class TestAliasedImports:
    def test_constructing_a_service_through_an_aliased_module_is_refused(self):
        found = violations(
            "import domain.versioning.proposal_service as ps\nps.ProposalService(repo)"
        )

        assert len(found) == 1 and "constructs" in found[0]

    def test_constructing_a_service_through_its_dotted_path_is_refused(self):
        found = violations(
            "import domain.ontology.services\ndomain.ontology.services.OntologyService(repo)"
        )

        assert len(found) == 1 and "constructs" in found[0]


def test_the_domain_layer_keeps_the_rule(capsys):
    """The real domain/ passes both checks."""
    assert check_domain_imports() == 0


SERVER_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


def deferred(source: str, path: str = "adapters/thing.py", allowed=None) -> list[str]:
    return [m for _, m in find_deferred_import_violations(ast.parse(source), path, allowed)]


class TestDeferredImports:
    def test_a_top_level_import_is_not_a_deferral(self):
        assert deferred("import spacy\n\ndef run():\n    return spacy.load('x')") == []

    def test_an_unlisted_import_in_a_function_is_refused(self):
        assert deferred("def run():\n    import spacy\n") == ["spacy"]

    def test_a_from_import_in_a_method_is_refused(self):
        source = "class A:\n    async def run(self):\n        from sklearn.cluster import DBSCAN\n"
        assert deferred(source) == ["sklearn.cluster"]

    def test_a_listed_import_is_allowed_only_in_its_own_file(self):
        allowed = {"adapters/thing.py": frozenset({"spacy"})}
        source = "def run():\n    import spacy\n"

        assert deferred(source, "adapters/thing.py", allowed) == []
        assert deferred(source, "adapters/other.py", allowed) == ["spacy"]

    def test_a_listed_file_does_not_allow_another_module(self):
        allowed = {"adapters/thing.py": frozenset({"spacy"})}

        assert deferred("def run():\n    import openai\n", allowed=allowed) == ["openai"]

    def test_the_list_stays_short(self):
        """A new deferral is a decision: raise this number on purpose, with CLAUDE.md."""
        assert sum(len(modules) for modules in DEFERRED_IMPORTS.values()) <= 25
        assert all(path.startswith("adapters/") for path in DEFERRED_IMPORTS)

    def test_the_app_code_keeps_the_rule(self, capsys):
        assert check_domain_imports() == 0


def test_importing_the_app_does_not_load_the_heavy_libraries():
    """The deferred packages stay off the start-up path (#1721)."""
    heavy = ["spacy", "sklearn", "openai", "anthropic", "trafilatura", "pypdf"]
    code = (
        f"import sys; sys.path.insert(0, {SERVER_ROOT!r})\n"
        "import app\n"
        f"loaded = [m for m in {heavy!r} if m in sys.modules]\n"
        "print(','.join(loaded))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=SERVER_ROOT, capture_output=True, text=True, timeout=120
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == ""
