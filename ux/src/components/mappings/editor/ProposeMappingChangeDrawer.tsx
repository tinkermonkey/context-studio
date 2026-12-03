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
  useChangeProposals,
  useCreateChangeProposal,
} from "@/api/hooks/proposals";
import type { Mapping, MappingRule, RuleReference } from "@/api/services/mappings";
import type { ChangeProposal, ProposedOperationRequest } from "@/api/services/proposals";
import { ProposalLink } from "@/components/proposals/ProposalLink";
import { RuleLine } from "../RuleLine";
import { isRuleKind, ruleLine } from "../ruleModel";
import { RuleEditor, fieldsOf, type EditedKind } from "./RuleEditor";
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
}

/** A proposal the change goes into, at a given seq (review's fix for a blocked change, #1865). */
export interface MappingChangeTarget {
  proposalId: string;
  /** The seq the server suggests: ahead of the change it unblocks when one is free. */
  seq: number;
}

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

function Result({ proposal, onClose }: { proposal: ChangeProposal; onClose: () => void }) {
  const added = proposal.operations.reduce((a, b) => (b.seq > a.seq ? b : a));
  return (
    <div className="stack-lg" data-testid="propose-mapping-change-done">
      <FormCallout variant="info" icon="check">
        Added as operation #{added.seq} of{" "}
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
  const [chosen, setChosen] = useState<string>(NEW_PROPOSAL);
  const [title, setTitle] = useState(`Fix mapping ${mapping.identifier}`);
  const [missing, setMissing] = useState<string[]>([]);
  const [done, setDone] = useState<ChangeProposal | null>(null);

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

  if (done) return <Result proposal={done} onClose={onClose} />;

  const submit = () => {
    if (draft.op === "update") {
      const empty = missingFields(fields, cleaned);
      setMissing(empty);
      if (empty.length > 0) return;
    }
    amend.reset();
    create.reset();
    const operation = draftOperation(mapping, draft, cleaned, rationale);
    if (target) {
      amend.mutate(
        { id: target.proposalId, operations: [{ ...operation, seq: target.seq }] },
        { onSuccess: onClose },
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
        { onSuccess: setDone },
      );
    } else {
      amend.mutate({ id: chosen, operations: [operation] }, { onSuccess: setDone });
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
          Adds to this proposal as operation #{target.seq}, ahead of the change it unblocks.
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
            onChange={setChosen}
            data-testid="propose-mapping-change-proposal"
          >
            <Select.Item value={NEW_PROPOSAL}>Start a new proposal</Select.Item>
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
          disabled={saving}
          data-testid="propose-mapping-change-submit"
        >
          {target || chosen !== NEW_PROPOSAL ? "Add to the proposal" : "Start the proposal"}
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
          key={`${draft.rule?.id ?? "settings"}-${draft.op}-${JSON.stringify(draft.value ?? null)}`}
          mapping={mapping}
          draft={draft}
          target={target}
          onClose={onClose}
        />
      )}
    </Drawer>
  );
}
