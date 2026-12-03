import { useMemo, useState } from "react";
import {
  Button,
  Drawer,
  Field,
  FormCallout,
  Select,
  TextArea,
  TextInput,
} from "@tinkermonkey/heimdall-ui";
import { ApiError } from "@/api/client/interceptors";
import { useMappingChoices } from "@/api/hooks/mappings";
import {
  useAmendChangeProposal,
  useChangeProposal,
  useChangeProposals,
  useCreateChangeProposal,
} from "@/api/hooks/proposals";
import type { Mapping, MappingRule, RuleReference } from "@/api/services/mappings";
import type {
  ChangeProposal,
  ProposedOperation,
  ProposedOperationRequest,
} from "@/api/services/proposals";
import { ProposalLink } from "@/components/proposals/ProposalLink";
import { RuleLine } from "../RuleLine";
import { isRuleKind, ruleLine } from "../ruleModel";
import { RuleEditor, fieldsOf, type EditedKind } from "./RuleEditor";
import { existingRuleChange, isEditable } from "./existingChange";
import { cleanParams, missingFields } from "./ruleFields";
import "./ruleEditor.css";

type Params = Record<string, unknown>;

/** What a person is about to propose: a change to one rule or the settings. */
export interface MappingChangeDraft {
  /** The rule changed; none for the mapping's settings. */
  rule?: MappingRule;
  op: "update" | "delete";
  /** Where the editor starts (a suggested fix's params or settings); else as they are. */
  value?: Params;
  /** Why, to start from (a suggested fix's summary). */
  rationale?: string;
  /**
   * An open proposal to add it to, picked for the person: the one whose
   * delete puts the rule at risk (#1868). Listed even when it isn't one of
   * the people's own.
   */
  proposal?: { id: string; title: string };
  /** Add it ahead of this operation of that proposal (the delete it unblocks). */
  before?: number;
}

/**
 * Where the change goes, at a given seq: a proposal (review's fix for a blocked
 * change, #1865), or with onDraft back to the caller, for a delete not yet
 * proposed (#1870).
 */
export type MappingChangeTarget = {
  /** The seq the server suggests: ahead of the change it unblocks when one is free. */
  seq: number;
} & (
  | { proposalId: string; onDraft?: never }
  | { proposalId?: never; onDraft: (operation: ProposedOperationRequest) => void }
);

interface ProposeMappingChangeDrawerProps {
  mapping: Mapping;
  /** The change to propose; the drawer is closed without one. */
  draft: MappingChangeDraft | null;
  /** Given, the change goes into this proposal at this seq, and the drawer closes when it does. */
  target?: MappingChangeTarget;
  onClose: () => void;
}

const NEW_PROPOSAL = "__new__";
/** The open proposals listed to add to: more than a person would pick from. */
const OPEN_PROPOSALS_LIMIT = 100;

/** The 422's per-operation messages, else the error's own. */
export function errorLines(error: unknown): string[] {
  if (error instanceof ApiError) {
    const errors = (error.body as { errors?: Array<{ message?: string }> } | undefined)?.errors;
    const messages = (errors ?? []).map((e) => e.message).filter((m): m is string => !!m);
    return messages.length > 0 ? messages : [error.detail];
  }
  return [error instanceof Error ? error.message : "The proposal could not be saved"];
}

/** What a proposal's operation on the rule (or the settings) does, as a person reads it. */
function ExistingChange({
  operation,
  rule,
  nameOf,
}: {
  operation: ProposedOperation;
  rule: MappingRule | undefined;
  nameOf: (id: string) => string;
}) {
  const fields = (operation.fields ?? {}) as Params;
  if (operation.op === "delete") {
    return <span>Deletes this rule.</span>;
  }
  if (rule) {
    const kind = isRuleKind(rule.kind) ? rule.kind : undefined;
    return (
      <RuleLine
        line={ruleLine(kind, (fields.params ?? {}) as Params)}
        label={({ id }) => ({ text: nameOf(id) })}
        data-testid="propose-mapping-change-existing-line"
      />
    );
  }
  const settings = (fields.settings ?? {}) as Params;
  return Object.keys(settings).length === 0 ? (
    <span>Clears the settings.</span>
  ) : (
    <code className="propose-mapping-change__settings">{JSON.stringify(settings)}</code>
  );
}

/** Names for the ids a rule or the settings name, from what the API resolved. */
function referenceLabels(references: RuleReference[]): Map<string, string> {
  return new Map(references.map((r) => [r.entity_id, r.title || r.identifier || r.entity_id]));
}

