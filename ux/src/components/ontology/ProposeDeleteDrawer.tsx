import { useMemo, useRef, useState } from "react";
import { Button, Drawer, Field, FormCallout, TextArea, TextInput } from "@tinkermonkey/heimdall-ui";
import { useCreateChangeProposal, usePreviewChangeProposal } from "@/api/hooks/proposals";
import type {
  ChangeProposal,
  ChangeProposalCreateRequest,
  ProposedOperationRequest,
} from "@/api/services/proposals";
import { errorLines } from "@/components/mappings/editor/ProposeMappingChangeDrawer";
import { BlockedChangeFixes } from "@/components/proposals/review/BlockedChangeFixes";
import { ProposalLink } from "@/components/proposals/ProposalLink";
import "./ProposeDeleteDrawer.css";

/** The delete's seq: a fix the server suggests takes a seq ahead of it (0) or after. */
const DELETE_SEQ = 1;

const KIND_LABELS = { class: "class", property: "relationship type" } as const;

export interface DeleteTarget {
  kind: keyof typeof KIND_LABELS;
  id: string;
  title: string;
  /** The taxonomy the proposal is on: the entity's own. */
  taxonomyId: string;
}

interface ProposeDeleteDrawerProps {
  /** What to delete; the drawer is closed without one. */
  target: DeleteTarget | null;
  onClose: () => void;
}

