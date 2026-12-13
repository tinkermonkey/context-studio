"""Tests for grounding adapter."""

import os
import sys
from unittest.mock import AsyncMock, MagicMock

import pytest

from adapters.reference.exceptions import (
    ReferenceSourceHTTPError,
    ReferenceSourceNetworkError,
    ReferenceSourceTimeoutError,
)
from adapters.reference.grounding import GroundingAdapter
from domain.extraction.ports import ReferenceResult
from domain.pipelines.exceptions import PipelineExternalServiceError, PipelineInputError
from domain.pipelines.schema_node_grounding.ports import GroundingSourceFailure
from domain.pipelines.schema_node_grounding.scoring import GroundingCandidate

_test_file = os.path.abspath(__file__)
_test_dir = os.path.dirname(_test_file)
_root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(_test_dir))))
sys.path.insert(0, _root_dir)


class TestGroundingAdapter:
    """Tests for GroundingAdapter."""

    @pytest.fixture
    def mock_dbpedia(self):
        """Create mock DBpedia source."""
        mock = MagicMock()
        mock.search_async = AsyncMock(
            return_value=[
                ReferenceResult(
                    uri="http://dbpedia.org/resource/Person",
                    label="Person",
                    description="A human being",
                    source="DBpedia",
                ),
                ReferenceResult(
                    uri="http://dbpedia.org/resource/Individual",
                    label="Individual",
                    description="A single thing or entity",
                    source="DBpedia",
                ),
            ]
        )
        return mock

    @pytest.fixture
    def mock_conceptnet(self):
        """Create mock ConceptNet source."""
        mock = MagicMock()
        mock.search_async = AsyncMock(
            return_value=[
                ReferenceResult(
                    uri="http://conceptnet.io/c/en/person",
                    label="person",
                    description="a human being",
                    source="ConceptNet",
                ),
            ]
        )
        return mock

    @pytest.mark.asyncio
    async def test_query_sources_with_both_sources(self, mock_dbpedia, mock_conceptnet):
        """Test querying both DBpedia and ConceptNet."""
        adapter = GroundingAdapter(dbpedia=mock_dbpedia, conceptnet=mock_conceptnet)

        result = await adapter.query_sources(
            label="person",
            sources=["DBpedia", "ConceptNet"],
        )

        candidates = result.candidates

        assert len(candidates) == 3
        assert all(isinstance(c, GroundingCandidate) for c in candidates)
        assert candidates[0].source in ["DBpedia", "ConceptNet"]

    @pytest.mark.asyncio
    async def test_query_sources_dbpedia_only(self, mock_dbpedia, mock_conceptnet):
        """Test querying only DBpedia."""
        adapter = GroundingAdapter(dbpedia=mock_dbpedia, conceptnet=mock_conceptnet)

        result = await adapter.query_sources(
            label="person",
            sources=["DBpedia"],
        )

        candidates = result.candidates

        assert len(candidates) == 2
        assert all(c.source == "DBpedia" for c in candidates)

    @pytest.mark.asyncio
    async def test_query_sources_empty_label(self, mock_dbpedia, mock_conceptnet):
        """Test with empty label returns empty list."""
        adapter = GroundingAdapter(dbpedia=mock_dbpedia, conceptnet=mock_conceptnet)

        result = await adapter.query_sources(label="", sources=["DBpedia"])

        assert result.candidates == []
        assert result.failed_sources == []

    @pytest.mark.asyncio
    async def test_query_sources_unknown_source(self, mock_dbpedia, mock_conceptnet):
        """Test with unknown source name raises PipelineInputError."""
        adapter = GroundingAdapter(dbpedia=mock_dbpedia, conceptnet=mock_conceptnet)

        with pytest.raises(PipelineInputError) as exc_info:
            await adapter.query_sources(
                label="person",
                sources=["UnknownSource"],
            )

        assert "Unknown grounding sources" in str(exc_info.value)
        assert "UnknownSource" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_query_sources_single_source_exception(self, mock_dbpedia, mock_conceptnet):
        """Test exception handling when one source query fails."""
        mock_dbpedia.search_async = AsyncMock(side_effect=Exception("DBpedia error"))
        adapter = GroundingAdapter(dbpedia=mock_dbpedia, conceptnet=mock_conceptnet)

        result = await adapter.query_sources(
            label="person",
            sources=["DBpedia", "ConceptNet"],
        )

        candidates = result.candidates

        # ConceptNet should succeed even though DBpedia failed
        assert len(candidates) == 1
        assert candidates[0].source == "ConceptNet"
        assert result.failed_sources == [
            GroundingSourceFailure(
                source="DBpedia", reason="DBpedia failed unexpectedly (Exception)"
            )
        ]

    @pytest.mark.asyncio
    async def test_query_sources_lists_a_down_source_with_its_reason(
        self, mock_dbpedia, mock_conceptnet
    ):
        """A source that raises a typed error is listed with that error's reason."""
        mock_conceptnet.search_async = AsyncMock(
            side_effect=ReferenceSourceHTTPError("ConceptNet answered HTTP 502")
        )
        adapter = GroundingAdapter(dbpedia=mock_dbpedia, conceptnet=mock_conceptnet)

        result = await adapter.query_sources(label="person", sources=["DBpedia", "ConceptNet"])

        assert {c.source for c in result.candidates} == {"DBpedia"}
        assert result.failed_sources == [
            GroundingSourceFailure(source="ConceptNet", reason="ConceptNet answered HTTP 502")
        ]

    @pytest.mark.asyncio
    async def test_query_sources_with_every_source_answering_lists_no_failures(
        self, mock_dbpedia, mock_conceptnet
    ):
        adapter = GroundingAdapter(dbpedia=mock_dbpedia, conceptnet=mock_conceptnet)

        result = await adapter.query_sources(label="person", sources=["DBpedia", "ConceptNet"])

        assert result.failed_sources == []

    @pytest.mark.asyncio
    async def test_query_sources_all_sources_fail(self, mock_dbpedia, mock_conceptnet):
        """Test exception raised when all sources fail."""
        mock_dbpedia.search_async = AsyncMock(
            side_effect=ReferenceSourceTimeoutError("DBpedia did not answer in time")
        )
        mock_conceptnet.search_async = AsyncMock(
            side_effect=ReferenceSourceNetworkError("Could not reach ConceptNet")
        )
        adapter = GroundingAdapter(dbpedia=mock_dbpedia, conceptnet=mock_conceptnet)

        with pytest.raises(PipelineExternalServiceError) as exc_info:
            await adapter.query_sources(
                label="person",
                sources=["DBpedia", "ConceptNet"],
            )

        message = str(exc_info.value)
        assert "All grounding sources failed" in message
        assert "DBpedia did not answer in time" in message
        assert "Could not reach ConceptNet" in message
