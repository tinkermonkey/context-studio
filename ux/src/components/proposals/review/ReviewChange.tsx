import { Fragment, type ReactNode } from "react";
import { Chip } from "@tinkermonkey/heimdall-ui";
import type { ProposedOperation } from "@/api/services/proposals";
import {
  SCOPE_VARIANT,
  attributeIdentifierOf,
  changeRows,
  fieldLabel,
  fieldLines,
  formatProbability,
  formatValue,
  operationSubject,
  planKind,
  type ChangeRow,
} from "../proposalModel";
import { mergedIds } from "../proposalModel";
import { matchedAlternative, plainEvidenceOf } from "../sourceModel";
import { showsAsTextDiff, wordDiff, type WordSegment } from "../textDiff";
import type { OperationContext } from "../useOperationContext";
import { ClassPill } from "./ReviewPills";
import { chosenOptions, type AttributeLookup } from "./individualAttributes";
import { isUnparsed } from "./attributeEdit";
import { AttributeValueEditor, type ValueEditing } from "./AttributeValueEditor";
import { longChangeFields } from "./wideDiff";
import type { ReviewSchema } from "./reviewSchema";

/** A relationship type's triple fields under the names a reviewer reads them by. */
const PROPERTY_FIELD_LABELS: Record<string, string> = {
  canonical_predicate: "predicate",
  domain_class_id: "source",
  range_class_id: "destination",
  // A relationship type's evidence lines, not the proposal's evidence.
  evidence: "spec evidence",
};

/** A field as the change rows read it. */
function labelOf(operation: ProposedOperation, field: string): string {
  return operation.kind === "property"
    ? (PROPERTY_FIELD_LABELS[field] ?? fieldLabel(field))
    : fieldLabel(field);
}

/** Fields that name classes: read as class pills (with their hovers) when the schema knows them. */
const CLASS_FIELDS = new Set([
  "class_ids",
  "class_id",
  "parent_class_id",
  "domain_class_id",
  "range_class_id",
]);

/** Fields that name other entities by id: read by name, the id in a tooltip. */
const NAMED_FIELDS = new Set([
  "concept_scheme_id",
  "taxonomy_id",
  "dataset_id",
  "source_id",
  "target_id",
  "property_definition_id",
]);

/** A field's value as a list of items, when it is one; undefined for a single value. */
function listOf(value: unknown): unknown[] | undefined {
  return Array.isArray(value) ? value : undefined;
}

/** A key for comparing list items: strings as they are, anything else as JSON. */
function itemKey(item: unknown): string {
  return typeof item === "string" ? item : JSON.stringify(item);
}

/** Whether a list change gains or loses an item; false when its items were only reordered. */
function listGainsOrLoses(before: unknown[] | undefined, after: unknown[] | undefined): boolean {
  const was = new Set((before ?? []).map(itemKey));
  const now = new Set((after ?? []).map(itemKey));
  return [...now].some((key) => !was.has(key)) || [...was].some((key) => !now.has(key));
}

interface ValueProps {
  field: string;
  value: unknown;
  operation: ProposedOperation;
  /** The proposal's operations, for a "$ref" to one of its creates. */
  operations: ProposedOperation[];
  context: OperationContext;
  schema: ReviewSchema;
}

/**
 * A "$ref" to a create of this proposal: "#seq title (new in this proposal)",
 * or, once it is applied, what it came to: created by this proposal, or the
 * existing individual a reviewer chose over it.
 */
export function newInProposal(id: string, operations: ProposedOperation[]): string | undefined {
  if (!id.startsWith("$")) return undefined;
  const create = operations.find((o) => o.op === "create" && o.ref && `$${o.ref}` === id);
  if (!create) return undefined;
  const subject = `#${create.seq} ${operationSubject(create)}`;
  if (create.status === "applied" && create.matched) {
    const title = matchedAlternative(create)?.title;
    return `${subject} (used the existing ${title ?? "individual"})`;
  }
  if (create.status === "applied") return `${subject} (created by this proposal)`;
  return `${subject} (new in this proposal)`;
}

