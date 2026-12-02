"""
Write the Context Studio logo's SVG files (the "Outline" mark, #1861).

The mark is drawn here once, in a 100-unit box laid out on the macOS icon grid
(an 80.46-unit tile with an 18-unit corner radius, centred). Every other file is
cut or composed from it. The wordmark and the social card's text are converted to
outlines from the Inter and JetBrains Mono fonts in ux/design/heimdall/fonts, so
the SVGs need no font to render.

Run from the repo root:  python brand/build.py   (needs fonttools, brotli, uharfbuzz)
Then make the PNGs and the app icon set:  see brand/README.md.
"""

import io
import re
import shutil
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "brand"
FONTS = ROOT / "ux" / "design" / "heimdall" / "fonts"

# Heimdall tokens (heimdall/src/tokens/tokens.css)
SHELL_BG = "#0F1729"  # --shell-bg
SHELL_BG_2 = "#13203A"  # --shell-bg-2: the mark's tile
AMBER = "#FBBF24"  # --accent-primary
INK_DARK = "#0B1220"  # text on a light ground
INK_LIGHT = "#F1F5F9"  # text on the dark shell
FG_2 = "#CBD5E1"
RIM = "#2A3A5C"  # --shell-border-2
FG_3 = "#94A3B8"

TILE = (9.77, 80.46)  # x/y origin and size of the tile inside the 100-unit box
TILE_PATH = "M27.77 9.77H72.23A18 18 0 0 1 90.23 27.77V72.23A18 18 0 0 1 72.23 90.23H27.77A18 18 0 0 1 9.77 72.23V27.77A18 18 0 0 1 27.77 9.77Z"
RIM_PATH = "M27.77 10.52H72.23A17.25 17.25 0 0 1 89.48 27.77V72.23A17.25 17.25 0 0 1 72.23 89.48H27.77A17.25 17.25 0 0 1 10.52 72.23V27.77A17.25 17.25 0 0 1 27.77 10.52Z"
# The tree: the root's stem and three branches, drawn like the app's hierarchy rows
TREE_PATH = "M34 38V70.5M34 48.5H43M34 59.5H43M34 70.5H43"


def mark_shapes(tile: str | None, line: str, accent: str, swatches: tuple[str, str, str]) -> str:
    """The mark's shapes in the 100-unit box. tile None draws the tree alone (one-colour versions)."""
    parts = []
    if tile:
        parts.append(f'<path fill="{tile}" d="{TILE_PATH}"/>')
        # A hairline rim, so the tile keeps its edge on Heimdall's own shell colours
        parts.append(f'<path fill="none" stroke="{RIM}" stroke-width="1.5" d="{RIM_PATH}"/>')
    parts += [
        f'<path d="{TREE_PATH}" stroke="{line}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
        f'<rect x="27.5" y="25.5" width="13" height="13" rx="3" fill="{accent}"/>',
        f'<rect x="46" y="44.5" width="26" height="8" rx="2.5" fill="{swatches[0]}"/>',
        f'<rect x="46" y="55.5" width="18" height="8" rx="2.5" fill="{swatches[1]}"/>',
        f'<rect x="46" y="66.5" width="30" height="8" rx="2.5" fill="{swatches[2]}"/>',
    ]
    return "".join(parts)


# Heimdall's domain colours for the branches: emerald, indigo, cyan
COLOUR = dict(tile=SHELL_BG_2, line="#64748B", accent=AMBER, swatches=("#10B981", "#818CF8", "#22D3EE"))


def mono(colour: str) -> dict:
    """One-colour mark: the tree alone, in one colour, with no tile."""
    return dict(tile=None, line=colour, accent=colour, swatches=(colour, colour, colour))


def svg(view_box: str, body: str, width: float, height: float, label: str = "Context Studio") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}" width="{width:g}" height="{height:g}" '
        f'role="img" aria-label="{label}">{body}</svg>\n'
    )


def mark_svg(colours: dict, size: int = 64) -> str:
    """The mark cut to its tile, edge to edge: favicons, the UI, lockups."""
    return svg(f"{TILE[0]} {TILE[0]} {TILE[1]} {TILE[1]}", mark_shapes(**colours), size, size)


def icon_svg() -> str:
    """The macOS app icon: the tile on the 1024 icon grid, with its transparent margin."""
    return svg("0 0 100 100", mark_shapes(**COLOUR), 1024, 1024)


