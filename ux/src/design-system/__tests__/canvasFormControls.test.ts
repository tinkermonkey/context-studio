import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

/**
 * Form controls must read on both canvases (#1321). Two gaps in the shell/canvas
 * split produced the bugs, and jsdom has no cascade, so guard the stylesheet itself:
 *
 * - The body carries the shell's light text colour, so a label, native select or
 *   plain text on the light canvas (and in the modals, drawers and dropdown panels
 *   Heimdall renders outside the canvas element) inherited near-white text.
 * - Native checkboxes, radios, range sliders and date pickers draw their chrome
 *   from `color-scheme`, so the dark canvas showed them as white boxes.
 */
describe("app-overrides.css canvas form controls", () => {
  const css = readFileSync(resolve(__dirname, "../app-overrides.css"), "utf8").replace(
    /\/\*[\s\S]*?\*\//g,
    "",
  );

  /** The declarations of every rule whose selector list is exactly `selector`, joined. */
  const declarationsOf = (selector: string): string =>
    [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)]
      .filter(([, selectors]) => selectors.replace(/\s+/g, " ").trim() === selector)
      .map(([, , block]) => block)
      .join("\n");

  it("gives the canvas and the portaled canvas surfaces the canvas text colour and accent", () => {
    const block = declarationsOf(".shell-layout__canvas, .modal, .drawer, .dropdown-panel");
    expect(block).toMatch(/color:\s*rgb\(var\(--canvas-fg-1\)\)/);
    expect(block).toMatch(/accent-color:\s*rgb\(var\(--accent-primary\)\)/);
  });

  it("switches native controls to the dark colour scheme on the dark canvas", () => {
    expect(declarationsOf("body.dark-canvas")).toMatch(/color-scheme:\s*dark/);
  });
});
