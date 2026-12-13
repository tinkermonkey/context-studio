import { Button, Icon } from "@tinkermonkey/heimdall-ui";
import { useAgreeWithClaim } from "@/api/hooks/claims";
import type { Claim } from "@/api/services/claims";
import { useToasts } from "@/components/ui/Toast";
import { VALIDITY_LABELS } from "./claimModel";
import "./claims.css";

/** Who decided: a person, as opposed to an approval policy or an agent. */
export const DECIDED_BY_PERSON = "user";

/**
 * One click for a claim split from the reason you gave when you decided a
 * proposal's operation: records the claim's triage (its validity, category,
 * severity and fix scope) as your verdict, with your reason as the rationale.
 * The button names the validity it will record. It is disabled until the claim
 * is triaged, and no verdict is recorded for you without the click; it is
 * offered only while the claim has none.
 */
export function AgreeWithReason({ claim }: { claim: Claim }) {
  const { toast } = useToasts();
  const agree = useAgreeWithClaim();
  if (claim.note_decided_by !== DECIDED_BY_PERSON || claim.verdict) return null;
  const triage = claim.triage;

  return (
    <div className="claim-agree" data-testid="claim-agree">
      <p className="claim-note">
        {triage
          ? "Split from the reason you gave when you decided this operation. Agree to record the triage as your verdict, with your reason as the rationale."
          : "Split from the reason you gave when you decided this operation. Triage it first: agreeing records what the triage found."}
      </p>
      <Button
        variant="primary"
        size="sm"
        onClick={() =>
          agree.mutate(claim.id, { onSuccess: () => toast("success", "Verdict recorded") })
        }
        disabled={!triage || agree.isPending}
        data-testid="claim-agree-button"
      >
        <Icon name="check" size={13} />{" "}
        {triage ? `Agree: ${VALIDITY_LABELS[triage.validity]}` : "Agree"}
      </Button>
    </div>
  );
}
