import type { ReactNode } from "react";
import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { ToastViewport, useToasts } from "@/components/ui/Toast";
import { PropertyDrawer } from "../PropertyDrawer";
import {
  createClass,
  createPropertyDefinition,
  createListClasses,
  createListRelationships,
} from "@/api/services/__tests__/fixtures/ontology.fixtures";

const server = setupServer();

beforeAll(() => {
  server.listen({ onUnhandledRequest: "error" });
});

afterEach(() => {
  server.resetHandlers();
});

afterAll(() => {
  server.close();
});

function setupDefaultHandlers() {
  server.use(
    http.get("*/api/classes", () => HttpResponse.json(createListClasses([]))),
    http.get("*/api/relationships", () => HttpResponse.json(createListRelationships([]))),
    http.get("*/api/properties/:id/attributes", () => HttpResponse.json([])),
    http.get("*/api/mappings/uses", () => HttpResponse.json({ uses: [], total: 0 })),
  );
}

/** The drawer with the toasts it raises shown, as the app shell shows them. */
function WithToasts({ children }: { children: ReactNode }) {
  const { toasts, dismiss } = useToasts();
  return (
    <>
      {children}
      <ToastViewport toasts={toasts} onDismiss={dismiss} />
    </>
  );
}

async function enterEditMode(user: ReturnType<typeof userEvent.setup>) {
  await waitFor(() => {
    expect(screen.getByTestId("inline-inspector-edit-button")).toBeInTheDocument();
  });
  await user.click(screen.getByTestId("inline-inspector-edit-button"));
}

describe("PropertyDrawer - canonical_predicate", () => {
  it("shows the canonical predicate in view mode", async () => {
    setupDefaultHandlers();

    render(
      <PropertyDrawer
        property={createPropertyDefinition({ id: "prop-001", canonical_predicate: "navigates-to" })}
      />,
    );

    await waitFor(() => {
      expect(screen.getByText("navigates-to")).toBeInTheDocument();
    });
  });

  it("autosaves the canonical predicate on edit", async () => {
    const user = userEvent.setup();
    let putBody: Record<string, unknown> | null = null;

    setupDefaultHandlers();
    server.use(
      http.put("*/api/properties/prop-001", async ({ request }) => {
        putBody = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json(
          createPropertyDefinition({ id: "prop-001", canonical_predicate: "navigates-to" }),
        );
      }),
    );

    render(
      <PropertyDrawer
        property={createPropertyDefinition({
          id: "prop-001",
          title: "Test Property",
          canonical_predicate: null,
        })}
      />,
    );

    await enterEditMode(user);

    await user.click(screen.getByTestId("property-drawer-canonical-predicate-field-view"));
    const input = screen.getByTestId("property-drawer-canonical-predicate-field-input");
    await user.clear(input);
    await user.type(input, "navigates-to");
    await user.tab();

    await waitFor(
      () => {
        expect(putBody).toMatchObject({ canonical_predicate: "navigates-to" });
      },
      { timeout: 3000 },
    );
  });
});

describe("PropertyDrawer - predicate can't be cleared", () => {
  it("shows an error instead of saving an empty predicate, and clears it on typing", async () => {
    const user = userEvent.setup();
    let putCalled = false;

    setupDefaultHandlers();
    server.use(
      http.put("*/api/properties/prop-001", () => {
        putCalled = true;
        return HttpResponse.json(createPropertyDefinition({ id: "prop-001" }));
      }),
    );

    render(
      <PropertyDrawer
        property={createPropertyDefinition({ id: "prop-001", canonical_predicate: "navigates-to" })}
      />,
    );

    await enterEditMode(user);

    await user.click(screen.getByTestId("property-drawer-canonical-predicate-field-view"));
    const input = screen.getByTestId("property-drawer-canonical-predicate-field-input");
    await user.clear(input);
    await user.tab();

    expect(
      await screen.findByText("A relationship type's predicate can't be cleared"),
    ).toBeInTheDocument();
    expect(putCalled).toBe(false);

    await user.type(screen.getByTestId("property-drawer-canonical-predicate-field-input"), "u");
    expect(
      screen.queryByText("A relationship type's predicate can't be cleared"),
    ).not.toBeInTheDocument();
  });
});