/** The operation a draft proposes, with no seq (the proposal gives it one). */
export function draftOperation(
  mapping: Mapping,
  draft: MappingChangeDraft,
  value: Params,
  rationale: string,
): Omit<ProposedOperationRequest, "seq"> {
  const why = rationale.trim() || null;
  if (draft.rule) {
    return draft.op === "delete"
      ? { op: "delete", kind: "mapping_rule", target_id: draft.rule.id, fields: {}, rationale: why }
      : {
          op: "update",
          kind: "mapping_rule",
          target_id: draft.rule.id,
          fields: { params: value },
          rationale: why,
        };
  }
  return {
    op: "update",
    kind: "mapping",
    target_id: mapping.id,
    fields: { settings: draft.op === "delete" ? {} : value },
    rationale: why,
  };
}

function Result({
  proposal,
  replaced,
  mapping,
  rule,
  onClose,
}: {
  proposal: ChangeProposal;
  replaced: boolean;
  mapping: Mapping;
  rule: MappingRule | undefined;
  onClose: () => void;
}) {
  // A proposal holds one operation on a rule: the one just added or edited
  const added =
    existingRuleChange(proposal, mapping, rule) ??
    proposal.operations.reduce((a, b) => (b.seq > a.seq ? b : a));
  return (
    <div className="stack-lg" data-testid="propose-mapping-change-done">
      <FormCallout variant="info" icon="check">
        {replaced ? "Edited" : "Added as"} operation #{added.seq} of{" "}
        <ProposalLink
          proposalId={proposal.id}
          operationId={added.id}
          data-testid="propose-mapping-change-proposal-link"
        >
          {proposal.title}
        </ProposalLink>
        {added.status === "applied"
          ? ". The taxonomy's approval policy applied it."
          : ". Review it there to apply it."}
      </FormCallout>
      <div className="propose-mapping-change__footer">
        <Button variant="primary" onClick={onClose} data-testid="propose-mapping-change-close">
          Done
        </Button>
      </div>
    </div>
  );
}

