import { useEffect, useRef, useState } from "react";
import { Button, Field, Select, TextInput } from "@tinkermonkey/heimdall-ui";
import type { ProposedOperation } from "@/api/services/proposals";
import { suggestParts } from "./reviewModel";

/** A relationship goes to every part, or to the one at this index. */
const EVERY_PART = "all";

export interface SplitElementProps {
  operation: ProposedOperation;
  /** The relationships awaiting a decision that use it: they move to the parts. */
  relationships: ProposedOperation[];
  /** A relationship as the reviewer reads it ("Den near → this"). */
  relationshipTitle: (relationship: ProposedOperation) => string;
  busy: boolean;
  /**
   * Split it into these parts, each relationship carried to the parts it names
   * (every part when it isn't named). Resolves with why the server refused, or
   * undefined once split.
   */
  onSplit: (parts: string[], carry: Record<string, number[]>) => Promise<string | undefined>;
}

/** Why the parts can't be sent as they are, or undefined. */
function partsProblem(parts: string[]): string | undefined {
  const titles = parts.map((p) => p.trim());
  if (titles.some((t) => !t)) return "Give every part a title.";
  if (new Set(titles).size !== titles.length) return "Each part needs its own title.";
  return undefined;
}

/**
 * OR SPLIT IT (#1679): an element that names several things ("Torx T20, T25")
 * becomes one element per part. The parts start from its title and can be
 * edited, added or removed; each keeps its class and source quote. Each of its
 * relationships goes to every part or to the one picked.
 */
export function SplitElement({
  operation,
  relationships,
  relationshipTitle,
  busy,
  onSplit,
}: SplitElementProps) {
  const title = typeof operation.fields?.title === "string" ? operation.fields.title : "";
  const [open, setOpen] = useState(false);
  const [parts, setParts] = useState<string[]>(() => suggestParts(title));
  const [carry, setCarry] = useState<Record<string, string>>({});
  const [partsError, setPartsError] = useState<string>();
  const [serverError, setServerError] = useState<string>();
  const firstPartRef = useRef<HTMLInputElement>(null);
  // Opening the form starts on the first part.
  useEffect(() => {
    if (open) firstPartRef.current?.focus();
  }, [open]);

  const edited = () => {
    setPartsError(undefined);
    setServerError(undefined);
  };
  const setPart = (index: number, value: string) => {
    setParts((all) => all.map((p, i) => (i === index ? value : p)));
    edited();
  };
  const removePart = (index: number) => {
    setParts((all) => all.filter((_, i) => i !== index));
    // A relationship sent to the removed part goes to every part; later ones shift down.
    setCarry((all) =>
      Object.fromEntries(
        Object.entries(all).map(([id, to]) => {
          if (to === EVERY_PART) return [id, to];
          const at = Number(to);
          if (at === index) return [id, EVERY_PART];
          return [id, String(at > index ? at - 1 : at)];
        }),
      ),
    );
    edited();
  };
  const cancel = () => {
    setOpen(false);
    setParts(suggestParts(title));
    setCarry({});
    edited();
  };
  const submit = async () => {
    const problem = partsProblem(parts);
    setPartsError(problem);
    if (problem) return;
    const chosen: Record<string, number[]> = {};
    for (const relationship of relationships) {
      const to = carry[relationship.id] ?? EVERY_PART;
      if (to !== EVERY_PART) chosen[relationship.id] = [Number(to)];
    }
    setServerError(
      await onSplit(
        parts.map((p) => p.trim()),
        chosen,
      ),
    );
  };

  if (!open) {
    return (
      <div className="review-chips">
        <Button
          variant="secondary"
          size="sm"
          disabled={busy}
          aria-expanded={false}
          aria-controls="review-split-form"
          onClick={() => setOpen(true)}
          data-testid="review-split-open"
        >
          Split into parts
        </Button>
        <span className="review-muted">It names several things: one element each.</span>
      </div>
    );
  }

  return (
    <form
      id="review-split-form"
      className="review-split"
      aria-label="Split into parts"
      onSubmit={(event) => {
        event.preventDefault();
        void submit();
      }}
      data-testid="review-split-form"
    >
      <span className="review-muted">
        Each part keeps its class and source quote. The element is recorded as split.
      </span>
      <ol className="review-split__parts" aria-label="Parts">
        {parts.map((part, i) => (
          <li key={i} className="review-split__part">
            <Field label={`Part ${i + 1}`} htmlFor={`review-split-part-${i + 1}`}>
              <TextInput
                ref={i === 0 ? firstPartRef : undefined}
                id={`review-split-part-${i + 1}`}
                value={part}
                error={
                  !!partsError &&
                  (!part.trim() || parts.filter((p) => p.trim() === part.trim()).length > 1)
                }
                aria-describedby={partsError ? "review-split-parts-error" : undefined}
                onChange={(event) => setPart(i, event.target.value)}
                data-testid={`review-split-part-${i + 1}`}
              />
            </Field>
            {parts.length > 2 && (
              <Button
                variant="ghost"
                size="sm"
                aria-label={`Remove part ${i + 1}`}
                disabled={busy}
                onClick={() => removePart(i)}
                data-testid={`review-split-remove-${i + 1}`}
              >
                Remove
              </Button>
            )}
          </li>
        ))}
      </ol>
      <div className="review-chips">
        <Button
          variant="ghost"
          size="sm"
          disabled={busy}
          onClick={() => {
            setParts((all) => [...all, ""]);
            edited();
          }}
          data-testid="review-split-add-part"
        >
          Add a part
        </Button>
      </div>
      {partsError && (
        <span id="review-split-parts-error" className="review-add__error" role="alert">
          {partsError}
        </span>
      )}
      {relationships.length > 0 && (
        <div className="review-split__carry" data-testid="review-split-carry">
          <span className="review-eyebrow">ITS RELATIONSHIPS GO TO</span>
          {relationships.map((relationship) => (
            <div key={relationship.id} className="review-split__carry-row">
              <span className="review-ellipsis" title={relationshipTitle(relationship)}>
                {relationshipTitle(relationship)}
              </span>
              <Select
                value={carry[relationship.id] ?? EVERY_PART}
                onChange={(to) => {
                  setCarry((all) => ({ ...all, [relationship.id]: to }));
                  edited();
                }}
                disabled={busy}
                ariaLabel={`Parts for ${relationshipTitle(relationship)}`}
                data-testid={`review-split-carry-${relationship.id}`}
              >
                <Select.Item value={EVERY_PART}>Every part</Select.Item>
                {parts.map((part, i) => (
                  <Select.Item key={i} value={String(i)}>
                    {part.trim() || `Part ${i + 1}`}
                  </Select.Item>
                ))}
              </Select>
            </div>
          ))}
        </div>
      )}
      {serverError && (
        <div className="review-failed" role="alert" data-testid="review-split-error">
          {serverError}
        </div>
      )}
      <div className="review-chips">
        <Button
          type="submit"
          variant="primary"
          size="sm"
          disabled={busy}
          aria-busy={busy ? true : undefined}
          data-testid="review-split-submit"
        >
          {`Split into ${parts.length}`}
        </Button>
        <Button variant="ghost" size="sm" onClick={cancel} data-testid="review-split-cancel">
          Cancel
        </Button>
      </div>
    </form>
  );
}
