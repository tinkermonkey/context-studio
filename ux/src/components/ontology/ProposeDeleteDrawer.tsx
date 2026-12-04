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

/** The removal's seq: a fix the server suggests takes a seq ahead of it (0) or after. */
const DELETE_SEQ = 1;

const KIND_LABELS = {
  class: "class",
  property: "relationship type",
  attribute: "attribute",
} as const;

export interface DeleteTarget {
  kind: keyof typeof KIND_LABELS;
  id: string;
  title: string;
  /** The taxonomy the proposal is on: the entity's own. */
  taxonomyId: string;
  /**
   * For an attribute: remove only this allowed value (#1949), an update that
   * keeps the others, instead of deleting the attribute. clearsDefault: the
   * value is the attribute's default, which the update clears with it.
   */
  removeValue?: { value: string; allowedValues: string[]; clearsDefault?: boolean };
}

interface ProposeDeleteDrawerProps {
  /** What to remove; the drawer is closed without one. */
  target: DeleteTarget | null;
  onClose: () => void;
}

/** The proposal's own change, at seq 1: the delete, or the allowed-value removal. */
function removalOperation(target: DeleteTarget): ProposedOperationRequest {
  const { kind, id, removeValue } = target;
  if (removeValue) {
    const kept = removeValue.allowedValues.filter((v) => v !== removeValue.value);
    // The default must stay an allowed value: removing it clears the default (null)
    const fields = removeValue.clearsDefault
      ? { allowed_values: kept, default_value: null }
      : { allowed_values: kept };
    return { seq: DELETE_SEQ, op: "update", kind, target_id: id, fields };
  }
  return { seq: DELETE_SEQ, op: "delete", kind, target_id: id, fields: {} };
}

/** The proposal's default title, the drawer's title, and how the text names the removal. */
function removalWords(target: DeleteTarget) {
  const what = KIND_LABELS[target.kind];
  if (target.removeValue) {
    const value = target.removeValue.value;
    return {
      title: `Remove allowed value ${value} of attribute ${target.title}`,
      heading: `Propose removing ${value} from ${target.title}`,
      change: "removal",
      action: "Propose removal",
      intro: `Mapping rules name this attribute, so removing its allowed value ${value} directly could break the ones that test it. The removal goes in as a proposal instead${
        target.removeValue.clearsDefault ? `, and clears the default, ${value}` : ""
      }.`,
    };
  }
  return {
    title: `Delete ${what} ${target.title}`,
    heading: `Propose deleting ${target.title}`,
    change: "delete",
    action: "Propose delete",
    intro: `Mapping rules name this ${what}, so deleting it directly would break them. The delete goes in as a proposal instead.`,
  };
}

function ProposeDeleteForm({ target, onClose }: { target: DeleteTarget; onClose: () => void }) {
  const words = removalWords(target);
  const [title, setTitle] = useState(words.title);
  const [rationale, setRationale] = useState("");
  // The fixes chosen so far, one per rule, each at the seq the server gave it
  const [held, setHeld] = useState<ProposedOperationRequest[]>([]);
  const [done, setDone] = useState<ChangeProposal | null>(null);
  const create = useCreateChangeProposal({ silent: true });

  const operations = useMemo<ProposedOperationRequest[]>(
    () => [{ ...removalOperation(target), rationale: rationale.trim() || null }, ...held],
    [target, rationale, held],
  );
  // The rationale and title don't change which rules a removal breaks or their fixes
  const previewRequest = useMemo<ChangeProposalCreateRequest>(
    () => ({
      taxonomy_id: target.taxonomyId,
      title: words.title,
      source: "user",
      review_only: false,
      supersedes: [],
      operations: operations.map((o) => (o.seq === DELETE_SEQ ? { ...o, rationale: null } : o)),
    }),
    [target, words.title, operations],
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
            ? `, with ${fixes} rule fix${fixes === 1 ? "" : "es"} applied ahead of the ${words.change}. `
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
      {deleteOperation && uses.length === 0 ? (
        // Rules name the attribute, but none tests the value removed
        <FormCallout variant="info" icon="info" data-testid="propose-delete-callout">
          Mapping rules name this {KIND_LABELS[target.kind]}, but none breaks if the {words.change}{" "}
          goes ahead. It goes in as a proposal, to apply in review.
        </FormCallout>
      ) : (
        <FormCallout variant="warn" icon="alert" data-testid="propose-delete-callout">
          {words.intro} Pick a fix for each rule to add it to the proposal, applied ahead of the{" "}
          {words.change}; a rule left unfixed blocks the {words.change} until it is fixed in review.
        </FormCallout>
      )}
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
        <section aria-label={`Mapping rules this ${words.change} would break`}>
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
            {uses.length === 0
              ? "No mapping rule tests what it removes: the proposal arrives unblocked."
              : open.length === 0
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
          {words.action}
        </Button>
      </div>
    </div>
  );
}

/**
 * Delete a class, relationship type or attribute that mapping rules name, or
 * remove one of an attribute's allowed values (#1949), as a proposal (#1870):
 * the rules it would break, each with the fixes review offers
 * (BlockedChangeFixes over a dry run of the proposal), and Propose, which
 * starts one proposal with the removal and every fix chosen here. A fix keeps
 * the seq the server gave it: one after the removal still applies ahead of
 * it, so the proposal arrives with those rules fixed.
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
      title={target ? removalWords(target).heading : ""}
      position="right"
      width="min(520px, 100vw)"
      className="propose-delete__drawer"
      data-testid="propose-delete"
    >
      {target && (
        <ProposeDeleteForm
          key={`${target.id}:${target.removeValue?.value ?? ""}`}
          target={target}
          onClose={onClose}
        />
      )}
    </Drawer>
  );
}
