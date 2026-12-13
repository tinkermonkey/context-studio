import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

/**
 * The app's `a { color: inherit }` reset sits in a later cascade layer than
 * Heimdall, so on an `<a class="btn btn--…">` it beats the button's own color
 * (a secondary button read as faded text on the light canvas). The reset must
 * leave `.btn` anchors alone, at zero specificity so that classes such as
 * `.llm-key-banner__link` still win over it. jsdom has no cascade, so guard the
 * stylesheet itself.
 */
describe("studio.css anchor reset", () => {
  const css = readFileSync(resolve(__dirname, "../studio.css"), "utf8").replace(
    /\/\*[\s\S]*?\*\//g,
    "",
  );

  it("does not set a color on every anchor", () => {
    expect(css).not.toMatch(/(^|\})\s*a\s*\{[^}]*\bcolor\s*:/);
  });

  it("inherits the text color for anchors that are not buttons, without raising specificity", () => {
    expect(css).toMatch(/:where\(\s*a:not\(\.btn\)\s*\)\s*\{[^}]*color:\s*inherit/);
  });
});
