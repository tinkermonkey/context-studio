/**
 * #2193: the review inspector reads an individual operation's attribute values
 * with its class in view. An update shows its target's class and what the
 * class means; each value row shows its attribute's definition and allowed
 * values (inherited ones too), or that the class lacks the attribute; a create
 * lists the values it sets.
 */
import { describe, it, expect, beforeAll, beforeEach, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import {
  component,
  entityPageHandlers,
  serviceClass,
  statusAttribute,
} from "@/test/entityPageHandlers";
import { goldPage, proposalHandlers } from "@/test/proposalFixtures";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import type { ChangeProposal } from "@/api/services/proposals";
import { ProposalDetailPage } from "../ProposalDetailPage";

const server = setupServer(...proposalHandlers, ...entityPageHandlers);

// A Service is a kind of Component here, so it inherits Component's status attribute.
const service = { ...serviceClass, parent_class_id: component.id };
const protocolAttribute = {
  ...statusAttribute,
  id: "attr-2",
  class_id: service.id,
  identifier: "protocol",
  title: "Protocol",
  description: "How clients call it.",
  allowed_values: ["http", "grpc"],
};

/** The gold attribute check's shape: an update setting the target's values (ind-2, a Service). */
const update = createProposedOperation({
  id: "op-values",
  seq: 1,
  op: "update",
  kind: "individual",
  target_id: "ind-2",
  base: { data_properties: { component_status: "open", protocol: null, colour: null } },
  fields: { data_properties: { component_status: "done", protocol: "grpc", colour: "red" } },
  rationale: "Gold values for Pipeline API.",
});
const create = createProposedOperation({
  id: "op-create",
  seq: 2,
  op: "create",
  kind: "individual",
  target_id: null,
  fields: {
    title: "Job Runner",
    class_ids: [component.id],
    data_properties: { component_status: "open" },
  },
  base: {},
});

let proposal: ChangeProposal;

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
beforeEach(() => {
  proposal = createChangeProposal({
    id: "proposal-1",
    taxonomy_id: "tax-1",
    title: "Gold attribute check",
    source: "mcp",
    status: "open",
    operations: structuredClone([update, create]),
  });
  server.use(
    http.get("*/api/proposals/:id", () => HttpResponse.json(proposal)),
    http.get("*/api/taxonomies/:id/gold", () => HttpResponse.json(goldPage(proposal.operations))),
    http.get("*/api/taxonomies/:id/classes", () => HttpResponse.json([component, service])),
    http.get("*/api/classes/:id/attribute-definitions", ({ params }) => {
      const items =
        params.id === component.id
          ? [statusAttribute]
          : params.id === service.id
            ? [protocolAttribute]
            : [];
      return HttpResponse.json({ items, total: items.length, limit: 500, offset: 0 });
    }),
  );
});
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

function renderPage(selectedOperationId: string) {
  return render(
    <ProposalDetailPage
      id="proposal-1"
      selectedOperationId={selectedOperationId}
      onSelectOperation={vi.fn()}
    />,
  );
}

describe("an individual update's values in the review inspector", () => {
  it("shows the target's class under the title and what the class means", async () => {
    renderPage("op-values");
    await screen.findByTestId("review-inspector", {}, { timeout: 10000 });
    await waitFor(() =>
      expect(screen.getByTestId("review-inspector-value-classes")).toHaveTextContent(
        /application\.service|ApplicationService/,
      ),
    );
    await waitFor(() =>
      expect(screen.getByTestId("review-definition")).toHaveTextContent("Exposed behavior"),
    );
  });

  it("reads each value with its attribute's definition and allowed values, inherited ones too", async () => {
    renderPage("op-values");
    const own = await screen.findByTestId("review-attribute-protocol", {}, { timeout: 10000 });
    expect(own).toHaveClass("review-attribute");
    expect(own).toHaveTextContent("How clients call it.");
    const allowed = within(own).getByRole("list", { name: "Values Protocol allows" });
    expect(within(allowed).getByText("grpc")).toHaveAttribute("aria-current", "true");
    expect(within(allowed).getByText("grpc")).toHaveClass("review-attribute__option--chosen");
    expect(within(allowed).getByText("http")).not.toHaveAttribute("aria-current");

    const inherited = await screen.findByTestId("review-attribute-component_status");
    expect(inherited).toHaveTextContent("Open or done.");
    expect(within(inherited).getByText("done")).toHaveAttribute("aria-current", "true");
    expect(screen.getByTestId("review-diff-row-data_properties.component_status")).toContainElement(
      inherited,
    );
  });

  it("says when the class has no such attribute", async () => {
    renderPage("op-values");
    const missing = await screen.findByTestId("review-attribute-colour", {}, { timeout: 10000 });
    expect(missing).toHaveClass("review-attribute--missing");
    expect(missing).toHaveTextContent("Its class has no attribute colour.");
  });

  it("reads the values of an update that also renames the individual", async () => {
    // Its base names the individual, so only the values' attributes need the target.
    proposal.operations[0] = {
      ...proposal.operations[0],
      base: { title: "Pipeline API", data_properties: { protocol: null } },
      fields: { title: "Pipeline Service", data_properties: { protocol: "grpc" } },
    };
    renderPage("op-values");
    const own = await screen.findByTestId("review-attribute-protocol", {}, { timeout: 10000 });
    expect(own).toHaveTextContent("How clients call it.");
    expect(screen.getByTestId("review-inspector-value-classes")).toBeInTheDocument();
  });

  it("claims no attribute is missing when a class's attributes failed to load", async () => {
    let failed = 0;
    server.use(
      http.get("*/api/classes/:id/attribute-definitions", ({ params }) => {
        if (params.id !== component.id) {
          return HttpResponse.json({ items: [protocolAttribute], total: 1, limit: 500, offset: 0 });
        }
        failed += 1;
        return HttpResponse.json({ detail: "boom" }, { status: 500 });
      }),
    );
    renderPage("op-values");
    await screen.findByTestId("review-attribute-protocol", {}, { timeout: 10000 });
    await waitFor(() => expect(failed).toBeGreaterThan(0));
    // Let the failed query settle before reading what it left.
    await new Promise((resolve) => setTimeout(resolve, 100));
    expect(screen.queryByText(/Its class has no attribute/)).not.toBeInTheDocument();
    expect(screen.queryByTestId("review-attribute-component_status")).not.toBeInTheDocument();
  });
});

describe("an individual create's values in the review inspector", () => {
  it("lists the values it sets, each with its attribute's definition", async () => {
    renderPage("op-create");
    const values = await screen.findByTestId("review-values", {}, { timeout: 10000 });
    expect(values).toHaveTextContent("ITS VALUES · 1");
    expect(
      within(values).getByTestId("review-diff-row-data_properties.component_status"),
    ).toHaveTextContent("open");
    // Only the values: the title and class read in the header.
    expect(within(values).queryByTestId("review-diff-row-title")).not.toBeInTheDocument();
    const attribute = await within(values).findByTestId("review-attribute-component_status");
    expect(attribute).toHaveTextContent("Open or done.");
    expect(within(attribute).getByText("open")).toHaveAttribute("aria-current", "true");
  });
});

describe("correcting an individual's values before accepting (#2228)", () => {
  type Apply = { operation_ids: string[]; edits?: Record<string, Record<string, unknown>> };
  let applied: Apply[];
  let refusal: string | undefined;
  beforeEach(() => {
    applied = [];
    refusal = undefined;
    server.use(
      http.post("*/api/proposals/:id/apply", async ({ request }) => {
        const body = (await request.json()) as Apply;
        applied.push(body);
        if (refusal) return HttpResponse.json({ detail: refusal }, { status: 422 });
        for (const op of proposal.operations) {
          if (!body.operation_ids.includes(op.id)) continue;
          Object.assign(op, { status: "applied", applied_fields: body.edits?.[op.id] ?? null });
        }
        return HttpResponse.json(proposal);
      }),
    );
  });

  async function correctStatus(operationId: string, value: string) {
    const user = userEvent.setup();
    renderPage(operationId);
    await user.click(
      await screen.findByTestId("review-attribute-component_status-edit", {}, { timeout: 10000 }),
    );
    await user.selectOptions(screen.getByTestId("review-attribute-component_status-select"), value);
    return user;
  }

  it("accepts a create with the corrected values, the whole set replacing the proposed one", async () => {
    const user = await correctStatus("op-create", "done");
    expect(screen.getByTestId("review-attribute-component_status-changed")).toHaveTextContent(
      "Changed from open",
    );
    const accept = screen.getByTestId("review-correct");
    expect(accept).toHaveTextContent("with these values");
    await user.click(accept);
    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0].edits).toEqual({
      "op-create": { data_properties: { component_status: "done" } },
    });
  });

  it("sends an update's corrected values as its only edit, with the values it didn't touch", async () => {
    const user = await correctStatus("op-values", "open");
    await user.click(screen.getByTestId("review-correct"));
    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0].edits).toEqual({
      "op-values": {
        data_properties: { component_status: "open", protocol: "grpc", colour: "red" },
      },
    });
  });

  it("shows the server's refusal on the attribute's row, until the value is corrected again", async () => {
    refusal = "seq 2: data_properties 'component_status' allows only ['open'], not ['done']";
    const user = await correctStatus("op-create", "done");
    await user.click(screen.getByTestId("review-correct"));
    const error = await screen.findByTestId("review-attribute-component_status-error");
    expect(error).toHaveTextContent("allows only ['open']");
    expect(screen.getByTestId("review-diff-row-data_properties.component_status")).toContainElement(
      error,
    );
    await user.click(screen.getByTestId("review-attribute-component_status-undo"));
    expect(screen.queryByText(/allows only \['open'\]/)).not.toBeInTheDocument();
  });

  it("shows the refusal on the row when the server fails the operation for its edit", async () => {
    // #2194 fails only that operation, with the attribute in its reason.
    server.use(
      http.post("*/api/proposals/:id/apply", async ({ request }) => {
        applied.push((await request.json()) as Apply);
        Object.assign(proposal.operations[1], {
          status: "failed",
          reason: "invalid_edit: data_properties 'component_status' allows only ['open']",
        });
        return HttpResponse.json(proposal);
      }),
    );
    const user = await correctStatus("op-create", "done");
    await user.click(screen.getByTestId("review-correct"));
    const error = await screen.findByTestId("review-attribute-component_status-error");
    expect(error).toHaveTextContent("allows only ['open']");
    // The correction is kept, to fix and accept again.
    expect(screen.getByTestId("review-attribute-component_status-changed")).toBeInTheDocument();
  });

  it("forgets a refusal once the operation is accepted", async () => {
    refusal = "seq 2: data_properties 'component_status' allows only ['open'], not ['done']";
    const user = await correctStatus("op-create", "done");
    await user.click(screen.getByTestId("review-correct"));
    await screen.findByTestId("review-attribute-component_status-error");
    refusal = undefined;
    await user.click(screen.getByTestId("review-correct"));
    await waitFor(() => expect(applied).toHaveLength(2));
    await user.click(await screen.findByTestId("review-change-decision"));
    expect(screen.queryByText(/allows only \['open'\]/)).not.toBeInTheDocument();
    expect(screen.queryByTestId("review-values-refused")).not.toBeInTheDocument();
  });

  it("accepts as proposed, with no values edit, once a correction is undone", async () => {
    const user = await correctStatus("op-create", "done");
    await user.click(screen.getByTestId("review-attribute-component_status-undo"));
    expect(screen.getByTestId("review-correct")).not.toHaveTextContent("with these values");
    await user.click(screen.getByTestId("review-correct"));
    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0].edits).toEqual({});
  });
});

