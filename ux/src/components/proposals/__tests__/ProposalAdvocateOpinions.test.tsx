import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { vi } from "vitest";
import { render } from "@/test/test-utils";
import { entityPageHandlers } from "@/test/entityPageHandlers";
import { proposalHandlers } from "@/test/proposalFixtures";
import { createAdvocate, createOpinion } from "@/components/advocates/__tests__/fixtures";
import type { Opinion, ProposalOpinions } from "@/api/services/advocates";
import { ProposalDetailPage } from "../ProposalDetailPage";

const server = setupServer(...proposalHandlers, ...entityPageHandlers);
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const ontologist = createAdvocate();
const architect = createAdvocate({ id: "adv-2", name: "Senior Software Architect" });

function opinionsOf(...onRename: Opinion[]): ProposalOpinions {
  return {
    proposal_id: "proposal-1",
    proposal: [
      createOpinion({
        id: "whole",
        operation_id: null,
        seq: null,
        stance: "concern",
        rationale: "Too much at once.",
      }),
    ],
    operations: [{ operation_id: "op-rename", seq: 1, opinions: onRename }],
    total: onRename.length + 1,
    stale: onRename.filter((o) => o.stale).length,
  };
}

function serve(opinions: ProposalOpinions, panel = [ontologist, architect]) {
  server.use(
    http.get("*/api/proposals/:id/opinions", () => HttpResponse.json(opinions)),
    http.get("*/api/taxonomies/:id/advocates", ({ params }) =>
      HttpResponse.json({ taxonomy_id: params.id, advocates: panel }),
    ),
  );
}

const renderPage = (selected?: string) =>
  render(
    <ProposalDetailPage
      id="proposal-1"
      selectedOperationId={selected}
      onSelectOperation={vi.fn()}
    />,
  );

