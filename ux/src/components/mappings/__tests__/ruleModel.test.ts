import { describe, it, expect } from "vitest";
import {
  inferRuleKind,
  lineEntities,
  ruleLine,
  settingsClassIds,
  type Segment,
} from "../ruleModel";

const texts = (segments: Segment[]) =>
  segments.map((s) => ("text" in s ? s.text : `${s.entity}:${s.id}`));

describe("ruleLine", () => {
  it("reads an element rule as a class becoming a class, with its guard and setters", () => {
    const line = ruleLine("element", {
      source_class: "c-actor",
      target_class: "c-person",
      when: { attribute: "a-type", in: ["human", "bot"] },
      set: [
        { attribute: "t-tech", from: "a-tech", suffix: "!" },
        { attribute: "t-note", value: "x" },
      ],
      match: "exactMatch",
    });
    expect(texts(line.source)).toEqual(["class:c-actor"]);
    expect(texts(line.target)).toEqual(["class:c-person"]);
    expect(line.notes.map(texts)).toEqual([
      ["only when", "attribute:a-type", "is", "human or bot"],
      ["sets", "attribute:t-tech", "from", "attribute:a-tech", '+ "!"'],
      ["sets", "attribute:t-note", 'to "x"'],
      ["SKOS match: exactMatch"],
    ]);
  });

  it("reads a not_in guard as is not", () => {
    const line = ruleLine("element", {
      source_class: "a",
      target_class: "b",
      when: { attribute: "t", not_in: ["human"] },
    });
    expect(texts(line.notes[0])).toContain("is not");
  });

  it("reads each other kind", () => {
    expect(texts(ruleLine("identity", { predicate: "p", target_class: "c" }).target)).toEqual([
      "class:c",
    ]);
    expect(
      texts(
        ruleLine("containment", { relationship_type: "r", parent: "source", mode: "strict" })
          .target,
      ),
    ).toEqual(["parent is the source end", "(strict)"]);
    const placement = ruleLine("placement", {
      relationship_type: "r",
      host: "source",
      target_class: "c",
    });
    expect(texts(placement.source)).toEqual(["property:r"]);
    expect(texts(placement.target)).toEqual(["class:c", "one per host (the source end hosts)"]);
    expect(lineEntities(placement)).toEqual([
      { entity: "property", id: "r" },
      { entity: "class", id: "c" },
    ]);
    const fold = ruleLine("fold", { predicate: "p", folded: "target", classes: ["c1", "c2"] });
    expect(texts(fold.notes[0])).toEqual(["only for", "class:c1", "class:c2"]);
    const relationship = ruleLine("relationship", {
      predicate: "p",
      target_relation: "q",
      direction: "flip",
      label: "uses",
    });
    expect(texts(relationship.target)).toEqual(["predicate:q"]);
    expect(relationship.notes.map(texts)).toEqual([["flips its direction"], ['labelled "uses"']]);
    const derived = ruleLine("derived", {
      via_classes: ["v"],
      from: { predicate: "p1", via_end: "source" },
      to: { predicate: "p2", via_end: "target", target_classes: ["t"] },
      target_relation: "q",
      label: "calls",
    });
    expect(texts(derived.source)).toEqual(["via", "class:v"]);
    expect(derived.notes.map(texts)).toEqual([
      ["first", "predicate:p1", "via its source end"],
      ["then", "predicate:p2", "via its target end", "to", "class:t"],
      ['labelled "calls"'],
    ]);
  });

  it("never throws on missing or malformed params", () => {
    expect(ruleLine("element", null)).toEqual({ source: [], target: [], notes: [] });
    expect(ruleLine(undefined, { source_class: "a" })).toEqual({
      source: [],
      target: [],
      notes: [],
    });
    expect(() => ruleLine("derived", { via_classes: "x", from: 3 })).not.toThrow();
  });

  it("lists every entity a line names, by role", () => {
    const line = ruleLine("element", {
      source_class: "c1",
      target_class: "c2",
      when: { attribute: "a1", in: ["x"] },
    });
    expect(lineEntities(line)).toEqual([
      { entity: "class", id: "c1" },
      { entity: "class", id: "c2" },
      { entity: "attribute", id: "a1" },
    ]);
  });
});

describe("inferRuleKind", () => {
  it("knows each kind from its params", () => {
    expect(inferRuleKind({ source_class: "a", target_class: "b" })).toBe("element");
    expect(inferRuleKind({ predicate: "p", target_class: "c" })).toBe("identity");
    expect(inferRuleKind({ relationship_type: "r" })).toBe("containment");
    expect(inferRuleKind({ relationship_type: "r", host: "source", target_class: "c" })).toBe(
      "placement",
    );
    expect(inferRuleKind({ host: "target" })).toBe("placement");
    expect(inferRuleKind({ predicate: "p", folded: "source" })).toBe("fold");
    expect(inferRuleKind({ predicate: "p", target_relation: "q" })).toBe("relationship");
    expect(inferRuleKind({ via_classes: ["a"], target_relation: "q" })).toBe("derived");
    expect(inferRuleKind({})).toBeUndefined();
  });
});

describe("settingsClassIds", () => {
  it("reads merge_by_name", () => {
    expect(settingsClassIds({ merge_by_name: ["a", "b"], fold_depth: 2 })).toEqual(["a", "b"]);
    expect(settingsClassIds(undefined)).toEqual([]);
  });
});
