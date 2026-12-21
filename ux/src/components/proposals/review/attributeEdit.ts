/**
 * A reviewer's corrections to an individual operation's attribute values
 * (#2228). They are sent as `applied_fields.data_properties`, which replaces
 * the proposed values (#2194), so the edit is always the whole set. The parsing
 * follows the server's datatype rules (`attribute_value_problem` in
 * local-server/domain/ontology/attribute_values.py).
 */
import type { AttributeDefinition } from "./individualAttributes";

/** The editor an attribute's value gets; arrays and objects have none. */
export type EditorKind = "select" | "string" | "number" | "integer" | "boolean" | "date";

/** A value being edited that doesn't parse yet: it can't be sent. */
export interface UnparsedValue {
  unparsed: string;
  problem: string;
}

/** Attribute identifier -> the value the reviewer set (or one that doesn't parse yet). */
export type ValueEdits = Record<string, unknown>;

const SCALAR_KINDS: Record<string, EditorKind | undefined> = {
  string: "string",
  number: "number",
  integer: "integer",
  boolean: "boolean",
  date: "date",
};

/** An ISO 8601 calendar date, as the server checks it. */
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

/** The editor for an attribute: its allowed values when it has them, else its datatype's. */
export function editorKind(attribute: AttributeDefinition): EditorKind | undefined {
  const kind = SCALAR_KINDS[attribute.datatype];
  if (!kind) return undefined;
  return (attribute.allowed_values ?? []).length > 0 ? "select" : kind;
}

export function isUnparsed(value: unknown): value is UnparsedValue {
  return !!value && typeof value === "object" && "unparsed" in value && "problem" in value;
}

/**
 * The value an editor's text stands for, by the attribute's datatype; or
 * why it doesn't parse. An allowed value is text: a number or boolean
 * attribute's option is read as its JSON ("3", "true"), as the server matches it.
 */
export function parseValue(attribute: AttributeDefinition, text: string): unknown {
  const kind = SCALAR_KINDS[attribute.datatype];
  const unparsed = (problem: string): UnparsedValue => ({ unparsed: text, problem });
  switch (kind) {
    case "integer": {
      const n = Number(text);
      return text.trim() !== "" && Number.isInteger(n) ? n : unparsed("Enter a whole number.");
    }
    case "number": {
      const n = Number(text);
      return text.trim() !== "" && Number.isFinite(n) ? n : unparsed("Enter a number.");
    }
    case "boolean":
      return text === "true" ? true : text === "false" ? false : unparsed("Choose true or false.");
    case "date":
      return ISO_DATE.test(text) ? text : unparsed("Enter a date (YYYY-MM-DD).");
    default:
      return text;
  }
}

/** A value as its editor holds it: text ("3", "true", "2026-12-21"). */
export function editorText(value: unknown): string {
  if (isUnparsed(value)) return value.unparsed;
  if (value === null || value === undefined) return "";
  return typeof value === "string" ? value : JSON.stringify(value);
}

/** The identifiers of the edited values that don't parse yet. */
export function unparsedIdentifiers(edits: ValueEdits): string[] {
  return Object.keys(edits).filter((identifier) => isUnparsed(edits[identifier]));
}

/**
 * The edit's data_properties: the values as they stand (`current`) with the
 * reviewer's edits over them, the whole set; undefined when nothing was edited.
 */
export function valuesPayload(
  current: Record<string, unknown>,
  edits: ValueEdits | undefined,
): Record<string, unknown> | undefined {
  if (!edits || Object.keys(edits).length === 0) return undefined;
  return { ...current, ...edits };
}

/**
 * The attribute a refusal names, as the server words one
 * ("data_properties 'color' allows only …"): the first of these identifiers
 * quoted in the message.
 */
export function refusedIdentifier(message: string, identifiers: string[]): string | undefined {
  return identifiers.find((identifier) => message.includes(`'${identifier}'`));
}
