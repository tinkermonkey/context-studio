"""Pydantic schemas for a taxonomy's claims (#1518)."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from domain.versioning.claims import (
    Claim,
    ClaimTriage,
    ClaimVerdict,
    ClaimVerdictEntry,
    ClaimState,
    NoteSource,
    Validity,
)

SCORE = Field(default=None, ge=0, le=3, description="0 to 3")


class ClaimTriageSchema(BaseModel):
    """A decision model's answers about a claim."""

    validity: Validity
    validity_probabilities: dict[str, float] = Field(default_factory=dict)
    category: Optional[str] = None
    category_probabilities: dict[str, float] = Field(default_factory=dict)
    severity: Optional[int] = Field(default=None, description="0 cosmetic to 3 blocking")
    fix_scope: Optional[int] = Field(default=None, description="0 wording to 3 roadmap")
    addressed_by_proposal: Optional[float] = Field(
        default=None, description="Probability the pending definition already resolves it"
    )
    model: str
    calibrated: bool
    cost_usd: Optional[float] = None
    latency_ms: Optional[float] = None
    run_id: Optional[str] = None
    triaged_at: datetime

    @classmethod
    def from_domain(cls, triage: ClaimTriage) -> "ClaimTriageSchema":
        return cls(**asdict(triage))


class ClaimVerdictRequest(BaseModel):
    """A person's verdict on a claim."""

    validity: Validity
    category: Optional[str] = Field(default=None, max_length=100)
    severity: Optional[int] = SCORE
    fix_scope: Optional[int] = SCORE
    rationale: str = ""

    def to_domain(self, adjudicated_by: str) -> ClaimVerdict:
        return ClaimVerdict(adjudicated_by=adjudicated_by, **self.model_dump())


class ClaimVerdictSchema(ClaimVerdictRequest):
    """A recorded verdict: benchmark gold."""

    adjudicated_by: str
    adjudicated_at: datetime

    @classmethod
    def from_domain(cls, verdict: ClaimVerdict) -> "ClaimVerdictSchema":
        return cls(**asdict(verdict))


class ClaimVerdictEntrySchema(BaseModel):
    """One line of a claim's verdict history: a verdict a person gave, or their clearing of one."""

    validity: Optional[Validity] = Field(
        default=None, description="What the person judged; null when they cleared the verdict"
    )
    adjudicated_by: str = Field(..., description="Who gave or cleared the verdict")
    adjudicated_at: datetime
    rationale: str = ""
    category: Optional[str] = None
    severity: Optional[int] = None
    fix_scope: Optional[int] = None

    @classmethod
    def from_domain(cls, entry: ClaimVerdictEntry) -> "ClaimVerdictEntrySchema":
        return cls(**asdict(entry))


class ClaimInput(BaseModel):
    """One claim to add, or to replace by key."""

    key: str = Field(..., min_length=1, max_length=255, description='"<note_ref>#<n>"')
    text: str = Field(..., min_length=1, description="The claim, in a sentence or two")
    note_ref: str = Field(..., min_length=1, max_length=255, description="The note it came from")
    note_source: NoteSource = Field(..., description="maintainer, reviewer or agent")
    note_agent: Optional[str] = Field(
        default=None,
        max_length=255,
        description="The agent that wrote the note (an advocate and its persona version, or a "
        "client such as Claude Code); required when note_source is agent, and only then",
    )
    note_text: Optional[str] = Field(default=None, description="The note's full text")
    subject_id: Optional[str] = Field(default=None, description="The entity the note was about")
    category_hint: Optional[str] = Field(default=None, max_length=100)
    affected_ids: list[str] = Field(
        default_factory=list,
        description="Entities the claim names; ids that match none move to unresolved_refs",
    )
    unresolved_refs: list[str] = Field(default_factory=list)
    proposed_change: Optional[str] = None
    # What an export carries, so it can be submitted back (see ClaimService.submit)
    superseded_at: Optional[datetime] = Field(
        default=None,
        description="When a re-split of the claim's note dropped it; null while current. A "
        "claim that carries it is stored as superseded, with its verdict and history",
    )
    superseded_by: Optional[str] = Field(
        default=None, description="The run of that re-split, if a run did it"
    )
    verdict: Optional[ClaimVerdictSchema] = Field(
        default=None, description="Kept only on a claim stored new (its first verdict)"
    )
    verdict_history: list[ClaimVerdictEntrySchema] = Field(
        default_factory=list,
        description="Every verdict given on the claim and every clearing of one, oldest "
        "first; kept only on a claim stored new",
    )

    def to_domain(self, taxonomy_id: str, source_run_id: Optional[str] = None) -> Claim:
        fields = self.model_dump(exclude={"verdict", "verdict_history"})
        return Claim(
            taxonomy_id=taxonomy_id,
            source_run_id=source_run_id,
            verdict=ClaimVerdict(**self.verdict.model_dump()) if self.verdict else None,
            verdict_history=[ClaimVerdictEntry(**e.model_dump()) for e in self.verdict_history],
            **fields,
        )


