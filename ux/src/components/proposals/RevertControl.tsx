import { useNavigate } from "@tanstack/react-router";
import { Button, Icon } from "@tinkermonkey/heimdall-ui";
import { ApiError } from "@/api/client/interceptors";
import { useProposeReversal } from "@/api/hooks/proposals";
import type { ChangeProposal } from "@/api/services/proposals";
import { useToasts } from "@/components/ui/Toast";
import { ProposeReversalDialog } from "./ProposeReversalDialog";
import { canRevert } from "./reversalModel";

interface RevertControlProps {
  proposal: ChangeProposal;
  /** Another action is running on the proposal. */
  busy: boolean;
  /** Its dialog is open (the page pauses its review keys meanwhile). */
  confirming: boolean;
  onConfirmingChange: (confirming: boolean) => void;
}

/**
 * The header's revert control (#2078): "Revert…" proposes the reversal, a new
 * proposal that undoes this one's changes on top of the latest state, and
 * opens it once made. A proposal is never undone in place. Nothing while a
 * reversal is under way or there's nothing to undo.
 */
export function RevertControl({
  proposal,
  busy,
  confirming,
  onConfirmingChange: setConfirming,
}: RevertControlProps) {
  const propose = useProposeReversal();
  const navigate = useNavigate();
  const { toast } = useToasts();
  if (!canRevert(proposal)) return null;

  const proposeReversal = async () => {
    setConfirming(false);
    try {
      const reversal = await propose.mutateAsync(proposal.id);
      toast("success", "Reversal proposed", "Review it to undo the changes.");
      navigate({ to: "/app/proposals/$proposalId", params: { proposalId: reversal.id } });
    } catch (error) {
      toast(
        "error",
        "Couldn't propose the reversal",
        error instanceof ApiError ? error.detail : "An unexpected error occurred.",
      );
    }
  };

  return (
    <>
      <Button
        variant="ghost"
        size="sm"
        disabled={busy || propose.isPending}
        onClick={() => setConfirming(true)}
        data-testid="proposal-revert"
      >
        <Icon name="reload" size={13} /> Revert…
      </Button>
      <ProposeReversalDialog
        isOpen={confirming}
        applied={proposal.operations.filter((o) => o.status === "applied").length}
        landed={!!proposal.landed}
        onClose={() => setConfirming(false)}
        onConfirm={() => void proposeReversal()}
      />
    </>
  );
}
