import { describe, it, expect } from "vitest";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import {
  atOrAboveThreshold,
  blockersOf,
  checkTriple,
  decisionProgress,
  decisionState,
  filterOperations,
  predicateCatalog,
  predicateDescriptions,
  tripleCatalogOf,
  tripleEditFields,
  triplesOf,
  hasProbabilities,
  hasTripleErrors,
  isBelowThreshold,
  isTripleEditable,
  nextSelection,
  outcomeRows,
  replacementLabel,
  resolutionLabel,
  resolutionResult,
  textEditsProblem,
  splitBlocked,
  splitStale,
  staleCause,
  staleCauseText,
  takesDecisions,
  type Triple,
} from "../decisionModel";

const op = createProposedOperation;

describe("probability threshold", () => {
  const ops = [
    op({ id: "a", probability: 0.82 }),
    op({ id: "b", probability: 0.6 }),
    op({ id: "c", probability: 0.59 }),
    op({ id: "d", probability: 0.95, stale: true }),
    op({ id: "e", probability: 0.9, status: "applied" }),
    op({ id: "f", probability: 0.7, status: "failed" }),
    op({ id: "g", probability: null }),
  ];

  it("selects awaiting, non-stale operations at or above the threshold", () => {
    expect(atOrAboveThreshold(ops, 0.6).map((o) => o.id)).toEqual(["a", "b", "f"]);
    expect(atOrAboveThreshold(ops, 0.85).map((o) => o.id)).toEqual([]);
    expect(atOrAboveThreshold(ops, 0).map((o) => o.id)).toEqual(["a", "b", "c", "f"]);
  });

  it("never selects a stale operation, however probable", () => {
    expect(atOrAboveThreshold(ops, 0.9).map((o) => o.id)).not.toContain("d");
  });

  it("mutes only probabilities below the threshold", () => {
    expect(isBelowThreshold(ops[2], 0.6)).toBe(true);
    expect(isBelowThreshold(ops[1], 0.6)).toBe(false);
    expect(isBelowThreshold(ops[6], 0.6)).toBe(false);
  });

  it("knows whether any operation has a probability", () => {
    expect(hasProbabilities(ops)).toBe(true);
    expect(hasProbabilities([op({ probability: null }), op({ probability: undefined })])).toBe(
      false,
    );
  });
});

describe("who decides", () => {
  it("takes decisions until reverted", () => {
    expect(takesDecisions(createChangeProposal({ status: "open" }))).toBe(true);
    expect(takesDecisions(createChangeProposal({ status: "done" }))).toBe(true);
    expect(takesDecisions(createChangeProposal({ status: "reverted" }))).toBe(false);
    // Withdrawn by its proposer or superseded (#1624): the server refuses decisions on it.
    expect(takesDecisions(createChangeProposal({ status: "withdrawn" }))).toBe(false);
  });

  it("splits awaiting operations into fresh and stale, dropping decided ones", () => {
    const ops = [
      op({ id: "a" }),
      op({ id: "b", stale: true }),
      op({ id: "c", status: "applied" }),
      op({ id: "d", status: "failed" }),
    ];
    expect(splitStale(ops, ["a", "b", "c", "d"])).toEqual({ fresh: ["a", "d"], stale: ["b"] });
  });
});

