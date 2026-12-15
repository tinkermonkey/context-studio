/**
 * What an individual operation's attribute values are judged against (#2193):
 * the individual's classes and the attributes those classes give it. The rules
 * follow the server's (`attributes_of_classes` and `attribute_value_problem` in
 * local-server/domain/ontology/attribute_values.py), so the inspector reads a
 * value as the server will check it.
 */
import { useAttributeDefinitionsOfClasses } from "@/api/hooks/ontology/useClasses";
import type { ProposedOperation } from "@/api/services/proposals";
import type { components } from "@/api/types";
import type { OperationContext } from "../useOperationContext";
import { shownFields } from "./reviewModel";
import type { ReviewSchema } from "./reviewSchema";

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

/**
 * The allowed values a value picks, as the server matches them: each item of a
 * list, and a number or boolean by its JSON text ("3", "true").
 */
export function chosenOptions(value: unknown): Set<string> {
  const items = Array.isArray(value) ? value : [value];
  return new Set(
    items
      .filter((item) => item !== null && item !== undefined)
      .map((item) => (typeof item === "string" ? item : JSON.stringify(item))),
  );
}

export interface IndividualAttributes {
  /** The classes an individual operation's values are judged against; none for any other operation. */
  classIds: string[];
  /** An attribute value's definition, by the attribute's identifier. */
  attributeOf: (identifier: string) => AttributeLookup;
}

/**
 * An individual operation's classes and the attributes they give it. An
 * attribute is "missing" only when every class is saved and known to the
 * schema and every class's attributes loaded: a class new in this proposal,
 * a request that failed or anything still loading leaves it unknown.
 */
export function useIndividualAttributes(
  operation: ProposedOperation | undefined,
  context: OperationContext,
  schema: ReviewSchema,
): IndividualAttributes {
  const classIds =
    operation && isIndividualValues(operation)
      ? individualClassIds(operation, context.classIdsOf(operation.target_id))
      : [];
  const savedClassIds = classIds.filter((id) => !id.startsWith("$"));
  const { attributes, loading, failed } = useAttributeDefinitionsOfClasses(
    savedClassIds.flatMap(schema.lineage),
  );
  const byIdentifier = attributesByIdentifier(savedClassIds, schema.lineage, attributes);
  const known =
    savedClassIds.length > 0 &&
    savedClassIds.length === classIds.length &&
    !loading &&
    !failed &&
    !schema.loading &&
    savedClassIds.every((id) => schema.classOf(id) !== undefined);
  return {
    classIds,
    attributeOf: (identifier) => byIdentifier.get(identifier) ?? (known ? "missing" : undefined),
  };
}
