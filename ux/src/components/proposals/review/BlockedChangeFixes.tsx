import { useId, useMemo, useState } from "react";
import { Button, FormCallout } from "@tinkermonkey/heimdall-ui";
import { useMapping, useMappingChoices } from "@/api/hooks/mappings";
import {
  useAmendChangeProposal,
  useChangeProposals,
  useProposeRuleFixes,
} from "@/api/hooks/proposals";
import type { MappingUse, SuggestedFix } from "@/api/services/mappings";
import type {
  ProposedOperation,
  ProposedOperationRequest,
  RuleFixOperationRequest,
} from "@/api/services/proposals";
import {
  ProposeMappingChangeDrawer,
  errorLines,
  type MappingChangeDraft,
  type MappingChangeTarget,
} from "@/components/mappings/editor/ProposeMappingChangeDrawer";
import { EntityLink } from "@/components/entity/EntityLink";
import { ProposalLink } from "@/components/proposals/ProposalLink";
import { mappingUseText } from "../decisionModel";
import "./review.css";

const BASIS_TEXT: Record<string, string> = {
  successor: "The replacement this proposal names",
  parent: "The parent class",
  same_name: "The same name on the taxonomy",
};

/** What a rule would match once a fix applies: "Would then match 3 individuals: Ada, Bo, Cy". */
export function effectText(fix: SuggestedFix): string | undefined {
  const effect = fix.effect;
  if (!effect) return undefined;
  const what = effect.count === 1 ? effect.matches.replace(/s$/, "") : effect.matches;
  const shown = effect.sample ?? [];
  const sample = shown.map((m) => m.title).join(", ");
  const more = effect.count > shown.length ? ", …" : "";
  const named = effect.names_new
    ? " (it names something this proposal creates, which has no data yet)"
    : "";
  return `Would then match ${effect.count} ${what}${sample ? `: ${sample}${more}` : ""}${named}`;
}

/** The seq a rule's fixes take in this proposal (one per rule), when they go in it. */
export function fixSeq(fixes: SuggestedFix[]): number | undefined {
  const seq = fixes.find((f) => f.in_this_proposal)?.operation.seq;
  return typeof seq === "number" ? seq : undefined;
}

const KIND_LABELS: Record<string, string> = {
  narrow_guard: "Narrow the guard",
  drop_parts: "Drop the parts that name it",
  edit_settings: "Edit the settings as suggested",
};

/** A fix's button label: a settings fix says what it names instead, or that it leaves it out. */
function fixLabel(fix: SuggestedFix, nameOf: (id: string | null | undefined) => string): string {
  if (fix.kind !== "edit_settings") return KIND_LABELS[fix.kind];
  return fix.replacement_id ? `Name ${nameOf(fix.replacement_id)} instead` : "Leave it out";
}

interface UseFixesProps {
  use: MappingUse;
  index: number;
  proposalId: string | undefined;
  /** Fixes are held by the caller (a delete not yet proposed, #1870), not added to a proposal. */
  drafting: boolean;
  taxonomyId: string;
  operations: ProposedOperation[];
  busy: boolean;
  onAdd: (fix: SuggestedFix) => void;
  onEdit: (use: MappingUse, seq: number) => void;
  /** Take back a held fix, by its seq (drafting only). */
  onUndo?: (seq: number) => void;
  /** Propose a fix for a rule of another taxonomy on that taxonomy (#1866), where the user chose. */
  onStartElsewhere: (fix: SuggestedFix, into: RuleFixInto) => void;
}

/** Where a fix for another taxonomy's rule goes: an open proposal there, or a new one. */
export type RuleFixInto =
  | { into_proposal_id: string }
  | { new_proposal: true }
  /** None open when the list was read: the server starts one, or joins the one opened since. */
  | Record<string, never>;

/** The value of the "a new proposal" choice. */
const NEW_PROPOSAL = "new";

