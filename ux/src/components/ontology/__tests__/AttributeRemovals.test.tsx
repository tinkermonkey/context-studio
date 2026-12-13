/**
 * Removing an attribute, or one of its allowed values (#1949): when a mapping
 * rule names the attribute, the removal goes into the Propose delete drawer
 * with the rules it would break and their fixes; otherwise a confirm, then the
 * change is made directly.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { ToastViewport, useToasts } from "@/components/ui/Toast";
import { statusAttribute } from "@/test/entityPageHandlers";
import type { MappingUse, SuggestedFix } from "@/api/services/mappings";
import type {
  ChangeProposalCreateRequest,
  NewProposedOperationRequest,
} from "@/api/services/proposals";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { AttributeRemovals } from "../AttributeRemovals";

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn() };
});

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const singleValue = {
  ...statusAttribute,
  id: "attr-2",
  identifier: "component_kind",
  allowed_values: ["service"],
  is_required: true,
  default_value: "service",
  sort_order: 1,
};

const removeRule: SuggestedFix = {
  kind: "delete_rule",
  summary: "Remove the rule",
  basis: null,
  replacement_id: null,
  effect: null,
  taxonomy_id: "tax-1",
  taxonomy_title: "DR spec",
  in_this_proposal: true,
  operation: {
    seq: 0,
    op: "delete",
    kind: "mapping_rule",
    target_id: "r-1",
    fields: {},
    rationale: "Remove the rule",
  },
};

/** A rule whose guard tests the attribute (fixed once the request holds seq 0). */
function guardUse(fixedBy: number | null): MappingUse {
  return {
    mapping_id: "map-1",
    mapping_identifier: "c4",
    mapping_title: "DR spec as C4",
    owner_taxonomy_id: "tax-1",
    owner_taxonomy_title: "DR spec",
    rule_id: "r-1",
    rule_kind: "element",
    rule_identifier: null,
    rule_position: 0,
    role: "guard_attribute",
    side: "source",
    entity_kind: "attribute",
    entity_id: statusAttribute.id,
    detail: "its guard tests done",
    fixed_by_seq: fixedBy,
    suggested_fixes: fixedBy == null ? [removeRule] : [],
  };
}

/** The server's dry run: the rule breaks unless `breaks` says otherwise. */
function serve({ breaks = true }: { breaks?: boolean } = {}) {
  const previews: ChangeProposalCreateRequest[] = [];
  const created: ChangeProposalCreateRequest[] = [];
  const dryRun = (request: ChangeProposalCreateRequest) => {
    const fixed = request.operations?.some((o) => o.seq === 0);
    return createChangeProposal({
      id: "preview",
      taxonomy_id: "tax-1",
      title: request.title,
      operations: request.operations?.map((o: NewProposedOperationRequest) =>
        createProposedOperation({
          id: `op-${o.seq}`,
          seq: o.seq ?? undefined,
          op: o.op,
          kind: o.kind,
          target_id: o.target_id,
          fields: o.fields,
          mapping_in_use:
            o.seq === 1 && breaks
              ? { uses: [guardUse(fixed ? 0 : null)], order: ["Fix element rule #1 of c4"] }
              : null,
        }),
      ),
    });
  };
  server.use(
    http.post("*/api/proposals", async ({ request }) => {
      const body = (await request.json()) as ChangeProposalCreateRequest;
      if (new URL(request.url).searchParams.get("dry_run") === "true") {
        previews.push(body);
        return HttpResponse.json(dryRun(body));
      }
      created.push(body);
      return HttpResponse.json(
        { ...dryRun(body), id: "prop-new", title: body.title },
        { status: 201 },
      );
    }),
  );
  return { previews, created };
}

/** The status attribute with done as its default. */
const doneByDefault = { ...statusAttribute, default_value: "done" };

