/**
 * Reverting a proposal proposes its reversal (#1668, #2078). A reversal and the
 * proposal it undoes link each other (`reverses` / `reversed_by`, #1667).
 */
import type { ChangeProposal } from "@/api/services/proposals";
import type { ChipVariant } from "./proposalModel";

export type ProposalLinkInfo = NonNullable<ChangeProposal["links"]>[number];

/** The proposal this one is the reversal of, if it is one. */
export function reversalOf(proposal: ChangeProposal): ProposalLinkInfo | undefined {
  return proposal.links?.find((link) => link.kind === "reverses");
}

/** A decided reversal whose every change was rejected: the reviewer kept the original. */
function rejectedReversal(link: ProposalLinkInfo): boolean {
  return link.status === "done" && link.operations_applied === 0;
}

/**
 * Its reversal still under way: open, or decided with changes applied but not
 * yet landed (a landed proposal is reversed only once its reversal lands).
 * One whose changes were all rejected is over: a new reversal can be proposed.
 */
export function pendingReversal(proposal: ChangeProposal): ProposalLinkInfo | undefined {
  if (proposal.status === "reversed") return undefined;
  return proposal.links?.find(
    (link) =>
      link.kind === "reversed_by" &&
      (link.status === "open" || (link.status === "done" && !rejectedReversal(link))),
  );
}

/**
 * Whether the header's revert control offers to revert the proposal (#2078),
 * which always proposes its reversal: only a decided proposal that applied a
 * change, isn't itself a reversal and has no reversal under way.
 */
export function canRevert(proposal: ChangeProposal): boolean {
  if (proposal.status !== "done") return false;
  if (!proposal.operations.some((o) => o.status === "applied")) return false;
  return !reversalOf(proposal) && !pendingReversal(proposal);
}

export interface ReversalChip {
  link: ProposalLinkInfo;
  label: string;
  variant: ChipVariant;
  /** On the proposal a landed reversal undid: "3 of 4 changes reversed". */
  count?: string;
}

/** How many of the reversal's changes were applied, as the original's strip says it. */
function reversedCount(link: ProposalLinkInfo): string | undefined {
  const applied = link.operations_applied;
  const total = link.operations_total;
  if (applied == null || total == null) return undefined;
  return `${applied} of ${total} change${total === 1 ? "" : "s"} reversed`;
}

/** One chip per reversal link, for the status strip and the Proposals list. */
export function reversalChips(proposal: ChangeProposal): ReversalChip[] {
  return (proposal.links ?? []).flatMap((link): ReversalChip[] => {
    if (link.kind === "reverses") return [{ link, label: "reverses", variant: "cyan" }];
    if (link.kind !== "reversed_by") return [];
    if (link.status === "open") return [{ link, label: "reversal open", variant: "amber" }];
    if (link.status === "done" && proposal.status === "reversed") {
      return [{ link, label: "reversed by", variant: "neutral", count: reversedCount(link) }];
    }
    if (rejectedReversal(link)) return [{ link, label: "reversal rejected", variant: "neutral" }];
    if (link.status === "done") return [{ link, label: "reversal not landed", variant: "amber" }];
    return [{ link, label: `reversal ${link.status ?? "missing"}`, variant: "neutral" }];
  });
}
