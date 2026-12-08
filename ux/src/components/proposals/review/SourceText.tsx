import { useEffect, useRef, type KeyboardEvent } from "react";
import { segmentText, type KeyedSpan } from "./sourceSpans";

export interface SourceTextProps {
  text: string;
  spans: KeyedSpan[];
  activeKey?: string | null;
  /**
   * Where the active item's highlight to bring into view starts: its first passage in
   * its evidence, which the inspector lists first (#2066). Else its first in the text.
   */
  activeStart?: number;
  onSelectKey: (key: string) => void;
  "data-testid"?: string;
  /** The container's class. */
  className: string;
  /** A highlight's classes, from the keys it covers. */
  markClassName: (keys: string[], active: boolean) => string;
  /** A highlight's accessible name. */
  markLabel: (keys: string[], chunk: string) => string | undefined;
  /** Each highlight's data-testid. */
  markTestId: string;
}

/**
 * Renders the source paragraph with every located provenance span highlighted.
 * Each highlight is linked to the item(s) whose provenance covers it: clicking
 * selects that item. Overlapping spans render as one segment per boundary with
 * the overlap class; clicking an overlapped segment cycles through its items.
 */
export function SourceText({
  text,
  spans,
  activeKey,
  activeStart,
  onSelectKey,
  "data-testid": testId,
  className,
  markClassName,
  markLabel,
  markTestId,
}: SourceTextProps) {
  const segments = segmentText(text, spans);
  const containerRef = useRef<HTMLParagraphElement>(null);
  // The item last selected by a click on one of its highlights: the reviewer is
  // looking at that highlight, so the text stays where it is.
  const clickedKey = useRef<string | undefined>(undefined);

  // Bring the active item's highlight into view inside the scrolling box: the one
  // at activeStart, else its first in the text.
  useEffect(() => {
    const box = containerRef.current;
    if (!box || !activeKey) return;
    if (clickedKey.current === activeKey) {
      clickedKey.current = undefined;
      return;
    }
    const current = 'mark[aria-current="true"]';
    const mark =
      (activeStart !== undefined &&
        box.querySelector<HTMLElement>(`${current}[data-start="${activeStart}"]`)) ||
      box.querySelector<HTMLElement>(current);
    if (!mark) return;
    const top = mark.offsetTop;
    if (top < box.scrollTop || top + mark.offsetHeight > box.scrollTop + box.clientHeight) {
      box.scrollTo?.({ top: Math.max(0, top - box.clientHeight / 3), behavior: "smooth" });
    }
  }, [activeKey, activeStart, text]);

  return (
    <p className={className} data-testid={testId} ref={containerRef}>
      {segments.map(({ start, end, covering }) => {
        const chunk = text.slice(start, end);
        if (covering.length === 0) return <span key={start}>{chunk}</span>;
        const keys = Array.from(new Set(covering.map((s) => s.key)));
        const activeIndex = activeKey ? keys.indexOf(activeKey) : -1;
        const active = activeIndex >= 0;
        // Re-clicking an active segment moves to the next covering item (overlaps).
        const select = () => {
          const key = keys[(activeIndex + 1) % keys.length];
          if (key !== activeKey) clickedKey.current = key;
          onSelectKey(key);
        };
        const onKeyDown = (e: KeyboardEvent<HTMLElement>) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            select();
          }
        };
        return (
          <mark
            key={start}
            className={markClassName(keys, active)}
            data-testid={markTestId}
            data-span-keys={keys.join(" ")}
            data-start={start}
            aria-current={active ? "true" : undefined}
            aria-label={markLabel(keys, chunk)}
            role="button"
            tabIndex={0}
            onClick={select}
            onKeyDown={onKeyDown}
          >
            {chunk}
          </mark>
        );
      })}
    </p>
  );
}
