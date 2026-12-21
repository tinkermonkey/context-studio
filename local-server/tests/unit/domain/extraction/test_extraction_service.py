"""
Unit tests for ExtractionService.

Tests recognition of individuals against the graph, property-definition
stamping, triple building and the relate stage's configured prompt.
"""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from domain.extraction.exceptions import ExtractionError
from domain.extraction.services import ExtractionService
from domain.pipelines.stage_prompts import StagePrompt


class FakeOntologyRepository:
    """Fake ontology repository for testing."""

    def get_by_semantic_similarity(self, embedding, limit=5):
        return []


class FakeEmbeddingService:
    """Fake embedding service for testing."""

    def embed(self, text):
        return [0.0] * 384  # Dummy embedding


class FakeLLMProvider:
    """Fake LLM provider for testing."""

    def complete(self, system_prompt, user_prompt, model, **kwargs):
        from domain.pipelines.ports import LLMResponse

        # Simple response for testing
        return LLMResponse(
            content='[{"label": "Apple", "type": "ORG", "confidence": 0.9}]',
            tokens_in=10,
            tokens_out=20,
            duration_ms=100.0,
            finish_reason="stop",
            model=model,
        )

    def is_model_available(self, model):
        return True

    def list_available_models(self):
        return ["gpt-4"]


class _Ontology:
    id = "onto-1"
    title = "Test Ontology"


