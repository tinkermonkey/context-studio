/**
 * A litmus operation read as what it is (#2009): a test by its question, an
 * attachment as "toward Risk" / "away from Assessment", an example by its
 * snippet and the answer it expects. Pure; OperationDiff and the review
 * inspector render it.
 */
import type { ProposedOperation } from "@/api/services/proposals";
import type { OperationContext } from "./useOperationContext";

export type LitmusKind = "litmus_test" | "litmus_attachment" | "litmus_example";

/** How each litmus kind is named on the page. */
export const LITMUS_KIND_LABELS: Record<LitmusKind, string> = {
  litmus_test: "litmus test",
  litmus_attachment: "litmus attachment",
  litmus_example: "litmus example",
};

export function isLitmus(
  operation: ProposedOperation,
): operation is ProposedOperation & { kind: LitmusKind } {
  return operation.kind in LITMUS_KIND_LABELS;
}

/** An operation's kind as the page names it: a litmus kind in words, others as they are. */
export function kindLabel(operation: ProposedOperation): string {
  return isLitmus(operation) ? LITMUS_KIND_LABELS[operation.kind] : operation.kind;
}

export interface LitmusReading {
  kind: LitmusKind;
  /** The test's question: its own, or the test an attachment or example belongs to. */
  question?: string;
  /** A test's identifier. */
  identifier?: string;
  /** A test's state (draft, retired), when the operation sets it. */
  state?: string;
  /** An attachment's entity by name, its kind, and which way a yes pushes. */
  entity?: string;
  entityKind?: string;
  polarity?: "toward" | "away";
  /** An example's passage, the answer it expects, why, and where it came from. */
  snippet?: string;
  expected?: boolean;
  reason?: string;
  origin?: string;
}

function text(value: unknown): string | undefined {
  return typeof value === "string" && value.trim().length > 0 ? value.trim() : undefined;
}

/**
 * What a litmus operation says, from its fields over its base (an update's
 * base holds only the fields it touches; a delete's is the whole entity). A
 * test named by id reads by its question once looked up, a "$ref" one by the
 * question of the test the proposal creates; an attachment's entity by name.
 */
export function litmusReading(
  operation: ProposedOperation,
  context: OperationContext,
): LitmusReading | undefined {
  if (!isLitmus(operation)) return undefined;
  const values = { ...operation.base, ...operation.fields } as Record<string, unknown>;
  const kind = operation.kind;
  if (kind === "litmus_test") {
    return {
      kind,
      question: text(values.question) ?? context.nameOf(operation.target_id, operation),
      identifier: text(values.identifier),
      state: text(values.state),
    };
  }
  const testId = text(values.test_id);
  const question = context.nameOf(testId, operation);
  if (kind === "litmus_attachment") {
    const entityId = text(values.entity_id);
    const polarity = text(values.polarity);
    return {
      kind,
      question,
      entity: context.nameOf(entityId, operation) ?? entityId,
      entityKind: text(values.entity_kind),
      polarity: polarity === "toward" || polarity === "away" ? polarity : undefined,
    };
  }
  return {
    kind,
    question,
    snippet: text(values.snippet),
    expected: typeof values.expected_answer === "boolean" ? values.expected_answer : undefined,
    reason: text(values.reason),
    origin: text(values.origin),
  };
}

/** "toward Risk", "away from Assessment". */
export function direction(reading: LitmusReading): string | undefined {
  if (!reading.entity) return undefined;
  if (reading.polarity === "away") return `away from ${reading.entity}`;
  if (reading.polarity === "toward") return `toward ${reading.entity}`;
  return `on ${reading.entity}`;
}

/** yes / no, for an example's expected answer. */
export function answerLabel(expected: boolean | undefined): string | undefined {
  return expected === undefined ? undefined : expected ? "yes" : "no";
}

/** The longest snippet a title quotes; the inspector shows it whole. */
const TITLE_SNIPPET = 60;

/**
 * A litmus operation's subject as a title reads it: a test's question; an
 * attachment's direction ("toward Risk"); an example's snippet, quoted and
 * clipped, with the answer it expects. Undefined when the operation says too
 * little, so the caller falls back to its generic subject.
 */
export function litmusSubject(reading: LitmusReading): string | undefined {
  if (reading.kind === "litmus_test") return reading.question ?? reading.identifier;
  if (reading.kind === "litmus_attachment") return direction(reading);
  if (!reading.snippet) return undefined;
  const snippet =
    reading.snippet.length > TITLE_SNIPPET
      ? `${reading.snippet.slice(0, TITLE_SNIPPET - 1)}…`
      : reading.snippet;
  const answer = answerLabel(reading.expected);
  return answer ? `“${snippet}” → ${answer}` : `“${snippet}”`;
}
