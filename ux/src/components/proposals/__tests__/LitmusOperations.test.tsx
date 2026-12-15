/**
 * Litmus operations read as what they are on the proposal review page (#2009):
 * a test by its question, an attachment as "toward X" / "away from Y" on its
 * test's question, an example by its snippet, expected answer and reason;
 * never as raw kinds or ids.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, beforeEach, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { entityPageHandlers } from "@/test/entityPageHandlers";
import { goldPage, proposalHandlers } from "@/test/proposalFixtures";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import type { ChangeProposal } from "@/api/services/proposals";
import { ProposalDetailPage } from "../ProposalDetailPage";
import { litmusReading, litmusSubject } from "../litmusOperation";
import { namedEntityIds, proposalRefs } from "../proposalModel";
import type { OperationContext } from "../useOperationContext";

const QUESTION = "Is this an ApplicationService rather than an ApplicationComponent?";
const EXISTING_QUESTION = "Does a user see it?";

const test = createProposedOperation({
  id: "op-test",
  seq: 0,
  op: "create",
  kind: "litmus_test",
  target_id: null,
  ref: "test",
  fields: { identifier: "application_service_not_application_component", question: QUESTION },
  rationale: "It exposes behavior; it is not a deployable part",
});
const toward = createProposedOperation({
  id: "op-toward",
  seq: 1,
  op: "create",
  kind: "litmus_attachment",
  target_id: null,
  fields: { test_id: "$test", entity_kind: "class", entity_id: "class-2", polarity: "toward" },
});
const away = createProposedOperation({
  id: "op-away",
  seq: 2,
  op: "create",
  kind: "litmus_attachment",
  target_id: null,
  fields: { test_id: "$test", entity_kind: "class", entity_id: "class-1", polarity: "away" },
});
const example = createProposedOperation({
  id: "op-example",
  seq: 3,
  op: "create",
  kind: "litmus_example",
  target_id: null,
  fields: {
    test_id: "$test",
    snippet: "The router chooses which provider answers each request.",
    expected_answer: true,
    reason: "It exposes behavior; it is not a deployable part",
    origin: "reviewer",
  },
});
// An example on a test the library already has: read by its looked-up question.
const onExisting = createProposedOperation({
  id: "op-existing",
  seq: 4,
  op: "create",
  kind: "litmus_example",
  target_id: null,
  fields: {
    test_id: "lt-9",
    snippet: "Settings page",
    expected_answer: false,
    reason: "Nobody sees a config file",
    origin: "gold",
  },
});
// An attachment on a relationship: read as its triple, not its id.
const onRelationship = createProposedOperation({
  id: "op-on-rel",
  seq: 5,
  op: "create",
  kind: "litmus_attachment",
  target_id: null,
  fields: { test_id: "$test", entity_kind: "relationship", entity_id: "rel-1", polarity: "toward" },
});

const server = setupServer(...proposalHandlers, ...entityPageHandlers);
let proposal: ChangeProposal;

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
beforeEach(() => {
  proposal = createChangeProposal({
    id: "proposal-1",
    taxonomy_id: "tax-1",
    title: "Why 'LLM Provider Router' is an ApplicationService",
    source: "user",
    source_detail: "review why",
    status: "open",
    operations: structuredClone([test, toward, away, example, onExisting, onRelationship]),
  });
  server.use(
    http.get("*/api/proposals/:id", () => HttpResponse.json(proposal)),
    http.get("*/api/taxonomies/:id/gold", () => HttpResponse.json(goldPage(proposal.operations))),
    http.get("*/api/litmus-tests/:id", ({ params }) =>
      params.id === "lt-9"
        ? HttpResponse.json({
            id: "lt-9",
            taxonomy_id: "tax-1",
            identifier: "a_user_sees_it",
            question: EXISTING_QUESTION,
            state: "kept",
            created_at: "2026-12-01T00:00:00Z",
            last_modified: "2026-12-01T00:00:00Z",
            attachments: [],
            example_count: 12,
            examples: [],
          })
        : HttpResponse.json({ detail: "not found" }, { status: 404 }),
    ),
  );
});
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

function renderPage(selectedOperationId?: string) {
  return render(
    <ProposalDetailPage
      id="proposal-1"
      selectedOperationId={selectedOperationId}
      onSelectOperation={vi.fn()}
    />,
  );
}

describe("litmus operations in the review list", () => {
  it("read by question, direction and snippet, never as raw kinds or ids", async () => {
    renderPage();
    const testRow = await screen.findByTestId("operation-diff-op-test", {}, { timeout: 10000 });
    expect(testRow).toHaveTextContent(`litmus test ${QUESTION}`);
    expect(screen.getByTestId("operation-diff-litmus-op-test")).toHaveTextContent(
      "application_service_not_application_component",
    );

    await waitFor(() =>
      expect(screen.getByTestId("operation-diff-op-toward")).toHaveTextContent(
        "litmus attachment toward ApplicationService",
      ),
    );
    expect(screen.getByTestId("operation-diff-op-away")).toHaveTextContent(
      "litmus attachment away from ApplicationComponent",
    );
    expect(screen.getByTestId("operation-diff-litmus-op-toward")).toHaveTextContent(
      `on “${QUESTION}”`,
    );

    const exampleRow = screen.getByTestId("operation-diff-op-example");
    expect(exampleRow).toHaveTextContent(
      "litmus example “The router chooses which provider answers each request.” → yes",
    );
    expect(screen.getByTestId("operation-diff-litmus-op-example")).toHaveTextContent(
      "It exposes behavior; it is not a deployable part",
    );

    await waitFor(() =>
      expect(screen.getByTestId("operation-diff-op-on-rel")).toHaveTextContent(
        "litmus attachment toward LLM Provider Router realizes Pipeline API",
      ),
    );

    const list = screen.getByTestId("proposal-review");
    expect(list).not.toHaveTextContent("litmus_attachment");
    expect(list).not.toHaveTextContent("class-2");
    expect(list).not.toHaveTextContent("rel-1");
    expect(list).not.toHaveTextContent("$test");
  });
});