/** One rule (or the settings) a blocked change names, and what fixes it. */
function UseFixes({
  use,
  index,
  proposalId,
  drafting,
  taxonomyId,
  operations,
  busy,
  onAdd,
  onEdit,
  onUndo,
  onStartElsewhere,
}: UseFixesProps) {
  const open = drafting || !!proposalId;
  const testId = `review-blocked-fix-${index}`;
  const ruleId = useId();
  const own = use.owner_taxonomy_id === taxonomyId;
  const fixes = use.suggested_fixes ?? [];
  // A rule of this taxonomy's fixes go in this proposal; another's go on its own taxonomy (#1866).
  const offered = fixes.filter((f) => f.in_this_proposal === own);
  const retargets = offered.filter((f) => f.kind === "retarget_rule");
  const others = offered.filter((f) => f.kind in KIND_LABELS);
  const { data: choices } = useMappingChoices(
    use.mapping_id,
    open && (retargets.length > 0 || others.some((f) => !!f.replacement_id)),
  );
  // A candidate's name: an entity either side offers, or a create of this proposal ("$ref").
  const nameOf = useMemo(() => {
    const titles = new Map<string, string>();
    for (const side of ["source", "target"] as const) {
      for (const of of ["classes", "predicates", "relationship_types", "attributes"] as const) {
        for (const choice of choices?.[side][of] ?? []) titles.set(choice.id, choice.title);
      }
    }
    return (id: string | null | undefined) => {
      if (!id) return "the replacement";
      if (id.startsWith("$")) {
        const create = operations.find((o) => o.ref === id.slice(1));
        const title = create?.fields?.title;
        return typeof title === "string" ? title : id;
      }
      return titles.get(id) ?? id;
    };
  }, [choices, operations]);

  const seq = fixSeq(fixes);
  const removal = offered.find((f) => f.kind === "delete_rule");
  const ownerTitle = use.owner_taxonomy_title ?? "another taxonomy";

  // Another taxonomy's rule: its open proposals, so the user picks the one the fix joins
  // when there are several (#1866); with one it joins that, with none a new one starts
  const startable = open && !own && !use.fixed_elsewhere && offered.length > 0;
  const ownerOpen = useChangeProposals(
    { taxonomy_id: use.owner_taxonomy_id, status: "open", fields: "summary", limit: 50 },
    { enabled: startable },
  );
  const openThere = ownerOpen.data?.items ?? [];
  const [into, setInto] = useState("");
  const startInto = (fix: SuggestedFix) => {
    if (openThere.length === 1) onStartElsewhere(fix, { into_proposal_id: openThere[0].id });
    else if (openThere.length === 0) onStartElsewhere(fix, {});
    else if (into === NEW_PROPOSAL) onStartElsewhere(fix, { new_proposal: true });
    else onStartElsewhere(fix, { into_proposal_id: into });
  };
  const choosing = openThere.length > 1;

  /** The fixes as actions: each retarget with where it comes from and its effect, then the rest. */
  const fixActions = (
    onPick: (fix: SuggestedFix) => void,
    prefix: string,
    edit?: () => void,
    locked = false,
  ) => (
    <>
      {retargets.length > 0 && (
        <ul className="review-blocked-fix__options" aria-label="Point the rule at">
          {retargets.map((fix, i) => (
            <li key={i} className="review-blocked-fix__option">
              <Button
                variant="secondary"
                size="sm"
                disabled={busy || locked}
                onClick={() => onPick(fix)}
                aria-describedby={`${ruleId} ${ruleId}-why-${i}`}
                data-testid={`${prefix}-retarget-${i}`}
              >
                Point at {nameOf(fix.replacement_id)}
              </Button>
              <span
                id={`${ruleId}-why-${i}`}
                className="review-muted"
                data-testid={`${prefix}-retarget-${i}-why`}
              >
                {[fix.basis ? (BASIS_TEXT[fix.basis] ?? fix.basis) : undefined, effectText(fix)]
                  .filter(Boolean)
                  .join(". ")}
              </span>
            </li>
          ))}
        </ul>
      )}
      <div className="review-blocked-fix__actions">
        {removal && (
          <Button
            variant="secondary"
            size="sm"
            disabled={busy || locked}
            onClick={() => onPick(removal)}
            aria-describedby={ruleId}
            data-testid={`${prefix}-remove`}
          >
            Remove rule
          </Button>
        )}
        {others.map((fix, i) => (
          <Button
            key={i}
            variant="secondary"
            size="sm"
            disabled={busy || locked}
            title={fix.summary}
            onClick={() => onPick(fix)}
            aria-describedby={ruleId}
            data-testid={`${prefix}-${fix.kind}-${i}`}
          >
            {fixLabel(fix, nameOf)}
          </Button>
        ))}
        {edit && (
          <Button
            variant="ghost"
            size="sm"
            disabled={busy || locked}
            onClick={edit}
            aria-describedby={ruleId}
            data-testid={`${prefix}-edit`}
          >
            {use.rule_id ? "Edit rule" : "Edit settings"}
          </Button>
        )}
      </div>
    </>
  );

  const elsewhere = use.fixed_elsewhere;

  let body;
  if (use.fixed_by_seq != null) {
    body = (
      <span className="review-blocked-fix__fixed">
        <span className="review-muted" data-testid={`${testId}-fixed`}>
          {drafting
            ? "Fixed by a change this proposal will make first."
            : `Fixed by operation #${use.fixed_by_seq}, which applies first.`}
        </span>
        {drafting && onUndo && (
          <Button
            variant="ghost"
            size="sm"
            disabled={busy}
            onClick={() => onUndo(use.fixed_by_seq as number)}
            aria-describedby={ruleId}
            data-testid={`${testId}-undo`}
          >
            Undo fix
          </Button>
        )}
      </span>
    );
  } else if (!own) {
    body = (
      <>
        <span className="review-muted" data-testid={`${testId}-elsewhere`}>
          This rule belongs to{" "}
          <EntityLink
            kind="taxonomy"
            id={use.owner_taxonomy_id}
            data-testid={`${testId}-owner-taxonomy`}
          >
            {ownerTitle}
          </EntityLink>
          : fixing it needs a proposal there, which lands first. This proposal can&apos;t change it.{" "}
          <EntityLink
            kind="mapping"
            id={use.mapping_id}
            search={{ rule: use.rule_id ?? "settings" }}
            data-testid={`${testId}-mapping`}
          >
            {use.rule_id ? "Open the rule" : "Open the settings"}
          </EntityLink>
        </span>
        {elsewhere ? (
          <span
            className="review-blocked-fix__waiting"
            data-state={elsewhere.operation_status}
            data-testid={`${testId}-waiting`}
          >
            Must land first:{" "}
            <ProposalLink
              proposalId={elsewhere.proposal_id}
              data-testid={`${testId}-waiting-proposal`}
            >
              {elsewhere.proposal_title}
            </ProposalLink>{" "}
            on {ownerTitle} ({elsewhere.proposal_status}; its fix, operation #{elsewhere.seq}, is{" "}
            {elsewhere.operation_status}). Once it lands, this {drafting ? "delete" : "change"} can
            be applied.
          </span>
        ) : (
          startable && (
            <div
              className="review-blocked-fix__elsewhere"
              role="group"
              aria-label={`Start a proposal on ${ownerTitle}`}
              data-testid={`${testId}-start`}
            >
              {ownerOpen.isPending ? (
                <span className="review-muted">Finding the open proposals on {ownerTitle}…</span>
              ) : ownerOpen.isError ? (
                <span className="review-muted" data-testid={`${testId}-start-unknown`}>
                  Couldn&apos;t read the open proposals on {ownerTitle}, so the fix can&apos;t say
                  which one it joins. Reload to try again.
                </span>
              ) : openThere.length === 1 ? (
                <span className="review-muted" data-testid={`${testId}-start-into`}>
                  Add one of these fixes to{" "}
                  <ProposalLink
                    proposalId={openThere[0].id}
                    data-testid={`${testId}-start-into-proposal`}
                  >
                    {openThere[0].title}
                  </ProposalLink>
                  , the open proposal on {ownerTitle}:
                </span>
              ) : choosing ? (
                <fieldset
                  className="review-blocked-fix__choose"
                  data-testid={`${testId}-start-choose`}
                >
                  <legend className="review-muted">
                    {ownerTitle} has {openThere.length} open proposals. Choose the one the fix
                    joins, then a fix:
                  </legend>
                  {[...openThere.map((p) => ({ id: p.id, title: p.title })), null].map((p) => {
                    const value = p ? p.id : NEW_PROPOSAL;
                    return (
                      <label key={value} className="review-blocked-fix__choice">
                        <input
                          type="radio"
                          name={`${ruleId}-into`}
                          value={value}
                          checked={into === value}
                          disabled={busy}
                          onChange={() => setInto(value)}
                          data-testid={`${testId}-start-choose-${p ? p.id : NEW_PROPOSAL}`}
                        />
                        {p ? p.title : "A new proposal"}
                      </label>
                    );
                  })}
                </fieldset>
              ) : (
                <span className="review-muted">
                  Start a proposal on {ownerTitle} with one of these fixes:
                </span>
              )}
              {fixActions(
                startInto,
                `${testId}-start`,
                undefined,
                ownerOpen.isPending || ownerOpen.isError || (choosing && !into),
              )}
            </div>
          )
        )}
      </>
    );
  } else if (!open) {
    body = (
      <span className="review-muted" data-testid={`${testId}-closed`}>
        Only an open proposal takes a fix.
      </span>
    );
  } else if (seq === undefined) {
    body = (
      <span className="review-muted" data-testid={`${testId}-none`}>
        No fix to suggest here: change the mapping on its own page, then come back.
      </span>
    );
  } else {
    body = fixActions(onAdd, testId, () => onEdit(use, seq));
  }

  return (
    <li className="review-blocked-fix" data-testid={testId}>
      <span id={ruleId} className="review-blocked-fix__rule">
        {mappingUseText({ ...use, fixed_by_seq: null })}
      </span>
      {body}
    </li>
  );
}

