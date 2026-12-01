import { useMemo } from "react";
import { Chip, Panel } from "@tinkermonkey/heimdall-ui";
import type { Mapping, MappingCheck, MappingProblem, MappingRule } from "@/api/services/mappings";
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

function RuleItem({ rule, problems }: { rule: MappingRule; problems: MappingProblem[] }) {
  const kind = isRuleKind(rule.kind) ? rule.kind : undefined;
  const line = useMemo(() => ruleLine(kind, rule.params), [kind, rule.params]);
  return (
    <li
      className={`mapping-rule${problems.length > 0 ? " mapping-rule--problem" : ""}`}
      data-testid={`mapping-rule-${rule.id}`}
      data-problem={problems.length > 0 || undefined}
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
      </div>
    </li>
  );
}

/**
 * A mapping's rules, a panel for each kind that has any, in the order they apply
 * (the first matching element rule wins). Rules a check flagged are marked.
 */
export function MappingRules({
  mapping,
  check,
}: {
  mapping: Mapping;
  check: MappingCheck | undefined;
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
                <RuleItem key={rule.id} rule={rule} problems={byRule.get(rule.id) ?? []} />
              ))}
            </ol>
          </Panel>
        );
      })}
    </>
  );
}
