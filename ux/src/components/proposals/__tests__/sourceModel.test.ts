/**
 * Extraction proposals beside their sources (#1555), in the browser: source
 * passages in evidence, a quote placed in its page's text, near matches, the
 * ends of a relationship create, and what a bulk accept leaves for a choice.
 */
import { describe, it, expect } from "vitest";
import { createProposedOperation } from "@/api/services/__tests__/fixtures/proposals.fixtures";
import {
  CREATE_NEW,
  alsoOnLabel,
  chosenAlternative,
  defaultNearMatchChoice,
  isNearMatch,
  lacksPassage,
  matchText,
  matchedAlternative,
  nearMatchHeldIds,
  nearMatchHeldNote,
  nearMatchesOf,
  noPassageHeldIds,
  noPassageHeldNote,
  pageAt,
  placePassage,
  plainEvidenceOf,
  relationshipEnds,
  relationshipEndsNote,
  sectionAt,
  sourcePassagesOf,
  titleClashOf,
  type PossibleDuplicate,
  type SourcePassage,
} from "../sourceModel";

const passage = (page: number | null, start = 10, end = 20, quote?: string): SourcePassage => ({
  sourceId: "src-1",
  page,
  start,
  end,
  quote,
});

const fridge = createProposedOperation({
  id: "op-fridge",
  seq: 1,
  op: "create",
  kind: "individual",
  target_id: null,
  ref: "fridge",
  fields: { title: "Whirlpool WRF555SDFZ", class_ids: ["class-1"] },
  alternatives: [
    { kind: "existing", entity_id: "ind-2", similarity: 0.81, title: "Garage fridge" },
    { kind: "existing", entity_id: "ind-1", similarity: 0.93, title: "Kitchen refrigerator" },
  ],
});
const filter = createProposedOperation({
  id: "op-filter",
  seq: 2,
  op: "create",
  kind: "individual",
  target_id: null,
  ref: "filter",
  fields: { title: "EveryDrop Filter 1", class_ids: ["class-1"] },
});
const uses = createProposedOperation({
  id: "op-uses",
  seq: 3,
  op: "create",
  kind: "relationship",
  target_id: null,
  fields: { property_definition_id: "prop-1", source_id: "$fridge", target_id: "$filter" },
});
const madeBy = createProposedOperation({
  id: "op-made-by",
  seq: 4,
  op: "create",
  kind: "relationship",
  target_id: null,
  fields: { property_definition_id: "prop-1", source_id: "ind-9", target_id: "$filter" },
});

describe("source passages in evidence", () => {
  const op = createProposedOperation({
    evidence: [
      { source_id: "src-1", page: 5, start: 100, end: 135, quote: "French door refrigerator" },
      { quote: "A plain quote", url: "https://example.com" },
      { source_id: "src-1", page: 54, start: 9000, end: 9040 },
    ],
  });

  it("reads passages apart from plain evidence, in their order", () => {
    expect(sourcePassagesOf(op)).toEqual([
      { sourceId: "src-1", page: 5, start: 100, end: 135, quote: "French door refrigerator" },
      { sourceId: "src-1", page: 54, start: 9000, end: 9040, quote: undefined },
    ]);
    expect(plainEvidenceOf(op)).toEqual([{ quote: "A plain quote", url: "https://example.com" }]);
  });

  it("names the further passages' pages, leaving out the first's", () => {
    expect(alsoOnLabel([passage(5)])).toBeUndefined();
    expect(alsoOnLabel([passage(5), passage(55)])).toBe("Also on p. 55");
    expect(alsoOnLabel([passage(5), passage(54), passage(1), passage(5)])).toBe(
      "Also on pp. 1, 54",
    );
    expect(alsoOnLabel([passage(5), passage(5)])).toBe("Also 1 more passage on this page");
    expect(alsoOnLabel([passage(null), passage(null), passage(null)])).toBe("Also 2 more passages");
  });

  it("lists only the shown passage's source's pages, and counts the other sources", () => {
    const other = (sourceId: string, page: number): SourcePassage => ({
      ...passage(page),
      sourceId,
    });
    // Page 9 of another source is not "p. 9" of this one.
    expect(alsoOnLabel([passage(5), other("src-2", 9)])).toBe("Also in 1 other source");
    expect(alsoOnLabel([passage(5), passage(54), other("src-2", 9), other("src-3", 1)])).toBe(
      "Also on p. 54; also in 2 other sources",
    );
    expect(alsoOnLabel([passage(5), other("src-2", 9), other("src-2", 12)])).toBe(
      "Also in 1 other source",
    );
  });

  it("finds a passage's page and section from the source's offsets", () => {
    expect(pageAt(0, [0, 100, 200])).toBe(1);
    expect(pageAt(150, [0, 100, 200])).toBe(2);
    expect(pageAt(250, [0, 100, 200])).toBe(3);
    expect(pageAt(5, [])).toBeNull();
    const headings = [
      { start: 0, title: "Safety" },
      { start: 120, title: "Parts and features" },
    ];
    expect(sectionAt(130, headings)).toBe("Parts and features");
    expect(sectionAt(10, headings)).toBe("Safety");
  });
});

