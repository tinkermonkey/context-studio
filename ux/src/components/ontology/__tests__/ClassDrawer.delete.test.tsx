/**
 * Deleting a class from its drawer (#1870): when mapping rules name the class
 * or one of its attributes, Delete proposes it, with the rules it would break;
 * otherwise it asks to type the name and deletes directly, as before.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { component, entityPageHandlers, statusAttribute } from "@/test/entityPageHandlers";
import type { ChangeProposalCreateRequest } from "@/api/services/proposals";
import { ClassDrawer } from "../ClassDrawer";

const server = setupServer(...entityPageHandlers);
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const attributeUse = {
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
  detail: null,
  fixed_by_seq: null,
  suggested_fixes: [],
};

async function clickDelete(container: HTMLElement) {
  await waitFor(() =>
    expect(container.querySelector('[data-action="delete"]')).toBeInTheDocument(),
  );
  await userEvent.setup().click(container.querySelector('[data-action="delete"]')!);
}

describe("ClassDrawer delete", () => {
  it("proposes the delete when a mapping rule names one of its attributes", async () => {
    const previews: ChangeProposalCreateRequest[] = [];
    let asked: string[] = [];
    server.use(
      http.get("*/api/classes/:id/attribute-definitions", () =>
        HttpResponse.json({ items: [statusAttribute], total: 1, limit: 500, offset: 0 }),
      ),
      http.get("*/api/mappings/uses", ({ request }) => {
        asked = new URL(request.url).searchParams.getAll("entity_id");
        return HttpResponse.json({
          uses: asked.includes(statusAttribute.id) ? [attributeUse] : [],
          total: 1,
        });
      }),
      http.post("*/api/proposals", async ({ request }) => {
        previews.push((await request.json()) as ChangeProposalCreateRequest);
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

    const { container } = render(<ClassDrawer classData={component} />);
    await waitFor(() => expect(asked).toContain(statusAttribute.id));
    await waitFor(async () => {
      await clickDelete(container);
      expect(screen.getByTestId("propose-delete")).toBeInTheDocument();
    });
    expect(screen.queryByTestId("type-confirm-dialog")).not.toBeInTheDocument();
    expect(asked).toEqual(expect.arrayContaining([component.id, statusAttribute.id]));
    await waitFor(() =>
      expect(previews[0]).toMatchObject({
        taxonomy_id: component.taxonomy_id,
        title: `Delete class ${component.title}`,
        operations: [{ seq: 1, op: "delete", kind: "class", target_id: component.id }],
      }),
    );
  });

  it("asks to type the name and deletes directly when no rule names it", async () => {
    const { container } = render(<ClassDrawer classData={component} />);
    await clickDelete(container);
    expect(await screen.findByTestId("type-confirm-dialog")).toBeInTheDocument();
    expect(screen.queryByTestId("propose-delete")).not.toBeInTheDocument();
  });
});
