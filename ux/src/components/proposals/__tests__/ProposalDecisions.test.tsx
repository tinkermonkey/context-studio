/**
 * Deciding on the proposal page (#1361): accept and reject from the inspector,
 * the probability threshold, checkbox selection with the bulk bar, Apply
 * anyway for stale operations, apply results, revert (and its 409) and the
 * decisions export.
 */
import { describe, it, expect, beforeAll, beforeEach, afterEach, afterAll, vi } from "vitest";
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { component, entityPageHandlers, serviceClass, taxonomy } from "@/test/entityPageHandlers";
import { openProposal, proposalHandlers, unamended } from "@/test/proposalFixtures";
import type { ChangeProposal } from "@/api/services/proposals";
import { createPredicate } from "@/api/services/__tests__/fixtures/ontology.fixtures";
import { downloadJson } from "@/lib/download";
import { ProposalDetailPage } from "../ProposalDetailPage";

vi.mock("@/lib/download", () => ({ downloadJson: vi.fn() }));

const server = setupServer(...proposalHandlers, ...entityPageHandlers);

let proposal: ChangeProposal;
let applied: Record<string, unknown>[];
let rejected: Record<string, unknown>[];
/** Operation id -> the failure reason an apply records instead of applying it. */
let failures: Record<string, string>;
let revertResponse: () => Response;

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
beforeEach(() => {
  proposal = structuredClone(openProposal);
  proposal.operations[2].result_entity_id = "prop-new";
  applied = [];
  rejected = [];
  failures = {};
  revertResponse = () => HttpResponse.json({ detail: "unset" }, { status: 500 });
  server.use(
    http.get("*/api/proposals/:id", () => HttpResponse.json(proposal)),
    http.post("*/api/proposals/:id/apply", async ({ request }) => {
      const body = (await request.json()) as { operation_ids: string[] };
      applied.push(body);
      for (const op of proposal.operations) {
        if (!body.operation_ids.includes(op.id)) continue;
        const edit = (body as { edits?: Record<string, Record<string, unknown>> }).edits?.[op.id];
        if (failures[op.id]) Object.assign(op, { status: "failed", reason: failures[op.id] });
        else Object.assign(op, { status: "applied", reason: null, stale: false });
        if (edit && op.status === "applied") {
          op.applied_fields = { ...edit, identifier: "component_uses_service" };
        }
      }
      return HttpResponse.json(proposal);
    }),
    http.post("*/api/proposals/:id/reject", async ({ request }) => {
      const body = (await request.json()) as { operation_ids: string[]; note: string | null };
      rejected.push(body);
      for (const op of proposal.operations) {
        if (body.operation_ids.includes(op.id)) {
          Object.assign(op, { status: "rejected", reason: body.note });
        }
      }
      return HttpResponse.json(proposal);
    }),
    http.post("*/api/proposals/:id/revert", () => revertResponse()),
  );
});
afterEach(() => {
  server.resetHandlers();
  vi.mocked(downloadJson).mockClear();
});
afterAll(() => server.close());

/** dr_spec classes with DR references, and the taxonomy's predicate catalog. */
function useDrSpec() {
  const dr = (identifier: string) => [{ source: "documentation_robotics", identifier }];
  const drClasses = [
    { ...component, external_references: dr("application.component") },
    { ...serviceClass, external_references: dr("application.service") },
  ];
  server.use(
    http.get("*/api/classes", () =>
      HttpResponse.json({ items: drClasses, total: 2, limit: 500, offset: 0 }),
    ),
    http.get("*/api/taxonomies/:id/classes", () => HttpResponse.json(drClasses)),
    http.get("*/api/taxonomies/:id/predicates", () =>
      HttpResponse.json(
        ["realizes", "serves", "uses"].map((identifier) =>
          createPredicate({ identifier, taxonomy_id: taxonomy.id }),
        ),
      ),
    ),
  );
}

type User = ReturnType<typeof userEvent.setup>;

/** Select ▾, then one of its picks. */
async function selectBulk(user: User, pick: "ready" | "threshold" | "awaiting") {
  await user.click(await screen.findByTestId("review-bulk-select"));
  await user.click(screen.getByTestId(`review-bulk-select-${pick}`));
}

/** Accept all ready: Select ▾ All ready, then Accept selected. */
async function acceptAllReady(user: User) {
  await selectBulk(user, "ready");
  await user.click(screen.getByTestId("proposal-selection-accept"));
}

