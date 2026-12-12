/**
 * The mapping page (#1758): a read-only view of a mapping's rules grouped by
 * kind and in order, as source-to-target chips, with what the check found marked;
 * the mappings on a taxonomy page; and "Used by mapping rules" on classes.
 * Proposing a change from the page, suggested fixes and deep links to a rule: #1874.
 * Rules open proposals would orphan, flagged with the proposal: #1868.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { entityPageHandlers } from "@/test/entityPageHandlers";
import type {
  Mapping,
  MappingCheck,
  MappingRule,
  RuleAtRisk,
  RuleReference,
} from "@/api/services/mappings";
import { MappingPage } from "../mappings_.$id";
import { ClassPage } from "../classes_.$id";
import { TaxonomyPage } from "../taxonomies_.$id";

const server = setupServer(...entityPageHandlers);

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn(), useSearch: () => ({}) };
});

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const ref = (
  role: string,
  entity_id: string,
  title: string,
  kind: RuleReference["kind"],
  extra: Partial<RuleReference> = {},
): RuleReference => ({
  side: role.startsWith("target") ? "target" : "source",
  kind,
  entity_id,
  role,
  values: [],
  identifier: title.toLowerCase(),
  title,
  found: true,
  ...extra,
});

const rule = (
  id: string,
  kind: MappingRule["kind"],
  position: number,
  params: Record<string, unknown>,
  references: RuleReference[],
  extra: Partial<MappingRule> = {},
): MappingRule => ({
  id,
  kind,
  position,
  identifier: null,
  description: null,
  params,
  curation: null,
  references,
  last_modified: "2026-11-30T12:00:00Z",
  ...extra,
});

const mapping: Mapping = {
  id: "map-1",
  identifier: "c4",
  title: "DR spec as C4",
  description: "How the DR spec reads as a C4 model",
  source_taxonomy: { id: "tax-1", identifier: "shop_spec", title: "Documentation Robotics" },
  target_taxonomy: { id: "tax-c4", identifier: "c4", title: "C4" },
  rule_count: 4,
  last_modified: "2026-11-30T12:00:00Z",
  created_at: "2026-11-28T12:00:00Z",
  settings: { merge_by_name: ["c-system"], fold_depth: 2 },
  settings_references: [
    ref("settings.merge_by_name", "c-system", "SoftwareSystem", "class", { side: "target" }),
  ],
  rules: [
    rule(
      "r-1",
      "element",
      0,
      {
        source_class: "c-actor",
        target_class: "c-person",
        when: { attribute: "a-type", in: ["human"] },
      },
      [
        ref("source_class", "c-actor", "Actor", "class"),
        ref("target_class", "c-person", "Person", "class"),
        ref("when.attribute", "a-type", "Actor type", "attribute", { values: ["human"] }),
      ],
      { identifier: "human-actor" },
    ),
    rule("r-2", "element", 1, { source_class: "c-gone", target_class: "c-system" }, [
      ref("source_class", "c-gone", "c-gone", "class", {
        title: null,
        identifier: null,
        found: false,
      }),
      ref("target_class", "c-system", "SoftwareSystem", "class"),
    ]),
    rule(
      "r-3",
      "relationship",
      0,
      { predicate: "p-calls", target_relation: "p-uses", direction: "keep" },
      [
        ref("predicate", "p-calls", "calls", "predicate"),
        ref("target_relation", "p-uses", "uses", "predicate"),
      ],
    ),
  ],
};

const check: MappingCheck = {
  mapping_id: "map-1",
  rules_checked: 3,
  ok: false,
  problems: [
    {
      kind: "broken_reference",
      message: "Rule 2 names class c-gone, which no longer exists",
      rule_id: "r-2",
      rule_kind: "element",
      rule_identifier: null,
      rule_position: 1,
      role: "source_class",
      entity_id: "c-gone",
      shadowed_by_rule_id: null,
      suggested_fixes: [
        {
          kind: "delete_rule",
          summary: "Delete element rule #2",
          taxonomy_id: "tax-1",
          taxonomy_title: "Documentation Robotics",
          in_this_proposal: false,
          operation: { op: "delete", kind: "mapping_rule", target_id: "r-2", fields: {} },
        },
      ],
    },
  ],
};

/** Proposal "Drop Actor" (seq 2, pending) would delete class Actor, which rule r-1 names. */
const risk: RuleAtRisk = {
  proposal_id: "prop-9",
  proposal_title: "Drop Actor",
  taxonomy_id: "tax-1",
  operation_id: "op-9",
  seq: 2,
  op: "delete",
  kind: "class",
  target_id: "c-actor",
  target_title: "Actor",
  status: "pending",
  use: {
    mapping_id: "map-1",
    mapping_identifier: "c4",
    mapping_title: "DR spec as C4",
    owner_taxonomy_id: "tax-1",
    owner_taxonomy_title: "Documentation Robotics",
    rule_id: "r-1",
    rule_kind: "element",
    rule_identifier: "human-actor",
    rule_position: 0,
    role: "source_class",
    side: "source",
    entity_kind: "class",
    entity_id: "c-actor",
    detail: null,
    fixed_by_seq: null,
    suggested_fixes: [
      {
        kind: "delete_rule",
        summary: "Delete element rule #1",
        taxonomy_id: "tax-1",
        taxonomy_title: "Documentation Robotics",
        in_this_proposal: true,
        operation: { seq: 1, op: "delete", kind: "mapping_rule", target_id: "r-1", fields: {} },
      },
    ],
  },
};

