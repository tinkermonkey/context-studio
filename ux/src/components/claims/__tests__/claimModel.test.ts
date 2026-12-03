import { describe, expect, it } from "vitest";
import { claimOne, claimTwo } from "@/test/claimFixtures";
import { categoryOptions, DEFAULT_CATEGORIES } from "../claimModel";

describe("categoryOptions", () => {
  it("offers the categories the claim's triage weighed, its run's vocabulary", () => {
    expect(categoryOptions(claimOne)).toEqual(["attribute_typing", "missing_attribute", "other"]);
  });

  it("offers the default set when no triage shows one, plus the categories in play", () => {
    expect(categoryOptions(claimTwo)).toEqual([...DEFAULT_CATEGORIES, "relationship_redundant"]);
    expect(categoryOptions({ ...claimTwo, verdict: null, category_hint: "naming" })).toEqual([
      ...DEFAULT_CATEGORIES,
      "naming",
    ]);
  });
});
