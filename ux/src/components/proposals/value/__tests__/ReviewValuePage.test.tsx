/**
 * The Review value page (#1616): what each extraction pipeline saves the
 * person reviewing it, as tiles, a by-pipeline table and rejection reasons,
 * over the last 30 days or all time.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import type { ReviewValue, ReviewValueFigures } from "@/api/services/proposals";
import { ReviewValuePage } from "../ReviewValuePage";

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

function figures(overrides: Partial<ReviewValueFigures> = {}): ReviewValueFigures {
  return {
    reviews: 0,
    proposed: 0,
    kept: 0,
    class_changed: 0,
    rejected: 0,
    added: 0,
    kept_share: null,
    class_changed_share: null,
    rejected_share: null,
    added_per_review: null,
    minutes_per_kept_element: null,
    timed_reviews: 0,
    cost_per_review_usd: null,
    costed_runs: 0,
    reasons: [],
    ...overrides,
  };
}

const SINGLE = figures({
  reviews: 2,
  proposed: 10,
  kept: 7,
  class_changed: 2,
  rejected: 1,
  added: 3,
  kept_share: 0.7,
  class_changed_share: 0.2,
  rejected_share: 0.1,
  added_per_review: 1.5,
  minutes_per_kept_element: 0.42,
  timed_reviews: 2,
  cost_per_review_usd: 0.84,
  costed_runs: 2,
  reasons: [{ reason_code: "too_generic", count: 1 }],
});

const REPORT: ReviewValue = {
  days: 30,
  decided_from: "2026-11-04T12:00:00Z",
  total: figures({
    ...SINGLE,
    reasons: [
      { reason_code: "too_generic", count: 4 },
      { reason_code: "none", count: 2 },
    ],
  }),
  rows: [
    {
      origin: {
        pipeline_type: "individual_extraction",
        implementation_id: "single_call",
        configuration_ref: "extraction-single-call",
        configuration_version: 2,
        digest: "abc",
        model: "claude-opus-5-5",
      },
      figures: SINGLE,
      baseline: false,
    },
    {
      origin: {
        pipeline_type: "individual_extraction",
        implementation_id: "find_then_type",
        configuration_ref: "extraction-find-then-type",
        configuration_version: 1,
        digest: "def",
        model: null,
      },
      figures: figures({ reviews: 1 }),
      baseline: false,
    },
  ],
};

function serve(report: (days: string | null) => ReviewValue) {
  const asked: (string | null)[] = [];
  server.use(
    http.get("*/api/review-value", ({ request }) => {
      const days = new URL(request.url).searchParams.get("days");
      asked.push(days);
      return HttpResponse.json(report(days));
    }),
  );
  return asked;
}

