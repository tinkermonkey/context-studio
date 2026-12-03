import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import type { ReactNode } from "react";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import type { Advocate } from "@/api/services/advocates";
import { TaxonomyPanelEditor } from "../TaxonomyPanelEditor";
import { createAdvocate } from "./fixtures";

const { toastSpy } = vi.hoisted(() => ({ toastSpy: vi.fn() }));
vi.mock("@/components/ui/Toast", () => ({
  ToastProvider: ({ children }: { children: ReactNode }) => children,
  useToasts: () => ({ toast: toastSpy, toasts: [], dismiss: vi.fn() }),
}));

const ontologist = createAdvocate();
const architect = createAdvocate({ id: "adv-2", name: "Senior Software Architect" });

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => {
  server.resetHandlers();
  toastSpy.mockClear();
});
afterAll(() => server.close());

function serve(panel: Advocate[], advocates: Advocate[] = [ontologist, architect]) {
  let seated = panel;
  const puts: unknown[] = [];
  server.use(
    http.get("*/api/advocates", () =>
      HttpResponse.json({ items: advocates, total: advocates.length }),
    ),
    http.get("*/api/taxonomies/:id/advocates", ({ params }) =>
      HttpResponse.json({ taxonomy_id: params.id, advocates: seated }),
    ),
    http.put("*/api/taxonomies/:id/advocates", async ({ request, params }) => {
      const body = (await request.json()) as { advocate_ids: string[] };
      puts.push(body);
      seated = advocates.filter((a) => body.advocate_ids.includes(a.id));
      return HttpResponse.json({ taxonomy_id: params.id, advocates: seated });
    }),
  );
  return puts;
}

describe("TaxonomyPanelEditor", () => {
  it("lists the panel's advocates, each linking to its page", async () => {
    serve([ontologist]);
    render(<TaxonomyPanelEditor taxonomyId="tax-dr" />);

    const list = await screen.findByTestId("taxonomy-panel-advocates");
    expect(list).toHaveAttribute("role", "list");
    const link = screen.getByTestId("taxonomy-panel-advocate-adv-1");
    expect(link).toHaveAttribute("role", "listitem");
    expect(link).toHaveAttribute("href", "/app/advocates?selected=adv-1");
    expect(link).toHaveTextContent("Senior Ontologist");
  });

  it("says when the panel is empty", async () => {
    serve([]);
    render(<TaxonomyPanelEditor taxonomyId="tax-dr" />);

    expect(
      await screen.findByText(
        "No advocates on this panel. Asking for opinions needs at least one.",
      ),
    ).toBeInTheDocument();
  });

  it("picks the panel from the active advocates and saves it whole", async () => {
    const puts = serve([ontologist]);
    const user = userEvent.setup();
    render(<TaxonomyPanelEditor taxonomyId="tax-dr" />);
    await screen.findByTestId("taxonomy-panel-advocates");

    await user.click(screen.getByTestId("taxonomy-panel-edit"));
    const picker = screen.getByTestId("taxonomy-panel-picker");
    expect(picker).toHaveAccessibleName("Advocates on the panel");
    expect(picker).toHaveValue(["adv-1"]);
    await user.selectOptions(picker, "adv-2");
    await user.click(screen.getByTestId("taxonomy-panel-save"));

    await waitFor(() => expect(puts).toEqual([{ advocate_ids: ["adv-1", "adv-2"] }]));
    expect(toastSpy).toHaveBeenCalledWith("success", "Panel saved · 2 advocates");
    expect(await screen.findByTestId("taxonomy-panel-advocate-adv-2")).toBeInTheDocument();
  });

  it("points to the Advocates page when none are defined", async () => {
    serve([], []);
    const user = userEvent.setup();
    render(<TaxonomyPanelEditor taxonomyId="tax-dr" />);
    await screen.findByTestId("taxonomy-panel-empty");

    await user.click(screen.getByTestId("taxonomy-panel-edit"));
    expect(screen.getByTestId("taxonomy-panel-manage")).toHaveAttribute("href", "/app/advocates");
  });

  it("says the panel could not load, and keeps Edit disabled, when its request fails", async () => {
    server.use(
      http.get("*/api/advocates", () => HttpResponse.json({ items: [], total: 0 })),
      http.get("*/api/taxonomies/:id/advocates", () =>
        HttpResponse.json({ detail: "boom" }, { status: 500 }),
      ),
    );
    render(<TaxonomyPanelEditor taxonomyId="tax-dr" />);

    expect(await screen.findByText("The panel could not be loaded.")).toBeInTheDocument();
    expect(screen.queryByTestId("taxonomy-panel-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("taxonomy-panel-edit")).toBeDisabled();
  });

  it("says the advocates could not load instead of saying none are defined", async () => {
    server.use(
      http.get("*/api/advocates", () => HttpResponse.json({ detail: "boom" }, { status: 500 })),
      http.get("*/api/taxonomies/:id/advocates", ({ params }) =>
        HttpResponse.json({ taxonomy_id: params.id, advocates: [] }),
      ),
    );
    const user = userEvent.setup();
    render(<TaxonomyPanelEditor taxonomyId="tax-dr" />);

    const edit = await screen.findByTestId("taxonomy-panel-edit");
    await waitFor(() => expect(edit).toBeEnabled());
    await user.click(edit);

    expect(await screen.findByText("The advocates could not be loaded.")).toBeInTheDocument();
    expect(screen.queryByTestId("taxonomy-panel-no-advocates")).not.toBeInTheDocument();
  });
});
