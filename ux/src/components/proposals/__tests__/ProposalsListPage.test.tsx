import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import {
  createOperation,
  deleteOperation,
  doneProposal,
  openProposal,
  proposalHandlers,
  renameOperation,
} from "@/test/proposalFixtures";
import { createTaxonomy } from "@/api/services/__tests__/fixtures/ontology.fixtures";
import { countsOf } from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { ProposalsListPage } from "../ProposalsListPage";

const navigate = vi.fn();
vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => navigate };
});

const server = setupServer(
  ...proposalHandlers,
  http.get("*/api/taxonomies", () =>
    HttpResponse.json({
      items: [
        createTaxonomy({ id: "tax-1", identifier: "dr_spec" }),
        createTaxonomy({ id: "tax-2", identifier: "house" }),
      ],
      total: 2,
      limit: 500,
      offset: 0,
    }),
  ),
);

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => {
  server.resetHandlers();
  navigate.mockReset();
});
afterAll(() => server.close());

describe("ProposalsListPage", () => {
  it("lists open proposals with taxonomy, source, status, pending, scope and age", async () => {
    render(<ProposalsListPage status="open" onFiltersChange={vi.fn()} />);

    const link = await screen.findByTestId("proposal-link-proposal-1");
    expect(link).toHaveTextContent("DR reflection plan: application layer");
    expect(link).toHaveAttribute("href", "/app/proposals/proposal-1");
    expect(link).toHaveClass("entity-link");
    expect(screen.queryByTestId("proposal-link-proposal-2")).not.toBeInTheDocument();

    const row = link.closest("tr") as HTMLElement;
    expect(within(row).getByText("documentation_robotics proposal-export.ts")).toHaveClass(
      "proposal-cell__detail",
    );
    expect(await within(row).findByText("dr_spec")).toBeInTheDocument();
    expect(within(row).getByText("pipeline")).toHaveClass("chip--violet");
    expect(within(row).getByText("open")).toHaveClass("chip--amber");
    expect(within(row).getByText("breaking")).toHaveClass("chip--rose");
    expect(within(row).getByText("6d")).toHaveClass("proposal-age");

    const pending = screen.getByTestId("proposal-pending-proposal-1");
    expect(pending).toHaveTextContent("3 of 4 · 1 applied");
    expect(within(pending).getByRole("progressbar")).toHaveAttribute("aria-valuenow", "25");

    expect(screen.getByTestId("proposals-count")).toHaveTextContent("1 of 1 proposals");
    expect(screen.getByTestId("proposals-table")).toHaveClass("schema-table-wrap");
  });

  it("asks for the summary form, so no operations are downloaded (#1626)", async () => {
    let requested: URL | undefined;
    server.use(
      http.get("*/api/proposals", ({ request }) => {
        requested = new URL(request.url);
        return HttpResponse.json({ items: [], total: 0, limit: 500, offset: 0 });
      }),
    );
    render(<ProposalsListPage status="open" onFiltersChange={vi.fn()} />);

    await vi.waitFor(() => expect(requested).toBeDefined());
    expect(requested?.searchParams.get("fields")).toBe("summary");
  });

  it("counts failed operations as still awaiting a decision", async () => {
    server.use(
      http.get("*/api/proposals", () =>
        HttpResponse.json({
          items: [
            {
              // The list's summary form: counts, no operations
              ...openProposal,
              operations: [],
              counts: countsOf([
                renameOperation,
                { ...deleteOperation, status: "failed", reason: "target_not_found: gone" },
                createOperation,
              ]),
            },
          ],
          total: 1,
          limit: 500,
          offset: 0,
        }),
      ),
    );
    render(<ProposalsListPage status="open" onFiltersChange={vi.fn()} />);

    const pending = await screen.findByTestId("proposal-pending-proposal-1");
    expect(pending).toHaveTextContent("2 of 3 · 1 applied · 1 failed");
    expect(within(pending).getByRole("progressbar")).toHaveAttribute("aria-valuenow", "33");
  });

  it("says which implementation and version produced a pipeline proposal", async () => {
    server.use(
      http.get("*/api/proposals", () =>
        HttpResponse.json({
          items: [
            {
              ...openProposal,
              origin: {
                pipeline_type: "individual_extraction",
                implementation_id: "find_then_type",
                configuration_ref: "extraction-find-then-type",
                configuration_version: 2,
                digest: "3f2a9c1b2d4e",
              },
            },
            { ...openProposal, id: "proposal-3", origin: null },
          ],
          total: 2,
          limit: 500,
          offset: 0,
        }),
      ),
    );
    render(<ProposalsListPage status="open" onFiltersChange={vi.fn()} />);

    const origin = await screen.findByTestId("proposal-origin-proposal-1");
    expect(origin).toHaveTextContent("find_then_type v2 · 3f2a9c");
    expect(origin).toHaveClass("chip--version");
    expect(origin).toHaveAttribute(
      "title",
      "Produced by the find_then_type implementation of individual_extraction, configuration" +
        " extraction-find-then-type version 2 (digest 3f2a9c1b2d4e)",
    );
    expect(origin.parentElement).toHaveClass("proposal-cell__origin");
    // A proposal no run recorded an origin for shows none
    expect(screen.getByTestId("proposal-link-proposal-3")).toBeInTheDocument();
    expect(screen.queryByTestId("proposal-origin-proposal-3")).not.toBeInTheDocument();
  });

  it("opens a proposal when its row is clicked", async () => {
    const user = userEvent.setup();
    render(<ProposalsListPage status="open" onFiltersChange={vi.fn()} />);

    const link = await screen.findByTestId("proposal-link-proposal-1");
    await user.click(within(link.closest("tr") as HTMLElement).getByText("6d"));
    expect(navigate).toHaveBeenCalledWith({
      to: "/app/proposals/$proposalId",
      params: { proposalId: "proposal-1" },
    });
  });

  it("reports filter changes for status and taxonomy", async () => {
    const onFiltersChange = vi.fn();
    const user = userEvent.setup();
    render(<ProposalsListPage status="all" onFiltersChange={onFiltersChange} />);
    await screen.findByTestId("proposal-link-proposal-2");

    const status = screen.getByTestId("proposals-status-filter");
    expect(status).toHaveAttribute("aria-label", "Status");
    expect(within(status).getByRole("radio", { name: "All" })).toHaveAttribute(
      "aria-checked",
      "true",
    );
    await user.click(within(status).getByRole("radio", { name: "Done" }));
    expect(onFiltersChange).toHaveBeenLastCalledWith({ status: "done", taxonomyId: undefined });

    const taxonomy = screen.getByTestId("proposals-taxonomy-filter");
    await user.click(await within(taxonomy).findByRole("radio", { name: "house" }));
    expect(onFiltersChange).toHaveBeenLastCalledWith({ status: "all", taxonomyId: "tax-2" });
  });

  it("filters by taxonomy in the browser and says when nothing matches", async () => {
    const { rerender } = render(
      <ProposalsListPage status="all" taxonomyId="tax-2" onFiltersChange={vi.fn()} />,
    );
    expect(await screen.findByTestId("proposal-link-proposal-2")).toBeInTheDocument();
    expect(screen.queryByTestId("proposal-link-proposal-1")).not.toBeInTheDocument();
    expect(screen.getByTestId("proposals-count")).toHaveTextContent("1 of 2 proposals");

    rerender(<ProposalsListPage status="reverted" onFiltersChange={vi.fn()} />);
    expect(await screen.findByText("No proposals match these filters.")).toBeInTheDocument();
  });

  it("lists done proposals not yet landed, and marks landed ones", async () => {
    const landedProposal = {
      ...doneProposal,
      id: "proposal-3",
      title: "Landed in the spec",
      landed: {
        repo: "documentation_robotics",
        commit: "ccc333",
        spec_version: "0.10.1",
        landed_at: "2026-11-09T12:00:00+00:00",
      },
    };
    const requests: string[] = [];
    server.use(
      http.get("*/api/proposals", ({ request }) => {
        const url = new URL(request.url);
        requests.push(url.search);
        const landed = url.searchParams.get("landed");
        const items = [doneProposal, landedProposal].filter(
          (p) => landed === null || !!p.landed === (landed === "true"),
        );
        return HttpResponse.json({ items, total: items.length, limit: 500, offset: 0 });
      }),
    );

    const { rerender } = render(<ProposalsListPage status="unlanded" onFiltersChange={vi.fn()} />);

    expect(await screen.findByTestId("proposal-link-proposal-2")).toBeInTheDocument();
    expect(screen.queryByTestId("proposal-link-proposal-3")).not.toBeInTheDocument();
    expect(screen.queryByTestId("proposal-landed-proposal-2")).not.toBeInTheDocument();
    expect(requests.at(-1)).toContain("status=done");
    expect(requests.at(-1)).toContain("landed=false");

    rerender(<ProposalsListPage status="done" onFiltersChange={vi.fn()} />);

    const landed = await screen.findByTestId("proposal-landed-proposal-3");
    expect(landed).toHaveTextContent("landed");
    expect(landed).toHaveClass("chip--cyan");
    expect(landed.closest(".proposal-status")).not.toBeNull();
    expect(requests.at(-1)).not.toContain("landed=");
  });

  it("shows an error banner when the list fails", async () => {
    server.use(
      http.get("*/api/proposals", () => HttpResponse.json({ detail: "boom" }, { status: 500 })),
    );
    render(<ProposalsListPage status="open" onFiltersChange={vi.fn()} />);
    expect(await screen.findByText("Failed to load proposals")).toBeInTheDocument();
  });

  it("shows each row's short id, which copies on click (#1800)", async () => {
    const user = userEvent.setup();
    render(<ProposalsListPage status="open" onFiltersChange={vi.fn()} />);

    const button = await screen.findByTestId("proposal-short-id-proposal-1");
    expect(button).toHaveTextContent("proposal");
    expect(button).toHaveAttribute("aria-label", "Copy proposal id proposal");
    await user.click(button);
    expect(await navigator.clipboard.readText()).toBe("proposal");
  });

  it("sends the search text as q once typing pauses, and shows what it was given", async () => {
    const user = userEvent.setup();
    const onFiltersChange = vi.fn();
    const requested: Array<string | null> = [];
    server.use(
      http.get("*/api/proposals", ({ request }) => {
        requested.push(new URL(request.url).searchParams.get("q"));
        return HttpResponse.json({ items: [], total: 0, limit: 500, offset: 0 });
      }),
    );
    const { rerender } = render(
      <ProposalsListPage status="open" onFiltersChange={onFiltersChange} />,
    );

    const box = screen.getByTestId("proposals-search");
    expect(box).toHaveAttribute("aria-label", "Search proposals");
    await user.type(box, "e03c9c04");
    await vi.waitFor(() =>
      expect(onFiltersChange).toHaveBeenCalledWith({
        status: "open",
        taxonomyId: undefined,
        query: "e03c9c04",
      }),
    );

    rerender(
      <ProposalsListPage status="open" query="e03c9c04" onFiltersChange={onFiltersChange} />,
    );
    await vi.waitFor(() => expect(requested).toContain("e03c9c04"));
  });
});
