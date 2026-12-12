/**
 * Fix the mapping rules a blocked change names, from review (#1865): the
 * server's suggested fixes as actions, each added to the same proposal at the
 * seq the server gives.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import type { Mapping, MappingChoices, MappingUse, SuggestedFix } from "@/api/services/mappings";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { BlockedChangeFixes, effectText, fixSeq } from "../BlockedChangeFixes";

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn() };
});

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const params = { source_class: "c-persona", target_class: "c-person" };

function fix(kind: string, extra: Partial<SuggestedFix> = {}, op = {}): SuggestedFix {
  return {
    kind,
    summary: `${kind} summary`,
    basis: null,
    replacement_id: null,
    effect: null,
    taxonomy_id: "tax-1",
    taxonomy_title: "Shop spec",
    in_this_proposal: true,
    operation: {
      seq: 1,
      op: kind === "delete_rule" ? "delete" : "update",
      kind: "mapping_rule",
      target_id: "r-1",
      fields: kind === "delete_rule" ? {} : { params: { ...params, source_class: "c-actor" } },
      rationale: `${kind} summary`,
      ...op,
    },
    ...extra,
  } as SuggestedFix;
}

function use(extra: Partial<MappingUse> = {}): MappingUse {
  return {
    mapping_id: "map-1",
    mapping_identifier: "c4",
    mapping_title: "DR spec as C4",
    owner_taxonomy_id: "tax-1",
    owner_taxonomy_title: "Shop spec",
    rule_id: "r-1",
    rule_kind: "element",
    rule_identifier: null,
    rule_position: 0,
    role: "source_class",
    side: "source",
    entity_kind: "class",
    entity_id: "c-persona",
    detail: null,
    fixed_by_seq: null,
    suggested_fixes: [
      fix("retarget_rule", {
        basis: "parent",
        replacement_id: "c-actor",
        effect: {
          matches: "individuals",
          count: 2,
          sample: [
            { id: "i-1", title: "Ada" },
            { id: "i-2", title: "Bo" },
          ],
          names_new: false,
        },
      }),
      fix(
        "retarget_rule",
        { basis: "successor", replacement_id: "$role" },
        { fields: { params: { ...params, source_class: "$role" } } },
      ),
      fix("delete_rule"),
    ],
    ...extra,
  };
}

const remove = createProposedOperation({
  id: "op-del",
  seq: 2,
  op: "delete",
  kind: "class",
  target_id: "c-persona",
});
const create = createProposedOperation({
  id: "op-role",
  seq: 0,
  op: "create",
  kind: "class",
  ref: "role",
  fields: { title: "Role" },
});

const choices: MappingChoices = {
  mapping_id: "map-1",
  source: {
    taxonomy_id: "tax-1",
    classes: [
      {
        id: "c-actor",
        title: "Actor",
        identifier: "actor",
        owner_id: null,
        owner_title: null,
        allowed_values: [],
      },
    ],
    predicates: [],
    relationship_types: [],
    attributes: [],
  },
  target: {
    taxonomy_id: "tax-c4",
    classes: [],
    predicates: [],
    relationship_types: [],
    attributes: [],
  },
};

const mapping: Mapping = {
  id: "map-1",
  identifier: "c4",
  title: "DR spec as C4",
  description: null,
  source_taxonomy: { id: "tax-1", identifier: "shop_spec", title: "Shop spec" },
  target_taxonomy: { id: "tax-c4", identifier: "c4", title: "C4" },
  rule_count: 1,
  last_modified: "2026-11-30T12:00:00Z",
  created_at: "2026-11-28T12:00:00Z",
  settings: {},
  settings_references: [],
  rules: [
    {
      id: "r-1",
      kind: "element",
      position: 0,
      identifier: null,
      description: null,
      params,
      curation: null,
      references: [],
      last_modified: "2026-11-30T12:00:00Z",
    },
  ],
};

/** The open proposals on another taxonomy a rule fix can join (#1866). */
function serveOpenThere(titles: string[]) {
  const items = titles.map((title, i) =>
    createChangeProposal({ id: `open-${i}`, title, status: "open", operations: [] }),
  );
  server.use(
    http.get("*/api/proposals", () =>
      HttpResponse.json({ items, total: items.length, limit: 50, offset: 0 }),
    ),
  );
}

