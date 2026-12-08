"""Pydantic schemas for advocates, taxonomy panels and advocates' opinions (#1780)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

from domain.advocacy.entities import Advocate, HitRate
from domain.advocacy.opinions import AssessedOpinion, Stance, StaleReason


class AdvocateCreateRequest(BaseModel):
    """A new advocate, at version 1."""

    name: str = Field(
        ..., min_length=1, max_length=255, description="Unique in the workspace, retired included"
    )
    constituent: str = Field(..., min_length=1, description="Who it speaks for")
    perspective: str = Field(
        ...,
        min_length=1,
        description="Markdown: what it cares about, what it would object to, how it weighs a change",
    )
    stated_bar: Optional[str] = Field(
        default=None,
        description=(
            "Markdown, in the advocate's own words: when it should oppose an operation and"
            " when a doubt is only a concern. Absent or empty for no bar"
        ),
    )
    configuration_ref: Optional[str] = Field(
        default=None,
        description="The advocate_review configuration that runs it; the type's default when absent",
    )


class AdvocateUpdateRequest(BaseModel):
    """
    An edit to an advocate's persona: only the fields sent change. Sending
    configuration_ref as null goes back to the type's default configuration;
    sending stated_bar as null or empty takes the advocate's bar away.
    A change bumps the version; an edit that changes nothing stores nothing.
    """

    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    constituent: Optional[str] = Field(default=None, min_length=1)
    perspective: Optional[str] = Field(default=None, min_length=1)
    stated_bar: Optional[str] = None
    configuration_ref: Optional[str] = None

    @property
    def clears_configuration_ref(self) -> bool:
        """Whether configuration_ref was sent as null."""
        return "configuration_ref" in self.model_fields_set and self.configuration_ref is None

    @property
    def clears_stated_bar(self) -> bool:
        """Whether stated_bar was sent as null."""
        return "stated_bar" in self.model_fields_set and self.stated_bar is None


class HitRateResponse(BaseModel):
    """How an advocate's judged claims came out (see domain.advocacy.entities.HitRate)."""

    judged: int = Field(..., description="Judged claims behind the rate, by current verdict")
    real_defect: int
    works_as_designed: int
    judgment_call: int
    out_of_scope: int
    rate: Optional[float] = Field(
        default=None, description="real_defect / judged, 0 to 1; null until a claim is judged"
    )

    @classmethod
    def from_domain(cls, hit_rate: HitRate) -> "HitRateResponse":
        return cls(
            judged=hit_rate.judged,
            real_defect=hit_rate.real_defect,
            works_as_designed=hit_rate.works_as_designed,
            judgment_call=hit_rate.judgment_call,
            out_of_scope=hit_rate.out_of_scope,
            rate=hit_rate.rate,
        )


class VersionHitRateResponse(HitRateResponse):
    """The hit rate of one persona version."""

    version: int


class AdvocateResponse(BaseModel):
    """An advocate, with the version and digest of its persona."""

    id: str
    name: str
    constituent: str
    perspective: str
    stated_bar: Optional[str] = Field(
        default=None, description="When it opposes and when a doubt is a concern; null for no bar"
    )
    configuration_ref: Optional[str] = None
    version: int = Field(..., description="1 when created, bumped by every edit to its persona")
    digest: str = Field(..., description="A digest of its persona; opinions record it")
    retired: bool
    retired_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    hit_rate: HitRateResponse = Field(
        ...,
        description=(
            "Of the claims its oppose and concern opinions became that a person has judged,"
            " the share that were real defects, over all its versions"
        ),
    )
    version_hit_rates: list[VersionHitRateResponse] = Field(
        ...,
        description=(
            "The same per persona version, oldest first; versions with no judged claim are"
            " left out"
        ),
    )

    @classmethod
    def from_domain(
        cls, advocate: Advocate, hit_rates: Optional[dict[int, HitRate]] = None
    ) -> "AdvocateResponse":
        """The advocate with its hit rates (its judged claims by persona version)."""
        by_version = hit_rates or {}
        overall = sum(by_version.values(), HitRate())
        return cls(
            id=advocate.id,
            name=advocate.name,
            constituent=advocate.constituent,
            perspective=advocate.perspective,
            stated_bar=advocate.stated_bar,
            configuration_ref=advocate.configuration_ref,
            version=advocate.version,
            digest=advocate.digest,
            retired=advocate.retired,
            retired_at=advocate.retired_at,
            created_at=advocate.created_at,
            updated_at=advocate.updated_at,
            hit_rate=HitRateResponse.from_domain(overall),
            version_hit_rates=[
                VersionHitRateResponse(**HitRateResponse.from_domain(rate).model_dump(), version=v)
                for v, rate in sorted(by_version.items())
            ],
        )


