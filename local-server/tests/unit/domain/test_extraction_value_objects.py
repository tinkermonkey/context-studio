"""
Unit tests for extraction domain value objects.

Tests cover immutability, type conversions, and validation for
ExtractionLayerResult.
"""

import pytest

from domain.extraction.value_objects import ExtractionLayerResult


class TestExtractionLayerResult:
    """Tests for ExtractionLayerResult frozen value object."""

    def test_extraction_layer_result_is_frozen(self):
        """ExtractionLayerResult is frozen and immutable."""
        result = ExtractionLayerResult(
            layer_number=0,
            layer_name="Test",
            entities_found=5,
            duration_ms=100,
            success=True,
        )

        with pytest.raises(Exception):
            result.layer_name = "Changed"

    def test_extraction_layer_result_with_error_message(self):
        """ExtractionLayerResult can store error message when failed."""
        result = ExtractionLayerResult(
            layer_number=1,
            layer_name="LLM Layer",
            entities_found=0,
            duration_ms=50,
            success=False,
            error_message="API timeout",
        )

        assert result.success is False
        assert result.error_message == "API timeout"
        assert result.entities_found == 0
