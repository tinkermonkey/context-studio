import { Button, Icon } from "@tinkermonkey/heimdall-ui";
import { useAgreeWithClaim } from "@/api/hooks/claims";
import type { Claim } from "@/api/services/claims";
import { useToasts } from "@/components/ui/Toast";
import "./claims.css";

/** Who decided: a person, as opposed to an approval policy or an agent. */
export const DECIDED_BY_PERSON = "user";

/**
 * One click for a claim split from the reason you gave when you decided a
 * proposal's operation: records it as your verdict as written (a real defect,
 * your reason as the rationale). No verdict is recorded for you without the
 * click, and it is offered only while the claim has none.
 */
export function AgreeWithReason({ claim }: { claim: Claim }) {
  const { toast } = useToasts();
  const agree = useAgreeWithClaim();
  if (claim.note_decided_by !== DECIDED_BY_PERSON || claim.verdict) return null;

  return (
    <div className="claim-agree" data-testid="claim-agree">
      <p className="claim-note">
        Split from the reason you gave when you decided this operation. Agree to record it as your
        verdict, as written: a real defect, your reason as the rationale.
      </p>
      <Button
        variant="primary"
        size="sm"
        onClick={() =>
          agree.mutate(claim.id, { onSuccess: () => toast("success", "Verdict recorded") })
        }
        disabled={agree.isPending}
        data-testid="claim-agree-button"
      >
        <Icon name="check" size={13} /> Agree with my reason
      </Button>
    </div>
  );
}
