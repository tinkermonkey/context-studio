import { ConfirmDialog } from "@tinkermonkey/heimdall-ui";
import type { Advocate } from "@/api/services/advocates";
import { advocatesCopy } from "./copy";

const copy = advocatesCopy.retire;

interface RetireAdvocateDialogProps {
  advocate: Advocate | null;
  onClose: () => void;
  onConfirm: (advocate: Advocate) => void;
}

/** Confirms retiring an advocate: it leaves every panel, and its opinions are kept. */
export function RetireAdvocateDialog({ advocate, onClose, onConfirm }: RetireAdvocateDialogProps) {
  return (
    <ConfirmDialog
      isOpen={advocate !== null}
      onClose={onClose}
      onConfirm={() => advocate && onConfirm(advocate)}
      title={copy.title}
      subtitle={advocate?.constituent}
      confirmLabel={copy.confirm}
      cancelLabel={copy.cancel}
      message={advocate ? copy.message(advocate.name) : ""}
      data-testid="advocate-retire-dialog"
    />
  );
}
