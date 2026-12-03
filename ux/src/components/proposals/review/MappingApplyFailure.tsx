import { Button } from "@tinkermonkey/heimdall-ui";
import type { ProposedOperation } from "@/api/services/proposals";
import type { MappingFailure } from "../decisionModel";
import { BlockedChangeFixes } from "./BlockedChangeFixes";

function seqText(seqs: number[]): string {
  return seqs.length === 1 ? `Seq ${seqs[0]}` : `Seqs ${seqs.join(", ")}`;
}

export interface MappingApplyFailureProps {
  operation: ProposedOperation;
  /** Where the failure stands now (see `mappingFailureOf`). */
  failure: MappingFailure;
  operations: ProposedOperation[];
  /** The proposal's taxonomy: only its own rules are fixed in it. */
  taxonomyId: string;
  /** The proposal, while it is open: fixes are added to it, and Retry applies. */
  proposalId?: string;
  busy?: boolean;
  /**
   * Apply this operation again, after the operations that fix its rules, with
   * its last edit or resolution: absent where nothing is decided.
   */
  onRetry?: (fixIds: string[]) => void;
}

/**
 * The failure of an operation that mapping rules refused at apply (#1869), as
 * the proposal reads now, in the apply results and the review inspector. While
 * a rule still names what it removes, each rule with its fixes (BlockedChangeFixes:
 * Point at, Remove rule, Edit rule here; a link to the owning taxonomy for a rule
 * of another). Once this proposal fixes every rule, Retry with its fixes applies
 * them with it (a later fix runs just ahead of it). Once nothing names it, Retry.
 */
export function MappingApplyFailure({
  operation,
  failure,
  operations,
  taxonomyId,
  proposalId,
  busy = false,
  onRetry,
}: MappingApplyFailureProps) {
  const canRetry = !!onRetry && !!proposalId;
  let text: string;
  let retry: { label: string; fixIds: string[] } | undefined;
  if (failure.state === "blocked") {
    const open = (operation.mapping_in_use?.uses ?? []).filter((u) => u.fixed_by_seq == null);
    const fixableHere = open.some((u) => u.owner_taxonomy_id === taxonomyId);
    text = fixableHere
      ? "The last apply failed: mapping rules name what it removes. Fix each rule below, then retry."
      : open.every((u) => u.fixed_elsewhere)
        ? "The last apply failed: mapping rules of another taxonomy name what it removes. A proposal there fixes them: once it lands, this offers Retry."
        : "The last apply failed: mapping rules of another taxonomy name what it removes. Start the fix there below; once it lands, this offers Retry.";
  } else if (failure.state === "fixed") {
    text = `The last apply failed: mapping rules named what it removes. ${seqText(failure.fixSeqs)} of this proposal fix${failure.fixSeqs.length === 1 ? "es" : ""} them; retrying applies ${failure.fixSeqs.length === 1 ? "it" : "them"} first.`;
    retry = { label: "Retry with its fixes", fixIds: failure.fixIds };
  } else {
    text =
      "The last apply failed because mapping rules named what it removes. Nothing names it any more: it can be applied now.";
    retry = { label: "Retry", fixIds: [] };
  }

  return (
    <div
      className="mapping-apply-failure"
      data-state={failure.state}
      data-testid="mapping-apply-failure"
    >
      <span className="mapping-apply-failure__text" data-testid="mapping-apply-failure-text">
        {text}
      </span>
      {failure.state === "blocked" && (
        <BlockedChangeFixes
          operation={operation}
          proposalId={proposalId}
          taxonomyId={taxonomyId}
          operations={operations}
          busy={busy}
        />
      )}
      {retry && canRetry && (
        <div className="mapping-apply-failure__actions">
          <Button
            variant="secondary"
            size="sm"
            disabled={busy}
            onClick={() => onRetry?.(retry.fixIds)}
            data-testid="mapping-apply-failure-retry"
          >
            {retry.label}
          </Button>
        </div>
      )}
    </div>
  );
}
