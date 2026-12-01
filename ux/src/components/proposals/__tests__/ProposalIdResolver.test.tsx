import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { openProposal, proposalHandlers } from "@/test/proposalFixtures";
import { ProposalIdResolver, isFullProposalId } from "../ProposalIdResolver";

const navigated = vi.fn();
vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return {
    ...actual,
    useNavigate: () => vi.fn(),
    Navigate: (props: unknown) => {
      navigated(props);
      return null;
    },
  };
});

const server = setupServer(...proposalHandlers);

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => {
  server.resetHandlers();
  navigated.mockReset();
});
afterAll(() => server.close());

const FULL = "e03c9c04-1111-4222-8333-444455556666";
const OTHER = "e03c9c04-9999-4222-8333-444455556666";

function listing(items: Array<{ id: string; title: string }>) {
  server.use(
    http.get("*/api/proposals", () =>
      HttpResponse.json({
        items: items.map((p) => ({ ...openProposal, ...p, operations: [] })),
        total: items.length,
        limit: 50,
        offset: 0,
      }),
    ),
  );
}

describe("ProposalIdResolver (#1800)", () => {
  it("tells a whole id from the start of one", () => {
    expect(isFullProposalId(FULL)).toBe(true);
    expect(isFullProposalId("e03c9c04")).toBe(false);
    expect(isFullProposalId("proposal-1")).toBe(false);
  });

  it("looks the id up through q", async () => {
    let q: string | null = null;
    server.use(
      http.get("*/api/proposals", ({ request }) => {
        q = new URL(request.url).searchParams.get("q");
        return HttpResponse.json({ items: [], total: 0, limit: 50, offset: 0 });
      }),
    );
    render(<ProposalIdResolver idStart="E03C9C04" search={{}} />);

    await screen.findByText("Proposal not found");
    expect(q).toBe("e03c9c04");
  });

  it("opens the proposal when exactly one id starts with it, keeping the selection", async () => {
    listing([{ id: FULL, title: "Only" }]);
    render(<ProposalIdResolver idStart="e03c9c04" search={{ selected: "op-1" }} />);

    await vi.waitFor(() => expect(navigated).toHaveBeenCalled());
    expect(navigated.mock.calls[0][0]).toMatchObject({
      params: { proposalId: FULL },
      search: { selected: "op-1" },
      replace: true,
    });
  });

  it("says so when no proposal starts with the id", async () => {
    listing([]);
    render(<ProposalIdResolver idStart="e03c9c04" search={{}} />);

    expect(await screen.findByText("Proposal not found")).toBeInTheDocument();
    expect(screen.getByText("No proposal has an id starting with e03c9c04.")).toBeInTheDocument();
  });

  it("ignores a match on words that isn't an id match", async () => {
    listing([{ id: "11111111-1111-4222-8333-444455556666", title: "mentions e03c9c04" }]);
    render(<ProposalIdResolver idStart="e03c9c04" search={{}} />);

    expect(await screen.findByText("Proposal not found")).toBeInTheDocument();
  });

  it("lists the proposals when several start with the id", async () => {
    listing([
      { id: FULL, title: "First" },
      { id: OTHER, title: "Second" },
    ]);
    render(<ProposalIdResolver idStart="e03c9c04" search={{}} />);

    expect(await screen.findByText("2 proposals start with e03c9c04")).toBeInTheDocument();
    expect(screen.getByTestId(`proposal-id-match-${FULL}`)).toHaveTextContent("First");
    expect(screen.getByTestId(`proposal-id-match-${OTHER}`)).toHaveTextContent("Second");
  });
});