describe("litmus operations in the review inspector", () => {
  it("an attachment says which way a yes pushes, on its test's question", async () => {
    renderPage("op-away");
    const change = await screen.findByTestId("review-litmus-change", {}, { timeout: 10000 });
    expect(change).toHaveClass("review-diff");
    expect(screen.getByTestId("review-inspector-eyebrow")).toHaveTextContent(
      "create · litmus attachment · seq 2",
    );
    await waitFor(() =>
      expect(screen.getByTestId("review-inspector-title")).toHaveTextContent(
        "away from ApplicationComponent",
      ),
    );
    expect(within(change).getByTestId("review-litmus-change-question")).toHaveTextContent(
      `Test${QUESTION}`,
    );
    expect(within(change).getByTestId("review-litmus-change-direction")).toHaveTextContent(
      "A yes pushesaway from ApplicationComponent · class",
    );
    // THE CHANGE reads the operation: no raw field rows.
    expect(screen.queryByTestId("review-diff-row-entity_id")).not.toBeInTheDocument();
  });

  it("an example shows its passage, the answer it expects and why", async () => {
    renderPage("op-example");
    const change = await screen.findByTestId("review-litmus-change", {}, { timeout: 10000 });
    expect(
      within(change).getByTestId("review-litmus-change-snippet").querySelector("blockquote"),
    ).toHaveTextContent("The router chooses which provider answers each request.");
    const answer = within(change)
      .getByTestId("review-litmus-change-expected")
      .querySelector(".review-litmus-change__answer");
    expect(answer).toHaveAttribute("data-answer", "yes");
    expect(answer).toHaveTextContent("yes");
    expect(within(change).getByTestId("review-litmus-change-reason")).toHaveTextContent(
      "It exposes behavior; it is not a deployable part",
    );
    expect(within(change).getByTestId("review-litmus-change-origin")).toHaveTextContent("reviewer");
  });

  it("a test shows its question and name", async () => {
    renderPage("op-test");
    const change = await screen.findByTestId("review-litmus-change", {}, { timeout: 10000 });
    expect(screen.getByTestId("review-inspector-title")).toHaveTextContent(QUESTION);
    expect(within(change).getByTestId("review-litmus-change-question")).toHaveTextContent(
      `Question${QUESTION}`,
    );
    expect(within(change).getByTestId("review-litmus-change-identifier")).toHaveTextContent(
      "application_service_not_application_component",
    );
  });

  it("an example of a test the library has reads by that test's question", async () => {
    renderPage("op-existing");
    const change = await screen.findByTestId("review-litmus-change", {}, { timeout: 10000 });
    await waitFor(() =>
      expect(within(change).getByTestId("review-litmus-change-question")).toHaveTextContent(
        EXISTING_QUESTION,
      ),
    );
    const answer = change.querySelector(".review-litmus-change__answer");
    expect(answer).toHaveAttribute("data-answer", "no");
  });
});

describe("litmus model", () => {
  const context: OperationContext = {
    endLabel: (end) => String(end ?? "any"),
    endTitle: () => undefined,
    currentProperty: () => undefined,
    targetGone: () => false,
    attribute: () => undefined,
    relationship: () => undefined,
    nameOf: () => undefined,
    predicateOf: () => undefined,
    classDefinition: () => undefined,
    classIdsOf: () => undefined,
  };

  it("a $ref test reads by its question; existing tests and attached entities are looked up", () => {
    const made = createChangeProposal({ operations: [test, toward, onExisting] });
    expect(proposalRefs(made).get("$test")?.title).toBe(QUESTION);
    const ids = namedEntityIds(made.operations, () => proposalRefs(made));
    expect(ids.litmusTests).toEqual(["lt-9"]);
    expect(ids.classes).toContain("class-2");
  });

  it("falls back to the generic subject when the operation names nothing it can read", () => {
    const bare = createProposedOperation({
      op: "create",
      kind: "litmus_attachment",
      target_id: null,
      fields: {},
    });
    const reading = litmusReading(bare, context)!;
    expect(reading.kind).toBe("litmus_attachment");
    expect(litmusSubject(reading)).toBeUndefined();
    // An attachment whose entity is unknown names it by id rather than nothing.
    const unnamed = litmusReading(
      { ...bare, fields: { entity_id: "pred-7", polarity: "away" } },
      context,
    )!;
    expect(litmusSubject(unnamed)).toBe("away from pred-7");
  });
});