describe("placing a quote in its page's text", () => {
  const page = { text: "Thank you. Your French door fridge is here.", start: 1000 };

  it("highlights the quote at its offsets, with the text around it", () => {
    const placed = placePassage(passage(5, 1016, 1034, "French door fridge"), { text: page });
    expect(placed).toEqual({
      before: "Thank you. Your ",
      quote: "French door fridge",
      after: " is here.",
      placed: true,
    });
  });

  it("shows the quote alone when the text at its offsets differs", () => {
    const placed = placePassage(passage(5, 1016, 1033, "Something else"), { text: page });
    expect(placed).toEqual({ before: "", quote: "Something else", after: "", placed: false });
  });

  it("shows the quote alone without the source's text, or outside it", () => {
    expect(placePassage(passage(5, 1016, 1033, "French door fridge")).placed).toBe(false);
    expect(placePassage(passage(5, 5000, 5010, "x"), { text: page }).placed).toBe(false);
  });

  it("cuts long text either side at a word", () => {
    const long = { text: `${"word ".repeat(100)}QUOTE${" more".repeat(100)}`, start: 0 };
    const placed = placePassage(passage(1, 500, 505, "QUOTE"), { text: long });
    expect(placed.placed).toBe(true);
    expect(placed.before.startsWith("…word")).toBe(true);
    expect(placed.after.endsWith("more…")).toBe(true);
  });
});

describe("near matches", () => {
  it("lists an individual create's alternatives, most alike first", () => {
    expect(isNearMatch(fridge)).toBe(true);
    expect(isNearMatch(filter)).toBe(false);
    expect(nearMatchesOf(fridge).map((a) => a.entity_id)).toEqual(["ind-1", "ind-2"]);
  });

  it("opens on the most alike existing individual, and sends it as the chosen alternative", () => {
    expect(defaultNearMatchChoice(fridge)).toBe("ind-1");
    expect(chosenAlternative("ind-1")).toEqual({ kind: "existing", entity_id: "ind-1" });
    expect(chosenAlternative(CREATE_NEW)).toBeUndefined();
  });

  it("opens on Create new when no alternative still exists", () => {
    const gone = { ...fridge, alternatives: [{ kind: "existing" as const, entity_id: "x" }] };
    expect(defaultNearMatchChoice(gone)).toBe(CREATE_NEW);
  });

  it("knows the existing individual a matched create applied as", () => {
    const applied = {
      ...fridge,
      status: "applied" as const,
      matched: true,
      result_entity_id: "ind-1",
    };
    expect(matchedAlternative(applied)?.title).toBe("Kitchen refrigerator");
    expect(matchedAlternative(fridge)).toBeUndefined();
  });
});