class TestRecognition:
    """
    Recognition logic (#1142): resolve extracted mentions to existing individuals.
    Precision-first — the tests lock exact-label, conservative vector acceptance,
    class scoping, the ambiguity/acronym guards (false-merge control), reference
    rewriting, and the index=None no-op. All infra-free (fake index + repo).
    """

    CLASS_SW = "cls-systemsoftware"
    CLASS_DB = "cls-datastore"
    _VEC = {
        "Kubernetes": [1.0, 0.0, 0.0],
        "K8s": [0.98, 0.02, 0.0],  # ~1.0 cos to Kubernetes
        "Nextflow": [0.0, 1.0, 0.0],  # orthogonal
        "Container Orchestrator": [0.6, 0.8, 0.0],  # ~0.6 cos -> below threshold
        "borderline": [
            0.93,
            0.3676,
            0.0,
        ],  # ~0.93 cos: passes long bar, fails acronym bar
        "Docker Swarm": [
            0.97,
            0.243,
            0.0,
        ],  # ~0.97 cos -> close to Kubernetes (ambiguity)
    }

    def _service(self, index):
        from domain.extraction.services import ExtractionService

        return ExtractionService(
            ontology_repo=_RecogRepo(),
            embedding_service=_RecogEmbedding(self._VEC),
            llm=Mock(),
            individual_index=index,
        )

    def _index_with_kubernetes(self):
        from tests.fakes.fake_individual_vector_index import FakeIndividualVectorIndex

        idx = FakeIndividualVectorIndex(self._VEC)
        idx.add("kube-id", "Kubernetes", [self.CLASS_SW])
        return idx

    def _typing_triple(self, mention, class_ref="technology.systemsoftware"):
        return {
            "subject": {"kind": "individual", "id": None, "label": mention},
            "predicate": {"label": "is_a"},
            "object": {"kind": "class", "label": class_ref},
        }

    def test_no_op_without_an_index(self):
        service = self._service(index=None)
        triples = [self._typing_triple("K8s")]
        out = service._recognize_individuals(triples, _Ontology())
        assert out[0]["subject"]["label"] == "K8s"
        assert out[0]["subject"]["id"] is None

    def test_exact_label_resolves_and_adopts_canonical_title(self):
        service = self._service(self._index_with_kubernetes())
        triples = [self._typing_triple("kubernetes")]  # case variant
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["label"] == "Kubernetes"
        assert triples[0]["subject"]["id"] == "kube-id"

    def test_vector_match_resolves_a_variant(self):
        service = self._service(self._index_with_kubernetes())
        triples = [self._typing_triple("K8s")]
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["label"] == "Kubernetes"
        assert triples[0]["subject"]["id"] == "kube-id"

    def test_below_threshold_stays_a_new_node(self):
        service = self._service(self._index_with_kubernetes())
        triples = [self._typing_triple("Container Orchestrator")]
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["label"] == "Container Orchestrator"
        assert triples[0]["subject"]["id"] is None

    def test_ambiguity_margin_refuses_to_guess(self):
        # Two existing individuals both very close to the query -> refuse (false-merge guard).
        idx = self._index_with_kubernetes()
        idx.add("swarm-id", "Docker Swarm", [self.CLASS_SW])
        service = self._service(idx)
        triples = [self._typing_triple("K8s")]
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["id"] is None  # ambiguous -> new node

    def test_acronym_guard_applies_a_stricter_bar_to_short_mentions(self):
        # "borderline" ~0.93: a long mention would resolve, but rename it to a
        # short surface so the acronym bar (0.95) rejects it.
        service = self._service(self._index_with_kubernetes())
        t = self._typing_triple("xyz")  # len 3 < recog_min_len
        # map the short surface to the borderline vector
        service._embedding_service = _RecogEmbedding({**self._VEC, "xyz": self._VEC["borderline"]})
        service._recognize_individuals([t], _Ontology())
        assert t["subject"]["id"] is None

    def test_class_scoping_prevents_cross_class_resolution(self):
        service = self._service(self._index_with_kubernetes())
        # same mention but typed to the Data Store class -> Kubernetes (SW class) excluded
        triples = [self._typing_triple("K8s", class_ref="application.dataobject")]
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["id"] is None

    def test_empty_graph_is_a_no_op(self):
        # The scored tournament situation: an index is wired but the graph has no
        # prior individuals, so recognition resolves nothing and rewrites nothing
        # -> output identical to recognition off (non-regression guarantee).
        from tests.fakes.fake_individual_vector_index import FakeIndividualVectorIndex

        service = self._service(FakeIndividualVectorIndex(self._VEC))  # empty index
        triples = [self._typing_triple("K8s")]
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["label"] == "K8s"
        assert triples[0]["subject"]["id"] is None

    def test_resolution_rewrites_relationship_object_references_too(self):
        service = self._service(self._index_with_kubernetes())
        triples = [
            self._typing_triple("K8s"),
            {
                "subject": {"kind": "individual", "id": None, "label": "Nextflow"},
                "predicate": {"label": "runs on"},
                "object": {"kind": "individual", "id": None, "label": "K8s"},
            },
        ]
        service._recognize_individuals(triples, _Ontology())
        assert triples[1]["object"]["label"] == "Kubernetes"
        assert triples[1]["object"]["id"] == "kube-id"

    # --- near misses (#1552): reported, never change the decision -------------

    def test_close_but_below_threshold_is_a_near_match(self):
        service = self._service(self._index_with_kubernetes())
        # ~0.85 cos to Kubernetes: under the 0.90 bar, inside the 0.10 band
        service._embedding_service = _RecogEmbedding(
            {**self._VEC, "Kube Engine": [0.85, 0.5268, 0.0]}
        )
        triples = [self._typing_triple("Kube Engine")]
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["id"] is None
        assert triples[0]["near_matches"] == [
            {"entity_id": "kube-id", "label": "Kubernetes", "similarity": 0.85}
        ]

    def test_far_below_threshold_has_no_near_matches(self):
        service = self._service(self._index_with_kubernetes())
        triples = [self._typing_triple("Container Orchestrator")]
        service._recognize_individuals(triples, _Ontology())
        assert "near_matches" not in triples[0]

    def test_ambiguous_candidates_are_near_matches(self):
        idx = self._index_with_kubernetes()
        idx.add("swarm-id", "Docker Swarm", [self.CLASS_SW])
        service = self._service(idx)
        triples = [self._typing_triple("K8s")]
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["id"] is None  # still refused
        assert [m["entity_id"] for m in triples[0]["near_matches"]] == ["kube-id", "swarm-id"]

    def test_short_mention_under_the_acronym_bar_is_a_near_match(self):
        service = self._service(self._index_with_kubernetes())
        service._embedding_service = _RecogEmbedding({**self._VEC, "xyz": self._VEC["borderline"]})
        t = self._typing_triple("xyz")
        service._recognize_individuals([t], _Ontology())
        assert t["subject"]["id"] is None
        assert [m["entity_id"] for m in t["near_matches"]] == ["kube-id"]

    def test_resolved_mention_has_no_near_matches(self):
        service = self._service(self._index_with_kubernetes())
        triples = [self._typing_triple("K8s")]
        service._recognize_individuals(triples, _Ontology())
        assert triples[0]["subject"]["id"] == "kube-id"
        assert "near_matches" not in triples[0]

    def test_near_matches_ride_only_on_the_searched_class(self):
        # The mention is searched in its first typing triple's class (System
        # Software); its typing as a Data Object gets no System Software near misses
        idx = self._index_with_kubernetes()
        idx.add("swarm-id", "Docker Swarm", [self.CLASS_SW])
        service = self._service(idx)
        triples = [
            self._typing_triple("K8s"),
            self._typing_triple("K8s", class_ref="application.dataobject"),
        ]
        service._recognize_individuals(triples, _Ontology())
        assert "near_matches" in triples[0]
        assert "near_matches" not in triples[1]

    def test_near_matches_ride_only_on_typing_triples(self):
        idx = self._index_with_kubernetes()
        idx.add("swarm-id", "Docker Swarm", [self.CLASS_SW])
        service = self._service(idx)
        relation = {
            "subject": {"kind": "individual", "id": None, "label": "K8s"},
            "predicate": {"label": "runs"},
            "object": {"kind": "individual", "id": None, "label": "Nextflow"},
        }
        triples = [self._typing_triple("K8s"), relation]
        service._recognize_individuals(triples, _Ontology())
        assert "near_matches" in triples[0]
        assert "near_matches" not in triples[1]


