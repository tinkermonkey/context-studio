/** The check behind the drawer's warning (#1934), and where an added operation or fix goes. */
import { describe, it, expect } from "vitest";
import type { Mapping, MappingRule, SuggestedFix } from "@/api/services/mappings";
import {
  createChangeProposal,
  createProposedOperation,
} from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { seqsFor } from "@/api/hooks/proposals/useProposalMutations";
import { existingRuleChange, isEditable } from "../existingChange";
import { fixDraft } from "../../MappingRules";

const mapping = { id: "map-1" } as Mapping;
const rule = { id: "r-1" } as MappingRule;

const proposal = (...operations: ReturnType<typeof createProposedOperation>[]) =>
  createChangeProposal({ operations });

describe("existingRuleChange", () => {
  it("finds the proposal's operation on the rule", () => {
    const onRule = createProposedOperation({
      id: "o-2",
      seq: 2,
      kind: "mapping_rule",
      target_id: "r-1",
    });
    const found = existingRuleChange(
      proposal(createProposedOperation({ seq: 1, kind: "mapping_rule", target_id: "r-9" }), onRule),
      mapping,
      rule,
    );
    expect(found?.id).toBe("o-2");
  });

  it("finds a settings change when there is no rule", () => {
    const settings = createProposedOperation({ id: "o-s", kind: "mapping", target_id: "map-1" });
    expect(existingRuleChange(proposal(settings), mapping, undefined)?.id).toBe("o-s");
    // A settings change is not a change to a rule, nor a rule's to the settings
    expect(existingRuleChange(proposal(settings), mapping, rule)).toBeUndefined();
  });

  it("leaves out withdrawn operations, other kinds and no proposal", () => {
    const withdrawn = createProposedOperation({
      kind: "mapping_rule",
      target_id: "r-1",
      status: "withdrawn",
    });
    const sameId = createProposedOperation({ kind: "class", target_id: "r-1" });
    expect(existingRuleChange(proposal(withdrawn, sameId), mapping, rule)).toBeUndefined();
    expect(existingRuleChange(undefined, mapping, rule)).toBeUndefined();
  });

  it("can edit only a pending or failed operation", () => {
    expect(isEditable(createProposedOperation({ status: "pending" }))).toBe(true);
    expect(isEditable(createProposedOperation({ status: "failed" }))).toBe(true);
    expect(isEditable(createProposedOperation({ status: "applied" }))).toBe(false);
    expect(isEditable(createProposedOperation({ status: "rejected" }))).toBe(false);
  });
});

describe("seqsFor", () => {
  it("adds after the last operation", () => {
    expect(seqsFor([1, 3], 2)).toEqual([4, 5]);
    expect(seqsFor([], 1)).toEqual([1]);
  });

  it("adds ahead of an operation, in the highest free seqs below it", () => {
    expect(seqsFor([1, 3], 1, 3)).toEqual([2]);
    expect(seqsFor([1, 2, 5], 2, 5)).toEqual([3, 4]);
    expect(seqsFor([1, 3], 1, 1)).toEqual([0]);
  });

  it("adds after the last when nothing below is free", () => {
    expect(seqsFor([0, 1], 1, 1)).toEqual([2]);
  });
});

describe("fixDraft", () => {
  const into = { proposal: { id: "p-1", title: "Drop persona" }, before: 1 };
  const fix = (seq: number) =>
    ({
      kind: "rule_delete",
      summary: "Delete the rule",
      operation: { seq, op: "delete", kind: "mapping_rule", target_id: "r-1" },
    }) as unknown as SuggestedFix;

  it("goes ahead of the change it unblocks, whatever seq the server suggested", () => {
    // The server falls back to after the proposal's last operation when nothing
    // below the change is free; the draft still aims ahead of the change.
    expect(fixDraft(fix(2), rule, into)).toMatchObject({
      op: "delete",
      proposal: into.proposal,
      before: 1,
    });
    expect(fixDraft(fix(0), rule, into).before).toBe(1);
  });

  it("names no proposal without one", () => {
    const draft = fixDraft(fix(0), rule);
    expect(draft.proposal).toBeUndefined();
    expect(draft.before).toBeUndefined();
  });
});
