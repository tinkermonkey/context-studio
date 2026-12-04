/**
 * How a "$ref" to a create of the proposal reads once that create has been
 * applied (#1763): created by the proposal, or the existing individual used.
 */
import { describe, it, expect } from "vitest";
import { createProposedOperation } from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { newInProposal } from "../ReviewChange";

const create = createProposedOperation({
  id: "op-fridge",
  seq: 1,
  op: "create",
  kind: "individual",
  target_id: null,
  ref: "fridge",
  fields: { title: "Whirlpool WRF555SDFZ" },
  alternatives: [
    { kind: "existing", entity_id: "ind-1", similarity: 0.93, title: "Kitchen refrigerator" },
  ],
});

describe("newInProposal", () => {
  it("is nothing for an id that is not a $ref to a create", () => {
    expect(newInProposal("ind-1", [create])).toBeUndefined();
    expect(newInProposal("$other", [create])).toBeUndefined();
  });

  it("calls a create that has not been applied new in this proposal", () => {
    expect(newInProposal("$fridge", [create])).toBe(
      "#1 Whirlpool WRF555SDFZ (new in this proposal)",
    );
  });

  it("says a create that was applied was created by this proposal", () => {
    const applied = { ...create, status: "applied" as const, result_entity_id: "ind-9" };
    expect(newInProposal("$fridge", [applied])).toBe(
      "#1 Whirlpool WRF555SDFZ (created by this proposal)",
    );
  });

  it("names the existing individual a matched create used", () => {
    const matched = {
      ...create,
      status: "applied" as const,
      matched: true,
      result_entity_id: "ind-1",
    };
    expect(newInProposal("$fridge", [matched])).toBe(
      "#1 Whirlpool WRF555SDFZ (used the existing Kitchen refrigerator)",
    );
  });
});
