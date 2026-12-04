import { describe, it, expect } from "vitest";
import { segmentText } from "../sourceSpans";

describe("segmentText", () => {
  const text = "abcdefghij";

  it("splits at every span boundary and records covering spans", () => {
    const segs = segmentText(text, [
      { key: "a", start: 2, end: 6 },
      { key: "b", start: 4, end: 8 },
    ]);
    expect(segs.map((s) => text.slice(s.start, s.end))).toEqual(["ab", "cd", "ef", "gh", "ij"]);
    expect(segs.map((s) => s.covering.map((c) => c.key))).toEqual([
      [],
      ["a"],
      ["a", "b"],
      ["b"],
      [],
    ]);
  });

  it("ignores unlocated and out-of-range spans", () => {
    const segs = segmentText(text, [
      { key: "x", quote: "zz", start: null, end: null },
      { key: "y", start: 5, end: 50 },
    ]);
    expect(segs).toHaveLength(1);
    expect(segs[0].covering).toEqual([]);
  });
});
