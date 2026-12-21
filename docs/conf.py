"""Sphinx configuration for the rcspp-dataset documentation site.

Build it from the repository root (README, "Development"):

    uv run --only-group docs sphinx-build -W -b html docs build/docs/html

The pages include the README's sections; the tables page is generated here, at
every build, from the sets' optimal*.csv files and solutions/ folders, so that
the site cannot disagree with them.
"""

import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

# The sets in the README's order, each with the extension of its instance
# files. A folder with an optimal.csv that is not listed here fails the build.
SETS = [
    ("rcspp/ng8", ".graph"),
    ("rcspp/ng16", ".graph"),
    ("rcspp/ng24", ".graph"),
    ("spprclib", ".sppcc"),
    ("roberti", ".vrp"),
]


def _describe() -> str:
    """The tag or commit the site is built from, shown in the sidebar's title."""
    try:
        return subprocess.run(
            ["git", "describe", "--tags", "--always"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


project = "rcspp-dataset"
author = "Simon Spoorendonk"
copyright = "2025–2026, Simon Spoorendonk"
release = _describe()
version = release

extensions = ["myst_parser"]
myst_heading_anchors = 3
# The pages that include a README section from its `## ...` heading start at
# H2, as the README does under its title; that heading is the page's title.
suppress_warnings = ["myst.header"]
# Curly quotes and ellipses, but no dashes: the tables' comments name command
# options (--elementary, --ng 16) outside code.
smartquotes_action = "qe"

html_theme = "furo"
html_title = f"rcspp-dataset {release}".strip()
html_baseurl = "https://spoorendonk.dk/rcspp-dataset/"
html_last_updated_fmt = None
html_show_sourcelink = False

ACCENT_LIGHT = "#0f766e"
ACCENT_DARK = "#2dd4bf"
GITHUB_MARK = (
    '<svg stroke="currentColor" fill="currentColor" stroke-width="0" viewBox="0 0 16 16">'
    '<path fill-rule="evenodd" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55'
    "-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13"
    "-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87"
    ".51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0"
    " .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44"
    " 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54"
    ' 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/>'
    "</svg>"
)
GITHUB_URL = "https://github.com/spoorendonk/rcspp-dataset"
# The author's other projects, the Code page of spoorendonk.dk, behind an
# outward arrow: the link leaves this site.
RELATED_URL = "https://spoorendonk.dk/code/"
RELATED_ICON = (
    '<svg fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"'
    ' stroke-linejoin="round" viewBox="0 0 16 16"><path d="M5 3h8v8M13 3 3 13"></path></svg>'
)
# The links to the repository and to the other projects, at the top of the
# sidebar on every page: Furo's own list (`sidebars` in its theme.conf), with
# sidebar/github.html and sidebar/related-work.html added under the brand.
templates_path = ["_templates"]
html_context = {
    "github_url": GITHUB_URL,
    "github_icon": GITHUB_MARK,
    "related_url": RELATED_URL,
    "related_icon": RELATED_ICON,
}
html_sidebars = {
    "**": [
        "sidebar/brand.html",
        "sidebar/github.html",
        "sidebar/related-work.html",
        "sidebar/search.html",
        "sidebar/scroll-start.html",
        "sidebar/navigation.html",
        "sidebar/ethical-ads.html",
        "sidebar/scroll-end.html",
        "sidebar/variant-selector.html",
    ]
}
html_theme_options = {
    "light_css_variables": {
        "color-brand-primary": ACCENT_LIGHT,
        "color-brand-content": ACCENT_LIGHT,
    },
    "dark_css_variables": {
        "color-brand-primary": ACCENT_DARK,
        "color-brand-content": ACCENT_DARK,
    },
    # The same links in the footer: a phone shows the sidebar only once it is
    # opened.
    "footer_icons": [
        {"name": "GitHub", "url": GITHUB_URL, "html": GITHUB_MARK, "class": ""},
        {"name": "Related work", "url": RELATED_URL, "html": RELATED_ICON, "class": ""},
    ],
}


# --- The tables page ---------------------------------------------------------

TABLES_DOC = "tables"
NO_VALUE = "—"


def _natural(name: str) -> list[Any]:
    """Sort key that puts ng8 before ng16 and E-n76 before E-n101."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", name)]


def _escape(text: str) -> str:
    """Markdown text that shows `text` as it is."""
    return re.sub(r"([\\`*_\[\]<>|{}$~#!])", r"\\\1", text)


def _read_table(path: Path) -> tuple[str, dict[str, str]]:
    """The comment of an optimal*.csv, and its values as written, by instance."""
    comment, values = [], {}
    lines = path.read_text().splitlines()
    rows = [line for line in lines if line.strip() and not line.startswith("#")]
    if not rows or rows[0].strip() != "instance,optimal":
        raise RuntimeError(f"{path}: the first row after the comments is not 'instance,optimal'")
    for line in lines:
        if line.startswith("#"):
            comment.append(line[1:].strip())
    for row in rows[1:]:
        fields = row.strip().split(",")
        if len(fields) != 2 or fields[0] in values:
            raise RuntimeError(f"{path}: cannot read the row '{row}'")
        float(fields[1])  # a value, or the build fails
        values[fields[0]] = fields[1]
    return " ".join(comment), values


def _levels(set_dir: Path) -> list[tuple[str, Path]]:
    """The set's levels and their tables: elementary first, then ng<k> by k.

    A table of another name (optimal-ng08.csv, optimal-ng.csv) fails the build.
    """
    ng = []
    for path in set_dir.glob("optimal*.csv"):
        if match := re.fullmatch(r"optimal-(ng[1-9][0-9]*)\.csv", path.name):
            ng.append((match[1], path))
        elif path.name != "optimal.csv":
            raise RuntimeError(f"{path}: not optimal.csv or optimal-ng<k>.csv")
    if not (set_dir / "optimal.csv").is_file():
        raise RuntimeError(f"{set_dir}: no optimal.csv")
    return [("elementary", set_dir / "optimal.csv"), *sorted(ng, key=lambda lv: _natural(lv[0]))]


def _check_solutions(name: str, solutions: Path, levels: list[tuple[str, str, dict[str, str]]]) -> None:
    """Fail on a .sol file the page would not show, as beside no listed value.

    So a path cannot go unseen: a file under a name the page does not look
    for, or at a level or instance it does not list, stops the build.
    """
    shown = {
        f"{inst}.{lv}.sol" for lv, _, values in levels for inst, v in values.items() if not _is_zero(v)
    }
    if not solutions.exists():
        return
    # Dotfiles (.DS_Store, editor swap files) are a local tree's, never committed.
    unshown = sorted(
        p.name for p in solutions.iterdir() if not p.name.startswith(".") and p.name not in shown
    )
    if unshown:
        raise RuntimeError(f"{name}/solutions: files beside no listed nonzero value: {unshown}")


def _level_title(level: str) -> str:
    return "elementary" if level == "elementary" else f"ng {level[2:]}"


def _is_zero(value: str) -> bool:
    return float(value) == 0.0


def _check_solution_places() -> None:
    """Fail on a .sol file anywhere but in a listed set's solutions/ folder.

    Compared on the names on disk, so a `Solutions/` folder fails on a
    case-insensitive file system too, where it would pass for `solutions/`.
    """
    sets = {name for name, _ in SETS}
    for path in ROOT.glob("**/*.sol"):
        rel = path.relative_to(ROOT)
        if rel.parts[0] in ("build", "docs") or any(p.startswith(".") for p in rel.parts):
            continue
        if rel.parent.name != "solutions" or rel.parent.parent.as_posix() not in sets:
            raise RuntimeError(f"{rel}: a .sol file outside every <set>/solutions/ folder")


def tables_markdown() -> str:
    """The generated part of the tables page, in MyST Markdown."""
    _check_solution_places()
    found = {p.parent.relative_to(ROOT).as_posix() for p in ROOT.glob("*/**/optimal*.csv")}
    found = {f for f in found if not f.startswith(("docs/", "build/", ".venv/"))}
    listed = {name for name, _ in SETS}
    if found != listed:
        raise RuntimeError(f"docs/conf.py SETS {sorted(listed)} but tables in {sorted(found)}")

    summary = ["| Set | Level | Instances | Values | 0.000 | Paths | Values with no path |"]
    summary.append("|---|---|---:|---:|---:|---:|---|")
    sections = []
    for name, ext in SETS:
        set_dir = ROOT / name
        instances = sorted((p.stem for p in set_dir.glob(f"*{ext}")), key=_natural)
        levels = [(lv, *_read_table(path)) for lv, path in _levels(set_dir)]
        solutions = set_dir / "solutions"
        _check_solutions(name, solutions, levels)

        head = "| Instance |" + "".join(f" {_level_title(lv)} | path |" for lv, _, _ in levels)
        rows = [head, "|---|" + "---:|---|" * len(levels)]
        for inst in instances:
            cells = [f"`{inst}`"]
            for lv, _, values in levels:
                value = values.get(inst)
                if value is None:
                    cells += [NO_VALUE, ""]
                elif _is_zero(value):
                    cells += [value, ""]
                else:
                    has_path = (solutions / f"{inst}.{lv}.sol").is_file()
                    cells += [value, "yes" if has_path else "**no**"]
            rows.append("| " + " | ".join(cells) + " |")

        sources = []
        for lv, comment, values in levels:
            unknown = sorted(set(values) - set(instances), key=_natural)
            if unknown:
                raise RuntimeError(f"{name}: values for instances with no file: {unknown}")
            table = "optimal.csv" if lv == "elementary" else f"optimal-{lv}.csv"
            sources.append(f"- **`{table}`**: {_escape(comment)}")
            nonzero = [i for i, v in values.items() if not _is_zero(v)]
            paths = [i for i in nonzero if (solutions / f"{i}.{lv}.sol").is_file()]
            missing = sorted(set(nonzero) - set(paths), key=_natural)
            summary.append(
                f"| [{name}](#{name.replace('/', '')}) | {_level_title(lv)} | {len(instances)}"
                f" | {len(values)} | {len(values) - len(nonzero)} | {len(paths)}"
                f" | {', '.join(f'`{i}`' for i in missing)} |"
            )

        sections.append(
            f"## {name}\n\n"
            f"{len(instances)} instances, `{name}/*{ext}`.\n\n"
            + "\n".join(rows)
            + "\n\nWhere the values come from, in the tables' own words:\n\n"
            + "\n".join(sources)
        )

    return "\n\n## Summary\n\n" + "\n".join(summary) + "\n\n" + "\n\n".join(sections) + "\n"


def _append_tables(app: Any, docname: str, source: list[str]) -> None:
    if docname == TABLES_DOC:
        source[0] += tables_markdown()


def _always_read_tables(app: Any, env: Any, added: Any, changed: Any, removed: Any) -> list[str]:
    """Read the tables page at every build: its sources are not under docs/."""
    return [TABLES_DOC]


# --- README links across pages -----------------------------------------------

# The page that includes the README from each of its docs:<name> markers on;
# docs:end ends what the site includes.
MARKER_PAGES = {
    "start": "index",
    "sets": "sets",
    "optima": "optima",
    "paths": "paths",
    "citing": "index",
    "end": None,
}


def _slug(title: str) -> str:
    """MyST's default heading anchor (GitHub's): lower case, punctuation dropped."""
    return re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")


def readme_anchor_pages() -> dict[str, str]:
    """The page each README heading lands on, by its anchor."""
    pages, page = {}, None
    for line in (ROOT / "README.md").read_text().splitlines():
        if marker := re.fullmatch(r"<!-- docs:(\w+) -->", line.strip()):
            if marker[1] not in MARKER_PAGES:
                raise RuntimeError(f"README.md: unknown marker {line.strip()}")
            page = MARKER_PAGES[marker[1]]
        elif (heading := re.match(r"#{2,6} (.+)", line)) and page:
            pages[_slug(heading[1])] = page
    return pages


def _link_across_pages(
    app: Any, relative_path: Path, parent_docname: str, content: list[str]
) -> None:
    """Point the README's `(#anchor)` links at the page that has the heading.

    A heading on the including page keeps its local link; one on another page
    gets `docs/<page>.md#anchor`, which the includes' `relative-docs` resolves.
    A link to a heading the site leaves out fails the build.
    """
    if Path(relative_path).name != "README.md":
        return
    pages = readme_anchor_pages()

    def target(match: re.Match[str]) -> str:
        anchor = match[1]
        if anchor not in pages:
            raise RuntimeError(f"README.md links #{anchor}, a heading the site does not show")
        page = pages[anchor]
        return match[0] if page == parent_docname else f"](docs/{page}.md#{anchor})"

    content[0] = re.sub(r"\]\(#([\w-]+)\)", target, content[0])


def setup(app: Any) -> None:
    app.connect("include-read", _link_across_pages)
    app.connect("source-read", _append_tables)
    app.connect("env-get-outdated", _always_read_tables)