function serve(openThere: string[] = []) {
  const sent: { amend: unknown[] } = { amend: [] };
  serveOpenThere(openThere);
  server.use(
    http.get("*/api/mappings/:id/choices", () => HttpResponse.json(choices)),
    http.get("*/api/mappings/:id", () => HttpResponse.json(mapping)),
    http.post("*/api/proposals/:id/amend", async ({ request }) => {
      sent.amend.push(await request.json());
      return HttpResponse.json(createChangeProposal({ id: "prop-1", status: "open" }));
    }),
  );
  return sent;
}

function renderFixes(uses: MappingUse[], proposalId: string | null = "prop-1") {
  const operation = { ...remove, mapping_in_use: { uses, order: [] } };
  return render(
    <BlockedChangeFixes
      operation={operation}
      proposalId={proposalId ?? undefined}
      taxonomyId="tax-1"
      operations={[create, operation]}
    />,
  );
}

describe("BlockedChangeFixes", () => {
  it("offers each retarget with its basis and effect, Remove rule and Edit rule, none picked", async () => {
    serve();
    renderFixes([use()]);
    expect(screen.getByTestId("review-blocked-fixes")).toBeInTheDocument();
    expect(screen.getByRole("list", { name: "Mapping rules that name it" })).toBeInTheDocument();
    // Named once the mapping's choices are read
    await waitFor(() =>
      expect(screen.getByTestId("review-blocked-fix-0-retarget-0")).toHaveTextContent(
        "Point at Actor",
      ),
    );
    expect(screen.getByTestId("review-blocked-fix-0-retarget-0-why")).toHaveTextContent(
      "The parent class. Would then match 2 individuals: Ada, Bo",
    );
    // A successor this proposal creates is named by its create's title
    expect(screen.getByTestId("review-blocked-fix-0-retarget-1")).toHaveTextContent(
      "Point at Role",
    );
    expect(screen.getByTestId("review-blocked-fix-0-remove")).toHaveTextContent("Remove rule");
    expect(screen.getByTestId("review-blocked-fix-0-edit")).toHaveTextContent("Edit rule");
    // Nothing is chosen until the reviewer clicks
    expect(screen.queryByRole("button", { pressed: true })).not.toBeInTheDocument();
  });

  it("adds Remove rule to this proposal at the seq the server gives", async () => {
    const sent = serve();
    const user = userEvent.setup();
    renderFixes([use()]);
    await user.click(screen.getByTestId("review-blocked-fix-0-remove"));
    await waitFor(() => expect(sent.amend).toHaveLength(1));
    expect(sent.amend[0]).toEqual({
      add: [
        {
          seq: 1,
          op: "delete",
          kind: "mapping_rule",
          target_id: "r-1",
          fields: {},
          rationale: "delete_rule summary",
        },
      ],
    });
  });

  it("adds a retarget as the server wrote it", async () => {
    const sent = serve();
    const user = userEvent.setup();
    renderFixes([use()]);
    await user.click(await screen.findByTestId("review-blocked-fix-0-retarget-0"));
    await waitFor(() => expect(sent.amend).toHaveLength(1));
    const added = (sent.amend[0] as { add: Array<Record<string, unknown>> }).add[0];
    expect(added).toMatchObject({
      seq: 1,
      op: "update",
      fields: { params: { source_class: "c-actor" } },
    });
  });

  it("opens the rule editor on this proposal, from the rule as it is, at the fix's seq", async () => {
    const sent = serve();
    const user = userEvent.setup();
    renderFixes([use()]);
    await user.click(screen.getByTestId("review-blocked-fix-0-edit"));
    const drawer = await screen.findByTestId("propose-mapping-change-form");
    expect(within(drawer).getByTestId("propose-mapping-change-target")).toHaveTextContent(
      "operation #1",
    );
    expect(within(drawer).queryByTestId("propose-mapping-change-proposal")).not.toBeInTheDocument();
    await user.click(within(drawer).getByTestId("propose-mapping-change-submit"));
    await waitFor(() => expect(sent.amend).toHaveLength(1));
    expect(sent.amend[0]).toMatchObject({
      add: [
        { seq: 1, op: "update", kind: "mapping_rule", target_id: "r-1", fields: { params: {} } },
      ],
    });
    // The rule's own params: no suggested fix is picked for the reviewer
    const added = (sent.amend[0] as { add: Array<{ fields: { params: object } }> }).add[0];
    expect(added.fields.params).toEqual(params);
  });

  it("says why the server refused a fix, and keeps the actions", async () => {
    serve();
    server.use(
      http.post("*/api/proposals/:id/amend", () =>
        HttpResponse.json({ detail: "seq 1 is taken in this proposal" }, { status: 409 }),
      ),
    );
    const user = userEvent.setup();
    renderFixes([use()]);
    await user.click(screen.getByTestId("review-blocked-fix-0-remove"));
    expect(await screen.findByTestId("review-blocked-fixes-error")).toHaveTextContent(
      "seq 1 is taken in this proposal",
    );
    expect(screen.getByTestId("review-blocked-fix-0-remove")).toBeEnabled();
  });

  it("names each settings fix by what it does, and ties every action to its rule", async () => {
    serve();
    renderFixes([
      use({
        rule_id: null,
        rule_kind: null,
        role: "merge_by_name",
        suggested_fixes: [
          fix("edit_settings", { replacement_id: "c-actor" }, { target_id: "map-1" }),
          fix("edit_settings", {}, { target_id: "map-1" }),
        ],
      }),
    ]);
    await waitFor(() =>
      expect(screen.getByTestId("review-blocked-fix-0-edit_settings-0")).toHaveTextContent(
        "Name Actor instead",
      ),
    );
    expect(screen.getByTestId("review-blocked-fix-0-edit_settings-1")).toHaveTextContent(
      "Leave it out",
    );
    expect(screen.getByTestId("review-blocked-fix-0-edit")).toHaveTextContent("Edit settings");
    // Screen readers hear which rule an action belongs to
    const rule = screen
      .getByTestId("review-blocked-fix-0")
      .querySelector(".review-blocked-fix__rule");
    expect(screen.getByTestId("review-blocked-fix-0-edit")).toHaveAttribute(
      "aria-describedby",
      rule?.id,
    );
  });

  it("describes a retarget by its rule and why", async () => {
    serve();
    renderFixes([use()]);
    const button = await screen.findByTestId("review-blocked-fix-0-retarget-0");
    expect(button).toHaveAccessibleDescription(/element rule.*The parent class/);
  });

  it("says when an open proposal has no fix to offer", () => {
    serve();
    renderFixes([use({ rule_id: null, role: "merge_by_name", suggested_fixes: [] })]);
    expect(screen.getByTestId("review-blocked-fix-0-none")).toBeInTheDocument();
    expect(screen.queryByTestId("review-blocked-fix-0-closed")).not.toBeInTheDocument();
  });

  it("shows a fixed use's seq and no actions", () => {
    serve();
    renderFixes([use({ fixed_by_seq: 1, suggested_fixes: [] })]);
    expect(screen.getByTestId("review-blocked-fix-0-fixed")).toHaveTextContent(
      "Fixed by operation #1",
    );
    expect(screen.queryByTestId("review-blocked-fix-0-remove")).not.toBeInTheDocument();
  });

  it("names the taxonomy that owns a rule on another taxonomy, with links", () => {
    serve();
    renderFixes([
      use({
        owner_taxonomy_id: "tax-c4",
        owner_taxonomy_title: "C4",
        suggested_fixes: [fix("delete_rule", { in_this_proposal: false })],
      }),
    ]);
    expect(screen.getByTestId("review-blocked-fix-0-elsewhere")).toHaveTextContent(
      "This rule belongs to C4",
    );
    // #1869: the owning taxonomy and the rule are links
    const owner = screen.getByTestId("review-blocked-fix-0-owner-taxonomy");
    expect(owner).toHaveTextContent("C4");
    expect(owner).toHaveAttribute("href", "/app/schema/taxonomies/tax-c4");
    expect(screen.getByTestId("review-blocked-fix-0-mapping")).toHaveAttribute(
      "href",
      "/app/schema/mappings/map-1?rule=r-1",
    );
    // Its fixes are not added to this proposal: no Edit rule here
    expect(screen.queryByTestId("review-blocked-fix-0-remove")).not.toBeInTheDocument();
    expect(screen.queryByTestId("review-blocked-fix-0-edit")).not.toBeInTheDocument();
  });

  it("starts a proposal on the owning taxonomy with the chosen fix (#1866)", async () => {
    serve();
    const sent: unknown[] = [];
    server.use(
      http.post("*/api/proposals/rule-fixes", async ({ request }) => {
        sent.push(await request.json());
        return HttpResponse.json({
          created: true,
          proposal: createChangeProposal({ id: "prop-c4", title: "Fix mapping rules" }),
        });
      }),
    );
    const user = userEvent.setup();
    renderFixes([
      use({
        owner_taxonomy_id: "tax-c4",
        owner_taxonomy_title: "C4",
        suggested_fixes: [
          fix(
            "delete_rule",
            { in_this_proposal: false, taxonomy_id: "tax-c4", taxonomy_title: "C4" },
            { seq: undefined },
          ),
        ],
      }),
    ]);
    const group = screen.getByRole("group", { name: "Start a proposal on C4" });
    expect(group).toHaveAttribute("data-testid", "review-blocked-fix-0-start");
    expect(group).toHaveClass("review-blocked-fix__elsewhere");
    await user.click(await within(group).findByText("Remove rule", { selector: "button:enabled" }));
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0]).toEqual({
      taxonomy_id: "tax-c4",
      operations: [
        expect.objectContaining({ op: "delete", kind: "mapping_rule", target_id: "r-1" }),
      ],
      blocked_proposal_id: "prop-1",
      blocked_change: null,
      // None open when read: the server starts one (or joins one opened since)
      into_proposal_id: null,
      new_proposal: false,
    });
    const started = await screen.findByTestId("review-blocked-fixes-started");
    expect(started).toHaveTextContent("Started proposal Fix mapping rules");
    expect(screen.getByTestId("review-blocked-fixes-started-proposal")).toHaveAttribute(
      "href",
      "/app/proposals/prop-c4",
    );
  });

  it("asks which open proposal the fix joins when there are several (#1866)", async () => {
    serve(["C4 cleanup", "C4 naming"]);
    const sent: Array<Record<string, unknown>> = [];
    server.use(
      http.post("*/api/proposals/rule-fixes", async ({ request }) => {
        sent.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json({
          created: false,
          proposal: createChangeProposal({ id: "open-1", title: "C4 naming" }),
        });
      }),
    );
    const user = userEvent.setup();
    renderFixes([
      use({
        owner_taxonomy_id: "tax-c4",
        owner_taxonomy_title: "C4",
        suggested_fixes: [fix("delete_rule", { in_this_proposal: false }, { seq: undefined })],
      }),
    ]);
    const choose = await screen.findByTestId("review-blocked-fix-0-start-choose");
    expect(choose).toHaveTextContent("C4 has 2 open proposals. Choose the one the fix joins");
    const remove = screen.getByTestId("review-blocked-fix-0-start-remove");
    // Nothing is picked for the user: no fix until a proposal is chosen
    expect(remove).toBeDisabled();
    expect(
      within(choose)
        .getAllByRole("radio")
        .map((r) => r.closest("label")?.textContent),
    ).toEqual(["C4 cleanup", "C4 naming", "A new proposal"]);
    await user.click(screen.getByRole("radio", { name: "C4 naming" }));
    expect(remove).toBeEnabled();
    await user.click(remove);
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0]).toMatchObject({ into_proposal_id: "open-1", new_proposal: false });

    await user.click(screen.getByTestId("review-blocked-fix-0-start-choose-new"));
    await user.click(remove);
    await waitFor(() => expect(sent).toHaveLength(2));
    expect(sent[1]).toMatchObject({ into_proposal_id: null, new_proposal: true });
  });

  it("offers no fix when the open proposals there can't be read (#1866)", async () => {
    serve();
    server.use(http.get("*/api/proposals", () => new HttpResponse(null, { status: 500 })));
    renderFixes([
      use({
        owner_taxonomy_id: "tax-c4",
        owner_taxonomy_title: "C4",
        suggested_fixes: [fix("delete_rule", { in_this_proposal: false }, { seq: undefined })],
      }),
    ]);
    expect(await screen.findByTestId("review-blocked-fix-0-start-unknown")).toHaveTextContent(
      "Couldn't read the open proposals on C4",
    );
    expect(screen.getByTestId("review-blocked-fix-0-start-remove")).toBeDisabled();
  });

  it("names the proposal on the owning taxonomy that must land first, with its state", () => {
    serve();
    renderFixes([
      use({
        owner_taxonomy_id: "tax-c4",
        owner_taxonomy_title: "C4",
        suggested_fixes: [],
        fixed_elsewhere: {
          proposal_id: "prop-c4",
          proposal_title: "Unmap Persona",
          proposal_status: "open",
          seq: 3,
          operation_status: "pending",
        },
      }),
    ]);
    const waiting = screen.getByTestId("review-blocked-fix-0-waiting");
    expect(waiting).toHaveClass("review-blocked-fix__waiting");
    expect(waiting).toHaveAttribute("data-state", "pending");
    expect(waiting).toHaveTextContent(
      "Must land first: Unmap Persona on C4 (open; its fix, operation #3, is pending)",
    );
    expect(screen.getByTestId("review-blocked-fix-0-waiting-proposal")).toHaveAttribute(
      "href",
      "/app/proposals/prop-c4",
    );
    expect(screen.queryByTestId("review-blocked-fix-0-start")).not.toBeInTheDocument();
  });

  it("links a settings use on another taxonomy to the mapping's settings", () => {
    serve();
    renderFixes([
      use({
        owner_taxonomy_id: "tax-c4",
        owner_taxonomy_title: "C4",
        rule_id: null,
        rule_kind: null,
        role: "settings.merge_by_name",
        suggested_fixes: [],
      }),
    ]);
    const link = screen.getByTestId("review-blocked-fix-0-mapping");
    expect(link).toHaveTextContent("Open the settings");
    expect(link).toHaveAttribute("href", "/app/schema/mappings/map-1?rule=settings");
  });

  it("offers no action on a proposal that is not open", () => {
    serve();
    renderFixes([use()], null);
    expect(screen.getByTestId("review-blocked-fix-0-closed")).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});