/** The rule editor drawer for one use, from the rule as it is, once its mapping is read. */
function EditDrawer({
  use,
  target,
  onClose,
}: {
  use: MappingUse;
  target: MappingChangeTarget;
  onClose: () => void;
}) {
  const { data: mapping } = useMapping(use.mapping_id);
  if (!mapping) return null;
  const rule = use.rule_id ? mapping.rules.find((r) => r.id === use.rule_id) : undefined;
  const draft: MappingChangeDraft | null = !use.rule_id || rule ? { rule, op: "update" } : null;
  return (
    <ProposeMappingChangeDrawer mapping={mapping} draft={draft} target={target} onClose={onClose} />
  );
}

export interface BlockedChangeFixesProps {
  operation: ProposedOperation;
  /** The proposal, when it is open; without it the rules are only listed. */
  proposalId?: string;
  /** The proposal's taxonomy: only its own rules are fixed in it. */
  taxonomyId: string;
  operations: ProposedOperation[];
  busy?: boolean;
  /**
   * Hold each chosen fix (its operation, at the seq the server gives) instead
   * of adding it to a proposal: for a delete not yet proposed (#1870). The
   * rules show as for an open proposal, and a fixed rule can be taken back.
   */
  onDraft?: (operation: ProposedOperationRequest) => void;
  /** Take back a held fix by its seq (with onDraft). */
  onUndo?: (seq: number) => void;
  /**
   * What the change is, for a change not proposed yet (with onDraft): named in the rationale of
   * a proposal started on another taxonomy for its rules (#1866).
   */
  blockedChange?: string;
}