class ClaimsSubmitRequest(BaseModel):
    """Claims to add or replace, matched by key within the taxonomy."""

    claims: list[ClaimInput] = Field(..., min_length=1, max_length=1000)


class ClaimCategoriesResponse(BaseModel):
    """The categories a claim's verdict may take: those its triage was configured with."""

    categories: dict[str, str] = Field(
        ...,
        description=(
            "Category -> when it applies, in the configuration's order: the claim's triage"
            " run's configuration, else that of the run behind the taxonomy's latest"
            " triage, else the default triage configuration"
        ),
    )


class ClaimResponse(ClaimInput):
    """A stored claim, with its triage and verdict once given."""

    id: str
    taxonomy_id: str
    source_run_id: Optional[str] = None
    state: ClaimState = Field(
        ...,
        description="superseded once a re-split of its note no longer produced it, else "
        "resolved once an applied proposal operation names it, else not_a_defect or judged "
        "once a person judged it (not a real defect, or a real one), else triaged once a "
        "decision model answered about it, else open",
    )
    superseded_at: Optional[datetime] = Field(
        default=None,
        description="When a re-split of the claim's note dropped it; null while current",
    )
    superseded_by: Optional[str] = Field(
        default=None, description="The run of that re-split, if a run did it"
    )
    verdict_history: list[ClaimVerdictEntrySchema] = Field(
        default_factory=list,
        description="Every verdict given on the claim and every clearing of one, oldest first",
    )
    resolved_by_operation_id: Optional[str] = Field(
        default=None, description="The applied operation that resolved it; null while none has"
    )
    resolved_by_proposal_id: Optional[str] = Field(
        default=None, description="The proposal of that operation"
    )
    note_proposal_id: Optional[str] = Field(
        default=None,
        description="The proposal the claim's note came from (an operation's note or a "
        "decision's reason); null for a client's note",
    )
    note_decided_by: Optional[str] = Field(
        default=None,
        description='Who made the decision whose reason the claim was split from ("user" when '
        "a person did, so they may agree with it); null for any other note",
    )
    note_advocate_id: Optional[str] = Field(
        default=None,
        description="The advocate whose opinion the claim's note is; null for any other note",
    )
    note_advocate_version: Optional[int] = Field(
        default=None,
        description="The persona version of that advocate the opinion was given under",
    )
    triage: Optional[ClaimTriageSchema] = None
    verdict: Optional[ClaimVerdictSchema] = None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, claim: Claim) -> "ClaimResponse":
        return cls(
            id=claim.id,
            taxonomy_id=claim.taxonomy_id,
            key=claim.key,
            text=claim.text,
            note_ref=claim.note_ref,
            note_source=claim.note_source,
            note_agent=claim.note_agent,
            note_text=claim.note_text,
            subject_id=claim.subject_id,
            category_hint=claim.category_hint,
            affected_ids=claim.affected_ids,
            unresolved_refs=claim.unresolved_refs,
            proposed_change=claim.proposed_change,
            source_run_id=claim.source_run_id,
            state=claim.state,
            superseded_at=claim.superseded_at,
            superseded_by=claim.superseded_by,
            verdict_history=[ClaimVerdictEntrySchema.from_domain(e) for e in claim.verdict_history],
            resolved_by_operation_id=claim.resolved_by_operation_id,
            resolved_by_proposal_id=claim.resolved_by_proposal_id,
            note_proposal_id=claim.note_proposal_id,
            note_decided_by=claim.note_decided_by,
            note_advocate_id=claim.note_advocate_id,
            note_advocate_version=claim.note_advocate_version,
            triage=ClaimTriageSchema.from_domain(claim.triage) if claim.triage else None,
            verdict=ClaimVerdictSchema.from_domain(claim.verdict) if claim.verdict else None,
            created_at=claim.created_at,
            updated_at=claim.updated_at,
        )
