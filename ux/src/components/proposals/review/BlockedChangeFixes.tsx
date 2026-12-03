import { useMemo, useState } from "react";
import { Button, FormCallout } from "@tinkermonkey/heimdall-ui";
import { useMapping, useMappingChoices } from "@/api/hooks/mappings";
import { useAmendChangeProposal } from "@/api/hooks/proposals";
import type { MappingUse, SuggestedFix } from "@/api/services/mappings";
import type { ProposedOperation, ProposedOperationRequest } from "@/api/services/proposals";
import {
  ProposeMappingChangeDrawer,
  errorLines,
  type MappingChangeDraft,
  type MappingChangeTarget,
} from "@/components/mappings/editor/ProposeMappingChangeDrawer";
import { mappingUseText } from "../decisionModel";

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

type Params = Record<string, unknown>;

interface UseFixesProps {
  use: MappingUse;
  index: number;
  proposalId: string | undefined;
  taxonomyId: string;
  operations: ProposedOperation[];
  busy: boolean;
  onAdd: (fix: SuggestedFix) => void;
  onEdit: (use: MappingUse, target: MappingChangeTarget, value?: Params) => void;
}

/** One rule (or the settings) a blocked change names, and what fixes it. */
function UseFixes({
  use,
  index,
  proposalId,
  taxonomyId,
  operations,
  busy,
  onAdd,
  onEdit,
}: UseFixesProps) {
  const testId = `review-blocked-fix-${index}`;
  const own = use.owner_taxonomy_id === taxonomyId;
  const fixes = use.suggested_fixes ?? [];
  const retargets = fixes.filter((f) => f.kind === "retarget_rule" && f.in_this_proposal);
  const { data: choices } = useMappingChoices(
    use.mapping_id,
    own && !!proposalId && retargets.length > 0,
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
  const removal = fixes.find((f) => f.kind === "delete_rule" && f.in_this_proposal);
  const others = fixes.filter((f) => f.in_this_proposal && f.kind in KIND_LABELS);
  const firstUpdate = fixes.find((f) => f.in_this_proposal && f.operation.op === "update");

  let body;
  if (use.fixed_by_seq != null) {
    body = (
      <span className="review-muted" data-testid={`${testId}-fixed`}>
        Fixed by operation #{use.fixed_by_seq}, which applies first.
      </span>
    );
  } else if (!own) {
    body = (
      <span className="review-muted" data-testid={`${testId}-elsewhere`}>
        This rule belongs to {use.owner_taxonomy_title ?? "another taxonomy"}: fixing it needs a
        proposal there, which lands first. This proposal can&apos;t change it.
      </span>
    );
  } else if (!proposalId || seq === undefined) {
    body = (
      <span className="review-muted" data-testid={`${testId}-closed`}>
        Only an open proposal takes a fix.
      </span>
    );
  } else {
    body = (
      <>
        {retargets.length > 0 && (
          <ul className="review-blocked-fix__options" aria-label="Point the rule at">
            {retargets.map((fix, i) => (
              <li key={i} className="review-blocked-fix__option">
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={busy}
                  onClick={() => onAdd(fix)}
                  data-testid={`${testId}-retarget-${i}`}
                >
                  Point at {nameOf(fix.replacement_id)}
                </Button>
                <span className="review-muted" data-testid={`${testId}-retarget-${i}-why`}>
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
              disabled={busy}
              onClick={() => onAdd(removal)}
              data-testid={`${testId}-remove`}
            >
              Remove rule
            </Button>
          )}
          {others.map((fix, i) => (
            <Button
              key={i}
              variant="secondary"
              size="sm"
              disabled={busy}
              title={fix.summary}
              onClick={() => onAdd(fix)}
              data-testid={`${testId}-${fix.kind}`}
            >
              {KIND_LABELS[fix.kind]}
            </Button>
          ))}
          <Button
            variant="ghost"
            size="sm"
            disabled={busy}
            onClick={() => {
              const fields = (firstUpdate?.operation.fields ?? {}) as Params;
              const value = (use.rule_id ? fields.params : fields.settings) as Params | undefined;
              onEdit(use, { proposalId, seq }, value);
            }}
            data-testid={`${testId}-edit`}
          >
            {use.rule_id ? "Edit rule" : "Edit settings"}
          </Button>
        </div>
      </>
    );
  }

  return (
    <li className="review-blocked-fix" data-testid={testId}>
      <span className="review-blocked-fix__rule">{mappingUseText(use)}</span>
      {body}
    </li>
  );
}

/** The rule editor drawer for one use, once its mapping is read. */
function EditDrawer({
  use,
  target,
  value,
  onClose,
}: {
  use: MappingUse;
  target: MappingChangeTarget;
  value?: Params;
  onClose: () => void;
}) {
  const { data: mapping } = useMapping(use.mapping_id);
  if (!mapping) return null;
  const rule = use.rule_id ? mapping.rules.find((r) => r.id === use.rule_id) : undefined;
  const draft: MappingChangeDraft | null =
    !use.rule_id || rule ? { rule, op: "update", value } : null;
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
}

/**
 * The rules a blocked change names (#1753), each with the fixes the server
 * suggests (#1871, #1867) as actions (#1865): Point at <entity> for each
 * replacement candidate with where it comes from and what the rule would then
 * match, Remove rule, and Edit rule (the rule editor, on this proposal). Each
 * adds its operation to this proposal at the seq the server gives, so the
 * review then shows the rule as fixed. None is picked for the reviewer. A rule
 * of another taxonomy is only described: its fix needs a proposal there.
 */
export function BlockedChangeFixes({
  operation,
  proposalId,
  taxonomyId,
  operations,
  busy = false,
}: BlockedChangeFixesProps) {
  const amend = useAmendChangeProposal();
  const [editing, setEditing] = useState<{
    use: MappingUse;
    target: MappingChangeTarget;
    value?: Params;
  } | null>(null);
  const uses = operation.mapping_in_use?.uses ?? [];
  if (uses.length === 0) return null;

  const add = (fix: SuggestedFix) => {
    if (!proposalId) return;
    amend.reset();
    amend.mutate({
      id: proposalId,
      operations: [fix.operation as unknown as ProposedOperationRequest],
    });
  };

  return (
    <div className="review-blocked-fixes" data-testid="review-blocked-fixes">
      <ul className="review-blocked-fixes__list" aria-label="Mapping rules that name it">
        {uses.map((use, index) => (
          <UseFixes
            key={`${use.mapping_id}-${use.rule_id ?? "settings"}-${use.role}-${use.entity_id}`}
            use={use}
            index={index}
            proposalId={proposalId}
            taxonomyId={taxonomyId}
            operations={operations}
            busy={busy || amend.isPending}
            onAdd={add}
            onEdit={(u, target, value) => setEditing({ use: u, target, value })}
          />
        ))}
      </ul>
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
          target={editing.target}
          value={editing.value}
          onClose={() => setEditing(null)}
        />
      )}
    </div>
  );
}