describe("PropertyDrawer - structure (#1482)", () => {
  it("shows the cardinality, flags and edge attributes", async () => {
    setupDefaultHandlers();
    server.use(
      http.get("*/api/properties/prop-001/attributes", () =>
        HttpResponse.json([
          {
            id: "a1",
            class_id: null,
            property_definition_id: "prop-001",
            identifier: "unit",
            title: "Unit",
            datatype: "string",
            is_required: true,
            allowed_values: ["each", "kg"],
            default_value: "each",
            sort_order: 1,
          },
          {
            id: "a2",
            class_id: null,
            property_definition_id: "prop-001",
            identifier: "quantity",
            title: "Quantity",
            datatype: "number",
            is_required: false,
            sort_order: 0,
          },
        ]),
      ),
    );

    render(
      <PropertyDrawer
        property={createPropertyDefinition({
          id: "prop-001",
          max_per_source: 1,
          hierarchy: true,
        })}
      />,
    );

    expect(await screen.findByText("per source 0..1 · per target 0..∞")).toBeInTheDocument();
    expect(screen.getByText("yes (no cycles)")).toBeInTheDocument();
    const attributes = await screen.findByTestId("property-edge-attributes");
    expect(attributes).toHaveTextContent("quantitynumber");
    expect(attributes).toHaveTextContent("unitstring required default each");
    expect(
      within(attributes).getByRole("list", { name: "Allowed values of unit" }),
    ).toHaveTextContent("each×kg×");
  });

  it("leaves the edge attributes section out when there are none", async () => {
    setupDefaultHandlers();
    render(<PropertyDrawer property={createPropertyDefinition({ id: "prop-001" })} />);

    expect(await screen.findByText("per source 0..∞ · per target 0..∞")).toBeInTheDocument();
    expect(screen.queryByTestId("property-edge-attributes")).not.toBeInTheDocument();
  });
});

describe("PropertyDrawer - definition Suggest", () => {
  it("refines the property's own definition", async () => {
    const user = userEvent.setup();
    let runBody: Record<string, unknown> | null = null;

    setupDefaultHandlers();
    server.use(
      http.post("*/api/pipelines/schema_node_definition_refinement/run", async ({ request }) => {
        runBody = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({ id: "run-1", status: "pending" });
      }),
      http.get("*/api/pipelines/runs/run-1", () =>
        HttpResponse.json({ id: "run-1", status: "completed" }),
      ),
      http.get("*/api/pipelines/runs/run-1/candidates", () => HttpResponse.json([])),
    );

    render(<PropertyDrawer property={createPropertyDefinition({ id: "prop-001" })} />);
    await enterEditMode(user);
    await user.click(screen.getByRole("button", { name: /Suggest/ }));

    await waitFor(() => {
      expect(runBody).toMatchObject({ node_id: "prop-001" });
    });
    // The server's default implementation and configuration run: none is named.
    expect(runBody).not.toHaveProperty("implementation_id");
    expect(runBody).not.toHaveProperty("configuration_ref");
  });
});

