import { describe, expect, it } from "vitest";
import { claimOne, claimTwo } from "@/test/claimFixtures";
import { categoryOptions } from "../claimModel";

describe("categoryOptions", () => {
  it("offers the categories the claim's triage was configured with, in their order", () => {
    // claim-1's triage returned probabilities for three; its run was configured with more.
    expect(
      categoryOptions(claimOne, ["missing_attribute", "attribute_typing", "naming", "other"]),
    ).toEqual(["missing_attribute", "attribute_typing", "naming", "other"]);
  });

  it("keeps the categories already in play that the configuration doesn't list", () => {
    expect(categoryOptions(claimTwo, ["definition", "other"])).toEqual([
      "definition",
      "other",
      "relationship_redundant",
    ]);
    expect(categoryOptions({ ...claimTwo, verdict: null, category_hint: "naming" }, [])).toEqual([
      "naming",
    ]);
  });
});
