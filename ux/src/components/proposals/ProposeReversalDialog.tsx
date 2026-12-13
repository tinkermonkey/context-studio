import { ConfirmDialog } from "@tinkermonkey/heimdall-ui";

interface ProposeReversalDialogProps {
  isOpen: boolean;
  /** How many changes the proposal applied: the most the reversal undoes. */
  applied: number;
  /** Its client landed it in its source: the reversal must land there too. */
  landed: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

/**
 * Confirm reverting a proposal by proposing its reversal (#1668, #2078): what
 * the new proposal holds, why nothing is undone in place, and that it is
 * decided like any.
 */
export function ProposeReversalDialog({
  isOpen,
  applied,
  landed,
  onClose,
  onConfirm,
}: ProposeReversalDialogProps) {
  // The server leaves out changes already undone, so the count is a ceiling.
  const changes =
    applied === 1
      ? "the change it applied, unless it is already undone"
      : `up to ${applied} changes it applied (any already undone are left out)`;
  return (
    <ConfirmDialog
      isOpen={isOpen}
      onClose={onClose}
      onConfirm={onConfirm}
      title="Revert this proposal?"
      variant="primary"
      message={
        <div className="stack" data-testid="propose-reversal-dialog">
          <p>
            Reverting proposes the reversal: nothing is undone in place, because later proposals
            build on what this one applied.
          </p>
          <p data-testid="propose-reversal-contents">
            A new proposal will undo {changes}: what it created is deleted, what it updated or moved
            is set back, and what it deleted is restored, starting from how things stand now.
          </p>
          <p>
            {landed
              ? "The reversal is reviewed, applied and landed like any proposal. Once it lands, this one is reversed."
              : "The reversal is reviewed and applied like any proposal. Once a change of it is applied, this one is reversed."}
          </p>
        </div>
      }
      confirmLabel="Propose the reversal"
    />
  );
}
