import { describe, it, expect } from "vitest";
import { daysOf, minutes, percent, perReview, reasonLabel, usd } from "../reviewValueModel";

describe("reviewValueModel", () => {
  it("asks for 30 days, or all time", () => {
    expect(daysOf("30")).toBe(30);
    expect(daysOf("all")).toBeNull();
  });

  it("writes figures, with a dash for none", () => {
    expect(percent(0.666)).toBe("67%");
    expect(percent(null)).toBe("—");
    expect(perReview(2)).toBe("2.0");
    expect(minutes(0.25)).toBe("0.25");
    expect(minutes(3.14)).toBe("3.1");
    expect(minutes(undefined)).toBe("—");
    expect(usd(0.0812)).toBe("$0.081");
    expect(usd(0.9)).toBe("$0.90");
    expect(usd(null)).toBe("—");
  });

  it("names reason codes as the Review page does", () => {
    expect(reasonLabel("not_in_text")).toBe("Not in this text");
    expect(reasonLabel("none")).toBe("No reason given");
    expect(reasonLabel("something_new")).toBe("something_new");
  });
});
