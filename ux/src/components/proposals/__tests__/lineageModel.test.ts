import { describe, it, expect } from "vitest";
import { doneProposal } from "@/test/proposalFixtures";
import type { ChangeProposal } from "@/api/services/proposals";
import { lineageSteps } from "../lineageModel";

type Link = NonNullable<ChangeProposal["links"]>[number];

function link(kind: Link["kind"], id: string, fields: Partial<Link> = {}): Link {
  return { kind, proposal_id: id, title: `Title ${id}`, status: "open", ...fields } as Link;
}

function proposalWith(links: Link[]): ChangeProposal {
  return { ...structuredClone(doneProposal), links };
}

describe("lineageSteps", () => {
  it("is empty without a supersede or reversal link", () => {
    expect(lineageSteps(proposalWith([]))).toEqual([]);
  });

  it("runs newest first: what replaced it, this proposal, what it replaced", () => {
    const steps = lineageSteps(
      proposalWith([link("supersedes", "old"), link("superseded_by", "new")]),
    );
    expect(steps).toEqual([
      { label: "superseded by · Title new", proposalId: "new" },
      { label: "This proposal" },
      { label: "supersedes · Title old", proposalId: "old" },
    ]);
  });

  it("words a reversal by its state, and counts what a landed one undid", () => {
    const steps = lineageSteps({
      ...proposalWith([
        link("reversed_by", "rev", { status: "done", operations_applied: 3, operations_total: 4 }),
      ]),
      status: "reversed",
    });
    expect(steps[0].label).toBe("reversed by · Title rev · 3 of 4 changes reversed");
  });

  it("falls back to the short id and cuts a long title", () => {
    const steps = lineageSteps(
      proposalWith([
        link("reverses", "abcdef123456", { title: "" }),
        link("supersedes", "long", { title: "x".repeat(80) }),
      ]),
    );
    expect(steps.map((s) => s.label)).toEqual([
      "This proposal",
      `supersedes · ${"x".repeat(47)}…`,
      "reverses · abcdef12",
    ]);
  });
});