class _RecogEmbedding:
    def __init__(self, vectors):
        self._vectors = vectors

    def embed(self, text):
        return self._vectors.get(text, [0.0, 0.0, 0.0])

    def embed_batch(self, texts):
        return [self.embed(t) for t in texts]


class _RecogRepo:
    """Minimal ontology repo exposing the two classes recognition scopes against."""

    def list_concept_schemes(self, taxonomy_id, limit=None):
        return [type("S", (), {"id": "scheme-1"})()]

    def list_classes(self, concept_scheme_id, limit=None):
        from domain.ontology.entities import Class
        from domain.ontology.value_objects import ExternalReference

        return [
            Class(
                id=TestRecognition.CLASS_SW,
                concept_scheme_id="scheme-1",
                taxonomy_id="onto-1",
                title="System Software",
                external_references=[
                    ExternalReference(
                        source="dr",
                        identifier="technology.systemsoftware",
                        uri=None,
                        metadata={},
                    )
                ],
            ),
            Class(
                id=TestRecognition.CLASS_DB,
                concept_scheme_id="scheme-1",
                taxonomy_id="onto-1",
                title="Data Object",
                external_references=[
                    ExternalReference(
                        source="dr",
                        identifier="application.dataobject",
                        uri=None,
                        metadata={},
                    )
                ],
            ),
        ]