describe("staleCause", () => {
  it("reads the fields from a target_changed failure", () => {
    const failed = op({ reason: "target_changed: description, title changed since proposed" });
    expect(staleCause(failed)).toEqual({
      gone: false,
      fields: ["description", "title"],
      anchors: [],
    });
  });

  it("says the target is gone from a target_missing failure", () => {
    expect(staleCause(op({ reason: "target_missing: property p1" })).gone).toBe(true);
  });

  it("compares the base with the current target, ignoring bookkeeping", () => {
    const stale = op({
      base: { description: "old", title: "Same", version: 2, last_modified: "x" },
    });
    const current = { description: "new", title: "Same", version: 5, last_modified: "y" };
    expect(staleCause(stale, current)).toEqual({
      gone: false,
      fields: ["description"],
      anchors: [],
    });
  });

  it("reads the lost anchors from a target_changed failure of anchored edits (#1630)", () => {
    const failed = op({
      reason:
        "target_changed: vision changed since proposed; vision edit 1: anchor 'contacts.' is not in the text",
    });
    const cause = staleCause(failed);
    expect(cause).toEqual({
      gone: false,
      fields: ["vision"],
      anchors: ["vision edit 1: anchor 'contacts.' is not in the text"],
    });
    expect(staleCauseText(cause)).toBe(
      "vision changed since it was proposed, and its edits no longer fit: vision edit 1: anchor 'contacts.' is not in the text.",
    );
  });

  it("counts an edited field as changed only when its edits no longer fit", () => {
    const edited = op({
      base: { description: "A room. Has walls.", title: "Room" },
      text_edits: { description: [{ replace: "Has walls.", with: "Has a door." }] },
    });
    const fits = { description: "A big room. Has walls.", title: "Room" };
    expect(staleCause(edited, fits)).toEqual({ gone: false, fields: [], anchors: [] });
    const lost = { description: "A room. Walled.", title: "Den" };
    expect(staleCause(edited, lost)).toEqual({
      gone: false,
      fields: ["description", "title"],
      anchors: ["description edit 1: anchor 'Has walls.' is not in the text"],
    });
  });

  it("applies anchored edits in order, as the server does", () => {
    const text = "One. Two. Two.";
    expect(textEditsProblem(text, [{ after: "One.", insert: " Half." }])).toBeUndefined();
    expect(textEditsProblem(text, [{ delete: "Two." }])).toBe(
      "edit 1: anchor 'Two.' appears 2 times: extend it until it is unique",
    );
    // The second edit sees what the first left.
    expect(
      textEditsProblem(text, [{ replace: "Two. Two.", with: "Three." }, { delete: "Three." }]),
    ).toBeUndefined();
    expect(textEditsProblem(null, [{ delete: "x" }])).toBe("edit 1: anchor 'x' is not in the text");
    // Overlapping places count: "ab ab" starts at 0 and 3 in "ab ab ab".
    expect(textEditsProblem("ab ab ab", [{ delete: "ab ab" }])).toBe(
      "edit 1: anchor 'ab ab' appears 2 times: extend it until it is unique",
    );
  });

  it("falls back to gone or unknown", () => {
    expect(staleCause(op({}), undefined, true)).toEqual({ gone: true, fields: [], anchors: [] });
    expect(staleCauseText(staleCause(op({})))).toBe("Its target changed after it was proposed.");
    expect(staleCauseText({ gone: false, fields: ["description"], anchors: [] })).toBe(
      "description changed since it was proposed.",
    );
  });
});

// ==================== Triple edits ====================

const catalog = tripleCatalogOf(
  [
    { id: "c-role", identifier: "customer" },
    { id: "c-process", identifier: "order" },
    { id: "c-event", identifier: "shipment" },
  ],
  predicateCatalog([{ identifier: "places" }, { identifier: "triggers" }, { identifier: "owns" }]),
);

const update = op({
  id: "op-u",
  seq: 1,
  op: "update",
  kind: "property",
  target_id: "p-owns",
  fields: { canonical_predicate: "places" },
  base: { canonical_predicate: "owns" },
});
const current = {
  canonical_predicate: "owns",
  domain_class_id: "c-role",
  range_class_id: "c-process",
};

describe("tripleCatalogOf and the predicate catalog", () => {
  it("maps class identifiers to class ids and reads the catalog", () => {
    expect(catalog.classIdByIdentifier.get("customer")).toBe("c-role");
    expect(catalog.identifierByClassId.get("c-event")).toBe("shipment");
    expect(catalog.classIdByIdentifier.size).toBe(3);
    expect([...(catalog.predicates ?? [])].sort()).toEqual(["owns", "places", "triggers"]);
  });

  it("has no catalog until the predicates load, or when the taxonomy has none", () => {
    expect(predicateCatalog(undefined)).toBeUndefined();
    expect(predicateCatalog([])).toBeUndefined();
  });

  it("gives an update's current and proposed triples by class identifier", () => {
    expect(triplesOf(update, catalog, current)).toEqual({
      current: { source: "customer", predicate: "owns", destination: "order" },
      proposed: { source: "customer", predicate: "places", destination: "order" },
    });
  });

  it("edits only property updates and deletes, in any taxonomy", () => {
    expect(isTripleEditable(update)).toBe(true);
    expect(isTripleEditable(op({ ...update, op: "delete" }))).toBe(true);
    expect(isTripleEditable(op({ ...update, op: "create", target_id: null }))).toBe(false);
    expect(isTripleEditable(op({ kind: "class" }))).toBe(false);
  });
});

