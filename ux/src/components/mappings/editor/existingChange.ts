import type { Mapping, MappingRule } from "@/api/services/mappings";
import type { ChangeProposal, ProposedOperation } from "@/api/services/proposals";

/**
 * The operation of a proposal that already changes this rule (or, without a
 * rule, the mapping's settings), if any (#1934). A proposal holds at most one
 * operation on a rule: the server refuses a second one ("… is also changed by
 * seq N"), so the drawer offers to edit this one instead. Withdrawn
 * operations no longer count.
 */
export function existingRuleChange(
  proposal: ChangeProposal | undefined,
  mapping: Mapping,
  rule: MappingRule | undefined,
): ProposedOperation | undefined {
  const [kind, target] = rule ? ["mapping_rule", rule.id] : ["mapping", mapping.id];
  return proposal?.operations
    .filter((o) => o.status !== "withdrawn" && o.kind === kind && o.target_id === target)
    .sort((a, b) => a.seq - b.seq)[0];
}

/** Whether an operation can still be edited in place: a pending or failed one. */
export function isEditable(operation: ProposedOperation): boolean {
  return operation.status === "pending" || operation.status === "failed";
}
