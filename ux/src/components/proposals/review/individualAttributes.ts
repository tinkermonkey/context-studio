/**
 * What an individual operation's attribute values are judged against (#2193):
 * the individual's classes and the attributes those classes give it.
 */
import type { ProposedOperation } from "@/api/services/proposals";
import type { components } from "@/api/types";
import { shownFields } from "./reviewModel";

export type AttributeDefinition = components["schemas"]["AttributeDefinitionResponse"];

/**
 * An attribute value's definition: the attribute, "missing" when the
 * individual's classes are known and none has it, undefined while unknown.
 */
export type AttributeLookup = AttributeDefinition | "missing" | undefined;

/** An individual create or update: the operations whose values have attributes to read. */
export function isIndividualValues(operation: ProposedOperation): boolean {
  return (
    operation.kind === "individual" && (operation.op === "create" || operation.op === "update")
  );
}

/**
 * The classes an individual operation's values are judged against: the ones
 * it sets (an edit's over the proposed), else its target individual's.
 */
export function individualClassIds(
  operation: ProposedOperation,
  targetClassIds: string[] | undefined,
): string[] {
  const set = shownFields(operation).class_ids;
  const ids = Array.isArray(set)
    ? set.filter((id): id is string => typeof id === "string" && id.length > 0)
    : [];
  return ids.length > 0 ? ids : (targetClassIds ?? []);
}

/**
 * The attributes an individual of these classes has, by identifier: each
 * class's own, then its ancestors' (`lineage`, nearest first); the first
 * class to declare an identifier wins.
 */
export function attributesByIdentifier(
  classIds: string[],
  lineage: (classId: string) => string[],
  attributes: AttributeDefinition[],
): Map<string, AttributeDefinition> {
  const order = [...new Set(classIds.flatMap(lineage))];
  const byIdentifier = new Map<string, AttributeDefinition>();
  for (const classId of order) {
    for (const attribute of attributes) {
      if (attribute.class_id === classId && !byIdentifier.has(attribute.identifier)) {
        byIdentifier.set(attribute.identifier, attribute);
      }
    }
  }
  return byIdentifier;
}
