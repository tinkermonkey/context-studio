import { useEffect, useRef, useState } from "react";
import { Button, Field, Select, TextInput } from "@tinkermonkey/heimdall-ui";

/** The class select's value for "keep the class as it stands". */
const KEEP_CLASS = "keep";

export interface AcceptWithTitleProps {
  /** The title the element has now: the field starts with it. */
  title: string;
  /** The classes it can be given, with how to read each one. */
  classes: { id: string }[];
  classLabel: (classId: string) => string;
  busy: boolean;
  /** Accept it as the title and, when one was picked, the class. */
  onAccept: (title: string, classId?: string) => void;
  /** Bumped by the page on key T: each new value opens the form. */
  openSignal?: number;
}

/**
 * OR ANOTHER TITLE (#2069): the element is right, but its title should read
 * differently. One step accepts it as the corrected title, with another class
 * when one is picked. Enter sends it, Escape closes it.
 */
export function AcceptWithTitle({
  title,
  classes,
  classLabel,
  busy,
  onAccept,
  openSignal = 0,
}: AcceptWithTitleProps) {
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState(title);
  const [classId, setClassId] = useState(KEEP_CLASS);
  const inputRef = useRef<HTMLInputElement>(null);
  const seenSignal = useRef(openSignal);
  useEffect(() => {
    if (openSignal === seenSignal.current) return;
    seenSignal.current = openSignal;
    setOpen(true);
  }, [openSignal]);
  // Opening the form starts in the title field, with the whole form in view.
  useEffect(() => {
    if (!open) return;
    inputRef.current?.focus();
    inputRef.current?.closest("form")?.scrollIntoView?.({ block: "nearest" });
  }, [open]);

  const close = () => {
    setOpen(false);
    setDraft(title);
    setClassId(KEEP_CLASS);
  };
  const corrected = draft.trim();
  const changedTitle = !!corrected && corrected !== title;
  const submit = () => {
    if (!changedTitle || busy) return;
    onAccept(corrected, classId === KEEP_CLASS ? undefined : classId);
    setOpen(false);
  };

  if (!open) {
    return (
      <div className="review-chips">
        <Button
          variant="secondary"
          size="sm"
          disabled={busy}
          aria-expanded={false}
          aria-controls="review-title-form"
          aria-keyshortcuts="T"
          onClick={() => setOpen(true)}
          data-testid="review-title-open"
        >
          Accept with another title
        </Button>
        <span className="review-muted">It is right, but should read differently.</span>
      </div>
    );
  }

  return (
    <form
      id="review-title-form"
      className="review-split"
      aria-label="Accept with another title"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          event.preventDefault();
          event.stopPropagation();
          close();
        }
      }}
      data-testid="review-title-form"
    >
      <Field label="Title" htmlFor="review-title-input">
        <TextInput
          ref={inputRef}
          id="review-title-input"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          data-testid="review-title-input"
        />
      </Field>
      <Select
        value={classId}
        onChange={setClassId}
        disabled={busy}
        ariaLabel="Class for the corrected title"
        data-testid="review-title-class"
      >
        <Select.Item value={KEEP_CLASS}>Keep its class</Select.Item>
        {classes.map((c) => (
          <Select.Item key={c.id} value={c.id}>
            {classLabel(c.id)}
          </Select.Item>
        ))}
      </Select>
      <div className="review-chips">
        <Button
          type="submit"
          variant="primary"
          size="sm"
          disabled={busy || !changedTitle}
          data-testid="review-title-submit"
        >
          Accept with this title
        </Button>
        <Button variant="ghost" size="sm" onClick={close} data-testid="review-title-cancel">
          Cancel
        </Button>
      </div>
    </form>
  );
}