function ProposeDeleteForm({ target, onClose }: { target: DeleteTarget; onClose: () => void }) {
  const what = KIND_LABELS[target.kind];
  const [title, setTitle] = useState(`Delete ${what} ${target.title}`);
  const [rationale, setRationale] = useState("");
  // The fixes chosen so far, one per rule, each at the seq the server gave it
  const [held, setHeld] = useState<ProposedOperationRequest[]>([]);
  const [done, setDone] = useState<ChangeProposal | null>(null);
  const create = useCreateChangeProposal({ silent: true });

  const operations = useMemo<ProposedOperationRequest[]>(
    () => [
      {
        seq: DELETE_SEQ,
        op: "delete",
        kind: target.kind,
        target_id: target.id,
        fields: {},
        rationale: rationale.trim() || null,
      },
      ...held,
    ],
    [target, rationale, held],
  );
  // The rationale and title don't change which rules a delete breaks or their fixes
  const previewRequest = useMemo<ChangeProposalCreateRequest>(
    () => ({
      taxonomy_id: target.taxonomyId,
      title: `Delete ${what} ${target.title}`,
      source: "user",
      review_only: false,
      supersedes: [],
      operations: operations.map((o) => (o.seq === DELETE_SEQ ? { ...o, rationale: null } : o)),
    }),
    [target, what, operations],
  );
  const preview = usePreviewChangeProposal(done ? null : previewRequest);
  const deleteOperation = preview.data?.operations.find((o) => o.seq === DELETE_SEQ);
  const uses = deleteOperation?.mapping_in_use?.uses ?? [];
  const open = uses.filter((u) => u.fixed_by_seq == null);
  const unfixed = open.filter((u) => u.owner_taxonomy_id === target.taxonomyId).length;
  // Another taxonomy's rule is fixed by a proposal there, never by this one (#1866: started
  // from here, or already open there)
  const waiting = open.filter((u) => u.fixed_elsewhere).length;
  const elsewhere = open.length - unfixed - waiting;

  // One fix per rule (or mapping's settings): a later choice replaces the
  // earlier one, even when the earlier one left the rule open and the server
  // then suggested another seq for it
  const sameTarget = (a: ProposedOperationRequest, b: ProposedOperationRequest) =>
    a.kind === b.kind && a.target_id === b.target_id;
  const hold = (operation: ProposedOperationRequest) =>
    setHeld((current) => [
      ...current.filter((o) => o.seq !== operation.seq && !sameTarget(o, operation)),
      operation,
    ]);
  const undo = (seq: number) => setHeld((current) => current.filter((o) => o.seq !== seq));
  // A held fix whose rule is still open (an edit that still names the entity):
  // the dry run shows no Undo for it, so it is counted here and can be cleared
  const ineffective = held.filter((o) =>
    open.some((u) => u.rule_id === o.target_id || u.mapping_id === o.target_id),
  ).length;
  const clearHeld =
    held.length > 0 ? (
      <Button
        variant="ghost"
        size="sm"
        onClick={() => setHeld([])}
        data-testid="propose-delete-clear-fixes"
      >
        Clear chosen fixes
      </Button>
    ) : null;

  if (done) {
    const fixes = done.operations.filter((o) => o.seq !== DELETE_SEQ).length;
    return (
      <div className="stack-lg" data-testid="propose-delete-done">
        <FormCallout variant="info" icon="check">
          Proposed in{" "}
          <ProposalLink proposalId={done.id} data-testid="propose-delete-proposal-link">
            {done.title}
          </ProposalLink>
          {fixes > 0
            ? `, with ${fixes} rule fix${fixes === 1 ? "" : "es"} applied ahead of the delete. `
            : ". "}
          Review it there to apply it.
        </FormCallout>
        <div className="propose-delete__footer">
          <Button variant="primary" onClick={onClose} data-testid="propose-delete-close">
            Done
          </Button>
        </div>
      </div>
    );
  }

  const submit = () => {
    create.reset();
    create.mutate(
      {
        ...previewRequest,
        title: title.trim() || previewRequest.title,
        operations,
      },
      { onSuccess: setDone },
    );
  };

  return (
    <div className="stack-lg" data-testid="propose-delete-form">
      <FormCallout variant="warn" icon="alert" data-testid="propose-delete-callout">
        Mapping rules name this {what}, so deleting it directly would break them. The delete goes in
        as a proposal instead. Pick a fix for each rule to add it to the proposal, applied ahead of
        the delete; a rule left unfixed blocks the delete until it is fixed in review.
      </FormCallout>
      {preview.isPending && (
        <p className="propose-delete__note" data-testid="propose-delete-loading">
          Finding the rules and their fixes…
        </p>
      )}
      {preview.error && (
        <FormCallout variant="error" icon="alert" data-testid="propose-delete-preview-error">
          {errorLines(preview.error).map((line, i) => (
            <div key={i}>{line}</div>
          ))}
          {clearHeld}
        </FormCallout>
      )}
      {deleteOperation && preview.data && (
        <section aria-label="Mapping rules this delete would break">
          <BlockedChangeFixes
            operation={deleteOperation}
            taxonomyId={target.taxonomyId}
            operations={preview.data.operations}
            busy={preview.isFetching || create.isPending}
            onDraft={hold}
            onUndo={undo}
            blockedChange={`the delete of ${KIND_LABELS[target.kind]} ${target.title}, not yet proposed`}
          />
        </section>
      )}
      <Field label="Title" htmlFor="propose-delete-title" required>
        <TextInput
          id="propose-delete-title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          data-testid="propose-delete-title"
        />
      </Field>
      <Field label="Why" hint="optional" htmlFor="propose-delete-rationale">
        <TextArea
          id="propose-delete-rationale"
          rows={2}
          value={rationale}
          onChange={(e) => setRationale(e.target.value)}
          data-testid="propose-delete-rationale"
        />
      </Field>
      {create.error && (
        <FormCallout variant="error" icon="alert" data-testid="propose-delete-error">
          {errorLines(create.error).map((line, i) => (
            <div key={i}>{line}</div>
          ))}
        </FormCallout>
      )}
      {deleteOperation && (
        <div className="propose-delete__summary">
          <p className="propose-delete__note" data-testid="propose-delete-summary">
            {open.length === 0
              ? "Every rule here is fixed: the proposal arrives unblocked."
              : [
                  unfixed > 0 &&
                    `${unfixed} rule${unfixed === 1 ? "" : "s"} still to fix, here or in review.`,
                  elsewhere > 0 &&
                    `${elsewhere} rule${elsewhere === 1 ? "" : "s"} of another taxonomy must be fixed there first.`,
                  waiting > 0 &&
                    `${waiting} rule${waiting === 1 ? " is" : "s are"} fixed by a proposal on another taxonomy, which must land first.`,
                  ineffective > 0 &&
                    `${ineffective} chosen fix${ineffective === 1 ? "" : "es"} still ${ineffective === 1 ? "leaves its" : "leave their"} rule naming it.`,
                ]
                  .filter(Boolean)
                  .join(" ")}
          </p>
          {ineffective > 0 && clearHeld}
        </div>
      )}
      <div className="propose-delete__footer">
        <Button variant="ghost" onClick={onClose} data-testid="propose-delete-cancel">
          Cancel
        </Button>
        <Button
          variant="danger"
          onClick={submit}
          disabled={create.isPending || preview.isFetching || !title.trim()}
          data-testid="propose-delete-submit"
        >
          Propose delete
        </Button>
      </div>
    </div>
  );
}

/**
 * Delete a class or relationship type that mapping rules name, as a proposal
 * (#1870): the rules it would break, each with the fixes review offers
 * (BlockedChangeFixes over a dry run of the proposal), and Propose delete,
 * which starts one proposal with the delete and every fix chosen here. A fix
 * keeps the seq the server gave it: one after the delete still applies ahead
 * of it, so the proposal arrives with those rules fixed.
 */
export function ProposeDeleteDrawer({ target, onClose }: ProposeDeleteDrawerProps) {
  const ref = useRef<HTMLDivElement>(null);
  // Every open Heimdall drawer closes on Escape (tinkermonkey/heimdall#472).
  // While a rule's edit drawer is open inside this one, Escape is meant for
  // that drawer alone: closing this one too would drop the fixes held so far.
  const close = () => {
    if (ref.current?.querySelector('[role="dialog"]:not([data-open="false"])')) return;
    onClose();
  };
  return (
    <Drawer
      ref={ref}
      isOpen={!!target}
      onClose={close}
      title={target ? `Propose deleting ${target.title}` : ""}
      position="right"
      width="min(520px, 100vw)"
      className="propose-delete__drawer"
      data-testid="propose-delete"
    >
      {target && <ProposeDeleteForm key={target.id} target={target} onClose={onClose} />}
    </Drawer>
  );
}