describe("advocate opinions in the proposal review", () => {
  it("puts a stance chip per advocate on the row, and none on rows without opinions", async () => {
    serve(
      opinionsOf(
        createOpinion({ id: "a", stance: "support" }),
        createOpinion({
          id: "b",
          advocate_id: "adv-2",
          advocate_name: "Senior Software Architect",
          stance: "oppose",
        }),
      ),
    );
    renderPage();

    const mine = await screen.findByTestId("opinion-chip-op-rename-adv-1");
    expect(mine).toHaveClass("chip--emerald");
    expect(mine).toHaveAttribute("data-stance", "support");
    expect(mine).toHaveAccessibleName("Senior Ontologist supports");
    expect(screen.getByTestId("opinion-chip-op-rename-adv-2")).toHaveClass("chip--rose");
    expect(
      within(screen.getByTestId("review-row-op-rename")).getAllByTestId(/^opinion-chip-/),
    ).toHaveLength(2);
    expect(screen.queryByTestId("opinion-chips-op-delete")).not.toBeInTheDocument();
  });

  it("dims a stale opinion and says it was given before the last amendment", async () => {
    serve(
      opinionsOf(
        createOpinion({
          id: "old",
          stance: "oppose",
          stale: true,
          stale_reasons: ["operation_amended"],
        }),
      ),
    );
    renderPage("op-rename");

    const chip = await screen.findByTestId("opinion-chip-op-rename-adv-1");
    expect(chip).toHaveClass("opinion-chip--stale");
    expect(chip).toHaveAttribute("data-stale", "true");
    const card = await screen.findByTestId("opinion-old");
    expect(card).toHaveClass("opinion-card--stale");
    expect(screen.getByTestId("opinion-stale-old")).toHaveTextContent(
      "given before the last amendment",
    );
  });

  it("shows rationale, citations, suggested change and lookups in the inspector", async () => {
    serve(
      opinionsOf(
        createOpinion({
          id: "full",
          stance: "concern",
          rationale: "Renaming breaks the mapping.",
          cited_ids: ["cls-9"],
          suggested_change: "Keep the old name as an alias.",
          tool_calls: [
            {
              name: "search_entities",
              input: { query: "realizes" },
              summary: "3 matches",
              is_error: false,
            },
          ],
        }),
      ),
    );
    renderPage("op-rename");

    const block = await screen.findByTestId("review-advocates");
    expect(within(block).getByTestId("opinion-rationale-full")).toHaveTextContent(
      "Renaming breaks the mapping.",
    );
    expect(within(block).getByTestId("opinion-cites-full")).toHaveTextContent("cls-9");
    expect(within(block).getByTestId("opinion-suggestion-full")).toHaveTextContent(
      "Keep the old name as an alias.",
    );
    const lookups = within(block).getByTestId("opinion-lookups-full");
    expect(lookups).toHaveTextContent("1 lookup");
    expect(lookups).toHaveTextContent("search_entities");
    expect(lookups).toHaveTextContent("3 matches");
    expect(
      within(block).getByRole("list", { name: "Advocates' opinions on this operation" }),
    ).toBeInTheDocument();
  });

  it("summarizes the panel at the top, with the opinions on the whole proposal", async () => {
    serve(
      opinionsOf(
        createOpinion({ id: "a", stance: "support" }),
        createOpinion({
          id: "b",
          advocate_id: "adv-2",
          stance: "support",
          stale: true,
          stale_reasons: ["operation_amended"],
        }),
      ),
    );
    renderPage();

    const summary = await screen.findByTestId("advocate-panel-summary");
    expect(within(summary).getByTestId("advocate-panel-count-support")).toHaveTextContent(
      "1 supports",
    );
    expect(within(summary).getByTestId("advocate-panel-count-concern")).toHaveTextContent(
      "1 concerned",
    );
    expect(within(summary).getByTestId("advocate-panel-count-stale")).toHaveTextContent("1 stale");
    expect(screen.getByTestId("advocate-panel-proposal-opinions")).toHaveTextContent(
      "Too much at once.",
    );
    expect(screen.getByRole("region", { name: "Advocates" })).toBeInTheDocument();
  });

  it("asks the advocates and follows the run until it ends", async () => {
    const user = userEvent.setup();
    let asked = 0;
    let polls = 0;
    serve(opinionsOf());
    server.use(
      http.post("*/api/proposals/proposal-1/opinions/runs", () => {
        asked += 1;
        return HttpResponse.json({ id: "run-9", status: "pending" }, { status: 202 });
      }),
      http.get("*/api/pipelines/runs/run-9", () => {
        polls += 1;
        return HttpResponse.json({ id: "run-9", status: polls < 2 ? "running" : "completed" });
      }),
    );
    renderPage();

    const ask = await screen.findByRole("button", { name: /Ask the advocates/ });
    await waitFor(() => expect(ask).toBeEnabled());
    await user.click(ask);

    expect(await screen.findByTestId("advocate-panel-running")).toHaveAttribute("role", "status");
    expect(screen.getByTestId("ask-advocates")).toBeDisabled();
    await waitFor(
      () => expect(screen.queryByTestId("advocate-panel-running")).not.toBeInTheDocument(),
      {
        timeout: 6000,
      },
    );
    expect(asked).toBe(1);
    expect(screen.getByTestId("ask-advocates")).toBeEnabled();
  });

  it("says why asking failed", async () => {
    const user = userEvent.setup();
    serve(opinionsOf());
    server.use(
      http.post("*/api/proposals/proposal-1/opinions/runs", () =>
        HttpResponse.json(
          { detail: "Background pipeline runs are not available" },
          { status: 503 },
        ),
      ),
    );
    renderPage();

    const ask = await screen.findByTestId("ask-advocates");
    await waitFor(() => expect(ask).toBeEnabled());
    await user.click(ask);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Background pipeline runs are not available",
    );
  });

  it("is not left busy when the run cannot be read", async () => {
    const user = userEvent.setup();
    serve(opinionsOf());
    server.use(
      http.post("*/api/proposals/proposal-1/opinions/runs", () =>
        HttpResponse.json({ id: "run-9", status: "pending" }, { status: 202 }),
      ),
      http.get("*/api/pipelines/runs/run-9", () =>
        HttpResponse.json({ detail: "gone" }, { status: 404 }),
      ),
    );
    renderPage();

    const ask = await screen.findByTestId("ask-advocates");
    await waitFor(() => expect(ask).toBeEnabled());
    await user.click(ask);
    expect(await screen.findByRole("alert")).toHaveTextContent("The run could not be read");
    expect(screen.queryByTestId("advocate-panel-running")).not.toBeInTheDocument();
    expect(screen.getByTestId("ask-advocates")).toBeEnabled();
  });

  it("offers nothing to ask when the panel is empty", async () => {
    serve(opinionsOf(), []);
    renderPage();

    expect(await screen.findByTestId("advocate-panel-empty")).toHaveTextContent(
      "No advocates sit on",
    );
    expect(screen.getByTestId("ask-advocates")).toBeDisabled();
  });

  it("never blocks a decision control, whatever the advocates think", async () => {
    serve(opinionsOf(createOpinion({ id: "a", stance: "oppose" })));
    renderPage("op-rename");

    await screen.findByTestId("opinion-chip-op-rename-adv-1");
    const inspector = screen.getByTestId("review-inspector");
    for (const button of within(inspector).getAllByRole("button", {
      name: /accept|apply|reject/i,
    })) {
      expect(button).not.toBeDisabled();
    }
    expect(screen.getByTestId("proposal-tally")).toHaveTextContent("need a decision");
  });
});
