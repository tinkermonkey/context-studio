import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { entityPageHandlers } from "@/test/entityPageHandlers";
import type { LitmusMeasurement, LitmusTestSummary } from "@/api/services/litmus";
import { ClassPage } from "@/routes/app/schema/classes_.$id";
import { IndividualPage } from "@/routes/app/data/individuals_.$id";
import { LitmusTests, agreementLabel } from "../LitmusTests";

const STAMP = "2026-12-04T00:00:00Z";

function aTest(overrides: Partial<LitmusTestSummary> = {}): LitmusTestSummary {
  return {
    id: "lt-1",
    taxonomy_id: "tax-1",
    identifier: "names_a_possible_harm",
    question: "Does the text name something that could go wrong?",
    state: "draft",
    measured_agreement: null,
    measured_examples: null,
    created_at: STAMP,
    last_modified: STAMP,
    example_count: 12,
    attachments: [
      {
        id: "la-1",
        entity_kind: "class",
        entity_id: "class-1",
        polarity: "toward",
        found: true,
        title: "ApplicationComponent",
        identifier: "application_component",
      },
    ],
    ...overrides,
  };
}

/** Lists by entity_id: `byEntity[id]` (none for any other id). */
function listHandler(byEntity: Record<string, LitmusTestSummary[]>) {
  return http.get("*/api/litmus-tests", ({ request }) => {
    const entityId = new URL(request.url).searchParams.get("entity_id") ?? "";
    const items = byEntity[entityId] ?? [];
    return HttpResponse.json({ items, total: items.length });
  });
}

function measurement(test: LitmusTestSummary): LitmusMeasurement {
  return {
    test,
    decision_model: "clef",
    agreement: 0.75,
    examples: 12,
    keep_rule: { min_agreement: 0.85, min_examples: 10 },
    cost_usd: 0.002,
    answers: [
      {
        example_id: "ex-1",
        snippet: "An outage could take the service down.",
        expected_answer: true,
        p_yes: 0.2,
        answer: false,
        agrees: false,
      },
      {
        example_id: "ex-2",
        snippet: "The design was reviewed.",
        expected_answer: false,
        p_yes: 0.1,
        answer: false,
        agrees: true,
      },
    ],
  };
}

const server = setupServer(...entityPageHandlers);

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe("agreementLabel", () => {
  it("reads the measured agreement, or says the test is unmeasured", () => {
    expect(agreementLabel(aTest())).toBe("Not measured yet");
    expect(agreementLabel(aTest({ measured_agreement: 0.916, measured_examples: 12 }))).toBe(
      "92% agreement on 12 examples",
    );
    expect(agreementLabel(aTest({ measured_agreement: 1, measured_examples: 1 }))).toBe(
      "100% agreement on 1 example",
    );
  });
});

