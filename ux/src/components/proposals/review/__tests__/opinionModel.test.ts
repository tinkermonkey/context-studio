import { describe, it, expect } from "vitest";
import { createOpinion } from "@/components/advocates/__tests__/fixtures";
import { latestPerAdvocate, opinionsByOperation, staleText, summarize } from "../opinionModel";

describe("opinionModel", () => {
  it("keeps each advocate's latest opinion on a row", () => {
    const first = createOpinion({ id: "a", stance: "concern" });
    const again = createOpinion({ id: "b", stance: "support" });
    const other = createOpinion({ id: "c", advocate_id: "adv-2" });
    expect(latestPerAdvocate([first, other, again]).map((o) => o.id)).toEqual(["b", "c"]);
  });

  it("says why an opinion is stale", () => {
    expect(staleText(createOpinion({ stale: true, stale_reasons: ["operation_amended"] }))).toBe(
      "given before the last amendment",
    );
    expect(
      staleText(
        createOpinion({ stale: true, stale_reasons: ["operation_amended", "advocate_edited"] }),
      ),
    ).toBe("given before the last amendment; given by an earlier version of the advocate");
  });

  it("counts current opinions by stance and stale ones apart", () => {
    const summary = summarize({
      proposal_id: "p",
      proposal: [createOpinion({ id: "w", operation_id: null, stance: "oppose" })],
      operations: [
        {
          operation_id: "op-rename",
          seq: 1,
          opinions: [
            createOpinion({ id: "x", stance: "support" }),
            createOpinion({ id: "y", advocate_id: "adv-2", stance: "support", stale: true }),
          ],
        },
      ],
      total: 3,
      stale: 1,
    });
    expect(summary.byStance).toEqual({ support: 1, concern: 0, oppose: 1, no_view: 0 });
    expect(summary).toMatchObject({ advocates: 2, stale: 1, total: 3 });
    expect(opinionsByOperation(undefined).size).toBe(0);
  });

  it("counts an advocate once per row when it was asked again", () => {
    const summary = summarize({
      proposal_id: "p",
      proposal: [],
      operations: [
        {
          operation_id: "op-rename",
          seq: 1,
          opinions: [
            createOpinion({ id: "first", stance: "concern" }),
            createOpinion({ id: "second", stance: "support" }),
          ],
        },
      ],
      total: 2,
      stale: 0,
    });
    expect(summary.byStance).toEqual({ support: 1, concern: 0, oppose: 0, no_view: 0 });
  });
});