describe("a decided individual's corrected values (#2228)", () => {
  it("reads as changed, each corrected value beside what was proposed, with no controls", async () => {
    Object.assign(proposal.operations[1], {
      status: "applied",
      applied_fields: {
        title: "Job Runner",
        class_ids: [component.id],
        data_properties: { component_status: "done" },
      },
    });
    renderPage("op-create");
    const decided = await screen.findByTestId("review-decided-values", {}, { timeout: 10000 });
    expect(decided).toHaveTextContent("with 1 value corrected");
    const values = screen.getByTestId("review-values");
    await waitFor(() =>
      expect(
        within(values).getByTestId("review-attribute-component_status-changed"),
      ).toHaveTextContent("Changed from open"),
    );
    expect(
      within(values).getByTestId("review-diff-row-data_properties.component_status"),
    ).toHaveTextContent("done");
    expect(screen.queryByTestId("review-attribute-component_status-edit")).not.toBeInTheDocument();
    expect(screen.queryByTestId("review-attribute-component_status-undo")).not.toBeInTheDocument();
  });

  it("says nothing was corrected when it applied with the proposed values", async () => {
    Object.assign(proposal.operations[1], {
      status: "applied",
      applied_fields: { data_properties: { component_status: "open" } },
    });
    renderPage("op-create");
    await screen.findByTestId("review-decided", {}, { timeout: 10000 });
    expect(screen.queryByTestId("review-decided-values")).not.toBeInTheDocument();
    expect(
      screen.queryByTestId("review-attribute-component_status-changed"),
    ).not.toBeInTheDocument();
  });
});
