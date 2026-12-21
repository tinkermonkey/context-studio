"""
Pydantic schemas for the Knowledge Extraction bounded context.

SourceSpanSchema is the span of source text a pipeline candidate cites; the
pipeline routes serialize it.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SourceSpanSchema(BaseModel):
    """Immutable representation of a span in source text with provenance information."""

    model_config = ConfigDict(from_attributes=True)

    quote: Optional[str] = Field(
        default=None,
        description="The verbatim or matched text from the source, or None if unresolved",
    )
    start: Optional[int] = Field(
        default=None,
        ge=0,
        description="Zero-indexed character position where the span begins, or None if unresolved",
    )
    end: Optional[int] = Field(
        default=None,
        ge=0,
        description=(
            "Zero-indexed character position where the span ends "
            "(exclusive), or None if unresolved"
        ),
    )
