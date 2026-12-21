"""Draw the link card: the image a link to the docs site or the repository shows.

Run it from the repository root, after make_figure.py, whose committed figure it
reads:

    python3 -I docs/figures/make_card.py

It writes, next to itself, `optimal-path-card.png` (1200×627, LinkedIn's
1.91:1): conf.py's Open Graph image, and the repository's social preview, which
GitHub takes only as an upload in the repository's settings. The card is the
name, a line about the dataset and the two links on a panel in the site's accent
colour, beside the figure without its text. The text is set in Inter, which must
be installed where fontconfig's `fc-match` finds it, and the PNG comes from
cairosvg, which `uvx` fetches and which needs the cairo library. The docs build
uses the committed file and never runs this script.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAIROSVG = ["uvx", "--from", "cairosvg==2.9.1", "cairosvg"]
# cairosvg picks a face by family and only knows normal and bold, so the medium
# and semibold weights are named as the families fontconfig lists.
FONT = "Inter"
FONT_MEDIUM = "Inter Medium"
FONT_SEMIBOLD = "Inter SemiBold"

NAME = ("rcspp-", "dataset")
BLURB = ("Instances of the resource", "constrained shortest path problem,", "with optimal paths")
LINKS = ("spoorendonk.dk/rcspp-dataset", "github.com/spoorendonk/rcspp-dataset")
ACCENT = "#0f766e"  # conf.py's ACCENT_LIGHT
FIGURE = HERE / "optimal-path-light.svg"
CARD = HERE / "optimal-path-card.png"

WIDTH, HEIGHT = 1200, 627
PANEL = 640
PAD = 64
NAME_SIZE, BLURB_SIZE, LINK_SIZE = 92, 29, 24


def figure() -> tuple[str, str]:
    """The figure's viewBox and its marks, without its root element and text."""
    svg = FIGURE.read_text(encoding="utf-8")
    view = re.search(r'viewBox="([^"]+)"', svg)
    if not view:
        sys.exit(f"make_card.py: no viewBox in {FIGURE.name}")
    svg = re.sub(r"<title>.*?</title>|<text[^>]*>[^<]*</text>|</?svg[^>]*>", "", svg, flags=re.S)
    return view[1], svg


def card() -> str:
    """The card as SVG."""
    view, marks = figure()
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>',
        f'<rect width="{PANEL}" height="{HEIGHT}" fill="{ACCENT}"/>',
    ]

    def text(y: float, size: int, family: str, line: str, extra: str = "") -> None:
        out.append(
            f'<text x="{PAD}" y="{y:g}" fill="#ffffff" font-family="{family}" '
            f'font-size="{size}"{extra}>{line}</text>'
        )

    for i, line in enumerate(NAME):
        text(160 + 90 * i, NAME_SIZE, FONT, line, ' font-weight="700" letter-spacing="-2.4"')
    for i, line in enumerate(BLURB):
        text(325 + 39 * i, BLURB_SIZE, FONT_MEDIUM, line)
    for i, line in enumerate(LINKS):
        text(498 + 44 * i, LINK_SIZE, FONT_SEMIBOLD, line)
    out.append(
        f'<svg x="{PANEL + 32}" y="32" width="{WIDTH - PANEL - 64}" height="{HEIGHT - 64}" '
        f'viewBox="{view}" preserveAspectRatio="xMidYMid meet">{marks}</svg>'
    )
    out.append("</svg>")
    return "\n".join(out)


def main() -> None:
    # Without Inter, fontconfig substitutes another face and the type no longer
    # fits the panel; stop rather than write that.
    if not shutil.which("fc-match"):
        sys.exit("make_card.py: needs fontconfig's fc-match, to check that Inter is installed.")
    for family in (FONT, FONT_MEDIUM, FONT_SEMIBOLD):
        found = subprocess.run(
            ["fc-match", "-f", "%{family}", family], capture_output=True, text=True
        ).stdout
        if family not in found:
            sys.exit(f"make_card.py: the {family} font is not installed (fc-match '{family}').")
    size = ["--output-width", str(WIDTH), "--output-height", str(HEIGHT)]
    subprocess.run([*CAIROSVG, "-", "-o", str(CARD), *size], input=card().encode(), check=True)


if __name__ == "__main__":
    main()