describe("checkTriple", () => {
  const triple = (source: string, predicate: string, destination: string): Triple => ({
    source,
    predicate,
    destination,
  });
  const check = (t: Triple, extra: Partial<Parameters<typeof checkTriple>[3]> = {}) =>
    checkTriple(t, catalog, "shop", { operation: update, others: [update], ...extra });

  it("accepts a triple of the taxonomy's classes and a catalog predicate", () => {
    const errors = check(triple("shipment", "triggers", "order"));
    expect(hasTripleErrors(errors)).toBe(false);
  });

  it("names an unknown class (in its taxonomy), an unknown predicate and empty parts", () => {
    expect(check(triple("typo", "triggers", "customer"))).toEqual({
      source: "No class typo in shop",
      destination: undefined,
      predicate: undefined,
    });
    expect(check(triple("customer", "befriends", "customer")).predicate).toBe(
      "befriends is not in the predicate catalog",
    );
    expect(check(triple("customer", "has space", "customer")).predicate).toBe(
      "has space is not a predicate verb",
    );
    expect(check(triple("", "", "")).source).toBe("Required");
    expect(check(triple("", "", "")).predicate).toBe("Required");
  });

  it("refuses a triple that another relationship type already has", () => {
    const existing = [
      {
        id: "p-other",
        identifier: "shipment_triggers_order",
        canonical_predicate: "triggers",
        domain_class_id: "c-event",
        range_class_id: "c-process",
      },
    ];
    const errors = check(triple("shipment", "triggers", "order"), { existing });
    expect(errors.triple).toMatch(
      /^shipment triggers order already exists as shipment_triggers_order/,
    );
    // The target itself may keep its own triple.
    const own = check(triple("customer", "owns", "order"), {
      existing: [
        {
          ...existing[0],
          id: "p-owns",
          canonical_predicate: "owns",
          domain_class_id: "c-role",
        },
      ],
    });
    expect(own.triple).toBeUndefined();
  });

  it("refuses a triple another open operation of the proposal makes", () => {
    const other = op({
      id: "op-c",
      seq: 4,
      op: "create",
      kind: "property",
      fields: {
        canonical_predicate: "triggers",
        domain_class_id: "c-event",
        range_class_id: "c-role",
      },
    });
    const errors = check(triple("shipment", "triggers", "customer"), {
      others: [update, other],
    });
    expect(errors.triple).toBe("seq 4 also produces shipment triggers customer.");
  });

  it("refuses an update edited back to the current triple, but not to the proposed one", () => {
    const now = triple("customer", "owns", "order");
    const proposed = triple("customer", "places", "order");
    expect(check(now, { current: now, proposed }).triple).toBe(
      "customer owns order is the current triple. To keep it, reject the update.",
    );
    // An update that leaves the triple alone proposes the current triple itself.
    expect(check(now, { current: now, proposed: now }).triple).toBeUndefined();
  });

  it("refuses every edit without a predicate catalog", () => {
    const noCatalog = { ...catalog, predicates: undefined };
    const errors = checkTriple(triple("shipment", "triggers", "order"), noCatalog, "shop", {
      operation: update,
      others: [update],
    });
    expect(errors.catalog).toMatch(/no predicate catalog/);
    expect(hasTripleErrors(errors)).toBe(true);
  });

  it("refuses a delete's replacement that is the current triple", () => {
    const remove = op({ ...update, op: "delete", fields: {} });
    const now = triple("customer", "owns", "order");
    expect(check(now, { operation: remove, current: now }).triple).toMatch(
      /is the current triple\. To keep it, reject the delete\./,
    );
  });
});