/** Reject all awaiting: Select ▾ All awaiting, then Reject selected. */
async function rejectAllAwaiting(user: User) {
  await selectBulk(user, "awaiting");
  await user.click(screen.getByTestId("proposal-selection-reject"));
}

function renderPage(selectedOperationId?: string) {
  return render(
    <ProposalDetailPage
      id="proposal-1"
      selectedOperationId={selectedOperationId}
      onSelectOperation={vi.fn()}
    />,
  );
}

describe("a DR relationship type's head (#1662)", () => {
  it("reads From → predicate → To, its ends as class pills by DR reference", async () => {
    renderPage("op-create");
    const title = await screen.findByTestId("review-inspector-title");
    const triple = title.querySelector(".review-type-triple")!;
    expect(triple).not.toBeNull();
    const pills = [...triple.children];
    expect(pills).toHaveLength(3);
    // From: ApplicationService, which has no DR reference, by its title.
    await waitFor(() => expect(pills[0]).toHaveTextContent("ApplicationService"));
    // The predicate, pointing on.
    expect(pills[1]).toHaveClass("review-pill--predicate");
    expect(pills[1]).toHaveTextContent("uses →");
    // To: ApplicationComponent, by its DR reference.
    await waitFor(() => expect(pills[2]).toHaveTextContent("application.component"));
    expect(pills[2]).not.toHaveTextContent("class-1");
    // The accessible name stays the type's title.
    expect(title).toHaveAttribute("aria-label");
    expect(title.getAttribute("aria-label")).not.toBe("");
  });
});

describe("deciding one operation in the inspector", () => {
  it("accepts it: applies just that operation and shows the results", async () => {
    const user = userEvent.setup();
    renderPage("op-rename");

    const decision = await screen.findByTestId("operation-decision");
    expect(within(decision).getByRole("group", { name: "Decision" })).toBeInTheDocument();
    await user.click(within(decision).getByTestId("operation-accept"));

    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0]).toEqual({
      operation_ids: ["op-rename"],
      amended_at: unamended(["op-rename"]),
      force_stale: [],
      edits: {},
    });
    const results = await screen.findByTestId("proposal-apply-results");
    expect(within(results).getByTestId("apply-results-ok")).toHaveTextContent("Applied 1 of 1.");
    expect(within(screen.getByTestId("apply-outcome-op-rename")).getByText("applied")).toHaveClass(
      "chip--emerald",
    );
    expect(screen.getByTestId("apply-result-op-rename")).toHaveTextContent(
      "component_serves_service",
    );
    // Decided now: the inspector has no decision controls left.
    await waitFor(() => expect(screen.queryByTestId("operation-decision")).not.toBeInTheDocument());
  });

  it("rejects it with the optional reason as the note", async () => {
    const user = userEvent.setup();
    renderPage("op-rename");

    await user.click(await screen.findByTestId("review-not"));
    await user.type(screen.getByTestId("review-note"), "Duplicate of seq 3");
    await user.click(screen.getByTestId("review-reason-other"));

    await waitFor(() => expect(rejected).toHaveLength(1));
    // A reason code and the note, from the inspector's reason step (#1662).
    expect(rejected[0]).toMatchObject({
      operation_ids: ["op-rename"],
      note: "Duplicate of seq 3",
      reason_code: "other",
    });
    expect(applied).toHaveLength(0);
  });

  it("rejects with the reason picked in the inspector", async () => {
    const user = userEvent.setup();
    renderPage("op-rename");

    // The inspector's reason step (#1662) offers the codes that fit a change (#1659).
    await user.click(await screen.findByTestId("review-not"));
    const reasons = screen.getByTestId("review-reasons");
    expect(within(reasons).getByRole("button", { name: "Keep as it is" })).toBeInTheDocument();
    await user.click(within(reasons).getByRole("button", { name: "Wrong" }));

    await waitFor(() => expect(rejected).toHaveLength(1));
    expect(rejected[0]).toMatchObject({ operation_ids: ["op-rename"], reason_code: "incorrect" });
  });

  it("edits a DR triple, then accepts it: the edit is sent and the result is marked edited", async () => {
    const user = userEvent.setup();
    useDrSpec();
    renderPage("op-rename");

    await user.click(await screen.findByRole("button", { name: "Edit, then accept" }));
    const predicate = await screen.findByTestId("operation-edit-predicate");
    await waitFor(() => expect(predicate).toHaveValue("serves"));
    await user.clear(predicate);
    await user.type(predicate, "uses");
    await user.click(screen.getByRole("button", { name: "Apply edited" }));

    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0]).toEqual({
      operation_ids: ["op-rename"],
      amended_at: unamended(["op-rename"]),
      force_stale: [],
      edits: {
        "op-rename": {
          canonical_predicate: "uses",
          domain_class_id: "class-1",
          range_class_id: "class-2",
        },
      },
    });
    const outcome = await screen.findByTestId("apply-outcome-op-rename");
    expect(within(outcome).getByText("edited")).toHaveClass("chip--violet");
    expect(screen.getByTestId("apply-result-op-rename")).toHaveTextContent(
      "component_uses_service",
    );
    // The diffs (results and operations table) show the triple that applied, not the proposed one.
    // The applied row is decided now: it shows under All, not Needs decision.
    await user.click(screen.getByRole("radio", { name: /^All · / }));
    await waitFor(() =>
      expect(
        screen
          .getAllByTestId("operation-diff-op-rename")
          .map((d) => d.querySelector(".op-diff__changed")?.textContent),
      ).toEqual(["uses", "uses"]),
    );
  });

  it("offers Edit, then accept only for DR relationship types", async () => {
    // A class update opens the review inspector (#1660): no triple editor there.
    renderPage("op-class");
    await screen.findByTestId("review-decide");
    expect(screen.queryByTestId("operation-edit")).not.toBeInTheDocument();
  });
});