describe("near matches found since a create was proposed (#2135)", () => {
  const found = (extra: Partial<PossibleDuplicate> = {}): PossibleDuplicate => ({
    individual_id: "ind-late",
    title: "Fridge",
    class_ids: ["c-1"],
    class_titles: ["Appliance"],
    matched_by: "key",
    similarity: null,
    same_class: true,
    offered: false,
    created_at: "2026-12-08T11:50:00Z",
    proposal_id: "prop-landed",
    proposal_title: "First extraction",
    ...extra,
  });
  const plain = createProposedOperation({
    id: "op-plain",
    op: "create",
    kind: "individual",
    target_id: null,
    ref: "plain",
    fields: { title: "Fridges", class_ids: ["c-1"] },
  });

  it("joins extraction's matches, after them, each with how it was found", () => {
    const withLate = {
      ...fridge,
      possible_duplicates: [found(), found({ individual_id: "ind-1", offered: true })],
    };
    const matches = nearMatchesOf(withLate);
    expect(matches.map((a) => a.entity_id)).toEqual(["ind-1", "ind-2", "ind-late"]);
    expect(matches[0].found?.offered).toBe(true);
    expect(matches[2]).toMatchObject({
      kind: "existing",
      title: "Fridge",
      found: { offered: false },
    });
  });

  it("makes a create with only a late match a near match, opening on it", () => {
    const late = { ...plain, possible_duplicates: [found()] };
    expect(isNearMatch(plain)).toBe(false);
    expect(isNearMatch(late)).toBe(true);
    expect(defaultNearMatchChoice(late)).toBe("ind-late");
  });

  it("opens on Create new when the only late match is in another class", () => {
    const other = found({ same_class: false, class_titles: ["Room"] });
    const late = { ...plain, possible_duplicates: [other] };
    expect(isNearMatch(late)).toBe(true);
    expect(nearMatchesOf(late).map((a) => a.entity_id)).toEqual(["ind-late"]);
    expect(defaultNearMatchChoice(late)).toBe(CREATE_NEW);
    // A same-class late match after it is chosen instead
    const both = {
      ...plain,
      possible_duplicates: [other, found({ individual_id: "ind-same" })],
    };
    expect(defaultNearMatchChoice(both)).toBe("ind-same");
  });

  it("is held by a bulk accept like extraction's near matches", () => {
    const late = { ...plain, possible_duplicates: [found()] };
    expect([...nearMatchHeldIds([late, filter])]).toEqual(["op-plain"]);
    expect(nearMatchHeldNote([late])).toBe("1 near match is left for you to decide.");
  });

  it("offers a failed create the individual it clashed with on its title, chosen first", () => {
    const clash = found({ individual_id: "ind-clash", matched_by: "title", title: "Fridges" });
    const failed = {
      ...fridge,
      status: "failed" as const,
      possible_duplicates: [found({ matched_by: "similarity", similarity: 0.9 }), clash],
    };
    expect(titleClashOf(failed)?.entity_id).toBe("ind-clash");
    expect(defaultNearMatchChoice(failed)).toBe("ind-clash");
    expect(titleClashOf({ ...failed, status: "pending" })).toBeUndefined();
  });

  it("knows the individual a create applied as once the server keeps it as an alternative", () => {
    const applied = {
      ...plain,
      status: "applied" as const,
      matched: true,
      result_entity_id: "ind-late",
      alternatives: [{ kind: "existing" as const, entity_id: "ind-late", title: "Fridge" }],
      possible_duplicates: [],
    };
    expect(matchedAlternative(applied)?.title).toBe("Fridge");
  });

  it("says how each matched", () => {
    expect(matchText(found({ matched_by: "title" }))).toBe("same title, in Appliance");
    expect(matchText(found({ matched_by: "title", same_class: false }))).toBe(
      "same title, but in Appliance: another class",
    );
    expect(matchText(found())).toBe(
      "same name once case, plurals and suffixes are ignored, in Appliance",
    );
    expect(matchText(found({ matched_by: "similarity", similarity: 0.912 }))).toBe(
      "similar title (similarity 0.91), in Appliance",
    );
  });
});

describe("a relationship create's ends", () => {
  const ops = [fridge, filter, uses, madeBy];

  it("says which ends are new in the proposal and which follow a near match", () => {
    const ends = relationshipEnds(uses, ops);
    expect(ends.map((e) => [e.role, e.kind, e.seq])).toEqual([
      ["source", "near", 1],
      ["target", "new", 2],
    ]);
    expect(relationshipEndsNote(ends)).toBe(
      "Source is #1, a near match: it follows the choice made there; target is new in this proposal (#2). Rejecting #1 or #2 leaves this relationship unable to apply.",
    );
  });

  it("names an existing end and a matched one", () => {
    expect(relationshipEnds(madeBy, ops)[0].kind).toBe("existing");
    const matched = {
      ...fridge,
      status: "applied" as const,
      matched: true,
      result_entity_id: "ind-1",
    };
    const ends = relationshipEnds(uses, [matched, filter, uses]);
    expect(relationshipEndsNote(ends)).toContain(
      "Source is #1, which used the existing Kitchen refrigerator",
    );
  });

  it("has no ends for other operations", () => {
    expect(relationshipEnds(fridge, ops)).toEqual([]);
  });
});

describe("what a bulk accept leaves for a near-match choice", () => {
  it("holds awaiting near matches and the operations that name them", () => {
    expect([...nearMatchHeldIds([fridge, filter, uses, madeBy])]).toEqual(["op-fridge", "op-uses"]);
  });

  it("looks for the near match's $ref only in id fields", () => {
    // A title that happens to read like the ref is just text: "$ref" resolves only in id fields.
    const named = createProposedOperation({
      id: "op-named",
      op: "create",
      kind: "individual",
      target_id: null,
      fields: { title: "$fridge", description: "$fridge" },
    });
    expect(nearMatchHeldIds([fridge, named]).has("op-named")).toBe(false);
  });

  it("holds nothing once the near match is decided", () => {
    const decided = { ...fridge, status: "applied" as const };
    expect(nearMatchHeldIds([decided, filter, uses]).size).toBe(0);
  });

  it("says what it left (near matches)", () => {
    expect(nearMatchHeldNote([])).toBeUndefined();
    expect(nearMatchHeldNote([fridge])).toBe("1 near match is left for you to decide.");
    expect(nearMatchHeldNote([fridge, fridge, uses])).toBe(
      "2 near matches are left for you to decide, with 1 operation that names one.",
    );
  });
});

