import { describe, it, expect } from "vitest";
import { ApiError } from "@/api/client/interceptors";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import {
  atOrAboveThreshold,
  blockersOf,
  checkDrTriple,
  decisionPreview,
  decisionProgress,
  decisionState,
  filterOperations,
  drEditFields,
  predicateCatalog,
  predicateDescriptions,
  drSpecOf,
  drTriplesOf,
  hasProbabilities,
  hasTripleErrors,
  isBelowThreshold,
  isDrEditable,
  nextSelection,
  outcomeRows,
  replacementLabel,
  resolutionLabel,
  resolutionResult,
  revertConflictOf,
  revertSummary,
  textEditsProblem,
  splitBlocked,
  splitStale,
  staleCause,
  staleCauseText,
  takesDecisions,
  type DrTriple,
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

// ==================== DR triple edits ====================

const dr = (identifier: string) => [{ source: "documentation_robotics", identifier }];
const spec = drSpecOf(
  [
    { id: "c-role", external_references: dr("business.businessrole") },
    { id: "c-process", external_references: dr("business.businessprocess") },
    { id: "c-event", external_references: dr("business.businessevent") },
    { id: "c-other", external_references: [] },
  ],
  predicateCatalog([
    { identifier: "performs" },
    { identifier: "triggers" },
    { identifier: "assigned-to" },
  ]),
);

const update = op({
  id: "op-u",
  seq: 1,
  op: "update",
  kind: "property",
  target_id: "p-assigned",
  fields: { canonical_predicate: "performs" },
  base: { canonical_predicate: "assigned-to" },
});
const current = {
  canonical_predicate: "assigned-to",
  domain_class_id: "c-role",
  range_class_id: "c-process",
};

describe("drSpecOf and the predicate catalog", () => {
  it("maps spec node ids to class ids and reads the catalog", () => {
    expect(spec.classIdByNode.get("business.businessrole")).toBe("c-role");
    expect(spec.nodeByClassId.get("c-event")).toBe("business.businessevent");
    expect(spec.classIdByNode.size).toBe(3);
    expect([...(spec.predicates ?? [])].sort()).toEqual(["assigned-to", "performs", "triggers"]);
  });

  it("has no catalog until the predicates load, or when the taxonomy has none", () => {
    expect(predicateCatalog(undefined)).toBeUndefined();
    expect(predicateCatalog([])).toBeUndefined();
  });

  it("gives an update's current and proposed triples by spec node", () => {
    expect(drTriplesOf(update, spec, current)).toEqual({
      current: {
        source: "business.businessrole",
        predicate: "assigned-to",
        destination: "business.businessprocess",
      },
      proposed: {
        source: "business.businessrole",
        predicate: "performs",
        destination: "business.businessprocess",
      },
    });
  });

  it("edits only property updates and deletes on dr_spec", () => {
    expect(isDrEditable(update, "dr_spec")).toBe(true);
    expect(isDrEditable(op({ ...update, op: "delete" }), "dr_spec")).toBe(true);
    expect(isDrEditable(update, "house")).toBe(false);
    expect(isDrEditable(op({ ...update, op: "create", target_id: null }), "dr_spec")).toBe(false);
    expect(isDrEditable(op({ kind: "class" }), "dr_spec")).toBe(false);
  });
});

describe("checkDrTriple", () => {
  const triple = (source: string, predicate: string, destination: string): DrTriple => ({
    source,
    predicate,
    destination,
  });
  const check = (t: DrTriple, extra: Partial<Parameters<typeof checkDrTriple>[2]> = {}) =>
    checkDrTriple(t, spec, { operation: update, others: [update], ...extra });

  it("accepts a triple of dr_spec classes and a catalog predicate", () => {
    const errors = check(triple("business.businessevent", "triggers", "business.businessprocess"));
    expect(hasTripleErrors(errors)).toBe(false);
  });

  it("names an unknown class, an unknown predicate and empty parts", () => {
    expect(check(triple("business.typo", "triggers", "business.businessrole"))).toEqual({
      source: "No class business.typo in dr_spec",
      destination: undefined,
      predicate: undefined,
    });
    expect(
      check(triple("business.businessrole", "befriends", "business.businessrole")).predicate,
    ).toBe("befriends is not in the predicate catalog");
    expect(check(triple("", "", "")).source).toBe("Required");
    expect(check(triple("", "", "")).predicate).toBe("Required");
  });

  it("refuses a triple that another relationship type already has", () => {
    const existing = [
      {
        id: "p-other",
        identifier: "businessevent_triggers_businessprocess",
        canonical_predicate: "triggers",
        domain_class_id: "c-event",
        range_class_id: "c-process",
      },
    ];
    const errors = check(triple("business.businessevent", "triggers", "business.businessprocess"), {
      existing,
    });
    expect(errors.triple).toMatch(
      /^business\.businessevent\.triggers\.business\.businessprocess already exists as businessevent_triggers_businessprocess/,
    );
    // The target itself may keep its own triple.
    const own = check(triple("business.businessrole", "assigned-to", "business.businessprocess"), {
      existing: [
        {
          ...existing[0],
          id: "p-assigned",
          canonical_predicate: "assigned-to",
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
        external_references: dr("business.businessevent.triggers.business.businessrole"),
      },
    });
    const errors = check(triple("business.businessevent", "triggers", "business.businessrole"), {
      others: [update, other],
    });
    expect(errors.triple).toBe(
      "seq 4 also produces business.businessevent.triggers.business.businessrole.",
    );
  });

  it("refuses an update edited back to the current triple, but not to the proposed one", () => {
    const now = triple("business.businessrole", "assigned-to", "business.businessprocess");
    const proposed = triple("business.businessrole", "performs", "business.businessprocess");
    expect(check(now, { current: now, proposed }).triple).toBe(
      "business.businessrole.assigned-to.business.businessprocess is the current triple. To keep it, reject the update.",
    );
    // An update that leaves the triple alone proposes the current triple itself.
    expect(check(now, { current: now, proposed: now }).triple).toBeUndefined();
  });

  it("refuses every edit without a predicate catalog", () => {
    const noCatalog = { ...spec, predicates: undefined };
    const errors = checkDrTriple(
      triple("business.businessevent", "triggers", "business.businessprocess"),
      noCatalog,
      { operation: update, others: [update] },
    );
    expect(errors.catalog).toMatch(/imported without its predicate catalog/);
    expect(hasTripleErrors(errors)).toBe(true);
  });

  it("refuses a delete's replacement that is the current triple", () => {
    const remove = op({ ...update, op: "delete", fields: {} });
    const now = triple("business.businessrole", "assigned-to", "business.businessprocess");
    expect(check(now, { operation: remove, current: now }).triple).toMatch(
      /is the current triple\. To keep it, reject the delete\./,
    );
  });
});

describe("the edits payload and the decision preview", () => {
  const edited: DrTriple = {
    source: "business.businessevent",
    predicate: "triggers",
    destination: "business.businessprocess",
  };

  it("sends the triple as Context Studio fields", () => {
    expect(drEditFields(edited, spec)).toEqual({
      canonical_predicate: "triggers",
      domain_class_id: "c-event",
      range_class_id: "c-process",
    });
  });

  it("previews DR's decision line, with fields only on an edit", () => {
    expect(decisionPreview(update, edited)).toEqual({
      seq: 1,
      op_id: "op-u",
      status: "applied",
      fields: {
        predicate: "triggers",
        source_spec_node_id: "business.businessevent",
        destination_spec_node_id: "business.businessprocess",
      },
      reason: null,
    });
    expect(decisionPreview(update)).toEqual({
      seq: 1,
      op_id: "op-u",
      status: "applied",
      reason: null,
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

describe("revert", () => {
  it("summarizes what a revert undoes", () => {
    const proposal = createChangeProposal({
      operations: [
        op({ id: "a", op: "create", status: "applied" }),
        op({ id: "b", op: "update", status: "applied" }),
        op({ id: "c", op: "delete", status: "applied", applied_fields: { identifier: "x" } }),
        op({ id: "d", op: "delete", status: "applied" }),
        op({ id: "e", status: "pending" }),
        op({ id: "f", status: "rejected" }),
      ],
    });
    expect(revertSummary(proposal)).toEqual({
      applied: 4,
      created: 1,
      updated: 2,
      deleted: 1,
      edited: 1,
      relationships: 0,
      open: 1,
    });
  });

  it("counts the relationships resolved deletes moved or deleted, for the revert to restore", () => {
    const proposal = createChangeProposal({
      operations: [
        op({ id: "a", op: "delete", kind: "property", status: "applied", resolution: deleted }),
        op({ id: "b", op: "delete", status: "applied" }),
      ],
    });
    expect(revertSummary(proposal)).toMatchObject({ deleted: 2, relationships: 2 });
  });

  it("reads the blockers from a 409 and ignores other errors", () => {
    const blocking = [{ kind: "individual", dependent_id: "i1", referenced_id: "c1" }];
    const conflict = new ApiError("refused", 409, "refused", { message: "refused", blocking });
    expect(revertConflictOf(conflict)).toEqual({ message: "refused", blocking });
    expect(revertConflictOf(new ApiError("x", 409, "can't be undone"))).toEqual({
      message: "can't be undone",
      blocking: [],
    });
    expect(revertConflictOf(new ApiError("boom", 500, "boom"))).toBeUndefined();
    expect(revertConflictOf(new Error("x"))).toBeUndefined();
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
