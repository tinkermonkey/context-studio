import { Icon } from "@tinkermonkey/heimdall-ui";
import { useToasts } from "@/components/ui/Toast";

/** How many characters of a proposal's id agents and people quote it by. */
export const SHORT_ID_LENGTH = 8;

export function shortProposalId(id: string): string {
  return id.slice(0, SHORT_ID_LENGTH);
}

interface ProposalShortIdProps {
  proposalId: string;
  "data-testid"?: string;
}

/**
 * A proposal's short id, as a button that copies it. Search the list for it,
 * or open /app/proposals/<short id>.
 */
export function ProposalShortId({
  proposalId,
  "data-testid": testId = "proposal-short-id",
}: ProposalShortIdProps) {
  const { toast } = useToasts();
  const short = shortProposalId(proposalId);

  const copy = async (event: React.MouseEvent) => {
    event.stopPropagation();
    try {
      await navigator.clipboard.writeText(short);
      toast("success", `Copied ${short}`);
    } catch {
      toast("error", "Couldn't copy the id");
    }
  };

  return (
    <button
      type="button"
      className="proposal-short-id"
      onClick={copy}
      title={`Copy ${short}`}
      aria-label={`Copy proposal id ${short}`}
      data-testid={testId}
    >
      <span>{short}</span>
      <Icon name="copy" size={12} />
    </button>
  );
}
