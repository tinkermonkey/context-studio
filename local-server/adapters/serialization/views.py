"""
The REST views of proposals and ontology entities.

The proposal routes, the bundle route and the chat/MCP tools all serialize
through these, so what an agent sees is what the UI sees.
"""

from typing import Any, Literal, Sequence

from pydantic import BaseModel

from adapters.web.schemas.ontology import (
    AttributeDefinitionResponse,
    ClassResponse,
    ConceptSchemeResponse,
    IndividualResponse,
    PropertyDefinitionResponse,
    RelationshipResponse,
    TaxonomyResponse,
)
from adapters.web.schemas.proposals import ChangeProposalResponse, ProposalLinkResponse
from domain.ontology.entities import (
    AttributeDefinition,
    Class,
    ConceptScheme,
    Individual,
    PropertyDefinition,
    Relationship,
    Taxonomy,
)
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    ChangeProposal,
    OperationStatus,
    ProposalLinkKind,
    ProposalStatus,
)

# The REST response each kind is serialized with.
_REST_RESPONSES: dict[type, type[BaseModel]] = {
    Taxonomy: TaxonomyResponse,
    ConceptScheme: ConceptSchemeResponse,
    Class: ClassResponse,
    Individual: IndividualResponse,
    PropertyDefinition: PropertyDefinitionResponse,
    Relationship: RelationshipResponse,
    AttributeDefinition: AttributeDefinitionResponse,
}
# Display-only or bulky REST fields the tools leave out.
_EXCLUDED_REST_FIELDS = {"color", "embedding"}


def proposal_response(
    service: ProposalService,
    proposal: ChangeProposal,
    dry_run: bool = False,
    with_usage: bool = True,
) -> ChangeProposalResponse:
    """
    The REST view of a proposal: stale flags, in-use blockers, replacement
    checks, domain/range mismatches and the possible duplicates of its pending and failed
    individual creates (#2067); for a dry run, each operation's
    auto-apply eligibility too (see ProposalService.auto_apply_operation_ids).
    """
    blockers, usage = service.in_use(proposal, with_usage=with_usage)
    duplicates = service.possible_duplicates(proposal) if with_usage else None
    origins = list(
        {d.proposal_id for flags in (duplicates or {}).values() for d in flags if d.proposal_id}
    )
    return ChangeProposalResponse.from_domain(
        proposal,
        service.stale_operation_ids(proposal),
        blockers,
        service.replacement_checks(proposal),
        service.auto_apply_operation_ids(proposal) if dry_run else None,
        usage,
        service.dataset_impacts(proposal) if with_usage else None,
        service.alternative_titles(proposal),
        service.domain_range_mismatches(proposal) if with_usage else None,
        links=proposal_links(service, proposal.id),
        mapping_uses=service.mapping_uses(proposal) if with_usage else None,
        possible_duplicates=duplicates,
        duplicate_proposal_titles={
            i: p.title for i, p in service.get_many(origins, with_operations=False).items()
        },
    )


# A link read from its source's side, and from its target's side (#1624)
_LinkKindName = Literal["supersedes", "superseded_by", "reverses", "reversed_by"]
_OUTGOING_KIND: dict[ProposalLinkKind, _LinkKindName] = {
    ProposalLinkKind.SUPERSEDES: "supersedes",
    ProposalLinkKind.REVERSES: "reverses",
}
_INVERSE_KIND: dict[ProposalLinkKind, _LinkKindName] = {
    ProposalLinkKind.SUPERSEDES: "superseded_by",
    ProposalLinkKind.REVERSES: "reversed_by",
}


def proposal_links(service: ProposalService, proposal_id: str) -> list[ProposalLinkResponse]:
    """The proposal's links to other proposals, seen from it, with each other's title and status."""
    return proposal_links_many(service, [proposal_id])[proposal_id]


def proposal_links_many(
    service: ProposalService, proposal_ids: Sequence[str]
) -> dict[str, list[ProposalLinkResponse]]:
    """
    proposal_links for a page of proposals, in a fixed number of reads: their links, the
    linked proposals without their operations, and the operation tallies of reversals.
    """
    links_by_id = service.links_of_many(proposal_ids)
    other_ids = list(
        dict.fromkeys(
            (
                link.target_proposal_id
                if link.source_proposal_id == proposal_id
                else link.source_proposal_id
            )
            for proposal_id, links in links_by_id.items()
            for link in links
        )
    )
    others = service.get_many(other_ids, with_operations=False) if other_ids else {}
    # Seen from the original, its reversal's outcome: how many of the changes it planned
    # were applied ("38 of 41 changes reversed")
    reversals = [i for i, other in others.items() if other.status is ProposalStatus.DONE]
    tallies = service.operation_tallies(reversals) if reversals else {}
    result: dict[str, list[ProposalLinkResponse]] = {}
    for proposal_id, links in links_by_id.items():
        responses = []
        for link in links:
            outgoing = link.source_proposal_id == proposal_id
            other_id = link.target_proposal_id if outgoing else link.source_proposal_id
            other = others.get(other_id)
            counted = (
                other is not None
                and link.kind is ProposalLinkKind.REVERSES
                and not outgoing
                and other.status is ProposalStatus.DONE
            )
            counts = tallies.get(other_id, []) if counted else []
            responses.append(
                ProposalLinkResponse(
                    kind=_OUTGOING_KIND[link.kind] if outgoing else _INVERSE_KIND[link.kind],
                    proposal_id=other_id,
                    title=other.title if other else None,
                    status=other.status if other else None,
                    created_at=link.created_at,
                    note=link.note,
                    operations_applied=(
                        sum(c.count for c in counts if c.status is OperationStatus.APPLIED)
                        if counted
                        else None
                    ),
                    operations_total=sum(c.count for c in counts) if counted else None,
                )
            )
        result[proposal_id] = responses
    return result


def rest_fields(entity: Any) -> dict[str, Any]:
    """An entity's fields as its REST response returns them, less color and embedding."""
    response = _REST_RESPONSES[type(entity)].model_validate(entity)
    return response.model_dump(mode="json", exclude=_EXCLUDED_REST_FIELDS)
