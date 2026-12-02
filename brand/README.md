# Context Studio logo

The logo is the "Seam" mark (#1861). It draws the app's own frame: the dark Heimdall shell around a light canvas, with the canvas's notched top-left corner, the amber bar of an active nav item, and a small graph on the canvas with the amber node selected. The wordmark is "Context Studio" in Inter SemiBold. Colours are Heimdall tokens: shell `#13203A` (`--shell-bg-2`), canvas `#FFFFFF`, amber `#FBBF24` (`--accent-primary`).

## Files

`svg/` holds the sources. Every other file is made from them.

| File | Use |
| --- | --- |
| `svg/mark.svg` | The mark, edge to edge. Favicons, the app's sidebar, the docs header. |
| `svg/icon.svg` | The macOS app icon: the mark on the 1024 icon grid, with its transparent margin. |
| `svg/mark-mono-dark.svg`, `svg/mark-mono-light.svg` | One colour (`#0F1729` or white), the canvas cut out. For print, embossing, or a ground the colour mark clashes with. |
| `svg/lockup-on-light.svg`, `svg/lockup-on-dark.svg` | Mark and wordmark on one line, for a light or a dark ground. |
| `svg/lockup-mono-dark.svg`, `svg/lockup-mono-light.svg` | The lockup in one colour. |
| `svg/social-card.svg` | The 1200 × 630 card link previews show for the field guide. |
| `png/` | PNG copies of the social card and the lockups, for places that take no SVG. |

The text in the lockups and the social card is converted to outlines, so the SVGs render without the fonts.

Copies in use elsewhere in the repo:

| Where | What | Made by |
| --- | --- | --- |
| `app/src-tauri/icons/` | The desktop app's icon set: `icon.icns`, `icon.ico`, `icon.png` and the PNG sizes `tauri.conf.json` lists | `tauri icon` |
| `app/splash/index.html` | The mark, inlined above the start-up message | by hand, from `svg/mark.svg` |
| `ux/public/` | `favicon.svg`, `favicon-32.png`, `apple-touch-icon.png`. The sidebar's title shows `favicon.svg` through `src/design-system/app-overrides.css` | `build.py`, `render.mjs` |
| `documentation/field-guide/` | `favicon.svg`, `apple-touch-icon.png`, `social-card.png` (its `og:image`) | `build.py`, `render.mjs` |
| `README.md` | The lockup, light or dark to match the reader's theme | links `svg/` |

## Regenerate

From the repo root:

```bash
# 1. The SVGs, from the drawing in build.py (needs: pip install fonttools brotli uharfbuzz)
python brand/build.py

# 2. The PNGs (needs the UI's Playwright: cd ux && npm ci && npx playwright install chromium)
node brand/render.mjs

# 3. The desktop icon set (needs: cd app && npm ci)
cd app && npx tauri icon ../brand/svg/icon.svg -o /tmp/cs-icons
cp /tmp/cs-icons/{32x32.png,128x128.png,128x128@2x.png,icon.icns,icon.ico,icon.png} src-tauri/icons/
```

`tauri icon` also writes Windows Store, iOS and Android sizes; only the files above are kept. If the mark changes, paste the new `svg/mark.svg` into `app/splash/index.html` as well.