describe("effectText and fixSeq", () => {
  it("say one match in the singular, and note a name the proposal creates", () => {
    expect(
      effectText(
        fix("retarget_rule", {
          effect: { matches: "relationships", count: 1, sample: [], names_new: true },
        }),
      ),
    ).toBe(
      "Would then match 1 relationship (it names something this proposal creates, which has no data yet)",
    );
    expect(fixSeq([fix("delete_rule", { in_this_proposal: false }, { seq: undefined })])).toBe(
      undefined,
    );
    expect(fixSeq([fix("delete_rule")])).toBe(1);
  });
});

describe("BlockedChangeFixes holding fixes for a delete not yet proposed (#1870)", () => {
  function renderDraft(uses: MappingUse[]) {
    const held: unknown[] = [];
    const undone: number[] = [];
    const operation = { ...remove, mapping_in_use: { uses, order: [] } };
    render(
      <BlockedChangeFixes
        operation={operation}
        taxonomyId="tax-1"
        operations={[create, operation]}
        onDraft={(o) => held.push(o)}
        onUndo={(seq) => undone.push(seq)}
      />,
    );
    return { held, undone };
  }

  it("hands a chosen fix to the caller instead of amending a proposal", async () => {
    const sent = serve();
    const user = userEvent.setup();
    const { held } = renderDraft([use()]);
    await user.click(screen.getByTestId("review-blocked-fix-0-remove"));
    expect(held).toEqual([expect.objectContaining({ seq: 1, kind: "mapping_rule", op: "delete" })]);
    expect(sent.amend).toHaveLength(0);
  });

  it("hands the rule editor's change to the caller at the fix's seq", async () => {
    const sent = serve();
    const user = userEvent.setup();
    const { held } = renderDraft([use()]);
    await user.click(screen.getByTestId("review-blocked-fix-0-edit"));
    const drawer = await screen.findByTestId("propose-mapping-change-form");
    expect(within(drawer).getByTestId("propose-mapping-change-target")).toHaveTextContent(
      "Goes into the delete's proposal",
    );
    await user.click(within(drawer).getByTestId("propose-mapping-change-submit"));
    await waitFor(() =>
      expect(held).toEqual([
        expect.objectContaining({ seq: 1, kind: "mapping_rule", op: "update" }),
      ]),
    );
    expect(sent.amend).toHaveLength(0);
    await waitFor(() =>
      expect(screen.queryByTestId("propose-mapping-change-form")).not.toBeInTheDocument(),
    );
  });

  it("names the delete not yet proposed when it starts a proposal on another taxonomy", async () => {
    serve(["C4 cleanup"]);
    const sent: Array<Record<string, unknown>> = [];
    server.use(
      http.post("*/api/proposals/rule-fixes", async ({ request }) => {
        sent.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json({
          created: false,
          proposal: createChangeProposal({ id: "prop-c4", title: "C4 cleanup" }),
        });
      }),
    );
    const user = userEvent.setup();
    const operation = {
      ...remove,
      mapping_in_use: {
        uses: [
          use({
            owner_taxonomy_id: "tax-c4",
            owner_taxonomy_title: "C4",
            suggested_fixes: [fix("delete_rule", { in_this_proposal: false }, { seq: undefined })],
          }),
        ],
        order: [],
      },
    };
    render(
      <BlockedChangeFixes
        operation={operation}
        taxonomyId="tax-1"
        operations={[operation]}
        onDraft={() => {}}
        blockedChange="the delete of class Persona, not yet proposed"
      />,
    );
    // The one open proposal there is named, and the fix joins it
    expect(await screen.findByTestId("review-blocked-fix-0-start-into")).toHaveTextContent(
      "Add one of these fixes to C4 cleanup, the open proposal on C4:",
    );
    await user.click(screen.getByTestId("review-blocked-fix-0-start-remove"));
    await waitFor(() => expect(sent).toHaveLength(1));
    expect(sent[0].into_proposal_id).toBe("open-0");
    expect(sent[0].new_proposal).toBe(false);
    expect(sent[0].blocked_proposal_id).toBeNull();
    expect(sent[0].blocked_change).toBe("the delete of class Persona, not yet proposed");
    expect(await screen.findByTestId("review-blocked-fixes-started")).toHaveTextContent(
      "Added the fix to proposal C4 cleanup",
    );
  });

  it("lets a held fix be taken back", async () => {
    serve();
    const user = userEvent.setup();
    const { undone } = renderDraft([use({ fixed_by_seq: 0, suggested_fixes: [] })]);
    expect(screen.getByTestId("review-blocked-fix-0-fixed")).toHaveTextContent(
      "Fixed by a change this proposal will make first.",
    );
    await user.click(screen.getByTestId("review-blocked-fix-0-undo"));
    expect(undone).toEqual([0]);
  });
});