/**
 * Classes by id, as a reviewer reads them: a class pill (with its hover) when
 * the taxonomy has it, an earlier create of this proposal as new in it, else
 * its name; an id that resolves to nothing stays as it is, never blank.
 */
export function ClassRefs({
  ids,
  operation,
  operations,
  context,
  schema,
}: {
  ids: string[];
  operation: ProposedOperation;
  operations: ProposedOperation[];
  context: OperationContext;
  schema: ReviewSchema;
}) {
  return (
    <span className="review-chips">
      {ids.map((id, i) => {
        const created = newInProposal(id, operations);
        if (!created && schema.classOf(id)) return <ClassPill key={`${id}-${i}`} classId={id} />;
        return (
          <span
            key={`${id}-${i}`}
            className={created ? "review-diff__name review-diff__name--new" : "review-diff__name"}
            title={id}
          >
            {created ?? context.nameOf(id, operation) ?? id}
          </span>
        );
      })}
    </span>
  );
}

/** One value of a field, as a reviewer reads it: a class pill, a name, lines, or text. */
function Value({ field, value, operation, operations, context, schema }: ValueProps): ReactNode {
  if (CLASS_FIELDS.has(field)) {
    const ids = typeof value === "string" ? [value] : (listOf(value) ?? []);
    if (ids.length > 0 && ids.every((id): id is string => typeof id === "string")) {
      return (
        <ClassRefs
          ids={ids}
          operation={operation}
          operations={operations}
          context={context}
          schema={schema}
        />
      );
    }
  }
  if (NAMED_FIELDS.has(field) && typeof value === "string" && value) {
    const created = newInProposal(value, operations);
    const name =
      created ??
      (field === "property_definition_id"
        ? context.predicateOf(value)
        : context.nameOf(value, operation));
    return (
      <span
        className={created ? "review-diff__name review-diff__name--new" : "review-diff__name"}
        title={value}
      >
        {name ?? value}
      </span>
    );
  }
  // A relationship type's spec evidence: one line each.
  if (field === "evidence" && Array.isArray(value) && value.length > 0) {
    return (
      <ul className="review-diff__lines">
        {value.map((line, i) => (
          <li key={i}>{formatValue(line)}</li>
        ))}
      </ul>
    );
  }
  const lines = fieldLines(field, value, (id) => context.endLabel(id, operation));
  if (lines && lines.length > 0) {
    return (
      <ul className="review-diff__lines">
        {lines.map((line, i) => (
          <li key={i}>{line}</li>
        ))}
      </ul>
    );
  }
  return formatValue(value);
}

/** A long text's change as one inline word diff: removed words struck, added ones marked. */
function WordDiff({
  segments,
  label,
  field,
}: {
  segments: WordSegment[];
  label: string;
  field: string;
}) {
  return (
    <p
      className="review-word-diff"
      aria-label={`${label}: what changed`}
      data-testid={`review-diff-text-${field}`}
    >
      {segments.map((segment, i) => (
        <Fragment key={i}>
          {i > 0 && " "}
          {segment.type === "removed" ? (
            <del className="review-word-diff__removed">{segment.text}</del>
          ) : segment.type === "added" ? (
            <ins className="review-word-diff__added">{segment.text}</ins>
          ) : segment.type === "folded" ? (
            <span className="review-word-diff__folded" title={`${segment.count} unchanged words`}>
              {segment.text}
            </span>
          ) : (
            segment.text
          )}
        </Fragment>
      ))}
    </p>
  );
}

/**
 * What an attribute value is judged against (#2193): the attribute's
 * definition and the values it allows, the value set marked among them; or
 * that the individual's classes have no such attribute.
 */
