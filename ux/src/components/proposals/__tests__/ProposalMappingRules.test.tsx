/**
 * Reviewing mapping operations on the proposal page (#1758): a mapping rule
 * reads as source-to-target chips in the list and the inspector (a create, a
 * delete struck through, an update as it is now and as it becomes), a mapping
 * names its target taxonomy and merged classes, and a rule operation is decided
 * like any other: accepted from the inspector.
 */
import { describe, it, expect, beforeAll, beforeEach, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { entityPageHandlers } from "@/test/entityPageHandlers";
import { proposalHandlers, unamended } from "@/test/proposalFixtures";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { createPredicate } from "@/api/services/__tests__/fixtures/ontology.fixtures";
import type { ChangeProposal } from "@/api/services/proposals";
import { ProposalDetailPage } from "../ProposalDetailPage";

const server = setupServer(...proposalHandlers, ...entityPageHandlers);

const ruleOperation = (overrides: Parameters<typeof createProposedOperation>[0]) =>
  createProposedOperation({ kind: "mapping_rule", scope: "additive", ...overrides });

const create = ruleOperation({
  id: "op-create",
  seq: 1,
  op: "create",
  target_id: null,
  fields: {
    mapping_id: "map-1",
    kind: "element",
    identifier: "component-open",
    position: 0,
    params: {
      source_class: "class-1",
      target_class: "class-2",
      when: { attribute: "attr-1", in: ["open"] },
    },
  },
});

const remove = ruleOperation({
  id: "op-delete",
  seq: 2,
  op: "delete",
  target_id: "rule-9",
  fields: {},
  base: {
    mapping_id: "map-1",
    kind: "relationship",
    params: { predicate: "pred-1", target_relation: "pred-2", direction: "flip" },
  },
});

// An update's base holds only what it touches: its kind comes from the params' shape.
const update = ruleOperation({
  id: "op-update",
  seq: 3,
  op: "update",
  target_id: "rule-3",
  base: { params: { predicate: "pred-1", target_class: "class-1" } },
  fields: { params: { predicate: "pred-1", target_class: "class-2" } },
});

const mapping = createProposedOperation({
  id: "op-mapping",
  seq: 4,
  kind: "mapping",
  op: "create",
  scope: "additive",
  target_id: null,
  fields: {
    identifier: "c4",
    title: "DR spec as C4",
    target_taxonomy_id: "tax-1",
    settings: { merge_by_name: ["class-2"], fold_depth: 2 },
  },
});

let proposal: ChangeProposal;
let applied: Record<string, unknown>[];

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
beforeEach(() => {
  proposal = createChangeProposal({
    id: "proposal-1",
    taxonomy_id: "tax-1",
    title: "Read DR as C4",
    source: "mcp",
    operations: [create, remove, update, mapping],
  });
  applied = [];
  server.use(
    http.get("*/api/proposals/:id", () => HttpResponse.json(proposal)),
    http.get("*/api/predicates", () =>
      HttpResponse.json([
        createPredicate({ id: "pred-1", identifier: "realizes" }),
        createPredicate({ id: "pred-2", identifier: "uses" }),
      ]),
    ),
    http.get("*/api/mappings/:id", () =>
      HttpResponse.json({ id: "map-1", identifier: "c4", title: "DR spec as C4" }),
    ),
    http.post("*/api/proposals/:id/apply", async ({ request }) => {
      const body = (await request.json()) as { operation_ids: string[] };
      applied.push(body);
      for (const op of proposal.operations) {
        if (body.operation_ids.includes(op.id)) Object.assign(op, { status: "applied" });
      }
      return HttpResponse.json(proposal);
    }),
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

/** The chips on one side of a rule line, by their text. */
function chips(line: HTMLElement, side: "source" | "target") {
  const container = line.querySelector(`[data-side="${side}"]`) as HTMLElement;
  return Array.from(container.querySelectorAll("[data-entity-id]")).map((el) => el.textContent);
}

describe("mapping rule operations in the list", () => {
  it("read as source-to-target chips, named from what they name", async () => {
    renderPage();

    const created = await screen.findByTestId("operation-rule-after-op-create");
    await waitFor(() => expect(chips(created, "source")).toEqual(["ApplicationComponent"]));
    expect(chips(created, "target")).toEqual(["ApplicationService"]);
    expect(screen.getByTestId("operation-diff-op-create")).toHaveTextContent(
      "element rule component-open",
    );
  });

  it("read as fields when an update changes only the rule's name", async () => {
    proposal = createChangeProposal({
      id: "proposal-1",
      taxonomy_id: "tax-1",
      title: "Rename a rule",
      operations: [
        ruleOperation({
          id: "op-rename",
          seq: 1,
          op: "update",
          target_id: "rule-3",
          base: { identifier: "old-name" },
          fields: { identifier: "new-name" },
        }),
      ],
    });
    renderPage();

    const diff = await screen.findByTestId("operation-diff-op-rename");
    expect(diff).toHaveTextContent("old-name");
    expect(diff).toHaveTextContent("new-name");
    expect(screen.queryByTestId("operation-rule-op-rename")).not.toBeInTheDocument();
  });

  it("strike a deleted rule through and name its predicates", async () => {
    renderPage();

    const removed = await screen.findByTestId("operation-rule-before-op-delete");
    expect(removed).toHaveClass("rule-line--removed");
    await waitFor(() => expect(chips(removed, "source")).toEqual(["realizes"]));
    expect(chips(removed, "target")).toEqual(["uses"]);
    expect(screen.getByTestId("operation-diff-op-delete")).toHaveTextContent("relationship rule");
  });
});

describe("a mapping rule operation in the inspector", () => {
  it("shows a create's rule, its guard and the mapping it is in", async () => {
    renderPage("op-create");

    const change = await screen.findByTestId("review-the-change");
    const line = await within(change).findByTestId("operation-rule-after-op-create");
    await waitFor(() => expect(chips(line, "source")).toEqual(["ApplicationComponent"]));
    expect(line).toHaveTextContent("only when");
    expect(line).toHaveTextContent("open");
    expect(await within(change).findByTestId("review-mapping-rule-where")).toHaveTextContent(
      "element rule of mapping c4, at position 1",
    );
    // The params and ids are chips, not rows of raw JSON.
    expect(within(change).queryByText("params")).not.toBeInTheDocument();
  });

  it("shows an update's rule as it is now and as it becomes", async () => {
    renderPage("op-update");

    const change = await screen.findByTestId("review-the-change");
    const rule = await within(change).findByTestId("operation-rule-op-update");
    const before = within(rule).getByTestId("operation-rule-before-op-update");
    const after = within(rule).getByTestId("operation-rule-after-op-update");
    await waitFor(() => expect(chips(before, "target")).toEqual(["ApplicationComponent"]));
    expect(chips(after, "target")).toEqual(["ApplicationService"]);
    expect(rule).toHaveAttribute("data-rule-kind", "identity");
    expect(rule).toHaveTextContent("Now");
    expect(rule).toHaveTextContent("Becomes");
  });

  it("names a mapping's target taxonomy and merged classes", async () => {
    renderPage("op-mapping");

    const settings = await screen.findByTestId("operation-mapping-op-mapping");
    await waitFor(() => expect(settings).toHaveTextContent("Documentation Robotics"));
    expect(settings).toHaveTextContent("ApplicationService");
    expect(settings).toHaveTextContent("Fold depth");
  });

  it("is accepted like any other operation", async () => {
    const user = userEvent.setup();
    renderPage("op-create");

    await user.click(await screen.findByTestId("review-correct"));

    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0]).toMatchObject({
      operation_ids: ["op-create"],
      amended_at: unamended(["op-create"]),
    });
  });
});