describe("the edits payload", () => {
  it("sends the triple as Context Studio fields", () => {
    const edited: Triple = { source: "shipment", predicate: "triggers", destination: "order" };
    expect(tripleEditFields(edited, catalog)).toEqual({
      canonical_predicate: "triggers",
      domain_class_id: "c-event",
      range_class_id: "c-process",
    });
  });
});

describe("outcomeRows", () => {
  it("lists the sent operations in seq order with what each did", () => {
    const proposal = createChangeProposal({
      operations: [
        op({ id: "a", seq: 1, op: "update", status: "applied", fields: { identifier: "x_y" } }),
        op({
          id: "b",
          seq: 2,
          op: "delete",
          status: "applied",
          applied_fields: { identifier: "b_assigned_to_a" },
        }),
        op({ id: "c", seq: 3, op: "delete", status: "applied" }),
        op({ id: "d", seq: 4, status: "failed", reason: "target_missing: property p" }),
        op({ id: "e", seq: 5, status: "pending" }),
      ],
    });
    const rows = outcomeRows(proposal, ["d", "a", "b", "c"]);
    expect(rows.map((r) => [r.operation.id, r.edited, r.result])).toEqual([
      ["a", false, "x_y"],
      ["b", true, "b_assigned_to_a"],
      ["c", false, "removed"],
      ["d", false, "target_missing: property p"],
    ]);
  });

  it("reports a matched create as the individual it used, not as a creation", () => {
    const proposal = createChangeProposal({
      operations: [
        op({
          id: "m",
          seq: 1,
          op: "create",
          kind: "individual",
          status: "applied",
          matched: true,
          result_entity_id: "ind-1",
          fields: { title: "Whirlpool" },
          alternatives: [{ kind: "existing", entity_id: "ind-1", title: "Kitchen refrigerator" }],
        }),
      ],
    });
    expect(outcomeRows(proposal, ["m"]).map((r) => r.result)).toEqual([
      "used existing Kitchen refrigerator",
    ]);
  });
});

const edge = (id: string, source: string, target: string) => ({
  relationship_id: id,
  source: { id: `${id}-s`, title: source, class_ids: ["c1"], class_titles: ["BusinessEvent"] },
  target: { id: `${id}-t`, title: target, class_ids: ["c2"], class_titles: ["BusinessFunction"] },
  attributes: {},
});

const blockers = {
  edges: [
    edge("r1", "Entity Changed Event", "Entity Enrichment"),
    edge("r2", "Sync Completed Event", "Conflict Resolution"),
  ],
  replacements: [],
  move_unavailable_reason: "none accepts BusinessFunction targets",
};

const deleted = {
  strategy: "delete" as const,
  replacement_property_id: null,
  replacement_identifier: null,
  reversed: false,
  edges: [
    {
      relationship_id: "r1",
      source_id: "s1",
      target_id: "t1",
      source_title: "Entity Changed Event",
      target_title: "Entity Enrichment",
    },
    {
      relationship_id: "r2",
      source_id: "s2",
      target_id: "t2",
      source_title: "Sync Completed Event",
      target_title: "Conflict Resolution",
    },
  ],
};

