/**
 * What a rule editor asks for, by rule kind: the fields of each kind's params
 * and of a mapping's settings, as the server reads them
 * (local-server/domain/mapping/rules.py). An entity field names the side of
 * the mapping (source or target taxonomy) and the kind of entity it picks, so
 * the editor offers only what that side has.
 */
import type { RuleKind } from "../ruleModel";

export type Side = "source" | "target";
/** What an id names, as the choices list them. */
export type ChoiceKind = "classes" | "predicates" | "relationship_types" | "attributes";

export type FieldSpec =
  | { key: string; label: string; type: "entity"; side: Side; of: ChoiceKind; required: boolean }
  | { key: string; label: string; type: "entities"; side: Side; of: ChoiceKind; required: boolean }
  | { key: string; label: string; type: "choice"; options: readonly string[]; required: boolean }
  | { key: string; label: string; type: "text"; required: boolean }
  | { key: string; label: string; type: "number"; required: boolean }
  | { key: string; label: string; type: "guard"; required: false }
  | { key: string; label: string; type: "setters"; fromSide: Side; required: false }
  | { key: string; label: string; type: "leg"; required: true };

export const ENDS = ["source", "target"] as const;
export const SKOS_MATCHES = [
  "skos:exactMatch",
  "skos:closeMatch",
  "skos:broadMatch",
  "skos:narrowMatch",
  "skos:relatedMatch",
] as const;

const entity = (
  key: string,
  label: string,
  side: Side,
  of: ChoiceKind,
  required = true,
): FieldSpec => ({ key, label, type: "entity", side, of, required });
const entities = (
  key: string,
  label: string,
  side: Side,
  of: ChoiceKind,
  required = false,
): FieldSpec => ({ key, label, type: "entities", side, of, required });
const choice = (
  key: string,
  label: string,
  options: readonly string[],
  required = true,
): FieldSpec => ({ key, label, type: "choice", options, required });

/** Each rule kind's fields, in the order the editor shows them. */
export const RULE_FIELDS: Record<RuleKind, FieldSpec[]> = {
  element: [
    entity("source_class", "Source class", "source", "classes"),
    entity("target_class", "Target class", "target", "classes"),
    { key: "when", label: "Only when", type: "guard", required: false },
    { key: "set", label: "Sets", type: "setters", fromSide: "source", required: false },
    choice("match", "SKOS match", SKOS_MATCHES, false),
  ],
  identity: [
    entity("predicate", "Joined by (source predicate)", "source", "predicates"),
    entity("target_class", "Target class", "target", "classes"),
  ],
  containment: [
    entity("relationship_type", "Source relationship type", "source", "relationship_types"),
    choice("parent", "Parent is the", ENDS),
    choice("mode", "Mode", ["strict", "shared"]),
  ],
  placement: [
    entity("relationship_type", "Source relationship type", "source", "relationship_types"),
    choice("host", "Host is the", ENDS),
    entity("target_class", "Instance class", "target", "classes"),
  ],
  fold: [
    entity("predicate", "Source predicate", "source", "predicates"),
    choice("folded", "Folded end", ENDS),
    entities("classes", "Only for classes", "source", "classes"),
    { key: "set", label: "Sets", type: "setters", fromSide: "source", required: false },
  ],
  relationship: [
    entity("predicate", "Source predicate", "source", "predicates"),
    entity("target_relation", "Target relation", "target", "predicates"),
    choice("direction", "Direction", ["keep", "flip"]),
    { key: "label", label: "Label", type: "text", required: false },
  ],
  derived: [
    entities("via_classes", "Via classes", "source", "classes", true),
    { key: "from", label: "First link", type: "leg", required: true },
    { key: "to", label: "Then", type: "leg", required: true },
    entity("target_relation", "Target relation", "target", "predicates"),
    { key: "label", label: "Label", type: "text", required: true },
  ],
};

/** A mapping's settings: classes merged by name, and how far a fold may travel. */
export const SETTINGS_FIELDS: FieldSpec[] = [
  entities("merge_by_name", "Merged by name", "target", "classes"),
  { key: "fold_depth", label: "Fold depth", type: "number", required: false },
];

/** A derived rule's leg: {predicate, via_end, target_classes?}. */
export const LEG_FIELDS: FieldSpec[] = [
  entity("predicate", "Predicate", "source", "predicates"),
  choice("via_end", "Via its", ENDS),
  entities("target_classes", "To target classes", "target", "classes"),
];

type Params = Record<string, unknown>;

function isEmpty(value: unknown): boolean {
  if (value === undefined || value === null || value === "") return true;
  if (Array.isArray(value)) return value.length === 0;
  if (typeof value === "object") return Object.keys(value as Params).length === 0;
  return false;
}

/**
 * The params as the server takes them: optional parts left empty are left out
 * (an empty guard, no setters, no classes), so an untouched optional field
 * never makes the params invalid.
 */
export function cleanParams(fields: FieldSpec[], params: Params): Params {
  const out: Params = {};
  for (const field of fields) {
    let value = params[field.key];
    if (field.type === "leg" && value && typeof value === "object") {
      value = cleanParams(LEG_FIELDS, value as Params);
    }
    if (field.type === "guard" && value && typeof value === "object") {
      const guard = value as Params;
      value = isEmpty(guard.attribute) ? undefined : guard;
    }
    if (field.type === "setters" && Array.isArray(value)) {
      value = value.filter((s) => !isEmpty((s as Params).attribute));
    }
    if (!isEmpty(value)) out[field.key] = value;
  }
  return out;
}

/**
 * The labels of the required fields left empty: a leg's own fields, a guard
 * with an attribute but no values, and a setter with an attribute but nothing
 * to set it from included.
 */
export function missingFields(fields: FieldSpec[], params: Params): string[] {
  return fields.flatMap((field) => {
    const value = params[field.key];
    if (field.type === "leg") {
      return missingFields(LEG_FIELDS, (value as Params) ?? {}).map((l) => `${field.label}: ${l}`);
    }
    if (field.type === "guard" && value && typeof value === "object") {
      const guard = value as Params;
      return isEmpty(guard.in) && isEmpty(guard.not_in) ? [`${field.label}: values`] : [];
    }
    if (field.type === "setters" && Array.isArray(value)) {
      const unset = (value as Params[]).some(
        (s) => s.from_name !== true && isEmpty(s.value) && isEmpty(s.from),
      );
      return unset ? [`${field.label}: a value or where it comes from`] : [];
    }
    return field.required && isEmpty(value) ? [field.label] : [];
  });
}
