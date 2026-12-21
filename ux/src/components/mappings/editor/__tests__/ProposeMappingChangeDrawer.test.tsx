/**
 * Propose a change to a mapping rule or its settings (#1874): the rule editor
 * per kind, and the drawer that adds the operation to an open proposal on the
 * source taxonomy or starts one. The warning when the proposal already changes
 * the rule (#1934), and a proposal picked for a rule at risk (#1868).
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import type { Mapping, MappingChoices, MappingRule } from "@/api/services/mappings";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { RuleEditor } from "../RuleEditor";
import {
  ProposeMappingChangeDrawer,
  draftOperation,
  type MappingChangeDraft,
} from "../ProposeMappingChangeDrawer";

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn() };
});

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const choice = (id: string, title: string, extra = {}) => ({
  id,
  title,
  identifier: title.toLowerCase(),
  owner_id: null,
  owner_title: null,
  allowed_values: [],
  ...extra,
});

const choices: MappingChoices = {
  mapping_id: "map-1",
  source: {
    taxonomy_id: "tax-1",
    classes: [choice("c-actor", "Actor"), choice("c-persona", "Persona")],
    predicates: [choice("p-calls", "calls")],
    relationship_types: [],
    attributes: [
      choice("a-type", "Actor type", {
        owner_id: "c-actor",
        owner_title: "Actor",
        allowed_values: ["human", "system"],
      }),
    ],
  },
  target: {
    taxonomy_id: "tax-c4",
    classes: [choice("c-person", "Person"), choice("c-system", "SoftwareSystem")],
    predicates: [choice("p-uses", "uses")],
    relationship_types: [],
    attributes: [],
  },
};

const rule: MappingRule = {
  id: "r-1",
  kind: "element",
  position: 0,
  identifier: "human-actor",
  description: null,
  params: { source_class: "c-actor", target_class: "c-person" },
  curation: null,
  references: [],
  last_modified: "2026-11-30T12:00:00Z",
};

const mapping: Mapping = {
  id: "map-1",
  identifier: "c4",
  title: "DR spec as C4",
  description: null,
  source_taxonomy: { id: "tax-1", identifier: "shop_spec", title: "Documentation Robotics" },
  target_taxonomy: { id: "tax-c4", identifier: "c4", title: "C4" },
  rule_count: 1,
  last_modified: "2026-11-30T12:00:00Z",
  created_at: "2026-11-28T12:00:00Z",
  settings: {},
  settings_references: [],
  rules: [rule],
};

const existing = createChangeProposal({
  id: "prop-1",
  taxonomy_id: "tax-1",
  title: "Tidy the C4 mapping",
  status: "open",
  operations: [createProposedOperation({ id: "op-1", seq: 3 })],
});

/** An open proposal that already changes rule r-1 (operation #2) and deletes class Actor (#3). */
const changesTheRule = createChangeProposal({
  id: "prop-2",
  taxonomy_id: "tax-1",
  title: "Retire actors",
  status: "open",
  operations: [
    createProposedOperation({
      id: "op-rule",
      seq: 2,
      op: "update",
      kind: "mapping_rule",
      target_id: "r-1",
      fields: { params: { source_class: "c-persona", target_class: "c-person" } },
      rationale: "Personas are people",
    }),
    createProposedOperation({
      id: "op-del",
      seq: 3,
      op: "delete",
      kind: "class",
      target_id: "c-actor",
    }),
  ],
});

function serve({ open = [existing], proposal = existing } = {}) {
  const sent: { amend?: unknown; create?: unknown; listed?: URLSearchParams } = {};
  server.use(
    http.get("*/api/mappings/:id/choices", () => HttpResponse.json(choices)),
    http.get("*/api/proposals", ({ request }) => {
      sent.listed = new URL(request.url).searchParams;
      return HttpResponse.json({ items: open, total: open.length });
    }),
    http.get("*/api/proposals/:id", () => HttpResponse.json(proposal)),
    http.post("*/api/proposals/:id/amend", async ({ request }) => {
      sent.amend = await request.json();
      const added = createProposedOperation({ id: "op-new", seq: 4, status: "pending" });
      return HttpResponse.json({ ...proposal, operations: [...proposal.operations, added] });
    }),
    http.post("*/api/proposals", async ({ request }) => {
      sent.create = await request.json();
      const added = createProposedOperation({ id: "op-first", seq: 1, status: "pending" });
      return HttpResponse.json(
        createChangeProposal({ id: "prop-new", title: "Fix mapping c4", operations: [added] }),
        { status: 201 },
      );
    }),
  );
  return sent;
}

