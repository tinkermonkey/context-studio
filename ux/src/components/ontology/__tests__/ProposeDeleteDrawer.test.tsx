/**
 * Show which mapping rules a delete would break before it is proposed (#1870):
 * the drawer lists them from a dry run of the proposal, with review's fixes,
 * holds the fixes chosen, and proposes the delete with them.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import type { Mapping, MappingChoices, MappingUse, SuggestedFix } from "@/api/services/mappings";
import type {
  ChangeProposalCreateRequest,
  NewProposedOperationRequest,
} from "@/api/services/proposals";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { ProposeDeleteDrawer, type DeleteTarget } from "../ProposeDeleteDrawer";

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn() };
});

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const target: DeleteTarget = {
  kind: "class",
  id: "c-persona",
  title: "Persona",
  taxonomyId: "tax-1",
};

const removeRule: SuggestedFix = {
  kind: "delete_rule",
  summary: "Remove the rule",
  basis: null,
  replacement_id: null,
  effect: null,
  taxonomy_id: "tax-1",
  taxonomy_title: "Shop spec",
  in_this_proposal: true,
  operation: {
    seq: 0,
    op: "delete",
    kind: "mapping_rule",
    target_id: "r-1",
    fields: {},
    rationale: "Remove the rule",
  },
};

function use(fixedBy: number | null): MappingUse {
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
    fixed_by_seq: fixedBy,
    suggested_fixes: fixedBy == null ? [removeRule] : [],
  };
}

const side = { classes: [], predicates: [], relationship_types: [], attributes: [] };
const choices: MappingChoices = {
  mapping_id: "map-1",
  source: { taxonomy_id: "tax-1", ...side },
  target: { taxonomy_id: "tax-c4", ...side },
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
      params: { source_class: "c-persona", target_class: "c-person" },
      curation: null,
      references: [],
      last_modified: "2026-11-30T12:00:00Z",
    },
  ],
};

/** The server's dry run: the delete is fixed once the request holds a fix at seq 0. */
function dryRun(request: ChangeProposalCreateRequest) {
  const fixed = request.operations?.some((o) => o.seq === 0);
  return createChangeProposal({
    id: "preview",
    taxonomy_id: "tax-1",
    title: request.title,
    operations: request.operations?.map((o: NewProposedOperationRequest) =>
      createProposedOperation({
        id: `op-${o.seq}`,
        seq: o.seq ?? undefined,
        op: o.op,
        kind: o.kind,
        target_id: o.target_id,
        mapping_in_use:
          o.seq === 1
            ? { uses: [use(fixed ? 0 : null)], order: ["Fix element rule #1 of c4"] }
            : null,
      }),
    ),
  });
}

function serve() {
  const previews: ChangeProposalCreateRequest[] = [];
  const created: ChangeProposalCreateRequest[] = [];
  server.use(
    http.post("*/api/proposals", async ({ request }) => {
      const body = (await request.json()) as ChangeProposalCreateRequest;
      if (new URL(request.url).searchParams.get("dry_run") === "true") {
        previews.push(body);
        return HttpResponse.json(dryRun(body));
      }
      created.push(body);
      return HttpResponse.json(
        { ...dryRun(body), id: "prop-new", title: body.title },
        { status: 201 },
      );
    }),
  );
  return { previews, created };
}

