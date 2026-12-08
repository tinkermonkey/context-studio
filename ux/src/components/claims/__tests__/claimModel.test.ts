import { describe, expect, it } from "vitest";
import { claimOne, claimTwo } from "@/test/claimFixtures";
import {
  CLAIM_STATES,
  DEFAULT_STATE_FILTER,
  STATE_FILTERS,
  apiFilters,
  categoryOptions,
  isStateFilter,
} from "../claimModel";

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

describe("the state filter", () => {
  it("offers the default first and every claim last", () => {
    expect(STATE_FILTERS[0]).toBe(DEFAULT_STATE_FILTER);
    expect(STATE_FILTERS.at(-1)).toBe("all");
    expect(STATE_FILTERS).toHaveLength(CLAIM_STATES.length + 2);
  });

  it("is sent as chosen, and left out when none is", () => {
    expect(apiFilters({ taxonomy: "t" }).state).toBeUndefined();
    expect(apiFilters({ taxonomy: "t", state: "superseded" }).state).toBe("superseded");
    expect(isStateFilter("needs_attention")).toBe(true);
    expect(isStateFilter("nope")).toBe(false);
  });
});