describe("a failed apply mapping rules refused (#1869)", () => {
  it("names the rule in the apply results, links its owning taxonomy, and holds Retry", async () => {
    const user = userEvent.setup();
    Object.assign(proposal.operations.find((o) => o.id === "op-rename")!, {
      mapping_in_use: {
        uses: [
          {
            mapping_id: "map-1",
            mapping_identifier: "c4",
            mapping_title: "C4 as DR",
            owner_taxonomy_id: "tax-c4",
            owner_taxonomy_title: "C4",
            rule_id: "rule-1",
            rule_kind: "element",
            rule_position: 0,
            role: "source_class",
            side: "target",
            entity_kind: "property",
            entity_id: "prop-1",
          },
        ],
        order: [],
      },
    });
    failures = { "op-rename": "mapping_in_use: property serves is named by 1 mapping rule(s)" };
    renderPage("op-rename");

    await user.click(
      within(await screen.findByTestId("operation-decision")).getByTestId("operation-accept"),
    );
    const result = await screen.findByTestId("apply-result-op-rename");
    const failure = await within(result).findByTestId("mapping-apply-failure");
    expect(failure).toHaveAttribute("data-state", "blocked");
    expect(within(result).getByTestId("review-blocked-fix-0-owner-taxonomy")).toHaveAttribute(
      "href",
      "/app/schema/taxonomies/tax-c4",
    );
    // Retry waits for the rule to be fixed: nothing would let it through yet
    expect(screen.queryByTestId("apply-retry-op-rename")).not.toBeInTheDocument();
    expect(within(result).queryByTestId("mapping-apply-failure-retry")).not.toBeInTheDocument();
    expect(screen.getByTestId("apply-reject-op-rename")).toBeInTheDocument();
  });
});