describe("ProposeDeleteDrawer", () => {
  it("lists the rules the delete would break, with review's fixes, none chosen", async () => {
    const { previews } = serve();
    render(<ProposeDeleteDrawer target={target} onClose={vi.fn()} />);

    expect(screen.getByTestId("propose-delete")).toHaveAttribute("role", "dialog");
    expect(screen.getByTestId("propose-delete-callout")).toHaveTextContent(
      "deleting it directly would break them",
    );
    expect(await screen.findByTestId("review-blocked-fix-0")).toHaveTextContent(
      "element rule #1 of mapping c4",
    );
    expect(screen.getByTestId("review-blocked-fix-0-remove")).toBeEnabled();
    expect(screen.getByTestId("propose-delete-summary")).toHaveTextContent("1 rule still to fix");
    // The dry run is the delete alone, at seq 1
    expect(previews[0].operations).toEqual([
      expect.objectContaining({ seq: 1, op: "delete", kind: "class", target_id: "c-persona" }),
    ]);
  });

  it("holds a chosen fix, shows the rule fixed, and can take it back", async () => {
    const { previews } = serve();
    const user = userEvent.setup();
    render(<ProposeDeleteDrawer target={target} onClose={vi.fn()} />);

    await user.click(await screen.findByTestId("review-blocked-fix-0-remove"));
    expect(await screen.findByTestId("review-blocked-fix-0-fixed")).toHaveTextContent(
      "Fixed by a change this proposal will make first.",
    );
    expect(screen.getByTestId("propose-delete-summary")).toHaveTextContent(
      "the proposal arrives unblocked",
    );
    expect(previews.at(-1)?.operations?.map((o) => o.seq)).toEqual([1, 0]);

    await user.click(screen.getByTestId("review-blocked-fix-0-undo"));
    expect(await screen.findByTestId("review-blocked-fix-0-remove")).toBeInTheDocument();
    expect(previews.at(-1)?.operations?.map((o) => o.seq)).toEqual([1]);
  });

  it("proposes the delete with the chosen fixes at their seqs", async () => {
    const { created } = serve();
    const user = userEvent.setup();
    render(<ProposeDeleteDrawer target={target} onClose={vi.fn()} />);

    await user.click(await screen.findByTestId("review-blocked-fix-0-remove"));
    await screen.findByTestId("review-blocked-fix-0-fixed");
    await user.type(screen.getByTestId("propose-delete-rationale"), "Persona is folded into Actor");
    await user.click(screen.getByTestId("propose-delete-submit"));

    await waitFor(() => expect(created).toHaveLength(1));
    expect(created[0]).toMatchObject({
      taxonomy_id: "tax-1",
      title: "Delete class Persona",
      source: "user",
      operations: [
        {
          seq: 1,
          op: "delete",
          kind: "class",
          target_id: "c-persona",
          rationale: "Persona is folded into Actor",
        },
        { seq: 0, op: "delete", kind: "mapping_rule", target_id: "r-1" },
      ],
    });
    const done = await screen.findByTestId("propose-delete-done");
    expect(done).toHaveTextContent("with 1 rule fix applied ahead of the delete");
    expect(screen.getByTestId("propose-delete-proposal-link")).toHaveTextContent(
      "Delete class Persona",
    );
  });

  it("shows the server's refusal next to the form", async () => {
    serve();
    server.use(
      http.post("*/api/proposals", ({ request }) =>
        new URL(request.url).searchParams.get("dry_run") === "true"
          ? HttpResponse.json(
              dryRun({
                taxonomy_id: "tax-1",
                title: "t",
                source: "user",
                review_only: false,
                supersedes: [],
                operations: [{ seq: 1, op: "delete", kind: "class", target_id: "c-persona" }],
              } as ChangeProposalCreateRequest),
            )
          : HttpResponse.json(
              {
                detail: {
                  message: "invalid",
                  errors: [{ seq: 1, code: "in_use", message: "Class has individuals" }],
                },
              },
              { status: 422 },
            ),
      ),
    );
    const user = userEvent.setup();
    render(<ProposeDeleteDrawer target={target} onClose={vi.fn()} />);
    await screen.findByTestId("review-blocked-fix-0");
    await user.click(screen.getByTestId("propose-delete-submit"));
    expect(await screen.findByTestId("propose-delete-error")).toHaveTextContent(
      "Class has individuals",
    );
  });

  it("keeps the drawer and its held fixes when Escape closes a rule's edit drawer", async () => {
    serve();
    server.use(
      http.get("*/api/mappings/:id/choices", () => HttpResponse.json(choices)),
      http.get("*/api/mappings/:id", () => HttpResponse.json(mapping)),
    );
    const onClose = vi.fn();
    const user = userEvent.setup();
    render(<ProposeDeleteDrawer target={target} onClose={onClose} />);
    await user.click(await screen.findByTestId("review-blocked-fix-0-edit"));
    await screen.findByTestId("propose-mapping-change");
    // Focus may be anywhere, even on the page, when Escape is pressed
    (document.activeElement as HTMLElement | null)?.blur();
    await user.keyboard("{Escape}");
    await waitFor(() =>
      expect(screen.queryByTestId("propose-mapping-change")).not.toBeInTheDocument(),
    );
    expect(onClose).not.toHaveBeenCalled();
    expect(screen.getByTestId("propose-delete-form")).toBeInTheDocument();

    screen.getByTestId("propose-delete-title").focus();
    await user.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });

  it("can clear chosen fixes when the dry run refuses them", async () => {
    const previews: ChangeProposalCreateRequest[] = [];
    server.use(
      http.post("*/api/proposals", async ({ request }) => {
        const body = (await request.json()) as ChangeProposalCreateRequest;
        previews.push(body);
        return body.operations?.some((o) => o.seq === 0)
          ? HttpResponse.json(
              {
                detail: {
                  message: "invalid",
                  errors: [{ seq: 0, code: "conflict", message: "seq 0 conflicts" }],
                },
              },
              { status: 422 },
            )
          : HttpResponse.json(dryRun(body));
      }),
    );
    const user = userEvent.setup();
    render(<ProposeDeleteDrawer target={target} onClose={vi.fn()} />);
    await user.click(await screen.findByTestId("review-blocked-fix-0-remove"));
    expect(await screen.findByTestId("propose-delete-preview-error")).toHaveTextContent(
      "seq 0 conflicts",
    );
    await user.click(screen.getByTestId("propose-delete-clear-fixes"));
    expect(await screen.findByTestId("review-blocked-fix-0-remove")).toBeInTheDocument();
    expect(previews.at(-1)?.operations?.map((o) => o.seq)).toEqual([1]);
  });

  it("renders nothing without a target", () => {
    render(<ProposeDeleteDrawer target={null} onClose={vi.fn()} />);
    expect(screen.queryByTestId("propose-delete-form")).not.toBeInTheDocument();
  });
});