function ProposeForm({
  mapping,
  draft,
  target,
  onClose,
}: {
  mapping: Mapping;
  draft: MappingChangeDraft;
  target?: MappingChangeTarget;
  onClose: () => void;
}) {
  const kind: EditedKind = draft.rule
    ? isRuleKind(draft.rule.kind)
      ? draft.rule.kind
      : "element"
    : "settings";
  const current = (draft.rule ? draft.rule.params : mapping.settings) as Params;
  const [value, setValue] = useState<Params>(draft.value ?? current);
  const [rationale, setRationale] = useState(draft.rationale ?? "");
  // A new proposal unless the person picks an open one: adding to one is a
  // choice, and the list arriving later never changes what they picked.
  const [chosen, setChosen] = useState<string>(
    target ? (target.proposalId ?? NEW_PROPOSAL) : (draft.proposal?.id ?? NEW_PROPOSAL),
  );
  // The chosen proposal's operation on this rule that the person chose to edit instead
  const [replacing, setReplacing] = useState<ProposedOperation | null>(null);
  const [title, setTitle] = useState(`Fix mapping ${mapping.identifier}`);
  const [missing, setMissing] = useState<string[]>([]);
  const [done, setDone] = useState<{ proposal: ChangeProposal; replaced: boolean } | null>(null);

  const taxonomyId = mapping.source_taxonomy.id;
  const { data: choices } = useMappingChoices(mapping.id, draft.op === "update");
  // People's own open proposals; a client's (DR, House) or a pipeline's are
  // theirs to change, not this page's.
  const { data: open } = useChangeProposals(
    {
      taxonomy_id: taxonomyId,
      status: "open",
      source: "user",
      fields: "summary",
      limit: OPEN_PROPOSALS_LIMIT,
    },
    { enabled: !target },
  );
  const { data: picked } = useChangeProposal(chosen === NEW_PROPOSAL ? "" : chosen);
  const existing =
    chosen === NEW_PROPOSAL ? undefined : existingRuleChange(picked, mapping, draft.rule);
  // Held until the person edits that operation instead or picks another proposal (#1934)
  const blocked = !!existing && replacing?.id !== existing.id;
  const amend = useAmendChangeProposal();
  const create = useCreateChangeProposal({ silent: true });
  const saving = amend.isPending || create.isPending;
  const error = amend.error ?? create.error;

  const labels = useMemo(
    () => referenceLabels(draft.rule ? draft.rule.references : mapping.settings_references),
    [draft.rule, mapping.settings_references],
  );
  // Every entity either side offers, by id, to name what the edited rule names.
  const names = useMemo(() => {
    const all = choices
      ? (["source", "target"] as const).flatMap((side) =>
          (["classes", "predicates", "relationship_types", "attributes"] as const).flatMap(
            (of) => choices[side][of],
          ),
        )
      : [];
    return new Map(all.map((c) => [c.id, c.title]));
  }, [choices]);
  const fields = fieldsOf(kind);
  const cleaned = cleanParams(fields, value);

  if (done)
    return (
      <Result
        proposal={done.proposal}
        replaced={done.replaced}
        mapping={mapping}
        rule={draft.rule}
        onClose={onClose}
      />
    );

  const choose = (id: string) => {
    setChosen(id);
    setReplacing(null);
  };

  const editInstead = (operation: ProposedOperation) => {
    setReplacing(operation);
    const fields = (operation.fields ?? {}) as Params;
    const proposed = draft.rule ? fields.params : fields.settings;
    if (draft.op === "update" && operation.op === "update" && proposed) {
      setValue(proposed as Params);
      setMissing([]);
    }
    if (!rationale.trim() && operation.rationale) setRationale(operation.rationale);
  };

  const submit = () => {
    if (draft.op === "update") {
      const empty = missingFields(fields, cleaned);
      setMissing(empty);
      if (empty.length > 0) return;
    }
    amend.reset();
    create.reset();
    if (blocked) return;
    const operation = draftOperation(mapping, draft, cleaned, rationale);
    // Review's fix goes back to the review, which shows it; elsewhere the drawer says what it did
    const finish = (replaced: boolean) => (proposal: ChangeProposal) =>
      target ? onClose() : setDone({ proposal, replaced });
    if (target?.onDraft) {
      target.onDraft({ ...operation, seq: target.seq });
      onClose();
    } else if (target && !replacing) {
      amend.mutate(
        { id: target.proposalId, operations: [{ ...operation, seq: target.seq }] },
        { onSuccess: finish(false) },
      );
    } else if (chosen === NEW_PROPOSAL) {
      create.mutate(
        {
          taxonomy_id: taxonomyId,
          title: title.trim() || `Fix mapping ${mapping.identifier}`,
          source: "user",
          review_only: false,
          supersedes: [],
          operations: [{ ...operation, seq: 1 }],
        },
        { onSuccess: finish(false) },
      );
    } else if (replacing) {
      amend.mutate(
        { id: chosen, replace: [{ ...operation, seq: replacing.seq }] },
        { onSuccess: finish(true) },
      );
    } else {
      const before = chosen === draft.proposal?.id ? draft.before : undefined;
      amend.mutate({ id: chosen, operations: [operation], before }, { onSuccess: finish(false) });
    }
  };

  const ruleKind = draft.rule && isRuleKind(draft.rule.kind) ? draft.rule.kind : undefined;
  return (
    <div className="stack-lg" data-testid="propose-mapping-change-form">
      {draft.rule && (
        <section className="propose-mapping-change__section" aria-label="The rule now">
          <span className="propose-mapping-change__label">Now</span>
          <RuleLine
            line={ruleLine(ruleKind, draft.rule.params)}
            label={({ id }) => ({ text: labels.get(id) ?? id })}
            tone={draft.op === "delete" ? "removed" : "before"}
            data-testid="propose-mapping-change-before"
          />
        </section>
      )}
      {draft.op === "delete" ? (
        <FormCallout variant="warn" icon="alert" data-testid="propose-mapping-change-delete">
          {draft.rule
            ? "Proposes deleting this rule. The rules after it move up one place."
            : "Proposes clearing the mapping's settings: no classes merged by name, the default fold depth."}
        </FormCallout>
      ) : (
        <>
          <RuleEditor
            kind={kind}
            value={value}
            onChange={(next) => {
              setValue(next);
              setMissing([]);
            }}
            choices={choices}
            labels={labels}
          />
          {draft.rule && (
            <section className="propose-mapping-change__section" aria-label="The rule after">
              <span className="propose-mapping-change__label">After</span>
              <RuleLine
                line={ruleLine(ruleKind, cleaned)}
                label={({ id }) => ({ text: names.get(id) ?? labels.get(id) ?? id })}
                data-testid="propose-mapping-change-after"
              />
            </section>
          )}
        </>
      )}
      {missing.length > 0 && (
        <FormCallout variant="error" icon="alert" data-testid="propose-mapping-change-missing">
          Still needed: {missing.join(", ")}.
        </FormCallout>
      )}
      <Field label="Why" hint="optional" htmlFor="propose-mapping-change-rationale">
        <TextArea
          id="propose-mapping-change-rationale"
          value={rationale}
          onChange={(e) => setRationale(e.target.value)}
          rows={2}
          data-testid="propose-mapping-change-rationale"
        />
      </Field>
      {target ? (
        <p className="propose-mapping-change__target" data-testid="propose-mapping-change-target">
          {target.onDraft
            ? "Goes into the delete's proposal, applied ahead of the delete."
            : `Adds to this proposal as operation #${target.seq}, ahead of the change it unblocks.`}
        </p>
      ) : (
        <Field
          label="Proposal"
          hint={`on ${mapping.source_taxonomy.title ?? "the source taxonomy"}`}
          htmlFor="propose-mapping-change-proposal"
        >
          <Select
            id="propose-mapping-change-proposal"
            value={chosen}
            onChange={choose}
            data-testid="propose-mapping-change-proposal"
          >
            <Select.Item value={NEW_PROPOSAL}>Start a new proposal</Select.Item>
            {draft.proposal && !open?.items.some((p) => p.id === draft.proposal?.id) && (
              <Select.Item value={draft.proposal.id}>Add to: {draft.proposal.title}</Select.Item>
            )}
            {(open?.items ?? []).map((proposal) => (
              <Select.Item key={proposal.id} value={proposal.id}>
                Add to: {proposal.title}
              </Select.Item>
            ))}
          </Select>
        </Field>
      )}
      {!target && chosen === NEW_PROPOSAL && (
        <Field label="Title" htmlFor="propose-mapping-change-title" required>
          <TextInput
            id="propose-mapping-change-title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            data-testid="propose-mapping-change-title"
          />
        </Field>
      )}
      {existing && blocked && (
        <FormCallout variant="warn" icon="alert" data-testid="propose-mapping-change-existing">
          <div className="stack-sm">
            <span>
              This proposal already changes {draft.rule ? "this rule" : "the settings"}:{" "}
              <ProposalLink
                proposalId={chosen}
                operationId={existing.id}
                data-testid="propose-mapping-change-existing-link"
              >
                operation #{existing.seq}
              </ProposalLink>{" "}
              ({existing.status}). A proposal holds one change to a rule.
            </span>
            <ExistingChange
              operation={existing}
              rule={draft.rule}
              nameOf={(id) => names.get(id) ?? labels.get(id) ?? id}
            />
            <div className="propose-mapping-change__choices">
              {isEditable(existing) && (
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => editInstead(existing)}
                  data-testid="propose-mapping-change-edit-existing"
                >
                  Edit that change instead
                </Button>
              )}
              {!target && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => choose(NEW_PROPOSAL)}
                  data-testid="propose-mapping-change-pick-another"
                >
                  Start a new proposal instead
                </Button>
              )}
            </div>
          </div>
        </FormCallout>
      )}
      {replacing && !blocked && (
        <FormCallout variant="info" icon="info" data-testid="propose-mapping-change-replacing">
          Editing operation #{replacing.seq} of this proposal: submitting replaces it.
        </FormCallout>
      )}
      {error && (
        <FormCallout variant="error" icon="alert" data-testid="propose-mapping-change-error">
          {errorLines(error).map((line, index) => (
            <div key={index}>{line}</div>
          ))}
        </FormCallout>
      )}
      <div className="propose-mapping-change__footer">
        <Button variant="ghost" onClick={onClose} data-testid="propose-mapping-change-cancel">
          Cancel
        </Button>
        <Button
          variant="primary"
          onClick={submit}
          disabled={saving || blocked}
          data-testid="propose-mapping-change-submit"
        >
          {target?.onDraft
            ? "Use this fix"
            : chosen === NEW_PROPOSAL
              ? "Start the proposal"
              : replacing && !blocked
                ? `Replace operation #${replacing.seq}`
                : "Add to the proposal"}
        </Button>
      </div>
    </div>
  );
}

