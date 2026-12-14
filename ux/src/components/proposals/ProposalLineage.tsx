import { useNavigate } from "@tanstack/react-router";
import { LineageRail } from "@tinkermonkey/heimdall-ui";
import type { ChangeProposal } from "@/api/services/proposals";
import { lineageSteps } from "./lineageModel";

/**
 * The proposals this one replaced or undid and those that replaced or undid it
 * (#2153), newest first, each linking to its proposal. Nothing when it has none.
 */
export function ProposalLineage({ proposal }: { proposal: ChangeProposal }) {
  const navigate = useNavigate();
  const steps = lineageSteps(proposal);
  if (steps.length === 0) return null;
  return (
    <LineageRail
      wrap
      className="proposal-summary__lineage"
      nodes={steps.map(({ label, proposalId }) => ({
        label,
        onClick: proposalId
          ? () => navigate({ to: "/app/proposals/$proposalId", params: { proposalId } })
          : undefined,
      }))}
      data-testid="proposal-lineage"
    />
  );
}