class AdvocateListResponse(BaseModel):
    """Advocates by name."""

    items: list[AdvocateResponse]
    total: int


class PanelRequest(BaseModel):
    """A taxonomy's whole panel: an empty list clears it, an id given twice is seated once."""

    advocate_ids: list[str] = Field(..., description="The whole panel; [] clears it")


class PanelResponse(BaseModel):
    """The advocates on a taxonomy's panel, by name."""

    taxonomy_id: str
    advocates: list[AdvocateResponse]


class AskAdvocatesRequest(BaseModel):
    """
    Whom to ask about which operations. With no advocate_ids the taxonomy's
    panel is asked; with no seqs the proposal's pending operations.
    """

    advocate_ids: Optional[list[str]] = Field(default=None, min_length=1)
    seqs: Optional[list[int]] = Field(default=None, min_length=1)
    claims: Optional[Literal["split", "triage"]] = Field(
        default=None,
        description="End the run by taking the opinions into claims: split runs notes_to_claims "
        "on the proposal (each oppose and concern opinion becomes claims of an agent's note), "
        "triage also runs claim_triage on its untriaged claims. A step that fails is a warning "
        "and the opinions stand",
    )


class ToolCallResponse(BaseModel):
    """One lookup an advocate made while forming its opinions."""

    name: str = Field(..., description="The tool it called (search_entities, get_entity, ...)")
    input: dict[str, Any] = Field(default_factory=dict, description="Its arguments")
    summary: str = Field("", description="What the tool answered, in one line")
    is_error: bool = False


class OpinionResponse(BaseModel):
    """One advocate's opinion, marked stale when what it was given on has changed."""

    id: str
    advocate_id: str
    advocate_name: Optional[str] = Field(
        default=None, description="The advocate's current name; null if it no longer exists"
    )
    advocate_version: int = Field(..., description="The version of the persona that gave it")
    advocate_digest: str
    run_id: str
    operation_id: Optional[str] = None
    seq: Optional[int] = None
    stance: Stance
    rationale: str
    cited_ids: list[str]
    suggested_change: Optional[str] = None
    tool_calls: list[ToolCallResponse] = Field(
        default_factory=list,
        description=(
            "The lookups the advocate made for the answer this opinion is part of, in order;"
            " empty when it was asked without tools"
        ),
    )
    created_at: datetime
    stale: bool
    stale_reasons: list[StaleReason] = Field(
        default_factory=list, description="Why it no longer speaks to what is there"
    )

    @classmethod
    def from_domain(
        cls, assessed: AssessedOpinion, advocate_name: Optional[str]
    ) -> "OpinionResponse":
        opinion = assessed.opinion
        return cls(
            id=opinion.id,
            advocate_id=opinion.advocate_id,
            advocate_name=advocate_name,
            advocate_version=opinion.advocate_version,
            advocate_digest=opinion.advocate_digest,
            run_id=opinion.run_id,
            operation_id=opinion.operation_id,
            seq=opinion.seq,
            stance=opinion.stance,
            rationale=opinion.rationale,
            cited_ids=list(opinion.cited_ids),
            suggested_change=opinion.suggested_change,
            tool_calls=[ToolCallResponse(**c.to_dict()) for c in opinion.tool_calls],
            created_at=opinion.created_at,
            stale=assessed.stale,
            stale_reasons=list(assessed.stale_reasons),
        )


class OperationOpinionsResponse(BaseModel):
    """The opinions on one operation, oldest first."""

    operation_id: str
    seq: int
    opinions: list[OpinionResponse]


class ProposalOpinionsResponse(BaseModel):
    """A proposal's opinions: on the whole proposal, and by operation (by seq)."""

    proposal_id: str
    proposal: list[OpinionResponse] = Field(
        default_factory=list, description="Opinions on the whole proposal, oldest first"
    )
    operations: list[OperationOpinionsResponse] = Field(
        default_factory=list, description="The operations that have opinions, by seq"
    )
    total: int
    stale: int = Field(..., description="How many of them are stale")