function serveMapping(
  overrides: { mapping?: Mapping; check?: MappingCheck; risks?: RuleAtRisk[] } = {},
) {
  server.use(
    http.get("*/api/mappings/:id/at-risk", () =>
      HttpResponse.json({
        mapping_id: "map-1",
        risks: overrides.risks ?? [],
        total: overrides.risks?.length ?? 0,
      }),
    ),
    http.get("*/api/mappings/:id/check", () => HttpResponse.json(overrides.check ?? check)),
    http.get("*/api/mappings/:id", () => HttpResponse.json(overrides.mapping ?? mapping)),
  );
}

describe("MappingPage", () => {
  it("shows the rules by kind, in order, as source-to-target chips", async () => {
    serveMapping();
    render(<MappingPage id="map-1" />);

    expect(await screen.findByRole("heading", { name: "DR spec as C4" })).toBeInTheDocument();
    const elements = screen.getByTestId("mapping-rules-element");
    expect(elements).toHaveTextContent("Element rules · 2");
    const items = within(elements)
      .getAllByRole("listitem", {})
      .filter((li) => li.dataset.testid?.startsWith("mapping-rule-r"));
    expect(items.map((li) => li.dataset.testid)).toEqual(["mapping-rule-r-1", "mapping-rule-r-2"]);

    const first = screen.getByTestId("mapping-rule-line-r-1");
    expect(within(first).getAllByTestId("mapping-rule-line-r-1-source-chip")).toHaveLength(1);
    expect(first.querySelector('[data-side="source"]')).toHaveTextContent("Actor");
    expect(first.querySelector('[data-side="target"]')).toHaveTextContent("Person");
    expect(first).toHaveTextContent("only when");
    expect(first).toHaveTextContent("human");
    expect(screen.getByTestId("mapping-rules-relationship")).toBeInTheDocument();
    expect(screen.queryByTestId("mapping-rules-derived")).not.toBeInTheDocument();
  });

  it("marks a rule the check flagged, and its missing entity", async () => {
    serveMapping();
    render(<MappingPage id="map-1" />);

    const flagged = await screen.findByTestId("mapping-rule-r-2");
    expect(flagged).toHaveAttribute("data-problem", "true");
    expect(flagged).toHaveClass("mapping-rule", "mapping-rule--problem");
    expect(await within(flagged).findByTestId("mapping-rule-problem-r-2")).toHaveTextContent(
      "1 problem",
    );
    expect(within(flagged).getByTestId("mapping-rule-problems-r-2")).toHaveTextContent(
      "names class c-gone, which no longer exists",
    );
    expect(within(flagged).getByTestId("mapping-rule-line-r-2-source-broken")).toHaveTextContent(
      "c-gone",
    );
    expect(screen.getByTestId("mapping-rule-r-1")).not.toHaveAttribute("data-problem");
    expect(await screen.findByTestId("mapping-problems")).toHaveTextContent("1 problem");
  });

  it("says nothing is wrong when the check passes", async () => {
    serveMapping({ check: { ...check, ok: true, problems: [] } });
    render(<MappingPage id="map-1" />);

    await screen.findByTestId("mapping-rule-r-1");
    await waitFor(() => expect(screen.getByTestId("entity-stats")).toHaveTextContent("PROBLEMS0"));
    expect(screen.queryByTestId("mapping-problems")).not.toBeInTheDocument();
  });

  it("changes rules through proposals, shows the settings, and links the taxonomies", async () => {
    serveMapping();
    render(<MappingPage id="map-1" />);

    expect(await screen.findByTestId("mapping-read-only")).toHaveTextContent(
      "Rules change through a proposal on Documentation Robotics",
    );
    expect(screen.getByTestId("mapping-settings")).toHaveTextContent("SoftwareSystem");
    expect(screen.getByTestId("mapping-settings")).toHaveTextContent("Fold depth");
    expect(screen.getByTestId("mapping-settings-actions-change")).toHaveTextContent(
      "Propose a change",
    );
    expect(screen.queryByRole("button", { name: /^(new|edit|delete)/i })).not.toBeInTheDocument();
    const identity = screen.getByTestId("entity-identity");
    expect(within(identity).getByRole("link", { name: "Documentation Robotics" })).toHaveAttribute(
      "href",
      "/app/schema/taxonomies/tax-1",
    );
  });

  it("shows not found for an unknown mapping", async () => {
    server.use(
      http.get("*/api/mappings/:id/check", () =>
        HttpResponse.json({ detail: "x" }, { status: 404 }),
      ),
      http.get("*/api/mappings/:id", () =>
        HttpResponse.json({ detail: "Mapping not found" }, { status: 404 }),
      ),
    );
    render(<MappingPage id="missing" />);
    expect(await screen.findByText("Mapping not found")).toBeInTheDocument();
  });
});