function Removals({
  uses,
  taxonomyId = "tax-1",
  attributes = [singleValue, statusAttribute],
}: {
  uses: MappingUse[] | undefined;
  taxonomyId?: string | null;
  attributes?: (typeof statusAttribute)[];
}) {
  const { toasts, dismiss } = useToasts();
  return (
    <>
      <AttributeRemovals
        attributes={attributes}
        uses={uses}
        taxonomyId={taxonomyId}
        data-testid="class-attributes"
      />
      <ToastViewport toasts={toasts} onDismiss={dismiss} />
    </>
  );
}

describe("AttributeRemovals", () => {
  it("lists the attributes with their values, a value removable only when another is left", () => {
    render(<Removals uses={[]} />);

    const list = screen.getByTestId("class-attributes");
    const rows = within(list).getAllByTestId(/^attribute-row-/);
    // In sort order
    expect(rows.map((r) => r.dataset.testid)).toEqual([
      "attribute-row-attr-1",
      "attribute-row-attr-2",
    ]);
    expect(rows[0]).toHaveTextContent("component_statusstring");
    expect(rows[1]).toHaveTextContent("component_kindstring required default service");
    expect(
      screen.getByRole("button", { name: "Remove allowed value open of component_status" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Remove allowed value done of component_status" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Remove allowed value service of component_kind" }),
    ).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Remove attribute component_kind" })).toBeEnabled();
  });

  it("removes an attribute no rule names directly, after a confirm", async () => {
    let deleted = "";
    server.use(
      http.delete("*/api/attribute-definitions/:id", ({ params }) => {
        deleted = params.id as string;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    render(<Removals uses={[]} />);

    await user.click(screen.getByTestId("attribute-remove-attr-1"));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("Remove the attribute component_status?");
    await user.click(within(dialog).getByRole("button", { name: "Remove" }));

    await waitFor(() => expect(deleted).toBe("attr-1"));
    expect(await screen.findByText("Removed the attribute component_status")).toBeInTheDocument();
    expect(screen.queryByTestId("propose-delete")).not.toBeInTheDocument();
  });

  it("removes a value of an attribute no rule names directly, keeping the others", async () => {
    let sent: unknown = null;
    server.use(
      http.put("*/api/attribute-definitions/:id", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({ ...statusAttribute, allowed_values: ["open"] });
      }),
    );
    const user = userEvent.setup();
    render(<Removals uses={[]} />);

    await user.click(
      screen.getByRole("button", { name: "Remove allowed value done of component_status" }),
    );
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("Remove done from the allowed values of component_status?");
    await user.click(within(dialog).getByRole("button", { name: "Remove" }));

    await waitFor(() => expect(sent).toEqual({ allowed_values: ["open"] }));
  });

  it("proposes deleting an attribute a rule names, with the rules it would break", async () => {
    const { previews } = serve();
    const user = userEvent.setup();
    render(<Removals uses={[guardUse(null)]} />);

    await user.click(screen.getByTestId("attribute-remove-attr-1"));
    expect(await screen.findByTestId("propose-delete-callout")).toHaveTextContent(
      "Mapping rules name this attribute, so deleting it directly would break them.",
    );
    expect(await screen.findByTestId("review-blocked-fix-0")).toBeInTheDocument();
    expect(previews[0].operations).toEqual([
      expect.objectContaining({ seq: 1, op: "delete", kind: "attribute", target_id: "attr-1" }),
    ]);
    expect(screen.queryByRole("dialog", { name: "Remove attribute" })).not.toBeInTheDocument();
  });

  it("proposes removing a value a rule tests, with its fix, in one proposal", async () => {
    const { previews, created } = serve();
    const user = userEvent.setup();
    render(<Removals uses={[guardUse(null)]} />);

    await user.click(
      screen.getByRole("button", { name: "Remove allowed value done of component_status" }),
    );
    expect(await screen.findByTestId("propose-delete-callout")).toHaveTextContent(
      "removing its allowed value done directly could break the ones that test it",
    );
    expect(previews[0].operations).toEqual([
      {
        seq: 1,
        op: "update",
        kind: "attribute",
        target_id: "attr-1",
        fields: { allowed_values: ["open"] },
        rationale: null,
      },
    ]);
    await user.click(await screen.findByTestId("review-blocked-fix-0-remove"));
    await screen.findByTestId("review-blocked-fix-0-fixed");
    await user.click(screen.getByRole("button", { name: "Propose removal" }));

    await waitFor(() => expect(created).toHaveLength(1));
    expect(created[0]).toMatchObject({
      taxonomy_id: "tax-1",
      title: "Remove allowed value done of attribute component_status",
      operations: [
        { seq: 1, op: "update", kind: "attribute", fields: { allowed_values: ["open"] } },
        { seq: 0, op: "delete", kind: "mapping_rule", target_id: "r-1" },
      ],
    });
    expect(await screen.findByTestId("propose-delete-done")).toHaveTextContent(
      "with 1 rule fix applied ahead of the removal",
    );
  });

  it("says when no rule tests the value removed", async () => {
    serve({ breaks: false });
    const user = userEvent.setup();
    render(<Removals uses={[guardUse(null)]} />);

    await user.click(
      screen.getByRole("button", { name: "Remove allowed value open of component_status" }),
    );
    expect(await screen.findByTestId("propose-delete-summary")).toHaveTextContent(
      "No mapping rule tests what it removes: the proposal arrives unblocked.",
    );
    expect(screen.getByTestId("propose-delete-callout")).toHaveTextContent(
      "Mapping rules name this attribute, but none breaks if the removal goes ahead.",
    );
  });

  it("clears the default with the value it removes, so the server accepts it", async () => {
    let sent: unknown = null;
    server.use(
      http.put("*/api/attribute-definitions/:id", async ({ request }) => {
        sent = await request.json();
        return HttpResponse.json({ ...statusAttribute, allowed_values: ["open"] });
      }),
    );
    const user = userEvent.setup();
    render(<Removals uses={[]} attributes={[doneByDefault]} />);

    await user.click(
      screen.getByRole("button", { name: "Remove allowed value done of component_status" }),
    );
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("It is the default, so the attribute will have no default.");
    await user.click(within(dialog).getByRole("button", { name: "Remove" }));

    await waitFor(() => expect(sent).toEqual({ allowed_values: ["open"], default_value: "" }));
  });

  it("proposes clearing the default with the value it removes", async () => {
    const { previews } = serve();
    const user = userEvent.setup();
    render(<Removals uses={[guardUse(null)]} attributes={[doneByDefault]} />);

    await user.click(
      screen.getByRole("button", { name: "Remove allowed value done of component_status" }),
    );
    expect(await screen.findByTestId("propose-delete-callout")).toHaveTextContent(
      "and clears the default, done.",
    );
    await waitFor(() =>
      expect(previews[0].operations![0].fields).toEqual({
        allowed_values: ["open"],
        default_value: null,
      }),
    );
  });

  it("sends the removal once, however fast Remove is clicked", async () => {
    let deletes = 0;
    server.use(
      http.delete("*/api/attribute-definitions/:id", () => {
        deletes += 1;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    render(<Removals uses={[]} />);

    await user.click(screen.getByTestId("attribute-remove-attr-1"));
    const confirm = within(await screen.findByRole("dialog")).getByRole("button", {
      name: "Remove",
    });
    await user.dblClick(confirm);

    expect(await screen.findByText("Removed the attribute component_status")).toBeInTheDocument();
    expect(deletes).toBe(1);
    expect(screen.queryByText(/Couldn't remove it/)).not.toBeInTheDocument();
  });

  it("waits for the rule lookup before removing anything", async () => {
    const user = userEvent.setup();
    render(<Removals uses={undefined} />);

    await user.click(screen.getByTestId("attribute-remove-attr-1"));
    expect(
      await screen.findByText(
        "Still checking which mapping rules name this attribute. Try Remove again in a moment.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("refuses a rule-named removal when there is no taxonomy to propose it on", async () => {
    const user = userEvent.setup();
    render(<Removals uses={[guardUse(null)]} taxonomyId={null} />);

    await user.click(screen.getByTestId("attribute-remove-attr-1"));
    expect(await screen.findByText(/no taxonomy to propose the change on/)).toBeInTheDocument();
    expect(screen.queryByTestId("propose-delete-form")).not.toBeInTheDocument();
  });
});