describe("LitmusTests", () => {
  it("renders nothing when no test sits on the entity", async () => {
    const { container } = render(<LitmusTests entityIds={["class-1"]} kind="class" />);
    await waitFor(() => expect(container.querySelector("[data-testid]")).toBeNull());
    expect(screen.queryByTestId("litmus-tests-panel")).not.toBeInTheDocument();
  });

  it("lists a class's tests with state, agreement and what a yes does", async () => {
    server.use(
      listHandler({
        "class-1": [aTest({ state: "kept", measured_agreement: 0.9, measured_examples: 12 })],
      }),
    );
    render(<LitmusTests entityIds={["class-1"]} kind="class" />);

    const panel = await screen.findByTestId("litmus-tests-panel");
    expect(within(panel).getByText("Litmus tests · 1")).toBeInTheDocument();
    expect(within(panel).getByRole("list", { name: "Litmus tests" })).toHaveClass("litmus-tests");
    const row = screen.getByTestId("litmus-test-lt-1");
    expect(row).toHaveClass("litmus-test");
    expect(within(row).getByText("kept")).toBeInTheDocument();
    expect(screen.getByTestId("litmus-agreement-lt-1")).toHaveTextContent(
      "90% agreement on 12 examples",
    );
    expect(within(row).getByText("A yes points to this class")).toHaveClass(
      "litmus-test__polarity",
    );
    // Measured on every example it has: no separate count
    expect(screen.queryByTestId("litmus-example-count-lt-1")).not.toBeInTheDocument();
  });

  it("on an individual, lists its classes' tests once, naming the class", async () => {
    const test = aTest();
    server.use(listHandler({ "class-1": [test], "class-2": [test] }));
    render(<LitmusTests entityIds={["ind-1", "class-1", "class-2"]} kind="individual" />);

    const panel = await screen.findByTestId("litmus-tests-panel");
    expect(within(panel).getAllByTestId(/^litmus-test-/)).toHaveLength(1);
    expect(
      within(panel).getByText("A yes points to ApplicationComponent (its class)"),
    ).toBeInTheDocument();
  });

  it("measures a test and shows the result and the examples answered otherwise", async () => {
    const user = userEvent.setup();
    const measured = aTest({ measured_agreement: 0.75, measured_examples: 12 });
    let posted: unknown;
    let listed = aTest();
    server.use(
      http.get("*/api/litmus-tests", () => HttpResponse.json({ items: [listed], total: 1 })),
      http.post("*/api/litmus-tests/:id/measure", async ({ request, params }) => {
        posted = { id: params.id, body: await request.json() };
        listed = measured;
        return HttpResponse.json(measurement(measured));
      }),
    );
    render(<LitmusTests entityIds={["class-1"]} kind="class" />);

    const button = await screen.findByTestId("litmus-measure-lt-1");
    expect(screen.getByTestId("litmus-example-count-lt-1")).toHaveTextContent("· 12 examples");
    expect(button).toHaveAccessibleName(
      "Measure “Does the text name something that could go wrong?” against its examples",
    );
    await user.click(button);

    const result = await screen.findByTestId("litmus-result-lt-1");
    expect(posted).toEqual({ id: "lt-1", body: {} });
    expect(result).toHaveAttribute("role", "status");
    expect(result).toHaveClass("litmus-test__result");
    expect(result).toHaveTextContent(
      "Measured with clef: 75% on 12 examples, so it is draft (kept at 85% on at least 10 examples).",
    );
    expect(result).toHaveTextContent("1 example answered otherwise:");
    expect(screen.getByTestId("litmus-miss-ex-1")).toHaveTextContent(
      "“An outage could take the service down.”: expected yes, got no (p yes 0.20)",
    );
    expect(screen.queryByTestId("litmus-miss-ex-2")).not.toBeInTheDocument();
    // The list refreshes with the recorded agreement
    await waitFor(() =>
      expect(screen.getByTestId("litmus-agreement-lt-1")).toHaveTextContent(
        "75% agreement on 12 examples",
      ),
    );
  });

  it("can't measure a test with no examples", async () => {
    server.use(listHandler({ "class-1": [aTest({ example_count: 0 })] }));
    render(<LitmusTests entityIds={["class-1"]} kind="class" />);

    const button = await screen.findByTestId("litmus-measure-lt-1");
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("title", "This test has no examples to measure it against");
  });

  it("says why a measure failed", async () => {
    const user = userEvent.setup();
    server.use(
      listHandler({ "class-1": [aTest()] }),
      http.post("*/api/litmus-tests/:id/measure", () =>
        HttpResponse.json({ detail: "clef is not configured" }, { status: 503 }),
      ),
    );
    render(<LitmusTests entityIds={["class-1"]} kind="class" />);

    await user.click(await screen.findByTestId("litmus-measure-lt-1"));

    const error = await screen.findByTestId("litmus-error-lt-1");
    expect(error).toHaveAttribute("role", "alert");
    expect(error).toHaveClass("litmus-test__result--error");
    expect(error).toHaveTextContent("Couldn't measure: clef is not configured");
    expect(screen.queryByTestId("litmus-result-lt-1")).not.toBeInTheDocument();
  });
});

describe("Litmus tests on the entity pages", () => {
  it("the class page lists the class's tests", async () => {
    server.use(listHandler({ "class-1": [aTest()] }));
    render(<ClassPage id="class-1" />);

    expect(await screen.findByTestId("litmus-tests-panel")).toBeInTheDocument();
    expect(screen.getByTestId("litmus-test-lt-1")).toBeInTheDocument();
  });

  it("the individual page lists the tests on its class", async () => {
    server.use(listHandler({ "class-1": [aTest()] }));
    render(<IndividualPage id="ind-1" />);

    expect(await screen.findByTestId("litmus-tests-panel")).toBeInTheDocument();
    expect(
      screen.getByText("A yes points to ApplicationComponent (its class)"),
    ).toBeInTheDocument();
  });
});