describe("what names a class the proposal creates (#1983)", () => {
  const classCreate = (id: string, ref: string, extra: Record<string, unknown> = {}) =>
    createProposedOperation({
      id,
      op: "create",
      kind: "class",
      target_id: null,
      ref,
      fields: { title: ref, concept_scheme_id: "scheme-1", ...extra },
      no_passage: id === "op-a",
    });
  const a = classCreate("op-a", "a");
  const b = classCreate("op-b", "b", { distinguish_from: [{ class_id: "$a", when: "x" }] });
  const back = createProposedOperation({
    id: "op-back",
    op: "update",
    kind: "class",
    target_id: "$a",
    fields: { distinguish_from: [{ class_id: "$b", when: "y" }] },
  });

  it("holds a class naming it in distinguish_from, and an update that targets it", () => {
    expect([...noPassageHeldIds([a, b, back])].sort()).toEqual(["op-a", "op-b", "op-back"]);
  });
});

describe("what a bulk accept holds back for want of a passage (#1575)", () => {
  const unplaced = { ...filter, no_passage: true };

  it("reads the server's no_passage flag", () => {
    expect(lacksPassage(unplaced)).toBe(true);
    expect(lacksPassage(filter)).toBe(false);
  });

  it("holds awaiting operations without a passage and the operations that name them", () => {
    expect([...noPassageHeldIds([filter, unplaced, uses, madeBy])].sort()).toEqual(
      ["op-filter", "op-made-by", "op-uses"].sort(),
    );
    expect(noPassageHeldIds([filter, uses]).size).toBe(0);
  });

  it("holds nothing once it is decided", () => {
    const decided = { ...unplaced, status: "rejected" as const };
    expect(noPassageHeldIds([decided, uses, madeBy]).size).toBe(0);
  });

  // A schema extraction's class without a passage, and what names it
  const unplacedClass = createProposedOperation({
    id: "op-c1",
    seq: 10,
    op: "create",
    kind: "class",
    target_id: null,
    ref: "c1",
    fields: { title: "Fixture", concept_scheme_id: "scheme-1" },
    no_passage: true,
  });
  const relationshipType = (id: string, fields: Record<string, unknown>, ref?: string) =>
    createProposedOperation({
      id,
      op: "create",
      kind: "property",
      target_id: null,
      ref,
      fields: { identifier: id, predicate_id: "pred-1", ...fields },
    });

  it("holds what names it as a relationship type's domain or range", () => {
    const byDomain = relationshipType("op-domain", {
      domain_class_id: "$c1",
      range_class_id: "c9",
    });
    const byRange = relationshipType("op-range", { domain_class_id: "c9", range_class_id: "$c1" });
    const other = relationshipType("op-other", { domain_class_id: "c9", range_class_id: "c8" });
    expect([...noPassageHeldIds([unplacedClass, byDomain, byRange, other])].sort()).toEqual(
      ["op-c1", "op-domain", "op-range"].sort(),
    );
  });

  it("holds what names it in a list of ids", () => {
    const member = createProposedOperation({
      id: "op-member",
      op: "create",
      kind: "individual",
      target_id: null,
      fields: { title: "Kitchen faucet", class_ids: ["class-1", "$c1"] },
    });
    expect([...noPassageHeldIds([unplacedClass, member])].sort()).toEqual(
      ["op-c1", "op-member"].sort(),
    );
  });

  it("holds what names a held operation, transitively, whatever the order", () => {
    // The relationship names the individual, which names the held class
    const link = createProposedOperation({
      id: "op-link",
      op: "create",
      kind: "relationship",
      target_id: null,
      fields: { property_definition_id: "prop-1", source_id: "$faucet", target_id: "ind-9" },
    });
    const faucet = createProposedOperation({
      id: "op-faucet",
      op: "create",
      kind: "individual",
      target_id: null,
      ref: "faucet",
      fields: { title: "Kitchen faucet", class_ids: ["$c1"] },
    });
    expect([...noPassageHeldIds([link, faucet, unplacedClass])].sort()).toEqual(
      ["op-c1", "op-faucet", "op-link"].sort(),
    );
  });

  it("says how many it held back", () => {
    expect(noPassageHeldNote([])).toBeUndefined();
    expect(noPassageHeldNote([unplaced])).toBe(
      "Held back 1 operation without a passage: accept it on its own.",
    );
    expect(noPassageHeldNote([unplaced, unplaced, uses])).toBe(
      "Held back 2 operations without a passage, with 1 that names one: accept each on its own.",
    );
    expect(noPassageHeldNote([uses, madeBy])).toBe(
      "Held back 2 operations that name an operation without a passage.",
    );
  });
});
