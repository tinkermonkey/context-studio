import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import type { ReactNode } from "react";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import {
  createListTaxonomies,
  createTaxonomy,
} from "@/api/services/__tests__/fixtures/ontology.fixtures";
import type { Advocate } from "@/api/services/advocates";
import { AdvocatesPage } from "../AdvocatesPage";
import { createAdvocate } from "./fixtures";

const { toastSpy } = vi.hoisted(() => ({ toastSpy: vi.fn() }));
vi.mock("@/components/ui/Toast", () => ({
  ToastProvider: ({ children }: { children: ReactNode }) => children,
  useToasts: () => ({ toast: toastSpy, toasts: [], dismiss: vi.fn() }),
}));

const ontologist = createAdvocate();
const architect = createAdvocate({
  id: "adv-2",
  name: "Senior Software Architect",
  constituent: "architects who model systems",
  configuration_ref: "advocate-opus",
  version: 3,
});
const retired = createAdvocate({
  id: "adv-3",
  name: "Old Reviewer",
  constituent: "nobody now",
  retired: true,
  retired_at: "2026-12-02T10:00:00Z",
});
const dr = createTaxonomy({
  id: "tax-dr",
  identifier: "shop_spec",
  title: "Documentation Robotics",
});
const life = createTaxonomy({ id: "tax-life", identifier: "life", title: "Life Sciences" });

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => {
  server.resetHandlers();
  toastSpy.mockClear();
});
afterAll(() => server.close());

function serve(
  advocates: Advocate[] = [ontologist, architect, retired],
  panels: Record<string, Advocate[]> = { "tax-dr": [ontologist, architect], "tax-life": [] },
) {
  server.use(
    http.get("*/api/advocates", ({ request }) => {
      const all = new URL(request.url).searchParams.get("include_retired") === "true";
      const items = advocates.filter((a) => all || !a.retired);
      return HttpResponse.json({ items, total: items.length });
    }),
    http.get("*/api/taxonomies", () => HttpResponse.json(createListTaxonomies([dr, life]))),
    http.get("*/api/taxonomies/:id/advocates", ({ params }) =>
      HttpResponse.json({ taxonomy_id: params.id, advocates: panels[params.id as string] ?? [] }),
    ),
    http.get("*/api/pipelines/types/advocate_review/implementations/default/configurations", () =>
      HttpResponse.json([]),
    ),
  );
}

const table = () => within(screen.getByTestId("advocates-table"));