describe("proposing a change from the mapping page", () => {
  it("offers each rule Propose a change and Propose delete", async () => {
    serveMapping();
    render(<MappingPage id="map-1" />);

    const actions = await screen.findByTestId("mapping-rule-actions-r-1");
    expect(within(actions).getByRole("button", { name: "Propose a change" })).toBeInTheDocument();
    expect(within(actions).getByRole("button", { name: "Propose delete" })).toBeInTheDocument();
    expect(screen.getByTestId("mapping-rule-actions-r-3")).toBeInTheDocument();
  });

  it("opens the editor for the rule's kind", async () => {
    const user = userEvent.setup();
    serveMapping();
    server.use(
      http.get("*/api/mappings/:id/choices", () => HttpResponse.json(null, { status: 404 })),
      http.get("*/api/proposals", () => HttpResponse.json({ items: [], total: 0 })),
    );
    render(<MappingPage id="map-1" />);

    await user.click(await screen.findByTestId("mapping-rule-actions-r-3-change"));
    const drawer = await screen.findByTestId("propose-mapping-change");
    expect(drawer).toHaveTextContent("Propose a change to relationship rule #1");
    expect(within(drawer).getByTestId("rule-editor")).toHaveAttribute("data-kind", "relationship");
    expect(within(drawer).getByTestId("propose-mapping-change-before")).toHaveTextContent("calls");
  });

  it("shows a broken rule's suggested fix, which opens the drawer with it", async () => {
    const user = userEvent.setup();
    serveMapping();
    server.use(http.get("*/api/proposals", () => HttpResponse.json({ items: [], total: 0 })));
    render(<MappingPage id="map-1" />);

    const fixes = await screen.findByTestId("mapping-rule-fixes-r-2");
    expect(fixes).toHaveTextContent("Delete element rule #2");
    expect(screen.queryByTestId("mapping-rule-fixes-r-1")).not.toBeInTheDocument();
    await user.click(within(fixes).getByTestId("mapping-rule-fixes-r-2-delete_rule"));

    const drawer = await screen.findByTestId("propose-mapping-change");
    expect(drawer).toHaveTextContent("Propose deleting element rule #2");
    expect(within(drawer).getByTestId("propose-mapping-change-rationale")).toHaveValue(
      "Delete element rule #2",
    );
  });

  it("highlights the rule a deep link names", async () => {
    serveMapping();
    render(<MappingPage id="map-1" highlight="r-3" />);

    const linked = await screen.findByTestId("mapping-rule-r-3");
    expect(linked).toHaveAttribute("data-highlighted", "true");
    expect(linked).toHaveAttribute("aria-current", "location");
    expect(linked).toHaveClass("mapping-rule--highlighted");
    expect(linked).toHaveAttribute("id", "rule-r-3");
    expect(screen.getByTestId("mapping-rule-r-1")).not.toHaveAttribute("data-highlighted");
  });
});

