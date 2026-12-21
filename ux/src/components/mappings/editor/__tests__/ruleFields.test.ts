import { describe, it, expect } from "vitest";
import { RULE_FIELDS, SETTINGS_FIELDS, cleanParams, missingFields } from "../ruleFields";

describe("cleanParams", () => {
  it("leaves out optional parts left empty", () => {
    expect(
      cleanParams(RULE_FIELDS.element, {
        source_class: "c-a",
        target_class: "c-b",
        when: {},
        set: [{ attribute: "", value: "" }],
        match: "",
      }),
    ).toEqual({ source_class: "c-a", target_class: "c-b" });
  });

  it("keeps a guard with an attribute, and setters with one", () => {
    const set = [{ attribute: "t-a", value: "x" }];
    const when = { attribute: "s-a", in: ["human"] };
    expect(
      cleanParams(RULE_FIELDS.element, { source_class: "c-a", target_class: "c-b", when, set }),
    ).toEqual({ source_class: "c-a", target_class: "c-b", when, set });
  });

  it("cleans a derived rule's legs", () => {
    expect(
      cleanParams(RULE_FIELDS.derived, {
        via_classes: ["c-v"],
        from: { predicate: "p-1", via_end: "target", target_classes: [] },
        to: { predicate: "p-2", via_end: "source" },
        target_relation: "p-t",
        label: "uses",
      }),
    ).toEqual({
      via_classes: ["c-v"],
      from: { predicate: "p-1", via_end: "target" },
      to: { predicate: "p-2", via_end: "source" },
      target_relation: "p-t",
      label: "uses",
    });
  });

  it("drops settings with nothing in them", () => {
    expect(cleanParams(SETTINGS_FIELDS, { merge_by_name: [], fold_depth: 2 })).toEqual({
      fold_depth: 2,
    });
  });
});

describe("missingFields", () => {
  it("names the required fields left empty", () => {
    expect(missingFields(RULE_FIELDS.relationship, { predicate: "p-1" })).toEqual([
      "Target relation",
      "Direction",
    ]);
  });

  it("asks a placement rule for all three of its fields", () => {
    expect(missingFields(RULE_FIELDS.placement, {})).toEqual([
      "Source relationship type",
      "Host is the",
      "Instance class",
    ]);
    expect(
      missingFields(RULE_FIELDS.placement, {
        relationship_type: "r-1",
        host: "target",
        target_class: "c-1",
      }),
    ).toEqual([]);
  });

  it("names a leg's own missing fields", () => {
    expect(
      missingFields(RULE_FIELDS.derived, {
        via_classes: ["c-v"],
        from: { predicate: "p-1" },
        to: { predicate: "p-2", via_end: "source" },
        target_relation: "p-t",
        label: "uses",
      }),
    ).toEqual(["First link: Via its"]);
  });

  it("names a guard with no values, and a setter with nothing to set", () => {
    const params = cleanParams(RULE_FIELDS.element, {
      source_class: "c-a",
      target_class: "c-b",
      when: { attribute: "s-a", in: [] },
      set: [{ attribute: "t-a", value: "" }],
    });
    expect(missingFields(RULE_FIELDS.element, params)).toEqual([
      "Only when: values",
      "Sets: a value or where it comes from",
    ]);
    expect(
      missingFields(RULE_FIELDS.element, {
        ...params,
        when: { attribute: "s-a", not_in: ["robot"] },
        set: [{ attribute: "t-a", from_name: true }],
      }),
    ).toEqual([]);
  });

  it("asks for nothing in the settings", () => {
    expect(missingFields(SETTINGS_FIELDS, {})).toEqual([]);
  });
});
