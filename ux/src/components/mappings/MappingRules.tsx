import { useEffect, useMemo, useRef } from "react";
import { Button, Chip, Panel } from "@tinkermonkey/heimdall-ui";
import type {
  Mapping,
  MappingCheck,
  MappingProblem,
  MappingRule,
  SuggestedFix,
} from "@/api/services/mappings";
import type { MappingChangeDraft } from "./editor/ProposeMappingChangeDrawer";
import { RuleLine, type EntityLabel } from "./RuleLine";
import {
  RULE_KINDS,
  RULE_KIND_HINTS,
  RULE_KIND_TITLES,
  isRuleKind,
  ruleLine,
  type RuleKind,
} from "./ruleModel";
import "./mappings.css";

/** The problems a check found with each rule, by rule id; the settings' under "". */
export function problemsByRule(check: MappingCheck | undefined): Map<string, MappingProblem[]> {
  const byRule = new Map<string, MappingProblem[]>();
  for (const problem of check?.problems ?? []) {
    const key = problem.rule_id ?? "";
    byRule.set(key, [...(byRule.get(key) ?? []), problem]);
  }
  return byRule;
}

/** Names a rule's entities from what the API says it names; flagged ones from its problems. */
export function ruleLabeler(rule: MappingRule, problems: MappingProblem[]) {
  const named = new Map(rule.references.map((ref) => [ref.entity_id, ref]));
  const flagged = new Map(
    problems
      .filter((p) => p.entity_id && p.kind !== "unreachable_rule")
      .map((p) => [p.entity_id, p]),
  );
  return ({ id }: { id: string }): EntityLabel => {
    const ref = named.get(id);
    const problem = flagged.get(id);
    return {
      text: ref?.title || ref?.identifier || id,
      broken: ref ? !ref.found || !!problem : !!problem,
      title:
        problem?.message ??
        (ref && !ref.found ? "No longer exists" : (ref?.identifier ?? undefined)),
    };
  };
}

function Problems({ problems, testId }: { problems: MappingProblem[]; testId: string }) {
  if (problems.length === 0) return null;
  return (
    <ul
      className="mapping-rule__problems"
      aria-label="Problems with this rule"
      data-testid={testId}
    >
      {problems.map((problem, index) => (
        <li key={index}>{problem.message}</li>
      ))}
    </ul>
  );
}

