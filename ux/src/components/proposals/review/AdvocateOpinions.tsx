import { Button, Chip, Icon } from "@tinkermonkey/heimdall-ui";
import { useNavigate } from "@tanstack/react-router";
import type { Opinion } from "@/api/services/advocates";
import type { AdvocateReview } from "./useAdvocateReview";
import {
  STANCES,
  STANCE_LABEL,
  STANCE_VARIANT,
  advocateName,
  latestPerAdvocate,
  staleText,
  summarize,
} from "./opinionModel";

/** An advocate's stance, as a chip: its name and what it thinks; dimmed when stale. */
export function StanceChip({ opinion, testId }: { opinion: Opinion; testId: string }) {
  const name = advocateName(opinion);
  const note = opinion.stale ? ` (${staleText(opinion)})` : "";
  return (
    <Chip
      variant={STANCE_VARIANT[opinion.stance]}
      className={opinion.stale ? "opinion-chip opinion-chip--stale" : "opinion-chip"}
      title={`${name} ${STANCE_LABEL[opinion.stance]}${note}`}
      aria-label={`${name} ${STANCE_LABEL[opinion.stance]}${note}`}
      data-stance={opinion.stance}
      data-stale={opinion.stale ? "true" : undefined}
      data-testid={testId}
    >
      <span className="review-ellipsis">
        {name} · {STANCE_LABEL[opinion.stance]}
      </span>
    </Chip>
  );
}

/** A row's stance chips: one per advocate, its latest opinion on the operation. */
export function OpinionChips({
  operationId,
  opinions,
}: {
  operationId: string;
  opinions: Opinion[] | undefined;
}) {
  if (!opinions || opinions.length === 0) return null;
  return (
    <span className="opinion-chips" data-testid={`opinion-chips-${operationId}`}>
      {latestPerAdvocate(opinions).map((opinion) => (
        <StanceChip
          key={opinion.advocate_id}
          opinion={opinion}
          testId={`opinion-chip-${operationId}-${opinion.advocate_id}`}
        />
      ))}
    </span>
  );
}

/**
 * One opinion in full: who, what they think, why, what they cite, what they
 * would change, and the lookups they made. A stale one is dimmed and says why.
 */
export function OpinionCard({ opinion }: { opinion: Opinion }) {
  const lookups = opinion.tool_calls ?? [];
  return (
    <li
      className={opinion.stale ? "opinion-card opinion-card--stale" : "opinion-card"}
      data-stale={opinion.stale ? "true" : undefined}
      data-testid={`opinion-${opinion.id}`}
    >
      <div className="opinion-card__head">
        <span className="opinion-card__name">{advocateName(opinion)}</span>
        <Chip variant={STANCE_VARIANT[opinion.stance]} data-testid={`opinion-stance-${opinion.id}`}>
          {STANCE_LABEL[opinion.stance]}
        </Chip>
        {opinion.stale && (
          <span className="opinion-card__stale" data-testid={`opinion-stale-${opinion.id}`}>
            {staleText(opinion)}
          </span>
        )}
      </div>
      <p className="opinion-card__rationale" data-testid={`opinion-rationale-${opinion.id}`}>
        {opinion.rationale}
      </p>
      {opinion.cited_ids.length > 0 && (
        <p className="opinion-card__cites" data-testid={`opinion-cites-${opinion.id}`}>
          <span className="review-muted">Cites</span>{" "}
          {opinion.cited_ids.map((id) => (
            <code key={id} className="review-mono">
              {id}
            </code>
          ))}
        </p>
      )}
      {opinion.suggested_change && (
        <p className="opinion-card__suggest" data-testid={`opinion-suggestion-${opinion.id}`}>
          <span className="review-muted">Suggests</span> {opinion.suggested_change}
        </p>
      )}
      {lookups.length > 0 && (
        <details className="opinion-card__lookups" data-testid={`opinion-lookups-${opinion.id}`}>
          <summary>
            {lookups.length} lookup{lookups.length === 1 ? "" : "s"}
          </summary>
          <ol>
            {lookups.map((call, index) => (
              <li key={index} className={call.is_error ? "opinion-lookup--error" : undefined}>
                <code className="review-mono">{call.name}</code>{" "}
                <span className="review-muted">{JSON.stringify(call.input)}</span>
                {call.summary && <span> → {call.summary}</span>}
              </li>
            ))}
          </ol>
        </details>
      )}
    </li>
  );
}