function Editor({
  kind,
  start = {},
}: {
  kind: "element" | "placement" | "settings";
  start?: object;
}) {
  const [value, setValue] = useState<Record<string, unknown>>(start as Record<string, unknown>);
  return (
    <>
      <RuleEditor kind={kind} value={value} onChange={setValue} choices={choices} />
      <output aria-label="Edited value">{JSON.stringify(value)}</output>
    </>
  );
}

describe("RuleEditor", () => {
  it("shows the fields of the rule's kind", () => {
    render(<Editor kind="element" start={rule.params} />);
    const editor = screen.getByTestId("rule-editor");
    expect(editor).toHaveAttribute("data-kind", "element");
    expect(within(editor).getByText("Source class")).toBeInTheDocument();
    expect(within(editor).getByText("Target class")).toBeInTheDocument();
    expect(within(editor).getByText("Only when")).toBeInTheDocument();
    expect(screen.getByTestId("rule-editor-source_class-picked")).toHaveTextContent("Actor");
  });

  it("asks a placement rule for its relationship type, host end and instance class", async () => {
    const user = userEvent.setup();
    render(<Editor kind="placement" start={{ relationship_type: "r-gone", host: "source" }} />);
    const editor = screen.getByTestId("rule-editor");
    expect(editor).toHaveAttribute("data-kind", "placement");
    expect(within(editor).getByText("Source relationship type")).toBeInTheDocument();
    expect(within(editor).getByText("Host is the")).toBeInTheDocument();
    expect(within(editor).getByText("Instance class")).toBeInTheDocument();
    // The instance class is a class of the target taxonomy.
    const instance = screen.getByTestId("rule-editor-target_class");
    await user.type(within(instance).getByRole("combobox"), "Pers");
    expect(screen.queryByText("Persona")).not.toBeInTheDocument();
    await user.click(await screen.findByText("Person"));
    expect(screen.getByRole("status", { name: "Edited value" })).toHaveTextContent(
      '"target_class":"c-person"',
    );
  });

  it("picks an entity from the right side of the mapping", async () => {
    const user = userEvent.setup();
    render(<Editor kind="element" start={{ source_class: "c-actor" }} />);
    const target = screen.getByTestId("rule-editor-target_class");
    await user.type(within(target).getByRole("combobox"), "Pers");
    // Only the target taxonomy's classes are offered: not the source's Persona.
    expect(screen.queryByText("Persona")).not.toBeInTheDocument();
    await user.click(await screen.findByText("Person"));
    expect(screen.getByRole("status", { name: "Edited value" })).toHaveTextContent(
      '"target_class":"c-person"',
    );
  });

  it("marks a picked id the side doesn't offer", () => {
    render(<Editor kind="element" start={{ source_class: "c-gone", target_class: "c-person" }} />);
    const gone = screen.getByTestId("rule-editor-source_class-picked");
    expect(gone).toHaveTextContent("c-gone");
    expect(gone).toHaveAttribute("title", "Not on this side of the mapping");
  });

  it("edits the settings' fold depth", async () => {
    const user = userEvent.setup();
    render(<Editor kind="settings" />);
    await user.type(screen.getByTestId("rule-editor-fold_depth"), "3");
    expect(screen.getByRole("status", { name: "Edited value" })).toHaveTextContent(
      '{"fold_depth":3}',
    );
  });
});

describe("draftOperation", () => {
  it("updates a rule's params, deletes a rule, or replaces the settings", () => {
    expect(draftOperation(mapping, { rule, op: "update" }, { a: 1 }, " why ")).toEqual({
      op: "update",
      kind: "mapping_rule",
      target_id: "r-1",
      fields: { params: { a: 1 } },
      rationale: "why",
    });
    expect(draftOperation(mapping, { rule, op: "delete" }, {}, "")).toMatchObject({
      op: "delete",
      kind: "mapping_rule",
      target_id: "r-1",
      rationale: null,
    });
    expect(draftOperation(mapping, { op: "delete" }, { fold_depth: 2 }, "")).toMatchObject({
      op: "update",
      kind: "mapping",
      target_id: "map-1",
      fields: { settings: {} },
    });
  });
});