class TestStampPropertyDefinitions:
    """Test the _stamp_property_definitions method of the relate stage."""

    QUALITY_CLASS_ID = "quality-class-id"
    PROPERTY_DEF_ID = "prop-def-id"
    OUTCOME_CLASS_ID = "outcome-class-id"

    @pytest.fixture
    def ontology_with_classes_and_properties(self):
        """Create a mock ontology with classes and property definitions."""
        from domain.ontology.entities import Class, PropertyDefinition
        from domain.ontology.value_objects import ExternalReference

        quality_class = Class(
            id=self.QUALITY_CLASS_ID,
            concept_scheme_id="scheme-1",
            taxonomy_id="onto-1",
            title="Quality Attribute",
            identifier="quality",
            external_references=[
                ExternalReference(
                    source="dr", identifier="quality.attribute", uri=None, metadata={}
                )
            ],
        )

        outcome_class = Class(
            id=self.OUTCOME_CLASS_ID,
            concept_scheme_id="scheme-1",
            taxonomy_id="onto-1",
            title="Outcome",
            identifier="outcome",
            external_references=[
                ExternalReference(source="dr", identifier="quality.outcome", uri=None, metadata={})
            ],
        )

        improves_property = PropertyDefinition(
            id=self.PROPERTY_DEF_ID,
            identifier="improves",
            title="improves",
            canonical_predicate="improves",
            ontology_mapping=None,
            domain_class_id=None,
            range_class_id=self.QUALITY_CLASS_ID,
            external_references=[],
        )

        produces_property = PropertyDefinition(
            id="prop-produces-id",
            identifier="produces",
            title="produces",
            canonical_predicate="produces",
            ontology_mapping=None,
            domain_class_id=None,
            range_class_id=self.OUTCOME_CLASS_ID,
            external_references=[],
        )

        no_range_property = PropertyDefinition(
            id="prop-no-range-id",
            identifier="relates",
            title="relates",
            canonical_predicate="relates",
            ontology_mapping=None,
            domain_class_id=None,
            range_class_id=None,
            external_references=[],
        )

        ontology = Mock()
        ontology.id = "onto-1"

        return {
            "ontology": ontology,
            "quality_class": quality_class,
            "outcome_class": outcome_class,
            "improves_property": improves_property,
            "produces_property": produces_property,
            "no_range_property": no_range_property,
        }

    @pytest.fixture
    def extraction_service_for_typing(self, ontology_with_classes_and_properties):
        """Create an ExtractionService configured for property-definition stamping tests."""
        ontology_repo = Mock()
        embedding_service = Mock()
        llm = Mock()

        ontology_data = ontology_with_classes_and_properties

        def mock_list_property_definitions(limit=None, taxonomy_id=None):
            if taxonomy_id is not None:
                return []  # none has a predicate in a taxonomy's catalog
            return [
                ontology_data["improves_property"],
                ontology_data["produces_property"],
                ontology_data["no_range_property"],
            ]

        ontology_repo.list_property_definitions = mock_list_property_definitions

        def mock_list_concept_schemes(taxonomy_id=None, limit=None):
            scheme = Mock()
            scheme.id = "scheme-1"
            return [scheme]

        def mock_list_classes(concept_scheme_id=None, limit=None):
            return [
                ontology_data["quality_class"],
                ontology_data["outcome_class"],
            ]

        ontology_repo.list_concept_schemes = mock_list_concept_schemes
        ontology_repo.list_classes = mock_list_classes

        service = ExtractionService(
            ontology_repo=ontology_repo,
            embedding_service=embedding_service,
            llm=llm,
        )

        return {
            "service": service,
            "ontology": ontology_data["ontology"],
            "ontology_repo": ontology_repo,
            "quality_class": ontology_data["quality_class"],
            "outcome_class": ontology_data["outcome_class"],
        }

    def test_property_definition_id_stamped(self, extraction_service_for_typing):
        """Test that property_definition_id is stamped on all relationship triples."""
        service = extraction_service_for_typing["service"]
        ontology = extraction_service_for_typing["ontology"]

        typing_triples = []
        relationship_triples = [
            {
                "subject": {"kind": "individual", "label": "System"},
                "predicate": {"property_definition_id": None, "label": "improves"},
                "object": {"kind": "individual", "label": "performance"},
                "confidence": 0.9,
                "provenance": "test",
            },
            {
                "subject": {"kind": "individual", "label": "Module"},
                "predicate": {"property_definition_id": None, "label": "produces"},
                "object": {"kind": "individual", "label": "result"},
                "confidence": 0.9,
                "provenance": "test",
            },
        ]

        result_triples, warnings = service._stamp_property_definitions(
            relationship_triples, typing_triples, ontology
        )

        assert warnings == []
        assert len(result_triples) == 2
        improves_triple = next(t for t in result_triples if t["predicate"]["label"] == "improves")
        produces_triple = next(t for t in result_triples if t["predicate"]["label"] == "produces")

        assert improves_triple["predicate"]["property_definition_id"] == self.PROPERTY_DEF_ID
        assert produces_triple["predicate"]["property_definition_id"] == "prop-produces-id"

    def test_predicate_not_found(self, extraction_service_for_typing, caplog):
        """Test that a predicate that doesn't resolve is logged at INFO and left unstamped."""
        service = extraction_service_for_typing["service"]
        ontology = extraction_service_for_typing["ontology"]

        typing_triples = []
        relationship_triples = [
            {
                "subject": {"kind": "individual", "label": "Item"},
                "predicate": {"property_definition_id": None, "label": "unknown_verb"},
                "object": {"kind": "individual", "label": "something"},
                "confidence": 0.9,
                "provenance": "test",
            }
        ]

        with caplog.at_level("INFO"):
            result_triples, warnings = service._stamp_property_definitions(
                relationship_triples, typing_triples, ontology
            )

        assert len(result_triples) == 1
        assert not result_triples[0]["predicate"].get("property_definition_id")
        assert "PropertyDefinition not found" in caplog.text
        assert "unknown_verb" in caplog.text

    def test_empty_relationship_triples_returns_empty(self, extraction_service_for_typing):
        """Test that empty relationship triples returns empty."""
        service = extraction_service_for_typing["service"]
        ontology = extraction_service_for_typing["ontology"]

        result_triples, warnings = service._stamp_property_definitions([], [], ontology)
        assert result_triples == []
        assert warnings == []

    def test_no_ontology_id_returns_unchanged(self, extraction_service_for_typing):
        """Test that ontology without id returns relationship_triples unchanged and adds warning."""
        service = extraction_service_for_typing["service"]
        ontology = Mock()
        ontology.id = None

        relationship_triples = [
            {
                "subject": {"kind": "individual", "label": "Test"},
                "predicate": {"property_definition_id": None, "label": "improves"},
                "object": {"kind": "individual", "label": "readability"},
                "confidence": 0.85,
                "provenance": "test",
            }
        ]

        result_triples, warnings = service._stamp_property_definitions(
            relationship_triples, [], ontology
        )
        assert result_triples == relationship_triples
        assert len(warnings) == 1
        assert "ontology.id is falsy" in warnings[0]

    def test_database_access_failure_raises_extraction_error(
        self, extraction_service_for_typing, caplog
    ):
        """Test that database access failures raise ExtractionError instead of silently losing data.

        When property_definition_index fails, we raise ExtractionError with the underlying
        cause chained. This makes the error explicit to the caller, preventing silent data loss.
        """
        import logging

        service = extraction_service_for_typing["service"]
        ontology = extraction_service_for_typing["ontology"]
        ontology_repo = extraction_service_for_typing["ontology_repo"]

        # Configure mock to raise exception on list_property_definitions
        ontology_repo.list_property_definitions = Mock(
            side_effect=RuntimeError("transient SQLite error")
        )

        typing_triples = []
        relationship_triples = [
            {
                "subject": {"kind": "individual", "label": "System"},
                "predicate": {"property_definition_id": None, "label": "improves"},
                "object": {"kind": "individual", "label": "performance"},
                "confidence": 0.9,
                "provenance": "test",
            },
            {
                "subject": {"kind": "individual", "label": "Module"},
                "predicate": {"property_definition_id": None, "label": "produces"},
                "object": {"kind": "individual", "label": "result"},
                "confidence": 0.9,
                "provenance": "test",
            },
        ]

        # Expect ExtractionError to be raised with underlying RuntimeError chained
        with pytest.raises(ExtractionError, match="Property-definition stamping failed"):
            with caplog.at_level(logging.ERROR):
                service._stamp_property_definitions(relationship_triples, typing_triples, ontology)

        # Assert error is logged with context
        assert any(
            "Property-definition stamping failed" in record.message
            for record in caplog.records
            if record.levelname == "ERROR"
        )
        assert "Property-definition stamping failed" in caplog.text
        assert "transient SQLite error" in caplog.text

    def test_programming_error_wrapped_in_extraction_error(self, extraction_service_for_typing):
        """Test that programming errors are wrapped in ExtractionError to signal critical failure.

        Even coding errors that would normally be re-raised are now wrapped in ExtractionError
        to make it explicit to the caller that the extraction cannot continue and data loss
        will result if not handled properly.
        """
        service = extraction_service_for_typing["service"]
        ontology = extraction_service_for_typing["ontology"]
        ontology_repo = extraction_service_for_typing["ontology_repo"]

        # Configure mock to raise TypeError (a programming error, not a database error)
        ontology_repo.list_property_definitions = Mock(
            side_effect=TypeError("unexpected type error")
        )

        typing_triples = []
        relationship_triples = [
            {
                "subject": {"kind": "individual", "label": "System"},
                "predicate": {"property_definition_id": None, "label": "improves"},
                "object": {"kind": "individual", "label": "performance"},
                "confidence": 0.9,
                "provenance": "test",
            }
        ]

        # All errors, including programming errors, are wrapped in ExtractionError
        with pytest.raises(ExtractionError, match="Property-definition stamping failed"):
            service._stamp_property_definitions(relationship_triples, typing_triples, ontology)