describe("a failed edit", () => {
  const replacement = {
    canonical_predicate: "uses",
    domain_class_id: "class-1",
    range_class_id: "class-2",
  };

  async function replaceDelete(user: ReturnType<typeof userEvent.setup>) {
    await user.click(await screen.findByRole("button", { name: "Replace instead" }));
    const predicate = await screen.findByTestId("operation-edit-predicate");
    await waitFor(() => expect(predicate).toHaveValue("realizes"));
    await user.clear(predicate);
    await user.type(predicate, "uses");
    await waitFor(() => expect(screen.getByTestId("operation-edit-apply")).toBeEnabled());
    await user.click(screen.getByRole("button", { name: "Apply replacement" }));
  }

  it("retries with the edit, never quietly as the proposed delete", async () => {
    const user = userEvent.setup();
    useDrSpec();
    proposal.operations[1].stale = false;
    failures = { "op-delete": "invalid_edit: seq 9 also produces it" };
    renderPage("op-delete");

    await replaceDelete(user);
    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0]).toEqual({
      operation_ids: ["op-delete"],
      amended_at: unamended(["op-delete"]),
      force_stale: [],
      edits: { "op-delete": replacement },
    });
    // Its failure is the edit's: the generic button says it applies the proposal.
    expect(await screen.findByTestId("apply-retry-op-delete")).toHaveTextContent("Retry edit");
    expect(screen.getByTestId("apply-as-proposed-op-delete")).toHaveTextContent(
      "Apply as proposed",
    );

    failures = {};
    await user.click(screen.getByTestId("apply-retry-op-delete"));
    await waitFor(() => expect(applied).toHaveLength(2));
    expect(applied[1]).not.toEqual({
      operation_ids: ["op-delete"],
      amended_at: unamended(["op-delete"]),
      force_stale: [],
      edits: {},
    });
    expect(applied[1]).toEqual({
      operation_ids: ["op-delete"],
      amended_at: unamended(["op-delete"]),
      force_stale: [],
      edits: { "op-delete": replacement },
    });
  });

  it("retries a mapping failure with the edit once nothing names it (#1869)", async () => {
    const user = userEvent.setup();
    useDrSpec();
    proposal.operations[1].stale = false;
    failures = { "op-delete": "mapping_in_use: property realizes is named by 1 mapping rule(s)" };
    renderPage("op-delete");

    await replaceDelete(user);
    await waitFor(() => expect(applied).toHaveLength(1));
    // The rule was fixed elsewhere: the failure reads clear and offers Retry.
    const result = await screen.findByTestId("apply-result-op-delete");
    expect(await within(result).findByTestId("mapping-apply-failure")).toHaveAttribute(
      "data-state",
      "clear",
    );

    failures = {};
    await user.click(within(result).getByTestId("mapping-apply-failure-retry"));
    await waitFor(() => expect(applied).toHaveLength(2));
    expect(applied[1]).toEqual({
      operation_ids: ["op-delete"],
      amended_at: unamended(["op-delete"]),
      force_stale: [],
      edits: { "op-delete": replacement },
    });
  });

  it("after a reload offers Apply as proposed, not a plain retry", async () => {
    Object.assign(proposal.operations[1], {
      status: "failed",
      stale: false,
      reason: "invalid_edit: predicate 'x' is not in the DR predicate catalog",
    });
    renderPage("op-delete");
    expect(await screen.findByTestId("operation-accept")).toHaveTextContent("Apply as proposed");
    // One failure message, the head's, with its reason; the callout says what can be done.
    expect(screen.getByTestId("review-failed")).toHaveTextContent(
      "The last apply failed: invalid_edit: predicate 'x' is not in the DR predicate catalog",
    );
    expect(screen.getByTestId("operation-failed-callout")).toHaveTextContent(
      "The edit wasn't applied. Edit it again, apply it as proposed, or reject it.",
    );
    expect(screen.getByTestId("review-inspector")).not.toHaveTextContent("under Change");
  });

  it("shows a plain failed type's failure once, in the inspector's head", async () => {
    Object.assign(proposal.operations[0], {
      status: "failed",
      stale: false,
      reason: "conflict: the identifier is taken",
    });
    renderPage("op-rename");
    expect(await screen.findByTestId("review-failed")).toHaveTextContent(
      "The last apply failed: conflict: the identifier is taken",
    );
    expect(screen.queryByTestId("operation-failed-callout")).not.toBeInTheDocument();
    expect(
      screen.getAllByRole("alert").filter((a) => /failed/i.test(a.textContent ?? "")),
    ).toHaveLength(1);
    expect(screen.getByTestId("operation-accept")).toHaveTextContent("Apply again");
  });

  it("keeps the edit through Apply anyway; a cancel shows no old reason, a 422 reaches the editor", async () => {
    const user = userEvent.setup();
    useDrSpec();
    Object.assign(proposal.operations[1], {
      status: "failed",
      reason: "invalid_edit: an older refusal",
    });
    renderPage("op-delete");

    await replaceDelete(user);
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Cancel" }),
    );
    expect(applied).toHaveLength(0);
    expect(screen.queryByTestId("operation-edit-server-error")).not.toBeInTheDocument();

    server.use(
      http.post("*/api/proposals/:id/apply", async ({ request }) => {
        applied.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json(
          { detail: "Edits for operations not being applied" },
          { status: 422 },
        );
      }),
    );
    await user.click(screen.getByRole("button", { name: "Apply replacement" }));
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Apply anyway" }),
    );
    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0]).toEqual({
      operation_ids: ["op-delete"],
      amended_at: unamended(["op-delete"]),
      force_stale: ["op-delete"],
      edits: { "op-delete": replacement },
    });
    expect(await screen.findByTestId("operation-edit-server-error")).toHaveTextContent(
      "Not applied: Edits for operations not being applied",
    );
  });
});

