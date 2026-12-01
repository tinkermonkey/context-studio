import type { ProposedOperation } from "@/api/services/proposals";
import {
  inferRuleKind,
  isRuleKind,
  lineEntities,
  ruleLine,
  settingsClassIds,
  type EntityRole,
  type RuleKind,
} from "./ruleModel";

/** What a mapping_rule operation changes: the rule's params before and after, and its kind. */
export interface OperationRule {
  kind: RuleKind | undefined;
  /** The kind of the params it has now; differs from kind when an update changes the kind. */
  beforeKind: RuleKind | undefined;
  /** The params the rule has now (an update's or a delete's base). */
  before: unknown;
  /** The params it will have (a create's or an update's). */
  after: unknown;
}

/**
 * A mapping_rule operation's rule. An update's base holds only the fields it
 * touches, so the kind comes from the operation, else from the params' shape.
 */
export function operationRule(operation: ProposedOperation): OperationRule {
  const before = operation.op === "create" ? undefined : operation.base?.params;
  const after = operation.op === "delete" ? undefined : operation.fields?.params;
  const named = operation.fields?.kind ?? operation.base?.kind;
  const kind = isRuleKind(named) ? named : inferRuleKind(after ?? before);
  const baseKind = operation.base?.kind;
  const beforeKind = isRuleKind(baseKind) ? baseKind : inferRuleKind(before);
  return { kind, beforeKind, before, after };
}

/** The ids of the entities a mapping or mapping_rule operation names, by what they are. */
export function mappingEntityIds(
  operation: ProposedOperation,
): Array<{ entity: EntityRole | "taxonomy"; id: string }> {
  if (operation.kind === "mapping") {
    const settings = operation.fields?.settings ?? operation.base?.settings;
    const target = operation.fields?.target_taxonomy_id ?? operation.base?.target_taxonomy_id;
    return [
      ...settingsClassIds(settings).map((id) => ({ entity: "class" as const, id })),
      ...(typeof target === "string" ? [{ entity: "taxonomy" as const, id: target }] : []),
    ];
  }
  if (operation.kind !== "mapping_rule") return [];
  const { kind, before, after } = operationRule(operation);
  return [before, after].flatMap((params) => lineEntities(ruleLine(kind, params)));
}