describe("blocked relationship-type deletes", () => {
  const blocked = op({ id: "blocked", op: "delete", kind: "property", probability: 0.9, blockers });
  const plain = op({ id: "plain", probability: 0.9 });

  it("an awaiting delete with blockers is blocked; a decided one is not", () => {
    expect(blockersOf(blocked)).toBe(blockers);
    expect(blockersOf({ ...blocked, status: "rejected" })).toBeUndefined();
    expect(blockersOf(plain)).toBeUndefined();
  });

  it("bulk accept and the threshold skip blocked deletes", () => {
    expect(splitBlocked([blocked, plain], ["blocked", "plain"])).toEqual({
      unblocked: ["plain"],
      blocked: ["blocked"],
    });
    expect(atOrAboveThreshold([blocked, plain], 0.6).map((o) => o.id)).toEqual(["plain"]);
  });

  it("the resolve button names its scope", () => {
    expect(resolutionLabel(blockers, "delete")).toBe("Apply: delete 2 relationships and the type");
    expect(resolutionLabel(blockers, "move", "relates_to")).toBe(
      "Apply: move 2 relationships to relates_to and delete the type",
    );
  });

  it("an applied resolution reads as what it did", () => {
    const applied = op({ id: "a", op: "delete", status: "applied", resolution: deleted });
    expect(resolutionResult(applied)).toBe("deleted 2 relationships and the type");
    const moved = {
      ...applied,
      resolution: { ...deleted, strategy: "move" as const, replacement_identifier: "relates_to" },
    };
    expect(resolutionResult(moved)).toBe("moved 2 relationships to relates_to, removed the type");
    expect(outcomeRows(createChangeProposal({ operations: [applied] }), ["a"])[0]).toMatchObject({
      resolved: true,
      result: "deleted 2 relationships and the type",
    });
    expect(resolutionResult(op({ id: "b", status: "applied" }))).toBeUndefined();
  });

  it("a reversed move says the ends swap (#1412)", () => {
    const type = { property_id: "p", identifier: "triggered_by", title: "t", reversed: false };
    expect(replacementLabel(type, false)).toBe("triggered_by");
    expect(replacementLabel(type, true)).toBe("triggered_by (proposed)");
    expect(replacementLabel({ ...type, reversed: true }, true)).toBe(
      "triggered_by (proposed, reversed: ends swap)",
    );
    const applied = op({
      id: "r",
      op: "delete",
      status: "applied",
      resolution: {
        ...deleted,
        strategy: "move" as const,
        replacement_identifier: "triggered_by",
        reversed: true,
      },
    });
    expect(resolutionResult(applied)).toBe(
      "moved 2 relationships to triggered_by with their ends swapped, removed the type",
    );
  });
});

describe("nextSelection", () => {
  const before = ["a", "b", "c", "d"];
  it("selects the row that was below the decided one", () => {
    expect(nextSelection(before, ["a", "c", "d"], "b")).toBe("c");
  });
  it("skips rows below it that were decided with it", () => {
    expect(nextSelection(before, ["a", "d"], "b")).toBe("d");
  });
  it("selects the new last row when the decided row was last", () => {
    expect(nextSelection(before, ["a", "b", "c"], "d")).toBe("c");
  });
  it("selects nothing when the list is empty", () => {
    expect(nextSelection(["a"], [], "a")).toBeUndefined();
  });
});

describe("predicateDescriptions", () => {
  it("reads each predicate's description from the taxonomy's predicates", () => {
    const predicates = [
      { identifier: "holds", description: "Keeps it." },
      { identifier: "uses", description: null },
      { identifier: "serves" },
    ];
    expect([...predicateDescriptions(predicates)]).toEqual([["holds", "Keeps it."]]);
  });
  it("is empty until the predicates load", () => {
    expect(predicateDescriptions(undefined).size).toBe(0);
  });
});

describe("a withdrawn operation (#1624)", () => {
  const ops = [
    op({ id: "a", status: "pending" }),
    op({ id: "b", status: "applied" }),
    op({ id: "c", status: "withdrawn" }),
  ];

  it("reads as withdrawn, not rejected", () => {
    expect(decisionState(ops[2])).toEqual({
      state: "withdrawn",
      label: "withdrawn",
      variant: "neutral",
    });
  });

  it("is neither decided nor counted", () => {
    const progress = decisionProgress(ops);
    expect(progress.total).toBe(2);
    expect(progress.awaiting).toBe(1);
    expect(progress.percent).toBe(50);
    expect(filterOperations(ops, "decided").map((o) => o.id)).toEqual(["b"]);
    expect(filterOperations(ops, "needs").map((o) => o.id)).toEqual(["a"]);
    expect(filterOperations(ops, "all").map((o) => o.id)).toEqual(["a", "b", "c"]);
  });
});