/** Pick the open proposal to add to: a new one is the default. */
async function pickOpenProposal(user: ReturnType<typeof userEvent.setup>) {
  const select = screen.getByTestId("propose-mapping-change-proposal");
  await waitFor(() => expect(within(select).getAllByRole("option")).toHaveLength(2));
  await user.selectOptions(select, "prop-1");
  expect(screen.getByTestId("propose-mapping-change-submit")).toHaveTextContent(
    "Add to the proposal",
  );
}

function renderDrawer(draft: MappingChangeDraft) {
  const onClose = vi.fn();
  render(<ProposeMappingChangeDrawer mapping={mapping} draft={draft} onClose={onClose} />);
  return onClose;
}

describe("ProposeMappingChangeDrawer", () => {
  it("warns when the proposal already changes the rule, and edits that change instead", async () => {
    const user = userEvent.setup();
    const sent = serve({ open: [changesTheRule], proposal: changesTheRule });
    renderDrawer({ rule, op: "update", value: { ...rule.params, target_class: "c-system" } });

    const select = screen.getByTestId("propose-mapping-change-proposal");
    await waitFor(() => expect(within(select).getAllByRole("option")).toHaveLength(2));
    await user.selectOptions(select, "prop-2");

    const warning = await screen.findByTestId("propose-mapping-change-existing");
    expect(warning).toHaveTextContent("This proposal already changes this rule: operation #2");
    expect(within(warning).getByTestId("propose-mapping-change-existing-line")).toHaveTextContent(
      "Persona",
    );
    // Held until the person chooses
    expect(screen.getByTestId("propose-mapping-change-submit")).toBeDisabled();

    await user.click(screen.getByTestId("propose-mapping-change-edit-existing"));
    expect(screen.queryByTestId("propose-mapping-change-existing")).not.toBeInTheDocument();
    expect(screen.getByTestId("propose-mapping-change-replacing")).toHaveTextContent(
      "Editing operation #2",
    );
    // The editor starts from what that operation proposes
    expect(screen.getByTestId("propose-mapping-change-after")).toHaveTextContent("Persona");
    expect(screen.getByTestId("propose-mapping-change-rationale")).toHaveValue(
      "Personas are people",
    );
    const submit = screen.getByTestId("propose-mapping-change-submit");
    expect(submit).toHaveTextContent("Replace operation #2");
    await user.click(submit);

    expect(await screen.findByTestId("propose-mapping-change-done")).toHaveTextContent(
      "Edited operation #2 of Retire actors",
    );
    expect(sent.amend).toEqual({
      replace: [
        {
          seq: 2,
          op: "update",
          kind: "mapping_rule",
          target_id: "r-1",
          fields: { params: { source_class: "c-persona", target_class: "c-person" } },
          rationale: "Personas are people",
        },
      ],
    });
  });

  it("picks another proposal from the warning", async () => {
    const user = userEvent.setup();
    serve({ open: [changesTheRule], proposal: changesTheRule });
    renderDrawer({ rule, op: "delete" });

    const select = screen.getByTestId("propose-mapping-change-proposal");
    await waitFor(() => expect(within(select).getAllByRole("option")).toHaveLength(2));
    await user.selectOptions(select, "prop-2");
    await screen.findByTestId("propose-mapping-change-existing");

    await user.click(screen.getByTestId("propose-mapping-change-pick-another"));
    expect(screen.queryByTestId("propose-mapping-change-existing")).not.toBeInTheDocument();
    expect(select).toHaveValue("__new__");
    expect(screen.getByTestId("propose-mapping-change-submit")).toBeEnabled();
  });

  it("adds a fix to the proposal that puts the rule at risk, ahead of its delete", async () => {
    const user = userEvent.setup();
    const atRisk = createChangeProposal({
      id: "prop-3",
      taxonomy_id: "tax-1",
      title: "Drop Actor",
      status: "open",
      source: "mcp",
      operations: [
        createProposedOperation({ id: "op-a", seq: 1, kind: "class", target_id: "c-x" }),
        createProposedOperation({
          id: "op-b",
          seq: 3,
          op: "delete",
          kind: "class",
          target_id: "c-actor",
        }),
      ],
    });
    const sent = serve({ open: [], proposal: atRisk });
    renderDrawer({
      rule,
      op: "delete",
      proposal: { id: "prop-3", title: "Drop Actor" },
      before: 3,
    });

    // Picked for the person, though it isn't one of the people's own
    const select = screen.getByTestId("propose-mapping-change-proposal");
    expect(select).toHaveValue("prop-3");
    expect(within(select).getByRole("option", { name: "Add to: Drop Actor" })).toBeInTheDocument();
    await waitFor(() => expect(screen.getByTestId("propose-mapping-change-submit")).toBeEnabled());
    await user.click(screen.getByTestId("propose-mapping-change-submit"));

    await screen.findByTestId("propose-mapping-change-done");
    expect(sent.amend).toMatchObject({
      add: [{ seq: 2, op: "delete", kind: "mapping_rule", target_id: "r-1" }],
    });
  });

  it("adds the change to an open proposal, with the next seq", async () => {
    const user = userEvent.setup();
    const sent = serve();
    renderDrawer({ rule, op: "update", value: { ...rule.params, target_class: "c-system" } });

    // The after line names what the choices name, once they load.
    await waitFor(() =>
      expect(screen.getByTestId("propose-mapping-change-after")).toHaveTextContent(
        "SoftwareSystem",
      ),
    );
    // A new proposal unless the person picks an open one.
    expect(screen.getByTestId("propose-mapping-change-submit")).toHaveTextContent(
      "Start the proposal",
    );
    await pickOpenProposal(user);
    expect(sent.listed?.get("source")).toBe("user");
    await user.type(screen.getByTestId("propose-mapping-change-rationale"), "Systems, not people");
    await user.click(screen.getByTestId("propose-mapping-change-submit"));

    expect(await screen.findByTestId("propose-mapping-change-done")).toHaveTextContent(
      "operation #4 of Tidy the C4 mapping",
    );
    expect(sent.amend).toEqual({
      add: [
        {
          seq: 4,
          op: "update",
          kind: "mapping_rule",
          target_id: "r-1",
          fields: { params: { source_class: "c-actor", target_class: "c-system" } },
          rationale: "Systems, not people",
        },
      ],
    });
  });

  it("starts a proposal on the source taxonomy when none is open", async () => {
    const user = userEvent.setup();
    const sent = serve({ open: [] });
    renderDrawer({ rule, op: "delete" });

    expect(await screen.findByTestId("propose-mapping-change-delete")).toBeInTheDocument();
    expect(screen.queryByTestId("rule-editor")).not.toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByTestId("propose-mapping-change-submit")).toHaveTextContent(
        "Start the proposal",
      ),
    );
    await user.click(screen.getByTestId("propose-mapping-change-submit"));

    expect(await screen.findByTestId("propose-mapping-change-done")).toBeInTheDocument();
    expect(sent.create).toMatchObject({
      taxonomy_id: "tax-1",
      title: "Fix mapping c4",
      operations: [{ seq: 1, op: "delete", kind: "mapping_rule", target_id: "r-1" }],
    });
  });

  it("names the required fields left empty, and clears it on an edit", async () => {
    const user = userEvent.setup();
    const sent = serve();
    renderDrawer({ rule, op: "update", value: { source_class: "c-actor" } });

    await screen.findByTestId("rule-editor");
    await user.click(screen.getByTestId("propose-mapping-change-submit"));
    expect(screen.getByTestId("propose-mapping-change-missing")).toHaveTextContent(
      "Still needed: Target class.",
    );
    expect(sent.amend).toBeUndefined();

    await user.click(screen.getByTestId("rule-editor-source_class-remove"));
    expect(screen.queryByTestId("propose-mapping-change-missing")).not.toBeInTheDocument();
  });

  it("shows the server's reasons when the operation is refused", async () => {
    const user = userEvent.setup();
    serve();
    server.use(
      http.post("*/api/proposals/:id/amend", () =>
        HttpResponse.json(
          {
            detail: {
              message: "Invalid operations",
              errors: [{ seq: 4, code: "invalid_params", message: "names class c-x, not found" }],
            },
          },
          { status: 422 },
        ),
      ),
    );
    renderDrawer({ rule, op: "update" });

    await screen.findByTestId("rule-editor");
    await pickOpenProposal(user);
    await user.click(screen.getByTestId("propose-mapping-change-submit"));
    expect(await screen.findByTestId("propose-mapping-change-error")).toHaveTextContent(
      "names class c-x, not found",
    );
  });
});