describe("PropertyDrawer - delete a relationship type mapping rules name (#1870)", () => {
  const use = {
    mapping_id: "map-1",
    mapping_identifier: "c4",
    mapping_title: "DR spec as C4",
    owner_taxonomy_id: "tax-1",
    owner_taxonomy_title: "DR spec",
    rule_id: "r-1",
    rule_kind: "relationship",
    rule_identifier: null,
    rule_position: 0,
    role: "source_relationship_type",
    side: "source",
    entity_kind: "property",
    entity_id: "prop-001",
    detail: null,
    fixed_by_seq: null,
    suggested_fixes: [],
  };

  it("proposes the delete on the domain class's taxonomy instead of deleting", async () => {
    const user = userEvent.setup();
    const previews: Array<Record<string, unknown>> = [];
    setupDefaultHandlers();
    server.use(
      http.get("*/api/mappings/uses", () => HttpResponse.json({ uses: [use], total: 1 })),
      http.get("*/api/classes/c-dom", () =>
        HttpResponse.json(createClass({ id: "c-dom", taxonomy_id: "tax-1" })),
      ),
      http.post("*/api/proposals", async ({ request }) => {
        previews.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json({
          id: "preview",
          taxonomy_id: "tax-1",
          title: "Delete",
          status: "open",
          source: "user",
          operations: [],
          counts: [],
          links: [],
        });
      }),
    );

    const { container } = render(
      <PropertyDrawer
        property={createPropertyDefinition({
          id: "prop-001",
          title: "Uses",
          domain_class_id: "c-dom",
        })}
      />,
    );
    // Delete proposes once the rules and the domain class are read
    await screen.findByText("Used by mapping rules");
    await waitFor(async () => {
      await user.click(container.querySelector('[data-action="delete"]')!);
      expect(screen.getByTestId("propose-delete")).toBeInTheDocument();
    });
    expect(screen.queryByTestId("property-delete-confirm")).not.toBeInTheDocument();
    await waitFor(() =>
      expect(previews[0]).toMatchObject({
        taxonomy_id: "tax-1",
        operations: [{ seq: 1, op: "delete", kind: "property", target_id: "prop-001" }],
      }),
    );
  });

  it("deletes directly when no mapping rule names it", async () => {
    const user = userEvent.setup();
    setupDefaultHandlers();
    const { container } = render(
      <PropertyDrawer property={createPropertyDefinition({ id: "prop-001" })} />,
    );
    await waitFor(async () => {
      await user.click(container.querySelector('[data-action="delete"]')!);
      expect(screen.getByTestId("property-delete-confirm")).toBeInTheDocument();
    });
    expect(screen.queryByTestId("propose-delete")).not.toBeInTheDocument();
  });

  it("refuses to delete a type rules name when it has no domain or range class", async () => {
    const user = userEvent.setup();
    setupDefaultHandlers();
    server.use(http.get("*/api/mappings/uses", () => HttpResponse.json({ uses: [use], total: 1 })));
    const { container } = render(
      <WithToasts>
        <PropertyDrawer
          property={createPropertyDefinition({
            id: "prop-001",
            domain_class_id: null,
            range_class_id: null,
          })}
        />
      </WithToasts>,
    );
    await screen.findByText("Used by mapping rules");
    await user.click(container.querySelector('[data-action="delete"]')!);
    expect(await screen.findByText(/no taxonomy to propose its delete on/)).toBeInTheDocument();
    expect(screen.queryByTestId("property-delete-confirm")).not.toBeInTheDocument();
    expect(screen.queryByTestId("propose-delete")).not.toBeInTheDocument();
  });

  it("holds Delete while the rule lookup has failed, rather than deleting directly", async () => {
    const user = userEvent.setup();
    setupDefaultHandlers();
    server.use(
      http.get("*/api/mappings/uses", () => HttpResponse.json({ detail: "boom" }, { status: 500 })),
    );
    const { container } = render(
      <WithToasts>
        <PropertyDrawer property={createPropertyDefinition({ id: "prop-001" })} />
      </WithToasts>,
    );
    await waitFor(() =>
      expect(container.querySelector('[data-action="delete"]')).toBeInTheDocument(),
    );
    await user.click(container.querySelector('[data-action="delete"]')!);
    expect(
      await screen.findByText(
        /Couldn't check which mapping rules name this relationship type|Still checking which mapping rules name this relationship type/,
      ),
    ).toBeInTheDocument();
    expect(screen.queryByTestId("property-delete-confirm")).not.toBeInTheDocument();
  });
});
