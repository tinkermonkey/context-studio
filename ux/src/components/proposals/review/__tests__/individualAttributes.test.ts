import { describe, it, expect } from "vitest";
import { createProposedOperation } from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { statusAttribute } from "@/test/entityPageHandlers";
import {
  attributesByIdentifier,
  individualClassIds,
  isIndividualValues,
} from "../individualAttributes";

const attribute = (id: string, classId: string, identifier: string) => ({
  ...statusAttribute,
  id,
  class_id: classId,
  identifier,
});

describe("individualClassIds", () => {
  it("takes the classes an operation sets, an edit's over the proposed", () => {
    const op = createProposedOperation({
      op: "update",
      kind: "individual",
      target_id: "ind-1",
      fields: { class_ids: ["class-a"] },
      applied_fields: { class_ids: ["class-b"] },
    });
    expect(individualClassIds(op, ["class-target"])).toEqual(["class-b"]);
  });

  it("falls back to the target's classes, and to none while they are unknown", () => {
    const op = createProposedOperation({
      op: "update",
      kind: "individual",
      target_id: "ind-1",
      fields: { data_properties: { status: "done" } },
    });
    expect(individualClassIds(op, ["class-target"])).toEqual(["class-target"]);
    expect(individualClassIds(op, undefined)).toEqual([]);
  });
});

describe("isIndividualValues", () => {
  it("is an individual create or update", () => {
    expect(isIndividualValues(createProposedOperation({ op: "update", kind: "individual" }))).toBe(
      true,
    );
    expect(isIndividualValues(createProposedOperation({ op: "delete", kind: "individual" }))).toBe(
      false,
    );
    expect(isIndividualValues(createProposedOperation({ op: "update", kind: "class" }))).toBe(
      false,
    );
  });
});

describe("attributesByIdentifier", () => {
  const lineage = (id: string) => (id === "child" ? ["child", "parent"] : [id]);

  it("gives a class its own attributes and its ancestors'", () => {
    const byId = attributesByIdentifier(["child"], lineage, [
      attribute("a1", "parent", "status"),
      attribute("a2", "child", "protocol"),
      attribute("a3", "other", "colour"),
    ]);
    expect([...byId.keys()].sort()).toEqual(["protocol", "status"]);
  });

  it("lets the nearest class's attribute win over an ancestor's of the same identifier", () => {
    const byId = attributesByIdentifier(["child"], lineage, [
      attribute("a1", "parent", "status"),
      attribute("a2", "child", "status"),
    ]);
    expect(byId.get("status")?.id).toBe("a2");
  });
});
