/** #2228: what a corrected attribute value is, and the edit that carries the corrections. */
import { describe, it, expect } from "vitest";
import { statusAttribute } from "@/test/entityPageHandlers";
import {
  editorKind,
  editorText,
  isUnparsed,
  parseValue,
  refusedIdentifier,
  unparsedIdentifiers,
  valuesPayload,
} from "../attributeEdit";
import { correctedValues } from "../reviewModel";
import { createProposedOperation } from "@/api/services/__tests__/fixtures/proposals.fixtures";

const attribute = (datatype: string, allowed: string[] | null = null) => ({
  ...statusAttribute,
  datatype,
  allowed_values: allowed,
});

describe("editorKind", () => {
  it("gives an attribute with allowed values a select, whatever its datatype", () => {
    expect(editorKind(attribute("string", ["open", "done"]))).toBe("select");
    expect(editorKind(attribute("integer", ["1", "2"]))).toBe("select");
  });

  it("gives each scalar datatype its own editor, and arrays and objects none", () => {
    for (const datatype of ["string", "number", "integer", "boolean", "date"]) {
      expect(editorKind(attribute(datatype))).toBe(datatype);
    }
    expect(editorKind(attribute("array"))).toBeUndefined();
    expect(editorKind(attribute("object"))).toBeUndefined();
  });
});

describe("parseValue", () => {
  it("keeps text as text", () => {
    expect(parseValue(attribute("string"), "  as typed ")).toBe("  as typed ");
  });

  it("reads numbers, whole ones for an integer", () => {
    expect(parseValue(attribute("number"), "2.5")).toBe(2.5);
    expect(parseValue(attribute("integer"), "7")).toBe(7);
    expect(parseValue(attribute("integer"), "7.5")).toEqual({
      unparsed: "7.5",
      problem: "Enter a whole number.",
    });
    expect(isUnparsed(parseValue(attribute("number"), ""))).toBe(true);
    expect(isUnparsed(parseValue(attribute("number"), "abc"))).toBe(true);
  });

  it("reads true and false, and an allowed value as the server matches it", () => {
    expect(parseValue(attribute("boolean"), "true")).toBe(true);
    expect(parseValue(attribute("boolean"), "false")).toBe(false);
    expect(parseValue(attribute("integer", ["1", "3"]), "3")).toBe(3);
  });

  it("takes a date only as YYYY-MM-DD", () => {
    expect(parseValue(attribute("date"), "2026-12-21")).toBe("2026-12-21");
    expect(parseValue(attribute("date"), "21/12/2026")).toEqual({
      unparsed: "21/12/2026",
      problem: "Enter a date (YYYY-MM-DD).",
    });
  });
});

describe("editorText", () => {
  it("writes a value as its editor holds it", () => {
    expect(editorText("open")).toBe("open");
    expect(editorText(3)).toBe("3");
    expect(editorText(false)).toBe("false");
    expect(editorText(null)).toBe("");
    expect(editorText({ unparsed: "x", problem: "Enter a number." })).toBe("x");
  });
});

describe("the edit's data_properties", () => {
  it("is the whole set, the corrections over the values as they stand", () => {
    expect(valuesPayload({ status: "open", size: 2 }, { status: "done" })).toEqual({
      status: "done",
      size: 2,
    });
  });

  it("is nothing while nothing was corrected", () => {
    expect(valuesPayload({ status: "open" }, undefined)).toBeUndefined();
    expect(valuesPayload({ status: "open" }, {})).toBeUndefined();
  });

  it("lists the corrections that don't parse yet", () => {
    expect(
      unparsedIdentifiers({ size: { unparsed: "x", problem: "Enter a number." }, status: "done" }),
    ).toEqual(["size"]);
  });
});

describe("refusedIdentifier", () => {
  it("finds the attribute a refusal names, as the server quotes it", () => {
    const message = "seq 2: data_properties 'component_status' allows only ['open', 'done']";
    expect(refusedIdentifier(message, ["status", "component_status"])).toBe("component_status");
    expect(refusedIdentifier("Something else went wrong", ["status"])).toBeUndefined();
  });
});

describe("correctedValues", () => {
  const operation = (fields: Record<string, unknown>) =>
    createProposedOperation({
      op: "update",
      kind: "individual",
      status: "applied",
      base: { data_properties: { size: 1, colour: "red" } },
      fields: { data_properties: { size: 2 } },
      ...fields,
    });

  it("lists the values applied other than proposed", () => {
    const applied = operation({
      applied_fields: { data_properties: { size: 3, colour: "red" } },
    });
    // colour was carried over from the individual unchanged: not a correction.
    expect(correctedValues(applied)).toEqual({ size: 3 });
  });

  it("is empty for an operation applied as proposed, or not applied", () => {
    expect(
      correctedValues(operation({ applied_fields: { data_properties: { size: 2 } } })),
    ).toEqual({});
    expect(correctedValues(operation({ status: "pending", applied_fields: null }))).toEqual({});
  });
});