describe("rules at risk from open proposals", () => {
  it("flags the rule, links to the proposal and offers the fix there", async () => {
    const user = userEvent.setup();
    serveMapping({ risks: [risk] });
    server.use(
      http.get("*/api/proposals", () => HttpResponse.json({ items: [], total: 0 })),
      http.get("*/api/proposals/:id", () => HttpResponse.json(null, { status: 404 })),
    );
    render(<MappingPage id="map-1" />);

    expect(await screen.findByTestId("mapping-rule-at-risk-r-1")).toHaveTextContent("At risk");
    expect(screen.getByTestId("mapping-rule-r-1")).toHaveAttribute("data-at-risk", "true");
    expect(screen.getByTestId("mapping-rule-r-1")).toHaveClass("mapping-rule--at-risk");
    expect(screen.queryByTestId("mapping-rule-at-risk-r-3")).not.toBeInTheDocument();
    expect(screen.getByTestId("mapping-at-risk")).toHaveTextContent("1 rule is at risk");

    const item = screen.getByTestId("mapping-rule-risks-r-1-op-9");
    expect(item).toHaveTextContent("Deletes class Actor in Drop Actor (operation #2, pending)");
    expect(within(item).getByTestId("mapping-rule-risks-r-1-op-9-link")).toHaveAttribute(
      "href",
      "/app/proposals/prop-9?selected=op-9",
    );
    expect(item).toHaveTextContent("Delete element rule #1");

    await user.click(within(item).getByTestId("mapping-rule-risks-r-1-op-9-change"));
    const drawer = await screen.findByTestId("propose-mapping-change");
    expect(drawer).toHaveTextContent("Propose a change to element rule #1");
    expect(within(drawer).getByTestId("propose-mapping-change-proposal")).toHaveValue("prop-9");
  });

  it("says when the proposal already fixes the rule, and offers nothing more", async () => {
    serveMapping({
      risks: [{ ...risk, use: { ...risk.use, fixed_by_seq: 1, suggested_fixes: [] } }],
    });
    render(<MappingPage id="map-1" />);

    const item = await screen.findByTestId("mapping-rule-risks-r-1-op-9");
    expect(item).toHaveTextContent("Operation #1 there already fixes this rule.");
    expect(screen.queryByTestId("mapping-rule-risks-r-1-op-9-change")).not.toBeInTheDocument();
  });

  it("sends the fix to the source taxonomy when the proposal is on the other one", async () => {
    serveMapping({ risks: [{ ...risk, taxonomy_id: "tax-c4" }] });
    render(<MappingPage id="map-1" />);

    const item = await screen.findByTestId("mapping-rule-risks-r-1-op-9");
    expect(item).toHaveTextContent(
      "Fix it in a proposal on Documentation Robotics, applied first.",
    );
    expect(screen.queryByTestId("mapping-rule-risks-r-1-op-9-change")).not.toBeInTheDocument();
  });

  it("flags the settings when a setting names what goes", async () => {
    serveMapping({ risks: [{ ...risk, use: { ...risk.use, rule_id: null, rule_kind: null } }] });
    render(<MappingPage id="map-1" />);

    expect(await screen.findByTestId("mapping-settings-risks-op-9")).toHaveTextContent(
      "Drop Actor",
    );
    expect(screen.queryByTestId("mapping-rule-at-risk-r-1")).not.toBeInTheDocument();
  });
});