/** The fixes the check suggests for a rule's (or the settings') problems, each once. */
export function uniqueFixes(problems: MappingProblem[]): SuggestedFix[] {
  const seen = new Set<string>();
  return problems
    .flatMap((p) => p.suggested_fixes ?? [])
    .filter((fix) => {
      const key = JSON.stringify([fix.kind, fix.operation]);
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
}

/** The draft a suggested fix starts: its operation, in the editor or as a delete. */
export function fixDraft(fix: SuggestedFix, rule: MappingRule | undefined): MappingChangeDraft {
  const fields = (fix.operation.fields ?? {}) as Record<string, unknown>;
  const value = (rule ? fields.params : fields.settings) as Record<string, unknown> | undefined;
  return {
    rule,
    op: fix.operation.op === "delete" ? "delete" : "update",
    value,
    rationale: fix.summary,
  };
}

/** The check's suggested fixes, each opening the propose drawer with it. */
export function SuggestedFixes({
  fixes,
  rule,
  onPropose,
  testId,
}: {
  fixes: SuggestedFix[];
  rule: MappingRule | undefined;
  onPropose: (draft: MappingChangeDraft) => void;
  testId: string;
}) {
  if (fixes.length === 0) return null;
  return (
    <ul className="mapping-rule__fixes" aria-label="Suggested fixes" data-testid={testId}>
      {fixes.map((fix, index) => (
        <li key={index} className="mapping-rule__fix">
          <span>{fix.summary}</span>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => onPropose(fixDraft(fix, rule))}
            data-testid={`${testId}-${fix.kind}`}
          >
            Propose this fix
          </Button>
        </li>
      ))}
    </ul>
  );
}

/** Propose a change / Propose delete, for a rule or the settings. */
export function ProposeActions({
  rule,
  onPropose,
  testId,
}: {
  rule: MappingRule | undefined;
  onPropose: (draft: MappingChangeDraft) => void;
  testId: string;
}) {
  return (
    <div className="mapping-rule__actions" data-testid={testId}>
      <Button
        variant="ghost"
        size="sm"
        onClick={() => onPropose({ rule, op: "update" })}
        data-testid={`${testId}-change`}
      >
        Propose a change
      </Button>
      <Button
        variant="ghost"
        size="sm"
        onClick={() => onPropose({ rule, op: "delete" })}
        data-testid={`${testId}-delete`}
      >
        Propose delete
      </Button>
    </div>
  );
}

/**
 * Scrolls the element into view when `on` turns true (a deep link to it).
 * Instantly: a smooth scroll is cut short by any later scroll, such as the
 * navigator bringing its selected row into view.
 */
export function useScrollIntoView<T extends HTMLElement>(on: boolean) {
  const ref = useRef<T>(null);
  useEffect(() => {
    if (on) ref.current?.scrollIntoView?.({ block: "center" });
  }, [on]);
  return ref;
}

function RuleItem({
  rule,
  problems,
  highlighted,
  onPropose,
}: {
  rule: MappingRule;
  problems: MappingProblem[];
  highlighted: boolean;
  onPropose: (draft: MappingChangeDraft) => void;
}) {
  const kind = isRuleKind(rule.kind) ? rule.kind : undefined;
  const line = useMemo(() => ruleLine(kind, rule.params), [kind, rule.params]);
  const ref = useScrollIntoView<HTMLLIElement>(highlighted);
  const className = [
    "mapping-rule",
    problems.length > 0 && "mapping-rule--problem",
    highlighted && "mapping-rule--highlighted",
  ]
    .filter(Boolean)
    .join(" ");
  return (
    <li
      ref={ref}
      id={`rule-${rule.id}`}
      className={className}
      data-testid={`mapping-rule-${rule.id}`}
      data-problem={problems.length > 0 || undefined}
      data-highlighted={highlighted || undefined}
      aria-current={highlighted ? "location" : undefined}
    >
      <span className="mapping-rule__position" title="Order among the rules of its kind">
        {rule.position + 1}
      </span>
      <div className="mapping-rule__body">
        {(rule.identifier || problems.length > 0) && (
          <div className="mapping-rule__head">
            {rule.identifier && <Chip form="id-tag">{rule.identifier}</Chip>}
            {problems.length > 0 && (
              <Chip variant="rose" data-testid={`mapping-rule-problem-${rule.id}`}>
                {problems.length} {problems.length === 1 ? "problem" : "problems"}
              </Chip>
            )}
          </div>
        )}
        <RuleLine
          line={line}
          label={ruleLabeler(rule, problems)}
          data-testid={`mapping-rule-line-${rule.id}`}
        />
        {rule.description && <span className="mapping-rule__description">{rule.description}</span>}
        <Problems problems={problems} testId={`mapping-rule-problems-${rule.id}`} />
        <SuggestedFixes
          fixes={uniqueFixes(problems)}
          rule={rule}
          onPropose={onPropose}
          testId={`mapping-rule-fixes-${rule.id}`}
        />
        <ProposeActions
          rule={rule}
          onPropose={onPropose}
          testId={`mapping-rule-actions-${rule.id}`}
        />
      </div>
    </li>
  );
}

/**
 * A mapping's rules, a panel for each kind that has any, in the order they apply
 * (the first matching element rule wins). Rules a check flagged are marked, with
 * the fixes it suggests; each rule can be proposed changed or deleted, and the
 * one a link named (highlightedRuleId) is scrolled to and highlighted.
 */
export function MappingRules({
  mapping,
  check,
  highlightedRuleId,
  onPropose,
}: {
  mapping: Mapping;
  check: MappingCheck | undefined;
  highlightedRuleId?: string;
  onPropose: (draft: MappingChangeDraft) => void;
}) {
  const byRule = problemsByRule(check);
  return (
    <>
      {RULE_KINDS.map((kind: RuleKind) => {
        const rules = mapping.rules
          .filter((rule) => rule.kind === kind)
          .sort((a, b) => a.position - b.position);
        if (rules.length === 0) return null;
        return (
          <Panel
            key={kind}
            title={`${RULE_KIND_TITLES[kind]} · ${rules.length}`}
            subtitle={RULE_KIND_HINTS[kind]}
            noPadding
            data-testid={`mapping-rules-${kind}`}
          >
            <ol className="mapping-rules" aria-label={RULE_KIND_TITLES[kind]}>
              {rules.map((rule) => (
                <RuleItem
                  key={rule.id}
                  rule={rule}
                  problems={byRule.get(rule.id) ?? []}
                  highlighted={rule.id === highlightedRuleId}
                  onPropose={onPropose}
                />
              ))}
            </ol>
          </Panel>
        );
      })}
    </>
  );
}