/**
 * Propose a change to a mapping rule, or the mapping's settings: edit it in
 * the rule editor (or start from a suggested fix), or delete it, and start a
 * proposal on the mapping's source taxonomy, or add the operation to one of
 * the people's open proposals there.
 */
export function ProposeMappingChangeDrawer({
  mapping,
  draft,
  target,
  onClose,
}: ProposeMappingChangeDrawerProps) {
  const what = draft?.rule
    ? `${draft.rule.kind} rule #${draft.rule.position + 1}${draft.rule.identifier ? ` '${draft.rule.identifier}'` : ""}`
    : "the settings";
  return (
    <Drawer
      isOpen={!!draft}
      onClose={onClose}
      title={
        draft ? `${draft.op === "delete" ? "Propose deleting" : "Propose a change to"} ${what}` : ""
      }
      position="right"
      width="min(520px, 100vw)"
      className="propose-mapping-change__drawer"
      data-testid="propose-mapping-change"
    >
      {draft && (
        // A new draft starts a new form (the key resets its state).
        <ProposeForm
          key={`${draft.rule?.id ?? "settings"}-${draft.op}-${draft.proposal?.id ?? ""}-${JSON.stringify(draft.value ?? null)}`}
          mapping={mapping}
          draft={draft}
          target={target}
          onClose={onClose}
        />
      )}
    </Drawer>
  );
}
