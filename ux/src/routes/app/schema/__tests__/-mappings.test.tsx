/**
 * The mapping page (#1758): a read-only view of a mapping's rules grouped by
 * kind and in order, as source-to-target chips, with what the check found marked;
 * the mappings on a taxonomy page; and "Used by mapping rules" on classes.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { entityPageHandlers } from "@/test/entityPageHandlers";
import type { Mapping, MappingCheck, MappingRule, RuleReference } from "@/api/services/mappings";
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
  source_taxonomy: { id: "tax-1", identifier: "dr_spec", title: "Documentation Robotics" },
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
    },
  ],
};

function serveMapping(overrides: { mapping?: Mapping; check?: MappingCheck } = {}) {
  server.use(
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

  it("is read-only, shows the settings, and links the taxonomies", async () => {
    serveMapping();
    render(<MappingPage id="map-1" />);

    expect(await screen.findByTestId("mapping-read-only")).toHaveTextContent("Read only");
    expect(screen.getByTestId("mapping-settings")).toHaveTextContent("SoftwareSystem");
    expect(screen.getByTestId("mapping-settings")).toHaveTextContent("Fold depth");
    expect(screen.queryByRole("button", { name: /new|edit|delete/i })).not.toBeInTheDocument();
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
  });

  it("shows nothing when no rule names it", async () => {
    render(<ClassPage id="class-1" />);
    await screen.findByTestId("class-individuals-panel");
    expect(screen.queryByTestId("mapping-used-by")).not.toBeInTheDocument();
  });
});