function AttributeMeaning({
  attribute,
  identifier,
  value,
}: {
  attribute: AttributeLookup;
  identifier: string;
  value: unknown;
}) {
  if (attribute === undefined) return null;
  const testId = `review-attribute-${identifier}`;
  if (attribute === "missing") {
    return (
      <p className="review-attribute review-attribute--missing" data-testid={testId}>
        Its class has no attribute {identifier}.
      </p>
    );
  }
  const allowed = attribute.allowed_values ?? [];
  const chosen = chosenOptions(value);
  return (
    <div className="review-attribute" data-testid={testId}>
      <p className="review-attribute__definition">
        {attribute.description || "No definition yet."}
      </p>
      {allowed.length > 0 && (
        <ul
          className="review-attribute__allowed"
          aria-label={`Values ${attribute.title || identifier} allows`}
          data-testid={`${testId}-allowed`}
        >
          {allowed.map((option) => {
            const isChosen = chosen.has(option);
            return (
              <li
                key={option}
                className={[
                  "review-attribute__option",
                  isChosen && "review-attribute__option--chosen",
                ]
                  .filter(Boolean)
                  .join(" ")}
                aria-current={isChosen ? "true" : undefined}
              >
                {option}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

/** One row of the change: was → now, a word diff for long text, or what a list gained and lost. */
function ChangeRowView({
  row: proposedRow,
  operation,
  operations,
  context,
  schema,
  onWide,
  attributeOf,
  valueEditing,
}: {
  row: ChangeRow;
  operation: ProposedOperation;
  operations: ProposedOperation[];
  context: OperationContext;
  schema: ReviewSchema;
  /** A long text change: opens it in the wide diff. */
  onWide?: () => void;
  /** An attribute value's definition, by the attribute's identifier. */
  attributeOf?: (identifier: string) => AttributeLookup;
  /** An attribute value row's editor, while its value can be corrected (#2228). */
  valueEditing?: (identifier: string) => ValueEditing | undefined;
}) {
  const label = labelOf(operation, proposedRow.field);
  const identifier = attributeIdentifierOf(proposedRow.field);
  const attribute = identifier !== undefined ? attributeOf?.(identifier) : undefined;
  const editing =
    identifier !== undefined && attribute && attribute !== "missing"
      ? valueEditing?.(identifier)
      : undefined;
  // An edited value reads as the value now; one that doesn't parse yet, as proposed.
  const row =
    editing?.edited !== undefined && !isUnparsed(editing.edited)
      ? { ...proposedRow, after: editing.edited }
      : proposedRow;
  const value = (v: unknown) => (
    <Value
      field={row.field}
      value={v}
      operation={operation}
      operations={operations}
      context={context}
      schema={schema}
    />
  );
  // A long text's change as words; a change of whitespace alone marks nothing, so it reads as was → now.
  const words =
    operation.op === "update" &&
    showsAsTextDiff(row.before, row.after) &&
    typeof row.before === "string" &&
    typeof row.after === "string"
      ? wordDiff(row.before, row.after)
      : undefined;
  const marksWords = !!words?.some((w) => w.type === "removed" || w.type === "added");
  // Proposed as anchored edits (#1630): how many, for the note over the change.
  const anchored = operation.op === "update" ? (operation.text_edits?.[row.field]?.length ?? 0) : 0;
  const before = listOf(row.before);
  const after = listOf(row.after);
  let body: ReactNode;
  if (operation.op === "create") {
    body = <div className="review-diff__now">{value(row.after)}</div>;
  } else if (operation.op === "delete") {
    body = <div className="review-diff__was">{value(row.before)}</div>;
  } else if (words && marksWords) {
    body = <WordDiff segments={words} label={label} field={row.field} />;
  } else if ((before || after) && listGainsOrLoses(before, after)) {
    // A list: what it gains and what it loses, by item.
    const kept = new Set((before ?? []).map(itemKey));
    const now = new Set((after ?? []).map(itemKey));
    const added = (after ?? []).filter((item) => !kept.has(itemKey(item)));
    const removed = (before ?? []).filter((item) => !now.has(itemKey(item)));
    body = (
      <div className="review-diff__list">
        {removed.length > 0 && (
          <div className="review-diff__was" data-testid={`review-diff-removed-${row.field}`}>
            <span className="review-diff__sign">−</span>
            {value(removed)}
          </div>
        )}
        {added.length > 0 && (
          <div className="review-diff__now" data-testid={`review-diff-added-${row.field}`}>
            <span className="review-diff__sign">+</span>
            {value(added)}
          </div>
        )}
      </div>
    );
  } else {
    // A single value, or a list whose items only moved: was → now.
    body = (
      <>
        {(before || after) && (before?.length ?? 0) === (after?.length ?? 0) && (
          <span className="review-muted" data-testid={`review-diff-reordered-${row.field}`}>
            Reordered
          </span>
        )}
        <div className="review-diff__was">{value(row.before)}</div>
        <div className="review-diff__now">{value(row.after)}</div>
      </>
    );
  }
  return (
    <div
      className="review-diff__row"
      data-op={operation.op}
      data-testid={`review-diff-row-${row.field}`}
    >
      <dt
        className="review-diff__field"
        title={attribute && attribute !== "missing" ? attribute.title || undefined : undefined}
      >
        {label}
        {onWide && (
          <button
            type="button"
            className="review-link review-diff__wide"
            aria-label={`Open ${label} wide, side by side`}
            title="Side by side (W)"
            onClick={onWide}
            data-testid={`review-wide-${row.field}`}
          >
            ⤢ Wide
          </button>
        )}
      </dt>
      <dd className="review-diff__values">
        {anchored > 0 && (
          <span className="review-muted" data-testid={`review-diff-anchored-${row.field}`}>
            {anchored === 1 ? "An anchored edit" : `${anchored} anchored edits`}: accepting applies{" "}
            {anchored === 1 ? "it" : "them"} to the text as it is then.
          </span>
        )}
        {identifier !== undefined && editing && attribute && attribute !== "missing" ? (
          <AttributeValueEditor attribute={attribute} identifier={identifier} editing={editing}>
            {body}
          </AttributeValueEditor>
        ) : (
          body
        )}
        {identifier !== undefined && (
          <AttributeMeaning
            attribute={attribute}
            identifier={identifier}
            value={operation.op === "delete" ? row.before : row.after}
          />
        )}
      </dd>
    </div>
  );
}

/**
 * THE CHANGE: one row per field it changes. An update reads was → now (long
 * text as an inline word diff, a list as what it gains and loses); a create
 * lists what it sets, a delete what it removes.
 */
/** A merge of individuals: who survives, who is folded in, and what moves. */
function MergeChange({
  operation,
  context,
}: {
  operation: ProposedOperation;
  context: OperationContext;
}) {
  const name = (id: string) => context.nameOf(id, operation) ?? id;
  const merged = mergedIds(operation);
  return (
    <div className="review-merge" data-testid="review-merge">
      <p>
        Keeps <strong data-testid="review-merge-survivor">{name(operation.target_id ?? "")}</strong>
      </p>
      <p>
        Merges{" "}
        <span data-testid="review-merge-merged">{merged.map(name).join(", ") || "nothing"}</span>{" "}
        into it, then deletes {merged.length === 1 ? "it" : "them"}
      </p>
      <span className="review-block__subtitle">
        Their relationships, sources, external references and attribute values move to the survivor
        (identical relationships fold into its own; its own values win), it takes a description it
        lacks, and their titles stay as its alternative labels. Reverting restores them.
      </span>
    </div>
  );
}

export function ChangeBlock({
  operation,
  operations,
  context,
  schema,
  onWide,
  omit = [],
  only,
  attributeOf,
  valueEditing,
}: {
  operation: ProposedOperation;
  operations: ProposedOperation[];
  context: OperationContext;
  schema: ReviewSchema;
  /** Open a long text change in the wide diff; without it, no Wide control shows. */
  onWide?: (field: string) => void;
  /** Fields shown elsewhere (a mapping rule's params, as chips). */
  omit?: string[];
  /** Only these fields (an individual create's attribute values). */
  only?: (field: string) => boolean;
  /** An individual's attribute value rows read with their attribute's definition (#2193). */
  attributeOf?: (identifier: string) => AttributeLookup;
  /** An attribute value row's editor, while its values can be corrected (#2228). */
  valueEditing?: (identifier: string) => ValueEditing | undefined;
}) {
  if (operation.op === "merge") return <MergeChange operation={operation} context={context} />;
  const wide = onWide ? longChangeFields(operation) : [];
  const shown = changeRows(operation).filter(
    (row) => !omit.includes(row.field) && (!only || only(row.field)),
  );
  const rows = shown.filter((row) => operation.op !== "update" || row.changed);
  const unchanged = operation.op === "update" ? shown.length - rows.length : 0;
  return (
    <>
      {rows.length > 0 ? (
        <dl className="review-diff" data-testid="review-diff">
          {rows.map((row) => (
            <ChangeRowView
              key={row.field}
              row={row}
              operation={operation}
              operations={operations}
              context={context}
              schema={schema}
              onWide={wide.includes(row.field) ? () => onWide?.(row.field) : undefined}
              attributeOf={attributeOf}
              valueEditing={valueEditing}
            />
          ))}
        </dl>
      ) : (
        <span className="review-muted" data-testid="review-diff">
          No field changes recorded.
        </span>
      )}
      {operation.op === "delete" && (
        <span className="review-block__subtitle">
          {`Removes ${operationSubject(operation)} and the fields above.`}
        </span>
      )}
      {unchanged > 0 && (
        <span className="review-block__subtitle" data-testid="review-diff-unchanged">
          {unchanged === 1
            ? "1 other field stays as it is."
            : `${unchanged} other fields stay as they are.`}
        </span>
      )}
    </>
  );
}

/** WHY: the rationale, the change plan's kind, how sure it is, its scope, and who proposed it. */
export function WhyBlock({
  operation,
  origin,
}: {
  operation: ProposedOperation;
  /** Who proposed it: the proposal's source and its detail. */
  origin?: string;
}) {
  const kind = planKind(operation);
  return (
    <>
      <p className="review-why" data-testid="review-why-rationale">
        {operation.rationale || "No rationale given."}
      </p>
      {operation.notes && (
        <p className="review-why review-muted" data-testid="review-why-notes">
          {operation.notes}
        </p>
      )}
      <div className="review-chips" data-testid="review-why-chips">
        {kind && <Chip form="id-tag">{kind}</Chip>}
        {operation.probability !== null && operation.probability !== undefined && (
          <Chip form="id-tag">p {formatProbability(operation.probability)}</Chip>
        )}
        <Chip variant={SCOPE_VARIANT[operation.scope]}>{operation.scope}</Chip>
        {origin && <span className="review-muted">{origin}</span>}
      </div>
    </>
  );
}

interface EvidenceItem {
  quote?: unknown;
  claim_id?: unknown;
  url?: unknown;
  entity_id?: unknown;
}

/** A sourceless operation's evidence: each quote with its caption (claim, entity, url). */
export function CaptionedEvidence({ operation }: { operation: ProposedOperation }) {
  const items = plainEvidenceOf(operation) as EvidenceItem[];
  if (items.length === 0) return null;
  return (
    <>
      {items.map((item, i) => {
        const caption = [item.claim_id, item.entity_id, item.url].filter(
          (v): v is string => typeof v === "string" && v.length > 0,
        );
        return (
          <figure key={i} className="review-quote" data-testid={`review-quote-${i + 1}`}>
            <blockquote className="review-evidence review-evidence--plain">
              {typeof item.quote === "string" ? item.quote : formatValue(item.quote)}
            </blockquote>
            {caption.length > 0 && (
              <figcaption className="review-quote__caption">{caption.join(" · ")}</figcaption>
            )}
          </figure>
        );
      })}
    </>
  );
}
