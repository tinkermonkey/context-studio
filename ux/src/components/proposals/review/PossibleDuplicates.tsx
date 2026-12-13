import { Button, FormCallout } from "@tinkermonkey/heimdall-ui";
import type { ProposedOperation } from "@/api/services/proposals";
import { ProposalLink } from "../ProposalLink";
import { formatAgo } from "../proposalModel";
import "./review.css";

type PossibleDuplicate = NonNullable<ProposedOperation["possible_duplicates"]>[number];

/** The most matches the callout lists; the rest are counted. */
export const MAX_SHOWN = 3;

/** How a match came about, in a reviewer's words. */
export function matchText(flag: PossibleDuplicate): string {
  const classes = flag.class_titles.join(", ");
  if (flag.matched_by === "title") {
    return flag.same_class
      ? `same title, in ${classes}`
      : `same title, but in ${classes}: another class`;
  }
  if (flag.matched_by === "key")
    return `same name once case, plurals and suffixes are ignored, in ${classes}`;
  return `similar title (similarity ${(flag.similarity ?? 0).toFixed(2)}), in ${classes}`;
}

interface PossibleDuplicatesProps {
  operation: ProposedOperation;
  onUse: (individualId: string) => void;
  busy?: boolean;
}

/**
 * "Possible duplicate": what an individual create awaiting its decision may
 * duplicate in the dataset as it is now, how each matched and where it came
 * from. Evidence only: "Use this one" applies the create as that individual (its
 * relationships follow it); accepting as proposed still creates a new one. A
 * create that failed on an exact title clash offers the clashing one as "Use the
 * existing one".
 */
export function PossibleDuplicates({ operation, onUse, busy = false }: PossibleDuplicatesProps) {
  const failedOnTitle = operation.status === "failed";
  // Awaiting, the card's near-match choice already offers what extraction found:
  // the callout adds only what has landed since. A failed create shows them all.
  const flags = (operation.possible_duplicates ?? []).filter(
    (flag) => failedOnTitle || !flag.offered,
  );
  if (flags.length === 0) return null;
  return (
    <FormCallout variant="warn" icon="alert" data-testid="review-possible-duplicates">
      <strong>Possible duplicate</strong>
      <ul className="review-duplicates" aria-label="Possible duplicates">
        {flags.slice(0, MAX_SHOWN).map((flag) => {
          const clash = failedOnTitle && flag.matched_by === "title" && flag.same_class;
          return (
            <li
              key={flag.individual_id}
              className="review-duplicates__item"
              data-testid={`review-possible-duplicate-${flag.individual_id}`}
            >
              <span className="review-duplicates__text">
                <strong>{flag.title}</strong>{" "}
                <span className="review-muted">{matchText(flag)}</span>
                {flag.created_at && (
                  <span
                    className="review-muted"
                    data-testid={`review-possible-duplicate-origin-${flag.individual_id}`}
                  >
                    {" · "}landed {formatAgo(flag.created_at)}
                    {flag.proposal_id && (
                      <>
                        {" from proposal "}
                        <ProposalLink proposalId={flag.proposal_id}>
                          {flag.proposal_title ?? flag.proposal_id.slice(0, 8)}
                        </ProposalLink>
                      </>
                    )}
                  </span>
                )}
              </span>
              <Button
                variant={clash ? "primary" : "secondary"}
                size="sm"
                disabled={busy}
                onClick={() => onUse(flag.individual_id)}
                data-testid={`review-use-possible-duplicate-${flag.individual_id}`}
              >
                {clash ? "Use the existing one" : "Use this one"}
              </Button>
            </li>
          );
        })}
      </ul>
      {flags.length > MAX_SHOWN && (
        <span className="review-muted">and {flags.length - MAX_SHOWN} more</span>
      )}
    </FormCallout>
  );
}