describe("AdvocatesPage", () => {
  it("shows an empty state with a create action when there are no advocates", async () => {
    serve([], {});
    const user = userEvent.setup();
    render(<AdvocatesPage onSelectedIdChange={vi.fn()} />);

    expect(await table().findByText("No advocates yet")).toBeInTheDocument();
    await user.click(table().getByTestId("empty-state-action"));
    expect(screen.getByTestId("advocate-form-modal")).toBeInTheDocument();
  });

  it("lists active advocates with who they speak for and the panels that seat them", async () => {
    serve();
    render(<AdvocatesPage onSelectedIdChange={vi.fn()} />);

    const row = await screen.findByTestId("advocate-row-adv-2");
    expect(row).toHaveClass("advocate-name-cell");
    expect(row).toHaveTextContent("Senior Software Architect");
    expect(table().getByText("architects who model systems")).toBeInTheDocument();
    expect((await table().findAllByText("Documentation Robotics")).length).toBe(2);
    expect(table().getByText("v3")).toBeInTheDocument();
    expect(screen.queryByTestId("advocate-row-adv-3")).not.toBeInTheDocument();
  });

  it("shows retired advocates on request, marked retired", async () => {
    serve();
    const user = userEvent.setup();
    render(<AdvocatesPage onSelectedIdChange={vi.fn()} />);
    await screen.findByTestId("advocate-row-adv-1");

    const control = screen.getByTestId("advocates-show-control");
    expect(control).toHaveAttribute("aria-label", "Show advocates");
    await user.click(within(control).getByRole("radio", { name: "With retired" }));

    const row = await screen.findByTestId("advocate-row-adv-3");
    expect(row).toHaveTextContent("retired");
  });

  it("filters by name or constituent", async () => {
    serve();
    const user = userEvent.setup();
    render(<AdvocatesPage onSelectedIdChange={vi.fn()} />);
    await screen.findByTestId("advocate-row-adv-1");

    await user.type(screen.getByPlaceholderText("Search by name or constituent…"), "architects");
    expect(screen.queryByTestId("advocate-row-adv-1")).not.toBeInTheDocument();
    expect(screen.getByTestId("advocate-row-adv-2")).toBeInTheDocument();
  });

  it("selects an advocate from its row", async () => {
    serve();
    const onSelectedIdChange = vi.fn();
    const user = userEvent.setup();
    render(<AdvocatesPage onSelectedIdChange={onSelectedIdChange} />);

    await user.click(await screen.findByTestId("advocate-row-adv-2"));
    expect(onSelectedIdChange).toHaveBeenCalledWith("adv-2");
  });

  it("opens the selected advocate in the inspector beside the table", async () => {
    serve();
    const { container } = render(<AdvocatesPage selectedId="adv-2" onSelectedIdChange={vi.fn()} />);

    const inspector = await screen.findByTestId("advocate-inspector");
    expect(container.querySelector('[data-testid="schema-page-layout"]')).toHaveClass("split-2");
    expect(inspector).toHaveTextContent("Senior Software Architect");
    expect(inspector).toHaveTextContent("advocate-opus");
    expect(screen.getByTestId("advocate-perspective")).toHaveAttribute("role", "region");
    expect(screen.getByTestId("advocate-edit-button")).toHaveAccessibleName("Edit advocate");
    expect(screen.getByTestId("advocate-retire-button")).toHaveAccessibleName("Retire advocate");
    expect(await within(inspector).findByText("Documentation Robotics")).toBeInTheDocument();
    // No stated bar, no section for one
    expect(screen.queryByTestId("advocate-stated-bar")).not.toBeInTheDocument();
  });

  it("shows an advocate's stated bar when it has one", async () => {
    const barred = { ...ontologist, stated_bar: "I oppose an **is-a** that isn't." };
    serve([barred]);
    render(<AdvocatesPage selectedId="adv-1" onSelectedIdChange={vi.fn()} />);

    const bar = await screen.findByTestId("advocate-stated-bar");
    expect(bar).toHaveAttribute("role", "region");
    expect(bar).toHaveAccessibleName("Stated bar");
    expect(bar).toHaveTextContent("I oppose an is-a that isn't.");
    expect(within(bar).getByText("is-a").tagName).toBe("STRONG");
  });

  it("shows an advocate's hit rate in the table and per persona version in the inspector", async () => {
    const judged = {
      ...ontologist,
      version: 2,
      hit_rate: {
        judged: 3,
        real_defect: 2,
        works_as_designed: 1,
        judgment_call: 0,
        out_of_scope: 0,
        rate: 2 / 3,
      },
      version_hit_rates: [
        {
          version: 1,
          judged: 2,
          real_defect: 1,
          works_as_designed: 1,
          judgment_call: 0,
          out_of_scope: 0,
          rate: 0.5,
        },
        {
          version: 2,
          judged: 1,
          real_defect: 1,
          works_as_designed: 0,
          judgment_call: 0,
          out_of_scope: 0,
          rate: 1,
        },
      ],
    };
    serve([judged]);
    render(<AdvocatesPage selectedId="adv-1" onSelectedIdChange={vi.fn()} />);

    expect(await screen.findByTestId("advocate-hit-rate-cell-adv-1")).toHaveTextContent("67% · 3");
    expect(screen.getByTestId("advocate-hit-rate-overall")).toHaveTextContent(
      "67% · 3 judged (2 real defect · 1 works as designed)",
    );
    expect(screen.getByTestId("advocate-hit-rate-version-1")).toHaveTextContent(
      "50% · 2 judged (1 real defect · 1 works as designed)",
    );
    expect(screen.getByTestId("advocate-hit-rate-version-2")).toHaveTextContent(
      "100% · 1 judged (1 real defect)",
    );
    expect(screen.queryByTestId("advocate-hit-rates-empty")).not.toBeInTheDocument();
  });

  it("says there is no hit rate while no claim from the advocate is judged", async () => {
    serve([ontologist]);
    render(<AdvocatesPage selectedId="adv-1" onSelectedIdChange={vi.fn()} />);

    expect(await screen.findByTestId("advocate-hit-rates-empty")).toBeInTheDocument();
    expect(screen.getByTestId("advocate-hit-rate-cell-adv-1")).toHaveTextContent("—");
    expect(screen.queryByTestId("advocate-hit-rates")).not.toBeInTheDocument();
  });

  it("says when an advocate sits on no panel", async () => {
    serve([ontologist], { "tax-dr": [], "tax-life": [] });
    render(<AdvocatesPage selectedId="adv-1" onSelectedIdChange={vi.fn()} />);

    expect(await screen.findByTestId("advocate-panels-empty")).toBeInTheDocument();
  });

  describe("define", () => {
    it("validates, then clears each error as the field is corrected", async () => {
      serve();
      const user = userEvent.setup();
      render(<AdvocatesPage onSelectedIdChange={vi.fn()} />);
      await user.click(screen.getByTestId("advocate-add-button"));

      await user.click(screen.getByTestId("advocate-submit-button"));
      expect(screen.getByText("Give the advocate a name.")).toBeInTheDocument();
      expect(screen.getByText("Say who the advocate speaks for.")).toBeInTheDocument();
      expect(screen.getByText("Describe the advocate's perspective.")).toBeInTheDocument();
      expect(screen.getByTestId("advocate-name-input")).toHaveAttribute("aria-invalid", "true");

      await user.type(screen.getByTestId("advocate-name-input"), "R");
      expect(screen.queryByText("Give the advocate a name.")).not.toBeInTheDocument();
      await user.type(screen.getByTestId("advocate-constituent-input"), "r");
      expect(screen.queryByText("Say who the advocate speaks for.")).not.toBeInTheDocument();
      await user.type(screen.getByTestId("advocate-perspective-input"), "p");
      expect(screen.queryByText("Describe the advocate's perspective.")).not.toBeInTheDocument();
    });

    it("creates the advocate and opens it", async () => {
      serve();
      let body: unknown;
      server.use(
        http.post("*/api/advocates", async ({ request }) => {
          body = await request.json();
          return HttpResponse.json(createAdvocate({ id: "adv-9", name: "Product Manager" }), {
            status: 201,
          });
        }),
      );
      const onSelectedIdChange = vi.fn();
      const user = userEvent.setup();
      render(<AdvocatesPage onSelectedIdChange={onSelectedIdChange} />);
      await user.click(screen.getByTestId("advocate-add-button"));

      await user.type(screen.getByTestId("advocate-name-input"), " Product Manager ");
      await user.type(screen.getByTestId("advocate-constituent-input"), "product managers");
      await user.type(screen.getByTestId("advocate-perspective-input"), "Cares about value.");
      await user.click(screen.getByTestId("advocate-submit-button"));

      await waitFor(() =>
        expect(screen.queryByTestId("advocate-form-modal")).not.toBeInTheDocument(),
      );
      expect(body).toEqual({
        name: "Product Manager",
        constituent: "product managers",
        perspective: "Cares about value.",
        stated_bar: null,
        configuration_ref: null,
      });
      expect(onSelectedIdChange).toHaveBeenCalledWith("adv-9");
      expect(toastSpy).toHaveBeenCalledWith("success", "Advocate created · Product Manager");
    });

    it("sends a stated bar when one is given", async () => {
      serve();
      let body: Record<string, unknown> = {};
      server.use(
        http.post("*/api/advocates", async ({ request }) => {
          body = (await request.json()) as Record<string, unknown>;
          return HttpResponse.json(createAdvocate({ id: "adv-9" }), { status: 201 });
        }),
      );
      const user = userEvent.setup();
      render(<AdvocatesPage onSelectedIdChange={vi.fn()} />);
      await user.click(screen.getByTestId("advocate-add-button"));

      const bar = screen.getByTestId("advocate-stated-bar-input");
      expect(bar).toHaveValue("");
      expect(bar).not.toHaveAttribute("aria-invalid", "true");
      await user.type(screen.getByTestId("advocate-name-input"), "Critic");
      await user.type(screen.getByTestId("advocate-constituent-input"), "readers");
      await user.type(screen.getByTestId("advocate-perspective-input"), "p");
      await user.type(bar, "  Oppose jargon.  ");
      await user.click(screen.getByTestId("advocate-submit-button"));

      await waitFor(() => expect(body.stated_bar).toBe("Oppose jargon."));
    });

    it("says when another advocate has the name", async () => {
      serve();
      server.use(
        http.post("*/api/advocates", () =>
          HttpResponse.json(
            { detail: "An advocate named 'Senior Ontologist' already exists" },
            { status: 409 },
          ),
        ),
      );
      const user = userEvent.setup();
      render(<AdvocatesPage onSelectedIdChange={vi.fn()} />);
      await user.click(screen.getByTestId("advocate-add-button"));
      await user.type(screen.getByTestId("advocate-name-input"), "Senior Ontologist");
      await user.type(screen.getByTestId("advocate-constituent-input"), "c");
      await user.type(screen.getByTestId("advocate-perspective-input"), "p");
      await user.click(screen.getByTestId("advocate-submit-button"));

      expect(
        await screen.findByText("Another advocate has this name (retired ones count)."),
      ).toBeInTheDocument();
      await user.type(screen.getByTestId("advocate-name-input"), " 2");
      expect(
        screen.queryByText("Another advocate has this name (retired ones count)."),
      ).not.toBeInTheDocument();
    });
  });

  describe("edit", () => {
    it("sends only the fields that changed", async () => {
      serve();
      let body: unknown;
      server.use(
        http.patch("*/api/advocates/:id", async ({ request }) => {
          body = await request.json();
          return HttpResponse.json({
            ...architect,
            constituent: "platform architects",
            version: 4,
          });
        }),
      );
      const user = userEvent.setup();
      render(<AdvocatesPage selectedId="adv-2" onSelectedIdChange={vi.fn()} />);
      await user.click(await screen.findByTestId("advocate-edit-button"));

      const constituent = screen.getByTestId("advocate-constituent-input");
      expect(constituent).toHaveValue("architects who model systems");
      await user.clear(constituent);
      await user.type(constituent, "platform architects");
      await user.click(screen.getByTestId("advocate-submit-button"));

      await waitFor(() => expect(body).toEqual({ constituent: "platform architects" }));
      expect(toastSpy).toHaveBeenCalledWith(
        "success",
        "Advocate saved · Senior Software Architect · v4",
      );
    });

    it("edits and clears a stated bar", async () => {
      const barred = { ...architect, stated_bar: "Oppose a dead end." };
      serve([ontologist, barred]);
      const bodies: unknown[] = [];
      server.use(
        http.patch("*/api/advocates/:id", async ({ request }) => {
          const body = (await request.json()) as { stated_bar?: string | null };
          bodies.push(body);
          return HttpResponse.json({ ...barred, stated_bar: body.stated_bar ?? null, version: 4 });
        }),
      );
      const user = userEvent.setup();
      render(<AdvocatesPage selectedId="adv-2" onSelectedIdChange={vi.fn()} />);

      await user.click(await screen.findByTestId("advocate-edit-button"));
      const bar = screen.getByTestId("advocate-stated-bar-input");
      expect(bar).toHaveValue("Oppose a dead end.");
      await user.clear(bar);
      await user.type(bar, "Oppose a type with no relationships.");
      await user.click(screen.getByTestId("advocate-submit-button"));
      await waitFor(() =>
        expect(bodies).toEqual([{ stated_bar: "Oppose a type with no relationships." }]),
      );
      await waitFor(() =>
        expect(screen.queryByTestId("advocate-form-modal")).not.toBeInTheDocument(),
      );

      // Emptied, it is sent as null, which clears it
      await user.click(screen.getByTestId("advocate-edit-button"));
      await user.clear(screen.getByTestId("advocate-stated-bar-input"));
      await user.click(screen.getByTestId("advocate-submit-button"));
      await waitFor(() => expect(bodies[1]).toEqual({ stated_bar: null }));
    });

    it("stores nothing when nothing changed", async () => {
      serve();
      const patch = vi.fn();
      server.use(http.patch("*/api/advocates/:id", patch));
      const user = userEvent.setup();
      render(<AdvocatesPage selectedId="adv-2" onSelectedIdChange={vi.fn()} />);
      await user.click(await screen.findByTestId("advocate-edit-button"));
      await user.click(screen.getByTestId("advocate-submit-button"));

      await waitFor(() => expect(toastSpy).toHaveBeenCalledWith("success", "Nothing changed."));
      expect(patch).not.toHaveBeenCalled();
    });
  });

  it("retires an advocate after confirming, and closes the inspector", async () => {
    serve();
    let retiredId: string | undefined;
    server.use(
      http.delete("*/api/advocates/:id", ({ params }) => {
        retiredId = params.id as string;
        return HttpResponse.json({ ...architect, retired: true });
      }),
    );
    const onSelectedIdChange = vi.fn();
    const user = userEvent.setup();
    render(<AdvocatesPage selectedId="adv-2" onSelectedIdChange={onSelectedIdChange} />);
    await user.click(await screen.findByTestId("advocate-retire-button"));

    const dialog = screen.getByTestId("advocate-retire-dialog");
    expect(dialog).toHaveTextContent("Retire Senior Software Architect?");
    await user.click(within(dialog).getByRole("button", { name: "Retire" }));

    await waitFor(() => expect(retiredId).toBe("adv-2"));
    await waitFor(() =>
      expect(toastSpy).toHaveBeenCalledWith(
        "success",
        "Advocate retired · Senior Software Architect",
      ),
    );
    expect(onSelectedIdChange).toHaveBeenCalledWith(undefined);
  });

  it("offers no edit or retire on a retired advocate", async () => {
    serve();
    const user = userEvent.setup();
    render(<AdvocatesPage selectedId="adv-3" onSelectedIdChange={vi.fn()} />);
    await screen.findByTestId("advocate-row-adv-1");
    await user.click(
      within(screen.getByTestId("advocates-show-control")).getByRole("radio", {
        name: "With retired",
      }),
    );

    expect(await screen.findByTestId("advocate-retired-note")).toBeInTheDocument();
    expect(screen.queryByTestId("advocate-edit-button")).not.toBeInTheDocument();
    expect(screen.queryByTestId("advocate-retire-button")).not.toBeInTheDocument();
  });
});
