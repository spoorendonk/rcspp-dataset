"""Draw the README's figure, the logo and the favicon from an instance and its path.

Run it from the repository root, with the Python standard library only:

    python3 -I docs/figures/make_figure.py

The instance is E-n76-k14_a of the roberti set, whose files have coordinates,
and the path the elementary optimum in its solutions/ folder, checked with
tools/check_solution.py before it is drawn. The script writes, next to itself,
`optimal-path-light.svg` and `optimal-path-dark.svg` (the figure, one per colour
mode), and `logo-light.svg`, `logo-dark.svg` and `favicon.svg` (the path alone,
cut from the figure). make_card.py then draws the link card from the light
figure. The docs build uses the committed files and never runs this script;
`--check` writes nothing and fails when a committed SVG is not the one it would
draw.
"""

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from check_solution import Checker, VrpInstance, parse_solution, read_instance  # noqa: E402

INSTANCE = ROOT / "roberti" / "E-n76-k14_a.vrp"
SOLUTION = ROOT / "roberti" / "solutions" / "E-n76-k14_a.elementary.sol"
FIGURE = "optimal-path"


@dataclass(frozen=True)
class Palette:
    """Colours of one mode; `accent` is conf.py's color-brand-primary."""

    accent: str
    ink: str
    customer: str


LIGHT = Palette("#0f766e", "#374151", "#b6c2cf")
DARK = Palette("#2dd4bf", "#d1d5db", "#4b5563")
# One favicon for light and dark browser tabs: a teal between the two accents.
FAVICON_ACCENT = "#0d9488"

SCALE = 8.0  # pixels per unit of the instance's coordinates
MARGIN = 16.0
DEPOT = 9.0  # half the depot square's side
FONT = 'font-family="Helvetica, Arial, sans-serif"'


@dataclass(frozen=True)
class Drawing:
    """The instance and path, placed on the canvas with y pointing up."""

    inst: VrpInstance
    path: list[int]

    @property
    def size(self) -> tuple[float, float]:
        xs, ys = zip(*self.inst.xy.values(), strict=True)
        return (
            (max(xs) - min(xs)) * SCALE + 2 * MARGIN,
            (max(ys) - min(ys)) * SCALE + 2 * MARGIN,
        )

    def at(self, v: int) -> tuple[float, float]:
        x, y = self.inst.xy[v]
        left = min(x for x, _ in self.inst.xy.values())
        top = max(y for _, y in self.inst.xy.values())
        return MARGIN + (x - left) * SCALE, MARGIN + (top - y) * SCALE

    def radius(self, v: int) -> float:
        """A customer's circle has an area in proportion to its profit."""
        return 2.1 * math.sqrt(self.inst.profits[v])

    def circle(self, v: int, fill: str) -> str:
        x, y = self.at(v)
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{self.radius(v):.1f}" fill="{fill}"/>'

    def loop(self, color: str, width: float) -> str:
        """The path as a closed line, from the depot back to it."""
        points = " L".join("{:.1f},{:.1f}".format(*self.at(v)) for v in self.path[:-1])
        return (
            f'<path d="M{points} Z" fill="none" stroke="{color}" stroke-width="{width:g}" '
            'stroke-linejoin="round"/>'
        )

    def depot(self, fill: str, half: float) -> str:
        x, y = self.at(self.inst.source)
        return (
            f'<rect x="{x - half:.1f}" y="{y - half:.1f}" width="{2 * half:.1f}" '
            f'height="{2 * half:.1f}" rx="{half / 4:.1f}" fill="{fill}"/>'
        )


def load() -> Drawing:
    """The instance and its path, which must pass the dataset's own checker."""
    _, errors = Checker().check_file(SOLUTION)
    if errors:
        raise SystemExit(f"{SOLUTION.relative_to(ROOT)}: {'; '.join(errors)}")
    return Drawing(read_instance(INSTANCE), parse_solution(SOLUTION.read_text())["path"])


def svg(size: tuple[float, float], view: tuple[float, ...], title: str, body: list[str]) -> str:
    """A standalone SVG document with a transparent background."""
    box = " ".join(f"{x:.1f}" for x in view)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]:.0f}" '
            f'height="{size[1]:.0f}" viewBox="{box}" role="img">',
            f"<title>{title}</title>",
            *body,
            "</svg>",
            "",
        ]
    )


def draw_figure(d: Drawing, pal: Palette) -> str:
    width, height = d.size
    on_path = set(d.path)
    # The large circles first, so that a small one near them stays visible.
    customers = sorted(d.inst.vertices - {d.inst.source}, key=lambda v: (-d.inst.profits[v], v))
    x, y = d.at(d.inst.source)
    body = [
        *(d.circle(v, pal.customer) for v in customers if v not in on_path),
        d.loop(pal.accent, 3.5),
        *(d.circle(v, pal.accent) for v in customers if v in on_path),
        d.depot(pal.ink, DEPOT),
        f'<text x="{x - DEPOT - 5:.1f}" y="{y + 5:.1f}" {FONT} font-size="15" '
        f'text-anchor="end" fill="{pal.ink}">depot</text>',
    ]
    title = f"{INSTANCE.stem}: its customers and its optimal path"
    return svg((width, height), (0, 0, width, height), title, body)


def draw_logo(d: Drawing, accent: str, depot: str, size: float, icon: bool) -> str:
    """The path alone on a square; an `icon` has only the loop and the depot,
    the loop about 2 pixels wide at 16 pixels."""
    points = [d.at(v) for v in d.path]
    xs, ys = [x for x, _ in points], [y for _, y in points]
    pad = 50.0 if icon else 26.0  # clear of the depot's square and the loop's stroke
    side = max(max(xs) - min(xs), max(ys) - min(ys)) + 2 * pad
    view = ((min(xs) + max(xs) - side) / 2, (min(ys) + max(ys) - side) / 2, side, side)
    body = [d.loop(accent, side / 8 if icon else side / 24)]
    if not icon:
        body += [d.circle(v, accent) for v in d.path[1:-1]]
    body.append(d.depot(depot, side / 8 if icon else side / 17))
    return svg((size, size), view, "rcspp-dataset", body)


def drawings(d: Drawing) -> dict[str, str]:
    """Every SVG, by file name."""
    out = {}
    for mode, pal in (("light", LIGHT), ("dark", DARK)):
        out[f"{FIGURE}-{mode}.svg"] = draw_figure(d, pal)
        out[f"logo-{mode}.svg"] = draw_logo(d, pal.accent, pal.ink, 128.0, icon=False)
    out["favicon.svg"] = draw_logo(d, FAVICON_ACCENT, FAVICON_ACCENT, 64.0, icon=True)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Draw the figure, the logo and the favicon.")
    parser.add_argument("--check", action="store_true", help="compare the SVGs, write nothing")
    args = parser.parse_args()

    svgs = drawings(load())
    if args.check:
        stale = [
            name
            for name, text in svgs.items()
            if not (HERE / name).is_file() or (HERE / name).read_text(encoding="utf-8") != text
        ]
        if stale:
            sys.exit(f"not what make_figure.py draws: {', '.join(stale)}; run it again")
        return
    for name, text in svgs.items():
        (HERE / name).write_text(text, encoding="utf-8")
    print(f"wrote {', '.join(svgs)}; now run make_card.py, which draws the card from the figure")


if __name__ == "__main__":
    main()