describe("stale operations", () => {
  beforeEach(() => {
    Object.assign(proposal.operations[1], {
      status: "failed",
      reason: "target_changed: description changed since proposed",
    });
  });

  it("needs Apply anyway, confirmed with what changed, then applies with force_stale", async () => {
    const user = userEvent.setup();
    renderPage("op-delete");

    expect(await screen.findByTestId("operation-stale-callout")).toHaveTextContent(
      "description changed since it was proposed. Applying it needs Apply anyway",
    );
    await user.click(screen.getByTestId("operation-accept"));
    expect(screen.getByTestId("operation-accept")).toHaveTextContent("Apply anyway");

    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByTestId("proposal-force-message")).toHaveTextContent(
      "seq 2 Remove application_component realizes application_service: description changed since it was proposed.",
    );
    expect(applied).toHaveLength(0);
    await user.click(within(dialog).getByRole("button", { name: "Apply anyway" }));

    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0]).toEqual({
      operation_ids: ["op-delete"],
      amended_at: unamended(["op-delete"]),
      force_stale: ["op-delete"],
      edits: {},
    });
  });

  it("applies nothing when the confirmation is cancelled", async () => {
    const user = userEvent.setup();
    renderPage("op-delete");
    await user.click(await screen.findByTestId("operation-accept"));
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Cancel" }),
    );
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(applied).toHaveLength(0);
  });
});

describe("the probability threshold", () => {
  it("defaults to 0.60 and selects the awaiting ones at or above", async () => {
    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByTestId("review-bulk-select"));
    const menu = screen.getByTestId("review-bulk-select-menu");
    expect(within(menu).getByTestId("proposal-threshold-value")).toHaveTextContent("0.60");
    // op-rename 0.82 and op-class 0.90; op-delete is stale (and 0.41).
    expect(within(menu).getByTestId("review-bulk-select-threshold")).toHaveTextContent(
      "At or above p 0.60 · 2",
    );
    expect(
      screen.getByTestId("review-row-op-delete").querySelector(".review-row__p"),
    ).toHaveTextContent("0.41");
    expect(
      screen.getByTestId("review-row-op-rename").querySelector(".review-row__p"),
    ).toHaveTextContent("0.82");

    await user.click(within(menu).getByTestId("review-bulk-select-threshold"));
    expect(screen.queryByTestId("review-bulk-select-menu")).not.toBeInTheDocument();
    expect(screen.getByTestId("operation-check-op-rename")).toBeChecked();
    expect(screen.getByTestId("operation-check-op-class")).toBeChecked();
    expect(screen.getByTestId("operation-check-op-delete")).not.toBeChecked();
    expect(screen.getByTestId("proposal-selection-count")).toHaveTextContent("2 selected");
    // Selecting never applies.
    expect(applied).toHaveLength(0);
  });

  it("never selects a stale operation, however low the threshold", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByTestId("review-bulk-select"));
    const slider = screen.getByTestId("proposal-threshold-slider") as HTMLInputElement;
    // Range inputs take their value from a change event, not typing.
    fireEvent.change(slider, { target: { value: "0" } });
    expect(await screen.findByTestId("proposal-threshold-value")).toHaveTextContent("0.00");
    const pick = screen.getByTestId("review-bulk-select-threshold");
    expect(pick).toHaveTextContent("At or above p 0.00 · 2");
    await user.click(pick);
    expect(screen.getByTestId("operation-check-op-delete")).not.toBeChecked();
    expect(screen.getByTestId("proposal-selection-count")).toHaveTextContent("2 selected");
  });

  it("is hidden when no operation has a probability", async () => {
    const user = userEvent.setup();
    proposal.operations = proposal.operations.map((o) => ({ ...o, probability: null }));
    renderPage();
    await screen.findByTestId("operation-diff-op-rename");
    await user.click(screen.getByTestId("review-bulk-select"));
    expect(screen.getByTestId("review-bulk-select-menu")).toBeInTheDocument();
    expect(screen.queryByTestId("review-bulk-select-threshold")).not.toBeInTheDocument();
    expect(screen.queryByTestId("proposal-threshold-slider")).not.toBeInTheDocument();
  });
});