class TestBuildTripleFromLLMOutput:
    """
    Tests for _build_triple_from_llm_output method.

    This method is the primary integration point where resolve_span() is called
    with real LLM provenance data. Tests cover the three distinct output branches:
    1. Fully-resolved spans (both start and end positions)
    2. Fuzzy-matched spans (no positions, quote preserved)
    3. Fully-null spans (no positions, no quote)
    """

    @pytest.fixture
    def service(self):
        """Create a minimal ExtractionService for testing."""
        return ExtractionService(
            ontology_repo=FakeOntologyRepository(),
            embedding_service=FakeEmbeddingService(),
            llm=FakeLLMProvider(),
        )

    def test_build_triple_fully_resolved_span(self, service):
        """Fully-resolved span (exact match with positions) branch."""
        triple_data = {
            "subject": {
                "kind": "individual",
                "id": "john_doe",
                "label": "John Doe",
                "class_id": "Researcher",
            },
            "predicate": {"label": "published", "property_definition_id": None},
            "object": {
                "kind": "individual",
                "id": "paper_123",
                "label": "Byzantine Fault Tolerance",
            },
            "confidence": 0.95,
            "provenance": {
                "text_offset_start": 0,
                "text_offset_end": 20,
                "raw": "John Doe published",
            },
        }
        text = "John Doe published a paper on Byzantine Fault Tolerance"
        ontology_id = "test_ontology"

        triple, warnings = service._build_triple_from_llm_output(triple_data, text, ontology_id)

        # Verify triple structure
        assert triple["subject"]["label"] == "John Doe"
        assert triple["predicate"]["label"] == "published"
        assert triple["object"]["label"] == "Byzantine Fault Tolerance"
        assert triple["confidence"] == 0.95

        # Verify provenance is fully resolved
        provenance = triple["provenance"]
        assert provenance.start is not None
        assert provenance.end is not None
        assert provenance.quote is not None

        # No warnings for fully resolved span
        assert len(warnings) == 0

    def test_build_triple_normalized_match_with_positions(self, service):
        """Normalized whitespace-collapsed match resolving to exact positions."""
        triple_data = {
            "subject": {
                "kind": "individual",
                "id": "alice",
                "label": "Alice",
                "class_id": "Person",
            },
            "predicate": {"label": "collaborates with", "property_definition_id": None},
            "object": {
                "kind": "individual",
                "id": "bob",
                "label": "Bob",
            },
            "confidence": 0.85,
            "provenance": {
                # Quote with slight variation (extra whitespace) that won't match exactly
                # but will match after normalization, with hint_start for fuzzy matching
                "text_offset_start": 6,  # Hints at "collaborates" location
                "text_offset_end": None,
                "raw": (
                    "collaborates  closely  with Bob"
                ),  # Extra spaces - matches only after normalization
            },
        }
        text = "Alice collaborates closely with Bob on research projects"
        ontology_id = "test_ontology"

        triple, warnings = service._build_triple_from_llm_output(triple_data, text, ontology_id)

        # Verify triple is built
        assert triple["subject"]["label"] == "Alice"
        assert triple["predicate"]["label"] == "collaborates with"
        assert triple["object"]["label"] == "Bob"

        # Verify provenance: normalized match should be found with exact positions
        provenance = triple["provenance"]
        assert provenance.quote is not None
        assert provenance.start is not None  # Normalized match provides positions
        assert provenance.end is not None

        # No warning when positions are resolved
        assert len(warnings) == 0

    def test_build_triple_fuzzy_match_quote_only_span(self, service):
        """Fuzzy-matched span with no exact positions (quote-only span)."""
        triple_data = {
            "subject": {
                "kind": "individual",
                "id": "alice",
                "label": "Alice",
                "class_id": "Person",
            },
            "predicate": {"label": "collaborates with", "property_definition_id": None},
            "object": {
                "kind": "individual",
                "id": "bob",
                "label": "Bob",
            },
            "confidence": 0.85,
            "provenance": {
                # Paraphrased quote that will fuzzy match (high similarity but not exact)
                "text_offset_start": 6,  # Hints for fuzzy match window
                "text_offset_end": None,
                "raw": "Alice collaborates with Bob",  # Close to actual text
            },
        }
        text = "Alice collaborates closely with Bob on research"
        ontology_id = "test_ontology"

        triple, warnings = service._build_triple_from_llm_output(triple_data, text, ontology_id)

        # Verify triple is built
        assert triple["subject"]["label"] == "Alice"
        assert triple["predicate"]["label"] == "collaborates with"
        assert triple["object"]["label"] == "Bob"

        # Verify provenance has quote but no positions (fuzzy match)
        provenance = triple["provenance"]
        assert provenance.quote is not None
        assert provenance.start is None and provenance.end is None

        # Should have a warning about fuzzy match
        assert len(warnings) == 1
        assert "fuzzy match only" in warnings[0].lower()

    def test_build_triple_fully_null_span_no_input(self, service):
        """Fully-null span (all None) when input quote is None/empty."""
        triple_data = {
            "subject": {
                "kind": "individual",
                "id": "charlie",
                "label": "Charlie",
                "class_id": "Person",
            },
            "predicate": {"label": "invented", "property_definition_id": None},
            "object": {
                "kind": "individual",
                "id": "invention_456",
                "label": "Quantum Computing",
            },
            "confidence": 0.92,
            "provenance": {
                # Empty raw quote (resolve_span returns fully-null for empty input)
                "text_offset_start": None,
                "text_offset_end": None,
                "raw": "",  # Empty string input
            },
        }
        text = "Charlie works on classical computing and distributed systems"
        ontology_id = "test_ontology"

        triple, warnings = service._build_triple_from_llm_output(triple_data, text, ontology_id)

        # Verify triple is still built (not dropped)
        assert triple["subject"]["label"] == "Charlie"
        assert triple["predicate"]["label"] == "invented"
        assert triple["object"]["label"] == "Quantum Computing"

        # Verify provenance is fully null (all None)
        provenance = triple["provenance"]
        assert provenance.quote is None
        assert provenance.start is None and provenance.end is None

        # Should have warning about unresolved span
        assert len(warnings) == 1
        assert "unresolved" in warnings[0].lower()
        assert "no match found" in warnings[0].lower()

    def test_build_triple_confidence_normalization(self, service):
        """Confidence values are clamped to [0.0, 1.0] range."""
        # Test over-max confidence
        triple_data_over = {
            "subject": {"kind": "individual", "id": "x", "label": "X"},
            "predicate": {"label": "test", "property_definition_id": None},
            "object": {"kind": "individual", "id": "y", "label": "Y"},
            "confidence": 2.5,  # > 1.0
            "provenance": {"text_offset_start": None, "text_offset_end": None, "raw": None},
        }
        text = "Some text"
        ontology_id = "test"

        triple_over, _ = service._build_triple_from_llm_output(triple_data_over, text, ontology_id)
        assert triple_over["confidence"] == 1.0

        # Test under-min confidence
        triple_data_under = {
            "subject": {"kind": "individual", "id": "x", "label": "X"},
            "predicate": {"label": "test", "property_definition_id": None},
            "object": {"kind": "individual", "id": "y", "label": "Y"},
            "confidence": -0.5,  # < 0.0
            "provenance": {"text_offset_start": None, "text_offset_end": None, "raw": None},
        }

        triple_under, _ = service._build_triple_from_llm_output(
            triple_data_under, text, ontology_id
        )
        assert triple_under["confidence"] == 0.0

    def test_build_triple_object_kind_discrimination(self, service):
        """Object kind determines object structure (literal vs. entity)."""
        # Test literal object
        triple_data_literal = {
            "subject": {"kind": "individual", "id": "x", "label": "X"},
            "predicate": {"label": "has_age", "property_definition_id": None},
            "object": {
                "kind": "literal",
                "value": "25",
                "datatype": "http://www.w3.org/2001/XMLSchema#integer",
            },
            "confidence": 0.9,
            "provenance": {"text_offset_start": None, "text_offset_end": None, "raw": None},
        }
        text = "Some text"
        ontology_id = "test"

        triple_lit, _ = service._build_triple_from_llm_output(
            triple_data_literal, text, ontology_id
        )
        assert triple_lit["object"]["kind"] == "literal"
        assert triple_lit["object"]["value"] == "25"
        assert triple_lit["object"]["datatype"] == "http://www.w3.org/2001/XMLSchema#integer"

        # Test entity object
        triple_data_entity = {
            "subject": {"kind": "individual", "id": "x", "label": "X"},
            "predicate": {"label": "knows", "property_definition_id": None},
            "object": {"kind": "individual", "id": "z", "label": "Z"},
            "confidence": 0.85,
            "provenance": {"text_offset_start": None, "text_offset_end": None, "raw": None},
        }

        triple_ent, _ = service._build_triple_from_llm_output(triple_data_entity, text, ontology_id)
        assert triple_ent["object"]["kind"] == "individual"
        assert triple_ent["object"]["id"] == "z"
        assert triple_ent["object"]["label"] == "Z"

    def test_build_triple_subject_class_ids_handling(self, service):
        """Subject with class_id creates class_ids array."""
        triple_data = {
            "subject": {
                "kind": "individual",
                "id": "person_1",
                "label": "Alice",
                "class_id": "Person",
            },
            "predicate": {"label": "works_for", "property_definition_id": None},
            "object": {
                "kind": "individual",
                "id": "org_1",
                "label": "TechCorp",
            },
            "confidence": 0.95,
            "provenance": {"text_offset_start": None, "text_offset_end": None, "raw": None},
        }
        text = "Alice works for TechCorp"
        ontology_id = "test"

        triple, _ = service._build_triple_from_llm_output(triple_data, text, ontology_id)

        # Verify class_ids array was created from class_id
        assert triple["subject"]["class_ids"] == ["Person"]

    def test_build_triple_subject_no_class_id_empty_array(self, service):
        """Subject without class_id creates empty class_ids array."""
        triple_data = {
            "subject": {
                "kind": "individual",
                "id": "person_1",
                "label": "Bob",
                # No class_id field
            },
            "predicate": {"label": "knows", "property_definition_id": None},
            "object": {
                "kind": "individual",
                "id": "person_2",
                "label": "Charlie",
            },
            "confidence": 0.88,
            "provenance": {"text_offset_start": None, "text_offset_end": None, "raw": None},
        }
        text = "Bob knows Charlie"
        ontology_id = "test"

        triple, _ = service._build_triple_from_llm_output(triple_data, text, ontology_id)

        # Verify class_ids is empty when class_id not provided
        assert triple["subject"]["class_ids"] == []

    def test_build_triple_missing_confidence_defaults_to_0_5(self, service):
        """Missing confidence defaults to 0.5."""
        triple_data = {
            "subject": {"kind": "individual", "id": "x", "label": "X"},
            "predicate": {"label": "test", "property_definition_id": None},
            "object": {"kind": "individual", "id": "y", "label": "Y"},
            # No confidence field
            "provenance": {"text_offset_start": None, "text_offset_end": None, "raw": None},
        }
        text = "Test"
        ontology_id = "test"

        triple, _ = service._build_triple_from_llm_output(triple_data, text, ontology_id)

        assert triple["confidence"] == 0.5

    def test_build_triple_exact_position_match(self, service):
        """Exact match with provided positions validates correctly."""
        triple_data = {
            "subject": {"kind": "individual", "id": "1", "label": "REST API"},
            "predicate": {"label": "provides", "property_definition_id": None},
            "object": {"kind": "individual", "id": "2", "label": "data access"},
            "confidence": 0.99,
            "provenance": {
                "text_offset_start": 4,
                "text_offset_end": 12,
                "raw": "REST API",
            },
        }
        text = "The REST API provides endpoints for data access"
        ontology_id = "test"

        triple, warnings = service._build_triple_from_llm_output(triple_data, text, ontology_id)

        # Verify exact match is recognized
        provenance = triple["provenance"]
        assert provenance.start == 4
        assert provenance.end == 12
        assert provenance.quote == "REST API"
        assert len(warnings) == 0


class TestConfiguredStagePrompts:
    """A configuration's prompt replaces the relate stage's default (#1317)."""

    @pytest.fixture
    def bare_service(self):
        service = ExtractionService(
            ontology_repo=FakeOntologyRepository(),
            embedding_service=FakeEmbeddingService(),
            llm=FakeLLMProvider(),
        )
        # No predicate vocabulary: the prompt's dynamic parts stay small
        service._predicate_options_by_class = lambda ontology, individuals: {}
        service._ontology_predicate_vocabulary = lambda ontology: []
        return service

    def test_derive_relationships_uses_the_configured_prompt(self, bare_service):
        system, user = bare_service._build_relationship_extraction_prompt(
            "Nextflow runs pipelines.",
            SimpleNamespace(title="Tools"),
            [("Nextflow", "Tool")],
            StagePrompt(system="Rule: {predicate_instruction}", user="{ontology}|{individuals}"),
        )
        assert system.startswith("Rule: predicate.label should be a short verb phrase")
        assert user == "Tools|- Nextflow (a Tool)"
