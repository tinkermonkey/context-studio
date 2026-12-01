import { Chip } from "@tinkermonkey/heimdall-ui";
import type { RuleLine as RuleLineModel, Segment } from "./ruleModel";
import "./mappings.css";

/** How one entity of a rule reads: its name, whether it is gone, and a tooltip. */
export interface EntityLabel {
  text: string;
  /** The entity no longer exists, or a check found something wrong with it. */
  broken?: boolean;
  title?: string;
}

interface RuleLineProps {
  line: RuleLineModel;
  /** Name an entity the rule mentions; the segment says what it is and where it appears. */
  label: (segment: Extract<Segment, { entity: unknown }>) => EntityLabel;
  /** How the rule changes: before is dimmed, removed is struck through. */
  tone?: "before" | "removed";
  "data-testid"?: string;
}

function Segments({
  segments,
  label,
  testId,
}: {
  segments: Segment[];
  label: RuleLineProps["label"];
  testId?: string;
}) {
  return (
    <>
      {segments.map((segment, index) => {
        if ("text" in segment) {
          return (
            <span key={index} className="rule-line__text">
              {segment.text}
            </span>
          );
        }
        const named = label(segment);
        return named.broken ? (
          <Chip
            key={index}
            variant="rose"
            title={named.title}
            data-testid={testId && `${testId}-broken`}
            data-entity-id={segment.id}
          >
            {named.text}
          </Chip>
        ) : (
          <Chip
            key={index}
            form="id-tag"
            title={named.title}
            data-testid={testId && `${testId}-chip`}
            data-entity-id={segment.id}
          >
            {named.text}
          </Chip>
        );
      })}
    </>
  );
}

/**
 * A mapping rule as what it matches, an arrow, what it becomes, and its notes
 * (a guard, setters, a direction), one per line. An entity is a chip; a missing
 * or flagged one is a rose chip.
 */
export function RuleLine({ line, label, tone, "data-testid": testId }: RuleLineProps) {
  const className = ["rule-line", tone && `rule-line--${tone}`].filter(Boolean).join(" ");
  return (
    <div className={className} data-testid={testId}>
      <div className="rule-line__main">
        <span className="rule-line__side" data-side="source">
          <Segments segments={line.source} label={label} testId={testId && `${testId}-source`} />
        </span>
        <span className="rule-line__arrow" aria-label="becomes" role="img">
          →
        </span>
        <span className="rule-line__side" data-side="target">
          <Segments segments={line.target} label={label} testId={testId && `${testId}-target`} />
        </span>
      </div>
      {line.notes.map((note, index) => (
        <div key={index} className="rule-line__note">
          <Segments segments={note} label={label} testId={testId && `${testId}-note`} />
        </div>
      ))}
    </div>
  );
}