describe("selection and the bulk bar", () => {
  it("accepts the checked operations, leaving stale ones for Apply anyway", async () => {
    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByTestId("operation-check-op-rename"));
    await user.click(screen.getByTestId("operation-check-op-delete"));
    const bar = screen.getByTestId("proposal-selection-bar");
    expect(within(bar).getByTestId("proposal-selection-count")).toHaveTextContent("2 selected");
    expect(bar).toHaveTextContent("1 stale: Accept selected leaves it for Apply anyway");
    // Decided operations have no checkbox, in any filter.
    await user.click(screen.getByRole("radio", { name: "All · 4" }));
    expect(screen.getByTestId("operation-diff-op-create")).toBeInTheDocument();
    expect(screen.queryByTestId("operation-check-op-create")).not.toBeInTheDocument();

    await user.click(within(bar).getByTestId("proposal-selection-accept"));
    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0]).toEqual({
      operation_ids: ["op-rename"],
      amended_at: unamended(["op-rename"]),
      force_stale: [],
      edits: {},
    });
    await waitFor(() =>
      expect(screen.queryByTestId("proposal-selection-bar")).not.toBeInTheDocument(),
    );
  });

  it("rejects the checked operations, and Clear unchecks them", async () => {
    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByTestId("operation-check-op-rename"));
    await user.click(screen.getByTestId("proposal-selection-clear"));
    expect(screen.queryByTestId("proposal-selection-bar")).not.toBeInTheDocument();
    expect(screen.getByTestId("operation-check-op-rename")).not.toBeChecked();

    await user.click(screen.getByTestId("operation-check-op-rename"));
    await user.click(screen.getByTestId("operation-check-op-class"));
    await user.click(screen.getByTestId("proposal-selection-reject"));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("Reject 2 selected?");
    await user.click(within(dialog).getByRole("button", { name: "Reject 2" }));
    await waitFor(() => expect(rejected).toHaveLength(1));
    expect(rejected[0]).toEqual({
      operation_ids: ["op-rename", "op-class"],
      note: null,
      reason_code: "other",
    });
    await waitFor(() =>
      expect(screen.queryByTestId("proposal-selection-bar")).not.toBeInTheDocument(),
    );
  });

  it("stores the Reject selected reason with each checked operation", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByTestId("operation-check-op-rename"));
    await user.click(screen.getByTestId("operation-check-op-class"));
    await user.click(screen.getByTestId("proposal-selection-reject"));
    const dialog = await screen.findByRole("dialog");
    await user.type(within(dialog).getByRole("textbox", { name: /Note/ }), "Out of scope");
    await user.click(within(dialog).getByRole("button", { name: "Reject 2" }));
    await waitFor(() => expect(rejected).toHaveLength(1));
    expect(rejected[0]).toEqual({
      operation_ids: ["op-rename", "op-class"],
      note: "Out of scope",
      reason_code: "other",
    });
  });

  it("leaves the checked operations checked when Reject selected is cancelled", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByTestId("operation-check-op-rename"));
    await user.click(screen.getByTestId("proposal-selection-reject"));
    const dialog = await screen.findByRole("dialog");
    await user.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(rejected).toHaveLength(0);
    expect(screen.getByTestId("operation-check-op-rename")).toBeChecked();
  });
});