/** The inspector's block: every opinion on the selected operation, newest first. */
export function OpinionList({
  opinions,
  label,
  testId,
}: {
  opinions: Opinion[];
  label: string;
  testId: string;
}) {
  if (opinions.length === 0) return null;
  return (
    <ul className="opinion-list" aria-label={label} data-testid={testId}>
      {[...opinions].reverse().map((opinion) => (
        <OpinionCard key={opinion.id} opinion={opinion} />
      ))}
    </ul>
  );
}

/**
 * The panel's summary at the top of the review: ask the advocates, follow the
 * run, the tally of what they think, and what they think of the proposal as a
 * whole. Advice only: it never blocks or changes a decision.
 */
export function AdvocatePanel({ review }: { review: AdvocateReview }) {
  const navigate = useNavigate();
  const { opinions, panel, run, asking, failure } = review;
  const summary = summarize(opinions);
  const empty = review.panelLoaded && (panel?.length ?? 0) === 0;
  const progress =
    run?.items_total != null ? ` (${run.items_done ?? 0} of ${run.items_total})` : "";

  return (
    <section
      className="advocate-panel"
      aria-label="Advocates"
      aria-busy={asking || undefined}
      data-testid="advocate-panel"
    >
      <div className="advocate-panel__row">
        <span className="review-eyebrow">ADVOCATES</span>
        {panel && panel.length > 0 && (
          <span className="advocate-panel__seated" data-testid="advocate-panel-seated">
            {panel.map((a) => a.name).join(" · ")}
          </span>
        )}
        <Button
          variant="secondary"
          size="sm"
          disabled={asking || empty || !review.panelLoaded}
          onClick={review.ask}
          data-testid="ask-advocates"
        >
          <Icon name="user" size={13} /> Ask the advocates
        </Button>
      </div>
      {empty && (
        <p className="review-muted" role="note" data-testid="advocate-panel-empty">
          No advocates sit on this taxonomy&apos;s panel.{" "}
          <a
            href="/app/advocates"
            className="entity-link"
            onClick={(event) => {
              event.preventDefault();
              void navigate({ to: "/app/advocates" });
            }}
          >
            Seat some
          </a>{" "}
          to ask them.
        </p>
      )}
      {asking && (
        <p role="status" className="advocate-panel__status" data-testid="advocate-panel-running">
          <Icon name="spinner" size={14} className="spin" /> Asking the advocates{progress}…
        </p>
      )}
      {failure && (
        <p role="alert" className="advocate-panel__failure" data-testid="advocate-panel-failure">
          {failure}
        </p>
      )}
      {summary.total > 0 && (
        <div className="advocate-panel__tally" data-testid="advocate-panel-summary">
          <span className="review-muted">
            {summary.advocates} advocate{summary.advocates === 1 ? "" : "s"}
          </span>
          {STANCES.filter((stance) => summary.byStance[stance] > 0).map((stance) => (
            <Chip
              key={stance}
              variant={STANCE_VARIANT[stance]}
              data-testid={`advocate-panel-count-${stance}`}
            >
              {summary.byStance[stance]} {STANCE_LABEL[stance]}
            </Chip>
          ))}
          {summary.stale > 0 && (
            <Chip variant="neutral" data-testid="advocate-panel-count-stale">
              {summary.stale} stale
            </Chip>
          )}
        </div>
      )}
      <OpinionList
        opinions={opinions?.proposal ?? []}
        label="Opinions on the whole proposal"
        testId="advocate-panel-proposal-opinions"
      />
    </section>
  );
}
