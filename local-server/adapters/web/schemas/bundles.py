"""Pydantic schemas for importing a Context Studio bundle as a change proposal."""

from typing import Optional

from pydantic import BaseModel, Field

from adapters.web.schemas.proposals import ChangeProposalResponse


class BundleKindCounts(BaseModel):
    """What the import plans for one kind of entity."""

    created: int = Field(..., description="Entities the plan creates")
    updated: int = Field(..., description="Entities the plan updates or moves")
    deleted: int = Field(..., description="Entities the plan deletes (these wait for review)")
    unchanged: int = Field(..., description="Entities that already match the bundle")


class BundleSupersededOperation(BaseModel):
    """An undecided operation of an earlier proposal that the import rejects."""

    id: str = Field(..., description="The operation's id")
    summary: str = Field(
        ..., description="The operation's type, kind and identifier, as in `proposal_summary`"
    )


class BundleSuperseded(BaseModel):
    """An earlier import's open proposal that this import supersedes, in whole or in part."""

    proposal_id: str = Field(..., description="The earlier proposal")
    title: str = Field(..., description="Its title")
    operations: list[BundleSupersededOperation] = Field(
        ..., description="Its undecided operations the import rejects as superseded"
    )
    closes_all: bool = Field(
        ...,
        description="Nothing is left of it to decide: it ends withdrawn (linked to the new"
        " proposal), not done. False: the rest stays open for its reviewer",
    )


class BundleProposalSummary(BaseModel):
    """A proposal in brief: what a caller needs to find it and see what it changes."""

    id: str = Field(..., description="The proposal's id (not stored on a dry run)")
    status: str = Field(..., description="The proposal's status")
    review_only: bool = Field(
        ..., description="A person decides every operation; the approval policy never applies"
    )
    operations: list[str] = Field(
        default_factory=list,
        description="One line per operation: its type, the kind of entity and its identifier"
        " (else its target id), as `create class cat`",
    )


class BundleImportResponse(BaseModel):
    """The plan for a bundle and the proposal made from it."""

    source: str = Field(..., description="The bundle's source")
    taxonomy_id: Optional[str] = Field(
        default=None, description="The bundle's taxonomy; None on a dry run that would create it"
    )
    taxonomy_created: bool = Field(
        ..., description="The import created the taxonomy (on a dry run: would create it)"
    )
    dry_run: bool = Field(..., description="Nothing was stored or changed")
    operation_count: int = Field(..., description="How many operations the plan has")
    counts: dict[str, BundleKindCounts] = Field(..., description="Per kind of entity")
    deletes: list[str] = Field(
        default_factory=list, description="The entities the plan deletes, described"
    )
    supersedes: list[BundleSuperseded] = Field(
        default_factory=list,
        description="The earlier open proposals of this bundle source that the import rejects"
        " operations of (on a dry run: would), because the new plan repeats them; when the plan"
        " is empty, every undecided operation of the same source and dataset",
    )
    proposal: Optional[ChangeProposalResponse] = Field(
        default=None,
        description=(
            "The proposal (not stored on a dry run); None when the workspace already matches"
            " the bundle, on a dry run that would create the taxonomy, or when `summary=true`"
            " asked for it in brief (see `proposal_summary`)"
        ),
    )
    proposal_summary: Optional[BundleProposalSummary] = Field(
        default=None,
        description="With `summary=true`, the proposal in brief; None otherwise or when there"
        " is no proposal",
    )