describe("accept all and the results", () => {
  it("applies every fresh awaiting operation; a failure is warned about and retryable", async () => {
    const user = userEvent.setup();
    failures = { "op-class": "target_changed: description changed since proposed" };
    renderPage();

    await acceptAllReady(user);
    await waitFor(() => expect(applied).toHaveLength(1));
    expect(applied[0]).toEqual({
      operation_ids: ["op-rename", "op-class"],
      amended_at: unamended(["op-rename", "op-class"]),
      force_stale: [],
      edits: {},
    });

    const results = await screen.findByTestId("proposal-apply-results");
    expect(within(results).getByTestId("apply-results-warning")).toHaveTextContent(
      "Applied 1 of 2. Seq 4 failed and stays failed: retry, or reject.",
    );
    const tiles = within(results).getByTestId("apply-results-tally");
    const tile = (color: string) =>
      tiles.querySelector(`.stat-tile--${color} .stat-tile__value`)?.textContent;
    // The proposal's tally: op-create was already applied.
    expect([tile("emerald"), tile("rose"), tile("amber"), tile("neutral")]).toEqual([
      "2",
      "1",
      "1",
      "0",
    ]);
    expect(screen.getByTestId("apply-result-op-class")).toHaveTextContent(
      "target_changed: description changed since proposed",
    );

    failures = {};
    await user.click(screen.getByTestId("apply-retry-op-class"));
    await waitFor(() => expect(applied).toHaveLength(2));
    expect(applied[1]).toEqual({
      operation_ids: ["op-class"],
      amended_at: unamended(["op-class"]),
      force_stale: [],
      edits: {},
    });
    // The retry joins the batch's outcomes instead of replacing them.
    expect(await screen.findByTestId("apply-results-ok")).toHaveTextContent("Applied 2 of 2.");
    expect(screen.getByTestId("apply-result-op-rename")).toHaveTextContent(
      "component_serves_service",
    );
  });

  it("rejects a failed operation from the results with a reason code", async () => {
    const user = userEvent.setup();
    failures = { "op-class": "target_changed: description changed since proposed" };
    renderPage();
    await acceptAllReady(user);
    await user.click(await screen.findByTestId("apply-reject-op-class"));

    await waitFor(() => expect(rejected).toHaveLength(1));
    expect(rejected[0]).toMatchObject({
      operation_ids: ["op-class"],
      reason_code: proposal.operations[3].stale ? "outdated" : "other",
    });
  });

  it("confirms rejecting all awaiting before rejecting every pending and failed operation", async () => {
    const user = userEvent.setup();
    renderPage();
    await rejectAllAwaiting(user);
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("Reject 3 selected?");
    expect(dialog).toHaveTextContent("A rejected operation can't be applied later.");
    await user.click(within(dialog).getByRole("button", { name: "Reject 3" }));
    await waitFor(() => expect(rejected).toHaveLength(1));
    expect(rejected[0]).toEqual({
      operation_ids: ["op-rename", "op-delete", "op-class"],
      note: null,
      reason_code: "other",
    });
  });

  it("stores the reject-all-awaiting reason with every rejected operation", async () => {
    const user = userEvent.setup();
    renderPage();
    await rejectAllAwaiting(user);
    const dialog = await screen.findByRole("dialog");
    await user.type(
      within(dialog).getByRole("textbox", { name: /Note/ }),
      "  superseded by the next export  ",
    );
    await user.click(within(dialog).getByRole("button", { name: "Reject 3" }));
    await waitFor(() => expect(rejected).toHaveLength(1));
    expect(rejected[0]).toEqual({
      operation_ids: ["op-rename", "op-delete", "op-class"],
      note: "superseded by the next export",
      reason_code: "other",
    });
  });

  it("offers the codes that fit updates and deletes, Out of date first for a stale one, and sends the one picked for every operation", async () => {
    const user = userEvent.setup();
    renderPage();
    await rejectAllAwaiting(user);
    const dialog = await screen.findByRole("dialog");
    const picker = within(dialog).getByTestId("reject-reason-picker");
    expect(picker).toHaveAttribute("role", "radiogroup");
    expect(
      within(picker)
        .getAllByRole("radio")
        .map((b) => b.textContent),
    ).toEqual(["Out of date", "Out of scope", "Wrong", "Keep as it is", "Other"]);
    expect(within(picker).getByRole("radio", { name: "Other" })).toBeChecked();

    await user.click(within(picker).getByRole("radio", { name: "Keep as it is" }));
    expect(within(picker).getByRole("radio", { name: "Keep as it is" })).toBeChecked();
    expect(within(picker).getByRole("radio", { name: "Keep as it is" })).toHaveClass(
      "reject-reason",
      "reject-reason--selected",
    );
    expect(within(picker).getByRole("radio", { name: "Other" })).not.toHaveClass(
      "reject-reason--selected",
    );
    await user.click(within(dialog).getByRole("button", { name: "Reject 3" }));
    await waitFor(() => expect(rejected).toHaveLength(1));
    expect(rejected[0]).toMatchObject({ reason_code: "keep_current" });
  });
});

