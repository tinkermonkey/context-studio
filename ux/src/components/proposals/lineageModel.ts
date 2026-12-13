/**
 * A proposal's lineage (#2153): the proposals it replaced or undid, and those
 * that replaced or undid it, as the chain `LineageRail` draws. The server gives
 * each proposal only its own links, so the chain runs one step each way.
 */
import type { ChangeProposal } from "@/api/services/proposals";
import { reversalChips, type ProposalLinkInfo } from "./reversalModel";

/** One node of the chain: this proposal (no `proposalId`), or a linked one. */
export interface LineageStep {
  label: string;
  proposalId?: string;
}

const TITLE_LIMIT = 48;

function linkTitle(link: ProposalLinkInfo): string {
  const title = link.title || link.proposal_id.slice(0, 8);
  return title.length > TITLE_LIMIT ? `${title.slice(0, TITLE_LIMIT - 1)}…` : title;
}

/** What each newer link says about the proposal that replaced or undid this one. */
function newerStep(proposal: ChangeProposal, link: ProposalLinkInfo): LineageStep {
  const chip =
    link.kind === "reversed_by" ? reversalChips({ ...proposal, links: [link] })[0] : undefined;
  const parts = [chip?.label ?? "superseded by", linkTitle(link), chip?.count].filter(Boolean);
  return { label: parts.join(" · "), proposalId: link.proposal_id };
}

function olderStep(link: ProposalLinkInfo): LineageStep {
  const relation = link.kind === "supersedes" ? "supersedes" : "reverses";
  return { label: `${relation} · ${linkTitle(link)}`, proposalId: link.proposal_id };
}

/**
 * The chain, newest first: what replaced or undid this proposal, this proposal,
 * then what it replaced or undid. Empty when the proposal has no such link.
 */
export function lineageSteps(proposal: ChangeProposal): LineageStep[] {
  const links = proposal.links ?? [];
  // The server lists links oldest first.
  const newer = links.filter((l) => l.kind === "superseded_by" || l.kind === "reversed_by");
  const older = links.filter((l) => l.kind === "supersedes" || l.kind === "reverses");
  if (newer.length === 0 && older.length === 0) return [];
  return [
    ...newer.reverse().map((link) => newerStep(proposal, link)),
    { label: "This proposal" },
    ...older.reverse().map(olderStep),
  ];
}
