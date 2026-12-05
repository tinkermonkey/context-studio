import { useMemo, useState } from "react";
import {
  PageHeader,
  Chip,
  Panel,
  ProgressBar,
  SegmentedControl,
  StatGrid,
  StatTile,
  Table,
} from "@tinkermonkey/heimdall-ui";
import { useReviewValue } from "@/api/hooks/proposals";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import {
  RANGES,
  daysOf,
  minutes,
  percent,
  perReview,
  reasonBars,
  tableRows,
  type Range,
  type ValueTableRow,
} from "./reviewValueModel";
import "./value.css";

const FIGURES: [keyof ValueTableRow, string][] = [
  ["reviews", "Reviews"],
  ["kept", "Kept as proposed"],
  ["changed", "Class changed"],
  ["rejected", "Not an element"],
  ["added", "Added / review"],
  ["minutes", "Min / kept element"],
  ["cost", "Cost / run"],
];

/**
 * What each extraction pipeline saves the person reviewing it, from normal
 * reviews: how much of a proposal is kept as proposed, how many classes are
 * changed and elements rejected or added, review minutes per element kept,
 * and what a run cost (#1616). Totals only: no element is listed.
 */
export function ReviewValuePage() {
  const [range, setRange] = useState<Range>("30");
  const { data, error, isLoading, refetch } = useReviewValue(daysOf(range));
  const rows = useMemo(() => tableRows(data?.rows ?? []), [data]);
  const total = data?.total;
  const bars = useMemo(() => (total ? reasonBars(total) : []), [total]);

  const header = (
    <PageHeader
      eyebrow="PIPELINES · FROM EVERY REVIEW"
      title="Review value"
      subtitle="What each extraction pipeline saves the person reviewing it: how much of a proposal is kept as proposed, and minutes per element kept. Recorded from normal reviews of extracted individuals; nobody fills anything in."
      actions={
        <SegmentedControl
          aria-label="Period"
          value={range}
          onChange={(value) => setRange(String(value) as Range)}
          options={[...RANGES]}
          data-testid="value-range"
        />
      }
      data-testid="value-header"
    />
  );

  if (error) {
    return (
      <div className="value-page" data-testid="value-page">
        {header}
        <ErrorBanner
          error={error}
          onRetry={() => refetch()}
          message="Failed to load review value"
        />
      </div>
    );
  }

  return (
    <div className="value-page" data-testid="value-page">
      {header}

      {isLoading || !total ? (
        <div className="skeleton entity-page__skeleton" aria-busy="true" />
      ) : rows.length === 0 ? (
        <EmptyState
          title={
            range === "all" ? "No extraction has been reviewed" : "No reviews in the last 30 days"
          }
          description="Decide the individuals of an extraction's proposal on its Review page, and what was kept, changed, rejected and added shows here."
          data-testid="value-empty"
        />
      ) : (
        <>
          <StatGrid columns={5} data-testid="value-tiles">
            <StatTile
              label="KEPT AS PROPOSED"
              value={percent(total.kept_share)}
              color="emerald"
              meta={`${total.kept} of ${total.proposed} proposed`}
              data-testid="value-kept"
            />
            <StatTile
              label="CLASS CHANGED"
              value={percent(total.class_changed_share)}
              color="violet"
              meta="kept with another class"
              data-testid="value-class-changed"
            />
            <StatTile
              label="NOT AN ELEMENT"
              value={percent(total.rejected_share)}
              color="rose"
              meta="rejected"
              data-testid="value-rejected"
            />
            <StatTile
              label="ADDED BY REVIEWER"
              value={perReview(total.added_per_review)}
              color="cyan"
              meta={`per review, ${total.added} in ${total.reviews}`}
              data-testid="value-added"
            />
            <StatTile
              label="MINUTES PER KEPT ELEMENT"
              value={minutes(total.minutes_per_kept_element)}
              color="amber"
              meta={`over ${total.timed_reviews} timed ${total.timed_reviews === 1 ? "review" : "reviews"}`}
              data-testid="value-minutes"
            />
          </StatGrid>

          <Panel
            noPadding
            title="By pipeline and version"
            role="region"
            aria-label="By pipeline and version"
            data-testid="value-pipelines"
          >
            <div className="value-table">
              <Table<ValueTableRow>
                rowKey="key"
                data={rows}
                columns={[
                  {
                    key: "name",
                    label: "Pipeline",
                    render: (_, row) => (
                      <div
                        className={
                          row.baseline
                            ? "value-pipeline value-pipeline--baseline"
                            : "value-pipeline"
                        }
                        data-testid={`value-row-${row.key}`}
                      >
                        <span className="value-pipeline__name">
                          {row.name}
                          {row.baseline && (
                            <Chip variant="cyan" data-testid="value-baseline">
                              baseline
                            </Chip>
                          )}
                        </span>
                        <span className="value-muted">{row.version}</span>
                      </div>
                    ),
                  },
                  ...FIGURES.map(([key, label]) => ({
                    key,
                    label,
                    render: (value: unknown) => (
                      <span className="value-number">{String(value)}</span>
                    ),
                  })),
                ]}
              />
            </div>
          </Panel>

          <div className="value-panels">
            <Panel
              title="Why elements are rejected"
              role="region"
              aria-label="Why elements are rejected"
              data-testid="value-reasons"
            >
              {bars.length === 0 ? (
                <p className="value-muted">Nothing was rejected.</p>
              ) : (
                <ul className="value-reasons">
                  {bars.map((bar) => (
                    <li
                      key={bar.code}
                      className="value-reason"
                      data-testid={`value-reason-${bar.code}`}
                    >
                      <span className="value-reason__label">{bar.label}</span>
                      <ProgressBar
                        percent={bar.percent}
                        color="rose"
                        height={6}
                        label={`${bar.label}: ${bar.count}`}
                      />
                      <span className="value-number">{bar.count}</span>
                    </li>
                  ))}
                </ul>
              )}
              <p className="value-muted">
                The reasons tell which stage to fix: finding, typing, or the schema&apos;s
                definitions.
              </p>
            </Panel>
            <Panel
              title="What is counted"
              role="region"
              aria-label="What is counted"
              data-testid="value-counted"
            >
              <ul className="value-notes">
                <li>
                  A person&apos;s decisions on the individuals an extraction proposed, each by the
                  pipeline, configuration version and model that proposed it.
                </li>
                <li>
                  Minutes per kept element count only reviews that recorded time, and every
                  individual they kept, retyped or added.
                </li>
                <li>Cost is what each run&apos;s model calls cost, when its model has a price.</li>
                <li>
                  From scratch is the baseline: reviews started from a source&apos;s Extract page
                  with no pipeline, every element added by hand. It is left out of the totals above.
                </li>
                <li>
                  Totals only: benchmark holdout documents count here, but none of their elements is
                  shown.
                </li>
              </ul>
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}