class Font:
    """One font face: shapes a line of text with HarfBuzz and returns it as SVG outlines."""

    def __init__(self, file_name: str):
        tt = TTFont(FONTS / file_name)
        tt.flavor = None
        buf = io.BytesIO()
        tt.save(buf)
        self.tt = TTFont(io.BytesIO(buf.getvalue()))
        self.hb_font = hb.Font(hb.Face(buf.getvalue()))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphs = self.tt.getGlyphSet()
        self.cap_height = self.tt["OS/2"].sCapHeight / self.upem

    def text(self, text: str, size: float, x: float, baseline: float, fill: str, tracking: float = 0.0) -> tuple[str, float]:
        """An SVG path of text at size px, starting at x on baseline; tracking in em. Returns (path, width)."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb_font, buf, {"kern": True, "liga": True})
        scale = size / self.upem
        order = self.tt.getGlyphOrder()
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        cursor = 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = order[info.codepoint]
            gx = x + (cursor + pos.x_offset) * scale
            self.glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, gx, baseline)))
            cursor += pos.x_advance + tracking * self.upem
        width = (cursor - tracking * self.upem) * scale
        return f'<path fill="{fill}" d="{pen.getCommands()}"/>', width


def placed_mark(colours: dict, x: float, y: float, size: float) -> str:
    s = size / TILE[1]
    return f'<g transform="translate({x - TILE[0] * s:.3f} {y - TILE[0] * s:.3f}) scale({s:.5f})">{mark_shapes(**colours)}</g>'


def lockup_svg(semibold: Font, colours: dict, text_fill: str) -> str:
    """Mark and wordmark on one line: mark 64, Inter SemiBold 40 with -0.02em tracking, centred on the mark."""
    mark, gap, size = 64, 18, 40
    baseline = mark / 2 + semibold.cap_height * size / 2
    word, width = semibold.text("Context Studio", size, mark + gap, baseline, text_fill, tracking=-0.02)
    total = mark + gap + width
    return svg(f"0 0 {total:.2f} {mark}", placed_mark(colours, 0, 0, mark) + word, round(total, 2), mark)


def social_card_svg(semibold: Font, regular: Font, mono_font: Font) -> str:
    """The 1200 x 630 card that link previews show for the field guide."""
    body = [f'<rect width="1200" height="630" fill="{SHELL_BG}"/>']
    # The mark's branches again, large and quiet, in the lower right
    for y, width in ((376, 340), (448, 240), (520, 400)):
        body.append(f'<rect x="{1200 - width + 24}" y="{y}" width="{width}" height="48" rx="12" fill="{SHELL_BG_2}"/>')
    body.append(placed_mark(COLOUR, 88, 88, 104))
    word, _ = semibold.text("Context Studio", 64, 88 + 104 + 28, 140 + semibold.cap_height * 64 / 2, INK_LIGHT, tracking=-0.025)
    body.append(word)
    for i, line in enumerate(["A local-first workbench for curating an ontology,", "for people and the agents that work with them."]):
        text, _ = regular.text(line, 36, 88, 296 + i * 52, FG_2, tracking=-0.01)
        body.append(text)
    url, _ = mono_font.text("tinkermonkey.github.io/context-studio", 22, 88, 552, FG_3)
    body.append(url)
    return svg("0 0 1200 630", "".join(body), 1200, 630, label="Context Studio: a local-first workbench for curating an ontology")


def write_splash_mark() -> None:
    """Inline the mark above the desktop app's start-up message (app/splash/index.html)."""
    splash = ROOT / "app" / "splash" / "index.html"
    view_box = f"{TILE[0]} {TILE[0]} {TILE[1]} {TILE[1]}"
    mark = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}" width="72" height="72" '
        f'aria-hidden="true">{mark_shapes(**COLOUR)}</svg>'
    )
    html, count = re.subn(r'<svg [^\n]*aria-hidden="true">.*?</svg>', lambda _: mark, splash.read_text())
    if count != 1:
        raise SystemExit(f"expected one inline mark in {splash.relative_to(ROOT)}, found {count}")
    splash.write_text(html)


def main() -> None:
    semibold = Font("inter/Inter-SemiBold.woff2")
    regular = Font("inter/Inter-Regular.woff2")
    mono_font = Font("jetbrains-mono/JetBrainsMono-Medium.woff2")
    files = {
        "mark.svg": mark_svg(COLOUR),
        "mark-mono-dark.svg": mark_svg(mono(SHELL_BG)),
        "mark-mono-light.svg": mark_svg(mono("#FFFFFF")),
        "icon.svg": icon_svg(),
        "lockup-on-light.svg": lockup_svg(semibold, COLOUR, INK_DARK),
        "lockup-on-dark.svg": lockup_svg(semibold, COLOUR, INK_LIGHT),
        "lockup-mono-dark.svg": lockup_svg(semibold, mono(SHELL_BG), SHELL_BG),
        "lockup-mono-light.svg": lockup_svg(semibold, mono("#FFFFFF"), "#FFFFFF"),
        "social-card.svg": social_card_svg(semibold, regular, mono_font),
    }
    out = BRAND / "svg"
    out.mkdir(exist_ok=True)
    for name, text in files.items():
        (out / name).write_text(text)
    # Copies the app and the docs serve as they are
    shutil.copy(out / "mark.svg", ROOT / "ux" / "public" / "favicon.svg")
    shutil.copy(out / "mark.svg", ROOT / "documentation" / "field-guide" / "favicon.svg")
    write_splash_mark()
    print(f"wrote {len(files)} files to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