/**
 * The rules a blocked change names (#1753), each with the fixes the server
 * suggests (#1871, #1867) as actions (#1865): Point at <entity> for each
 * replacement candidate with where it comes from and what the rule would then
 * match, Remove rule, and Edit rule (the rule editor, on this proposal). Each
 * adds its operation to this proposal at the seq the server gives, so the
 * review then shows the rule as fixed; with onDraft each goes to the caller
 * instead (#1870). None is picked for the reviewer. A rule of another taxonomy
 * names that taxonomy and links to it and to the rule (#1869), and offers its
 * fixes as Start a proposal on <taxonomy> (#1866): the chosen fix goes to that
 * taxonomy's one open proposal; with several the user picks one (or a new
 * proposal) first; with none it starts a new one naming this proposal (or the
 * change not yet proposed). Once a proposal there fixes it, the rule names that
 * proposal and its state: it must land first.
 */
export function BlockedChangeFixes({
  operation,
  proposalId,
  taxonomyId,
  operations,
  busy = false,
  onDraft,
  onUndo,
  blockedChange,
}: BlockedChangeFixesProps) {
  const amend = useAmendChangeProposal();
  const startElsewhere = useProposeRuleFixes();
  const [editing, setEditing] = useState<{ use: MappingUse; seq: number } | null>(null);
  const uses = operation.mapping_in_use?.uses ?? [];
  if (uses.length === 0) return null;

  const add = (fix: SuggestedFix) => {
    const fixOperation = fix.operation as unknown as ProposedOperationRequest;
    if (onDraft) {
      onDraft(fixOperation);
      return;
    }
    if (!proposalId) return;
    amend.reset();
    amend.mutate({ id: proposalId, operations: [fixOperation] });
  };

  const start = (fix: SuggestedFix, into: RuleFixInto) => {
    startElsewhere.reset();
    startElsewhere.mutate({
      into_proposal_id: "into_proposal_id" in into ? into.into_proposal_id : null,
      new_proposal: "new_proposal" in into,
      taxonomy_id: fix.taxonomy_id,
      operations: [fix.operation as unknown as RuleFixOperationRequest],
      blocked_proposal_id: proposalId ?? null,
      blocked_change: proposalId ? null : (blockedChange ?? null),
    });
  };
  const started = startElsewhere.data;

  const target = (seq: number): MappingChangeTarget =>
    onDraft ? { seq, onDraft } : { proposalId: proposalId as string, seq };

  return (
    <div className="review-blocked-fixes" data-testid="review-blocked-fixes">
      <ul className="review-blocked-fixes__list" aria-label="Mapping rules that name it">
        {uses.map((use, index) => (
          <UseFixes
            key={`${use.mapping_id}-${use.rule_id ?? "settings"}-${use.role}-${use.entity_id}`}
            use={use}
            index={index}
            proposalId={proposalId}
            drafting={!!onDraft}
            taxonomyId={taxonomyId}
            operations={operations}
            busy={busy || amend.isPending || startElsewhere.isPending}
            onAdd={add}
            onEdit={(u, seq) => setEditing({ use: u, seq })}
            onUndo={onUndo}
            onStartElsewhere={start}
          />
        ))}
      </ul>
      {started && (
        <FormCallout
          variant="info"
          icon="check"
          role="status"
          data-testid="review-blocked-fixes-started"
        >
          {started.created ? "Started" : "Added the fix to"} proposal{" "}
          <ProposalLink
            proposalId={started.proposal.id}
            data-testid="review-blocked-fixes-started-proposal"
          >
            {started.proposal.title}
          </ProposalLink>
          . It must land before this change can be applied.
        </FormCallout>
      )}
      {startElsewhere.error && (
        <FormCallout variant="error" icon="alert" data-testid="review-blocked-fixes-start-error">
          {errorLines(startElsewhere.error).map((line, i) => (
            <div key={i}>{line}</div>
          ))}
        </FormCallout>
      )}
      {amend.error && (
        <FormCallout variant="error" icon="alert" data-testid="review-blocked-fixes-error">
          {errorLines(amend.error).map((line, i) => (
            <div key={i}>{line}</div>
          ))}
        </FormCallout>
      )}
      {editing && (
        <EditDrawer
          use={editing.use}
          target={target(editing.seq)}
          onClose={() => setEditing(null)}
        />
      )}
    </div>
  );
}
