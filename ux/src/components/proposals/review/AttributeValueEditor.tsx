import { useEffect, useRef, useState, type ReactNode } from "react";
import { Button, NumberInput, Select, TextInput } from "@tinkermonkey/heimdall-ui";
import type { AttributeDefinition } from "./individualAttributes";
import { editorKind, editorText, isUnparsed, parseValue } from "./attributeEdit";

/** What a value row needs to correct its value before the operation is accepted (#2228). */
export interface ValueEditing {
  /** The value the operation proposed. */
  proposed: unknown;
  /** The value the reviewer set, while edited (it may not parse yet). */
  edited?: unknown;
  /** The server refused the edit for this attribute: why. */
  refusal?: string;
  disabled: boolean;
  /** A decided operation's corrected value: what was proposed, and no controls. */
  readOnly?: boolean;
  onEdit: (value: unknown) => void;
  onUndo: () => void;
}

export interface AttributeValueEditorProps {
  attribute: AttributeDefinition;
  identifier: string;
  editing: ValueEditing;
  /** The row's value as it stands, shown while the editor is closed. */
  children: ReactNode;
}

/**
 * A value row's editor (#2228): Edit opens the editor for the attribute's
 * datatype, a select of its allowed values, else a text, number, true/false
 * or date field. Each change is kept as the operation's edit, sent when it is
 * accepted. An edited value says what was proposed, with Undo; a value that
 * doesn't parse, or one the server refused, says why on the row.
 */
export function AttributeValueEditor({
  attribute,
  identifier,
  editing,
  children,
}: AttributeValueEditorProps) {
  const [open, setOpen] = useState(false);
  // What was typed, while the editor is open: "4.0" parses to 4, and showing the
  // parsed value back would take the "." or "0" the reviewer is typing.
  const [draft, setDraft] = useState<string>();
  const groupRef = useRef<HTMLDivElement>(null);
  const editRef = useRef<HTMLButtonElement>(null);
  const wasOpen = useRef(false);
  useEffect(() => {
    // Focus goes into the editor as it opens and back to Edit as it closes, never
    // to the page, where a keystroke would be a review shortcut.
    if (open) groupRef.current?.querySelector<HTMLElement>("input, button")?.focus();
    else if (wasOpen.current) editRef.current?.focus();
    wasOpen.current = open;
  }, [open]);
  const kind = editorKind(attribute);
  if (!kind && !editing.readOnly) return <>{children}</>;
  const { proposed, edited, refusal, disabled, readOnly, onEdit, onUndo } = editing;
  const isEdited = edited !== undefined;
  const text = draft ?? editorText(isEdited ? edited : proposed);
  const close = () => {
    setOpen(false);
    setDraft(undefined);
  };
  const undo = () => {
    setDraft(undefined);
    onUndo();
  };
  const problem = isUnparsed(edited) ? edited.problem : refusal;
  const label = `Value of ${attribute.title || identifier}`;
  const inputId = `review-attribute-${identifier}-input`;
  const errorId = `review-attribute-${identifier}-error`;
  const change = (next: string) => {
    setDraft(next);
    const value = parseValue(attribute, next);
    if (!isUnparsed(value) && editorText(value) === editorText(proposed)) onUndo();
    else onEdit(value);
  };
  const invalid = problem
    ? { "aria-invalid": true as const, "aria-describedby": errorId, error: true }
    : {};

  let input: ReactNode;
  if (kind === "select" || kind === "boolean") {
    const options = kind === "boolean" ? ["true", "false"] : (attribute.allowed_values ?? []);
    input = (
      <Select
        id={inputId}
        value={text}
        onChange={change}
        disabled={disabled}
        ariaLabel={label}
        error={!!problem}
        placeholder="Choose a value"
        data-testid={`review-attribute-${identifier}-select`}
      >
        {options.map((option) => (
          <Select.Item key={option} value={option}>
            {option}
          </Select.Item>
        ))}
      </Select>
    );
  } else if (kind === "number" || kind === "integer") {
    input = (
      <NumberInput
        id={inputId}
        value={text}
        step={kind === "integer" ? 1 : "any"}
        disabled={disabled}
        aria-label={label}
        onChange={(event) => change(event.target.value)}
        data-testid={`review-attribute-${identifier}-input`}
        {...invalid}
      />
    );
  } else {
    input = (
      <TextInput
        id={inputId}
        type={kind === "date" ? "date" : "text"}
        value={text}
        disabled={disabled}
        aria-label={label}
        onChange={(event) => change(event.target.value)}
        data-testid={`review-attribute-${identifier}-input`}
        {...invalid}
      />
    );
  }

  return (
    <div
      className={["review-value", isEdited && "review-value--edited"].filter(Boolean).join(" ")}
      data-testid={`review-attribute-${identifier}-value`}
    >
      {open ? (
        <div
          id={`review-attribute-${identifier}-editor`}
          className="review-value__editor"
          role="group"
          aria-label={`Edit ${attribute.title || identifier}`}
          ref={groupRef}
          onKeyDown={(event) => {
            // An Escape from the Select's list (a portal outside this group) closes the list only.
            if (event.key === "Escape" && event.currentTarget.contains(event.target as Node)) {
              event.preventDefault();
              event.stopPropagation();
              close();
            }
          }}
          data-testid={`review-attribute-${identifier}-editor`}
        >
          {input}
          <Button
            variant="ghost"
            size="sm"
            onClick={close}
            data-testid={`review-attribute-${identifier}-done`}
          >
            Done
          </Button>
        </div>
      ) : (
        children
      )}
      {problem && (
        <p id={errorId} className="review-value__error" role="alert" data-testid={errorId}>
          {problem}
        </p>
      )}
      <div className="review-value__actions">
        {isEdited && (
          <span
            className="review-value__changed"
            data-testid={`review-attribute-${identifier}-changed`}
          >
            Changed from <code>{editorText(proposed) || "nothing"}</code>
          </span>
        )}
        {!open && !readOnly && (
          <button
            type="button"
            ref={editRef}
            className="review-link review-link--accent"
            disabled={disabled}
            aria-expanded={false}
            onClick={() => setOpen(true)}
            data-testid={`review-attribute-${identifier}-edit`}
          >
            Edit
          </button>
        )}
        {isEdited && !readOnly && (
          <button
            type="button"
            className="review-link"
            disabled={disabled}
            onClick={undo}
            data-testid={`review-attribute-${identifier}-undo`}
          >
            Undo
          </button>
        )}
      </div>
    </div>
  );
}
