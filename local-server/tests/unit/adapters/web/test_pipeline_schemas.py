"""
Unit tests for pipeline schemas, specifically testing extra field preservation.

Tests verify that type-specific fields survive Pydantic's model_dump() method
due to the extra="allow" configuration in PipelineRunRequest.
"""

from adapters.web.schemas.pipelines import (
    IndividualExtractionRunRequest,
    SchemaConnectionRefinementRunRequest,
    SchemaDefinitionRefinementRunRequest,
    SchemaExtractionRunRequest,
    SchemaGroundingRunRequest,
)


class TestPipelineRunRequestExtraFieldPreservation:
    """Test that type-specific fields are preserved through model_dump()."""

    def test_individual_extraction_text_field_survives_model_dump(self) -> None:
        """Test that text field is preserved in model_dump() for IndividualExtractionRunRequest."""
        request = IndividualExtractionRunRequest.model_validate(
            {
                "text": "sample text for extraction",
                "ontology_id": "test_ontology",
                "implementation_id": "default",
                "configuration_ref": "default",
            }
        )

        dumped = request.model_dump()

        assert "text" in dumped
        assert dumped["text"] == "sample text for extraction"

    def test_individual_extraction_ontology_id_survives_model_dump(self) -> None:
        """Test that ontology_id field is preserved in model_dump()."""
        request = IndividualExtractionRunRequest.model_validate(
            {
                "text": "sample text",
                "ontology_id": "my_ontology",
                "implementation_id": "default",
                "configuration_ref": "default",
            }
        )

        dumped = request.model_dump()

        assert "ontology_id" in dumped
        assert dumped["ontology_id"] == "my_ontology"

    def test_schema_extraction_documents_field_survives_model_dump(self) -> None:
        """Test that documents field is preserved in model_dump() for SchemaExtractionRunRequest."""
        request = SchemaExtractionRunRequest(
            documents=["doc1", "doc2", "doc3"],
            scope="my_scope",
            implementation_id="default",
            configuration_ref="default",
        )

        dumped = request.model_dump()

        assert "documents" in dumped
        assert dumped["documents"] == ["doc1", "doc2", "doc3"]

    def test_schema_extraction_scope_field_survives_model_dump(self) -> None:
        """Test that optional scope field is preserved in model_dump()."""
        request = SchemaExtractionRunRequest(
            documents=["doc1"],
            scope="custom_scope",
            implementation_id="default",
            configuration_ref="default",
        )

        dumped = request.model_dump()

        assert "scope" in dumped
        assert dumped["scope"] == "custom_scope"

    def test_schema_grounding_node_id_field_survives_model_dump(self) -> None:
        """Test that node_id is preserved in model_dump() for SchemaGroundingRunRequest."""
        request = SchemaGroundingRunRequest.model_validate(
            {
                "node_id": "cls-1",
                "implementation_id": "default",
                "configuration_ref": "grounding-default",
            }
        )

        dumped = request.model_dump()

        assert dumped["node_id"] == "cls-1"
        assert dumped["node_type"] == "Class"
        assert dumped["sources"] is None

    def test_schema_grounding_sources_field_survives_model_dump(self) -> None:
        """Test that sources field is preserved in model_dump()."""
        sources = ["dbpedia", "wikidata", "conceptnet"]
        request = SchemaGroundingRunRequest.model_validate(
            {
                "node_id": "n1",
                "sources": sources,
                "implementation_id": "default",
                "configuration_ref": "default",
            }
        )

        dumped = request.model_dump()

        assert "sources" in dumped
        assert dumped["sources"] == sources

    def test_schema_definition_refinement_node_id_field_survives_model_dump(
        self,
    ) -> None:
        """Test that node_id field is preserved for SchemaDefinitionRefinementRunRequest."""
        request = SchemaDefinitionRefinementRunRequest(
            node_id="def_node1",
            current_definition="A definition",
            implementation_id="default",
            configuration_ref="default",
            groundings=None,
            extraction_usages=None,
        )

        dumped = request.model_dump()

        assert "node_id" in dumped
        assert dumped["node_id"] == "def_node1"
        assert "current_definition" in dumped
        assert dumped["current_definition"] == "A definition"

    def test_schema_connection_refinement_scope_id_field_survives_model_dump(
        self,
    ) -> None:
        """Test that scope_id and current_connections fields are preserved.

        For SchemaConnectionRefinementRunRequest."""
        connections = [{"source": "n1", "target": "n2"}]
        request = SchemaConnectionRefinementRunRequest(
            scope_id="scope1",
            current_connections=connections,
            implementation_id="default",
            configuration_ref="default",
            groundings=None,
            extraction_usages=None,
        )

        dumped = request.model_dump()

        assert "scope_id" in dumped
        assert dumped["scope_id"] == "scope1"
        assert "current_connections" in dumped
        assert dumped["current_connections"] == connections

    def test_base_fields_preserved_in_all_request_types(self) -> None:
        """Test that base request fields are preserved for all types."""
        request = IndividualExtractionRunRequest.model_validate(
            {
                "text": "sample",
                "ontology_id": "test",
                "implementation_id": "my_impl",
                "configuration_ref": "my_config",
            }
        )

        dumped = request.model_dump()

        assert dumped["implementation_id"] == "my_impl"
        assert dumped["configuration_ref"] == "my_config"

    def test_field_values_match_after_round_trip(self) -> None:
        """Test that field values are identical after model_dump() round trip."""
        original_text = "extraction text with special chars: éàü"
        original_ontology = "ontology_123"

        request = IndividualExtractionRunRequest.model_validate(
            {
                "text": original_text,
                "ontology_id": original_ontology,
            }
        )

        dumped = request.model_dump()

        assert dumped["text"] == original_text
        assert dumped["ontology_id"] == original_ontology

    def test_multiple_type_specific_fields_preserved_together(self) -> None:
        """Test that multiple type-specific fields are all preserved simultaneously."""
        documents = ["doc1", "doc2"]
        scope = "test_scope"

        request = SchemaExtractionRunRequest(
            documents=documents,
            scope=scope,
            implementation_id="default",
            configuration_ref="v1",
        )

        dumped = request.model_dump()

        # Verify all type-specific fields are present
        assert "documents" in dumped
        assert "scope" in dumped
        # Verify base fields are also present
        assert "implementation_id" in dumped
        assert "configuration_ref" in dumped
        # Verify values match
        assert dumped["documents"] == documents
        assert dumped["scope"] == scope
