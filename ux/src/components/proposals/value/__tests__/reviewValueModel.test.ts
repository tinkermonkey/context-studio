import { describe, it, expect } from "vitest";
import {
  daysOf,
  minutes,
  percent,
  perReview,
  reasonLabel,
  tableRows,
  usd,
} from "../reviewValueModel";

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

describe("tableRows", () => {
  const row = (implementation_id: string, baseline: boolean) => ({
    origin: {
      pipeline_type: "individual_extraction",
      implementation_id,
      configuration_ref: implementation_id === "from_scratch" ? "from_scratch" : "cfg",
      configuration_version: 1,
      digest: "d",
      model: null,
    },
    figures: {
      reviews: 1,
      proposed: 0,
      kept: 0,
      class_changed: 0,
      rejected: 0,
      added: 2,
      kept_share: null,
      class_changed_share: null,
      rejected_share: null,
      added_per_review: 2,
      minutes_per_kept_element: 1.5,
      timed_reviews: 1,
      cost_per_review_usd: null,
      costed_runs: 0,
      reasons: [],
    },
    baseline,
  });

  it("names the from-scratch row and says it had no pipeline", () => {
    const [baseline] = tableRows([row("from_scratch", true)]);

    expect(baseline.baseline).toBe(true);
    expect(baseline.name).toBe("From scratch");
    expect(baseline.version).toBe("no pipeline: every element added by hand");
    expect(baseline.kept).toBe("—");
    expect(baseline.minutes).toBe("1.5");
  });

  it("keeps a pipeline's implementation and version", () => {
    const [pipeline] = tableRows([row("single_call", false)]);

    expect(pipeline.baseline).toBe(false);
    expect(pipeline.name).toBe("single_call");
    expect(pipeline.version).toBe("cfg v1");
  });
});