describe("mappings on a taxonomy page", () => {
  it("lists the mappings from or to the taxonomy", async () => {
    server.use(
      http.get("*/api/mappings", () =>
        HttpResponse.json({ items: [{ ...mapping, rules: undefined }], total: 1 }),
      ),
    );
    render(<TaxonomyPage id="tax-1" />);

    const panel = await screen.findByTestId("taxonomy-mappings-panel");
    const link = within(panel).getByTestId("taxonomy-mapping-link-map-1");
    expect(link).toHaveTextContent("DR spec as C4");
    expect(link).toHaveAttribute("href", "/app/schema/mappings/map-1");
    expect(panel).toHaveTextContent("Documentation Robotics as C4");
  });

  it("shows no panel when there are none", async () => {
    render(<TaxonomyPage id="tax-1" />);
    await screen.findByTestId("taxonomy-schemes-panel");
    expect(screen.queryByTestId("taxonomy-mappings-panel")).not.toBeInTheDocument();
  });
});

describe("Used by mapping rules on a class page", () => {
  const use = {
    mapping_id: "map-1",
    mapping_identifier: "c4",
    mapping_title: "DR spec as C4",
    owner_taxonomy_id: "tax-1",
    owner_taxonomy_title: "Documentation Robotics",
    rule_id: "r-1",
    rule_kind: "element",
    rule_identifier: "human-actor",
    rule_position: 0,
    role: "source_class",
    side: "source",
    entity_kind: "class",
    entity_id: "class-1",
  };

  it("lists the rules that name the class, each linking to its mapping", async () => {
    let asked: string[] = [];
    server.use(
      http.get("*/api/mappings/uses", ({ request }) => {
        asked = new URL(request.url).searchParams.getAll("entity_id");
        return HttpResponse.json({ uses: [use], total: 1 });
      }),
    );
    render(<ClassPage id="class-1" />);

    const panel = await screen.findByTestId("mapping-used-by");
    expect(asked).toContain("class-1");
    expect(panel).toHaveTextContent("Used by mapping rules · 1");
    const row = within(panel).getByTestId("mapping-use-r-1-class-1");
    expect(row).toHaveTextContent("element rule #1 'human-actor'");
    expect(within(row).getByRole("link", { name: "c4" })).toHaveAttribute(
      "href",
      "/app/schema/mappings/map-1",
    );
    expect(
      within(row).getByRole("link", { name: "element rule #1 'human-actor'" }),
    ).toHaveAttribute("href", "/app/schema/mappings/map-1?rule=r-1");
  });

  it("shows nothing when no rule names it", async () => {
    render(<ClassPage id="class-1" />);
    await screen.findByTestId("class-individuals-panel");
    expect(screen.queryByTestId("mapping-used-by")).not.toBeInTheDocument();
  });
});