describe("ReviewValuePage", () => {
  it("shows the totals, a row per pipeline and version, and the rejection reasons", async () => {
    const asked = serve(() => REPORT);
    render(<ReviewValuePage />);

    const table = await screen.findByRole("region", { name: "By pipeline and version" });
    expect(asked).toEqual(["30"]);
    expect(screen.getByTestId("value-page")).toHaveClass("value-page");
    expect(
      within(screen.getByTestId("value-header")).getByRole("heading", { level: 1 }),
    ).toHaveTextContent("Review value");

    expect(screen.getByTestId("value-kept")).toHaveTextContent("70%");
    expect(screen.getByTestId("value-kept")).toHaveTextContent("7 of 10 proposed");
    expect(screen.getByTestId("value-class-changed")).toHaveTextContent("20%");
    expect(screen.getByTestId("value-rejected")).toHaveTextContent("10%");
    expect(screen.getByTestId("value-added")).toHaveTextContent("1.5");
    expect(screen.getByTestId("value-minutes")).toHaveTextContent("0.42");
    expect(screen.getByTestId("value-minutes")).toHaveTextContent("over 2 timed reviews");

    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows).toHaveLength(2);
    expect(rows[0]).toHaveTextContent("single_call");
    expect(rows[0]).toHaveTextContent("extraction-single-call v2 · claude-opus-5-5");
    expect(rows[0]).toHaveTextContent("70%");
    expect(rows[0]).toHaveTextContent("$0.84");
    // Nothing decided, no time and no cost: dashes, not zeros
    expect(rows[1]).toHaveTextContent("extraction-find-then-type v1");
    expect(within(rows[1]).getAllByText("—").length).toBeGreaterThanOrEqual(5);

    const reasons = screen.getByRole("region", { name: "Why elements are rejected" });
    expect(within(reasons).getByTestId("value-reason-too_generic")).toHaveTextContent(
      "Too generic",
    );
    expect(within(reasons).getByRole("progressbar", { name: "Too generic: 4" })).toHaveAttribute(
      "aria-valuenow",
      "100",
    );
    expect(within(reasons).getByTestId("value-reason-none")).toHaveTextContent("No reason given");
    expect(
      within(reasons).getByRole("progressbar", { name: "No reason given: 2" }),
    ).toHaveAttribute("aria-valuenow", "50");
  });

  it("shows from-scratch reviews as the baseline row, first", async () => {
    const baseline = {
      origin: {
        pipeline_type: "individual_extraction",
        implementation_id: "from_scratch",
        configuration_ref: "from_scratch",
        configuration_version: 1,
        digest: "from_scratch",
        model: null,
      },
      figures: figures({
        reviews: 1,
        added: 12,
        added_per_review: 12,
        minutes_per_kept_element: 1.8,
        timed_reviews: 1,
      }),
      baseline: true,
    };
    serve(() => ({ ...REPORT, rows: [baseline, ...(REPORT.rows ?? [])] }));
    render(<ReviewValuePage />);

    const table = await screen.findByRole("region", { name: "By pipeline and version" });
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows).toHaveLength(3);
    expect(rows[0]).toHaveTextContent("From scratch");
    expect(rows[0]).toHaveTextContent("no pipeline: every element added by hand");
    expect(rows[0]).toHaveTextContent("1.8");
    expect(within(rows[0]).getByTestId("value-baseline")).toHaveTextContent("baseline");
    expect(within(rows[0]).getByTestId("value-row-from_scratch:from_scratch:1:")).toHaveClass(
      "value-pipeline",
      "value-pipeline--baseline",
    );
    expect(within(rows[1]).queryByTestId("value-baseline")).not.toBeInTheDocument();
    // The totals stay the pipelines'
    expect(screen.getByTestId("value-kept")).toHaveTextContent("70%");
  });

  it("shows the table when only from-scratch reviews were made", async () => {
    serve(() => ({
      days: 30,
      decided_from: "2026-11-04T12:00:00Z",
      total: figures(),
      rows: [
        {
          origin: {
            pipeline_type: "individual_extraction",
            implementation_id: "from_scratch",
            configuration_ref: "from_scratch",
            configuration_version: 1,
            digest: "from_scratch",
            model: null,
          },
          figures: figures({ reviews: 1, added: 4, added_per_review: 4 }),
          baseline: true,
        },
      ],
    }));
    render(<ReviewValuePage />);

    const table = await screen.findByRole("region", { name: "By pipeline and version" });
    expect(within(table).getByTestId("value-baseline")).toBeInTheDocument();
    expect(screen.queryByText("No reviews in the last 30 days")).not.toBeInTheDocument();
  });

  it("switches between the last 30 days and all time", async () => {
    const asked = serve((days) => ({ ...REPORT, days: days ? Number(days) : null }));
    const user = userEvent.setup();
    render(<ReviewValuePage />);
    await screen.findByRole("region", { name: "By pipeline and version" });

    // The test double renders the control as a group; Heimdall's is a radiogroup
    const range = screen.getByTestId("value-range");
    expect(range).toHaveAttribute("aria-label", "Period");
    expect(within(range).getByRole("radio", { name: "30 days" })).toHaveAttribute(
      "aria-checked",
      "true",
    );
    await user.click(within(range).getByRole("radio", { name: "All time" }));

    await screen.findByRole("radio", { name: "All time", checked: true });
    expect(asked).toEqual(["30", null]);
  });

  it("says so when nothing was reviewed", async () => {
    serve(() => ({ days: 30, decided_from: "2026-11-04T12:00:00Z", total: figures(), rows: [] }));
    render(<ReviewValuePage />);

    expect(await screen.findByText("No reviews in the last 30 days")).toBeInTheDocument();
    expect(
      screen.queryByRole("region", { name: "By pipeline and version" }),
    ).not.toBeInTheDocument();
  });

  it("shows an error with a retry", async () => {
    server.use(http.get("*/api/review-value", () => HttpResponse.json({}, { status: 500 })));
    render(<ReviewValuePage />);

    expect(await screen.findByText("Failed to load review value")).toBeInTheDocument();
  });
});
