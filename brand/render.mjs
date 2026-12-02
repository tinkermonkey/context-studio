// Render the logo's PNGs from the SVGs brand/build.py writes, with the Playwright
// Chromium the UI's end-to-end tests use. Run from the repo root after
// `cd ux && npm ci && npx playwright install chromium`:  node brand/render.mjs
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const requireFromUx = createRequire(join(root, "ux", "package.json"));
let chromium;
try {
  ({ chromium } = requireFromUx("@playwright/test"));
} catch {
  ({ chromium } = requireFromUx("playwright"));
}

// [source svg, output png, width, height]
const outputs = [
  ["brand/svg/social-card.svg", "brand/png/social-card.png", 1200, 630],
  ["brand/svg/social-card.svg", "documentation/field-guide/social-card.png", 1200, 630],
  ["brand/svg/mark.svg", "ux/public/apple-touch-icon.png", 180, 180],
  ["brand/svg/mark.svg", "ux/public/favicon-32.png", 32, 32],
  ["brand/svg/mark.svg", "documentation/field-guide/apple-touch-icon.png", 180, 180],
  ["brand/svg/lockup-on-light.svg", "brand/png/lockup-on-light.png", 717, 128],
  ["brand/svg/lockup-on-dark.svg", "brand/png/lockup-on-dark.png", 717, 128],
];

// CHROMIUM_PATH points at another Chromium when Playwright's own is not installed
const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
const page = await browser.newPage();
for (const [source, output, width, height] of outputs) {
  const svg = readFileSync(join(root, source), "utf8");
  await page.setViewportSize({ width, height });
  await page.setContent(
    `<style>html,body{margin:0;background:transparent}svg{display:block;width:${width}px;height:${height}px}</style>${svg}`,
  );
  await page.locator("svg").screenshot({ path: join(root, output), omitBackground: true });
  console.log(`${output} (${width}x${height})`);
}
await browser.close();