describe("revert", () => {
  it("says what it undoes before reverting", async () => {
    const user = userEvent.setup();
    revertResponse = () => {
      proposal.status = "reverted";
      return HttpResponse.json({ events_reverted: 1, proposal });
    };
    renderPage();

    await user.click(await screen.findByTestId("proposal-revert"));
    expect(await screen.findByTestId("proposal-revert-message")).toHaveTextContent(
      "Undoes the 1 operation this proposal applied, in one transaction: 1 created removed. The 3 operations still awaiting a decision are rejected.",
    );
    await user.click(
      within(screen.getByRole("dialog")).getByRole("button", { name: "Revert proposal" }),
    );

    // Reverted: read-only.
    await waitFor(() =>
      expect(screen.getByTestId("proposal-status")).toHaveTextContent("reverted"),
    );
    expect(screen.queryByTestId("proposal-actions")).not.toBeInTheDocument();
    expect(screen.queryByTestId("review-bulk-select")).not.toBeInTheDocument();
    expect(screen.queryByTestId("operation-check-op-rename")).not.toBeInTheDocument();
  });

  it("shows the later edits a revert will overwrite before it reverts", async () => {
    const user = userEvent.setup();
    server.use(
      http.get("*/api/proposals/:id/revert/preview", () =>
        HttpResponse.json({
          overwritten: [
            {
              entity_id: "cls-1",
              entity_type: "class",
              label: "Service",
              field: "description",
              applied_value: "Runs a task",
              current_value: "Edited by hand",
            },
          ],
        }),
      ),
    );
    renderPage();

    await user.click(await screen.findByTestId("proposal-revert"));

    const preview = await screen.findByTestId("revert-preview");
    expect(preview).toHaveAttribute("role", "group");
    expect(preview).toHaveTextContent("Reverting overwrites 1 edit made since it was applied");
    const row = within(preview).getByTestId("revert-preview-row-cls-1-description");
    expect(row).toHaveClass("revert-preview__row");
    expect(row).toHaveTextContent("Service description");
    expect(row).toHaveTextContent("now Edited by hand");
    expect(row).toHaveTextContent("applied as Runs a task");
    // The revert is still the reviewer's call.
    expect(
      within(screen.getByRole("dialog")).getByRole("button", { name: "Revert proposal" }),
    ).toBeEnabled();
  });

  it("says nothing was edited when the preview is empty, and when it can't be checked", async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByTestId("proposal-revert"));
    expect(await screen.findByTestId("revert-preview-none")).toHaveTextContent(
      "No field this proposal updated has been edited since it was applied.",
    );
    await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Cancel" }));

    server.use(
      http.get("*/api/proposals/:id/revert/preview", () =>
        HttpResponse.json({ detail: "boom" }, { status: 500 }),
      ),
    );
    await user.click(screen.getByTestId("proposal-revert"));
    const warning = await screen.findByTestId("revert-preview-error");
    expect(warning).toHaveAttribute("role", "alert");
    expect(
      within(screen.getByRole("dialog")).getByRole("button", { name: "Revert proposal" }),
    ).toBeEnabled();
  });

  it("explains a refused (409) revert: nothing changed, what blocks it, what to do first", async () => {
    const user = userEvent.setup();
    revertResponse = () =>
      HttpResponse.json(
        {
          detail: {
            message:
              "Batch run proposal-1 can't be reverted: 1 entities outside it depend on entities it created",
            blocking: [{ kind: "individual", dependent_id: "ind-9", referenced_id: "prop-new" }],
          },
        },
        { status: 409 },
      );
    renderPage();

    await user.click(await screen.findByTestId("proposal-revert"));
    await user.click(
      within(await screen.findByRole("dialog")).getByRole("button", { name: "Revert proposal" }),
    );

    const conflict = await screen.findByTestId("revert-conflict");
    expect(within(conflict).getByTestId("revert-conflict-message")).toHaveTextContent(
      "Can't revert DR reflection plan: application layer. 1 entity made after it depends on what it created. Nothing was changed.",
    );
    const blockers = within(conflict).getByTestId("revert-conflict-blockers");
    expect(within(blockers).getByRole("link", { name: "ind-9" })).toHaveAttribute(
      "href",
      "/app/data/individuals/ind-9",
    );
    expect(blockers).toHaveTextContent("individual ind-9");
    expect(blockers).toHaveTextContent("service_uses_component prop-new");
    expect(conflict).toHaveTextContent("Remove or retype those first");
    // Still open: nothing was reverted.
    expect(screen.getByTestId("proposal-status")).toHaveTextContent("open");

    await user.click(within(conflict).getByTestId("revert-conflict-dismiss"));
    expect(screen.queryByTestId("revert-conflict")).not.toBeInTheDocument();
  });
});

describe("export decisions", () => {
  it("downloads the decisions file for a dr_spec proposal", async () => {
    const user = userEvent.setup();
    const decisions = [{ seq: 1, op_id: "op-rename", status: "pending", reason: null }];
    server.use(http.get("*/api/proposals/:id/decisions", () => HttpResponse.json(decisions)));
    renderPage();

    await user.click(await screen.findByTestId("proposal-export-decisions"));
    await waitFor(() =>
      expect(downloadJson).toHaveBeenCalledWith("dr-decisions-proposal.json", decisions),
    );
  });

  it("is not offered outside dr_spec", async () => {
    server.use(
      http.get("*/api/taxonomies/:id", () =>
        HttpResponse.json({ ...taxonomy, identifier: "house" }),
      ),
    );
    renderPage();
    await screen.findByTestId("review-bulk-select");
    await waitFor(() =>
      expect(screen.getByTestId("proposal-page")).toHaveTextContent("PROPOSAL · house"),
    );
    expect(screen.queryByTestId("proposal-export-decisions")).not.toBeInTheDocument();
  });
});
