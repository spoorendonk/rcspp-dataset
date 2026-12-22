rcspp-dataset is a public data repository: instances of the resource constrained shortest path problem (RCSPP) as plain text files, with tables of reference optima, a stored optimal path beside each value, a checker for those paths, and a Sphinx site at https://spoorendonk.dk/rcspp-dataset/. There is no package and nothing to build but the site.

## Layout

- `rcspp/ng8`, `rcspp/ng16`, `rcspp/ng24`: 56 `.graph` files each. `spprclib/`: 45 `.sppcc` files. `roberti/`: 31 `.vrp` files. `docs/sets.md` defines the formats.
- In each of these five set folders: `optimal.csv` (elementary optima), `optimal-ng<k>.csv` (optima of the ng-route relaxation) and `solutions/<instance>.<level>.sol` (a path that reaches the value; the level is `elementary` or `ng<k>`). `docs/optima.md` and `docs/paths.md` define them.
- `tools/check_solution.py` checks `.sol` files with the standard library only; `tools/test_check_solution.py` tests it.
- `docs/`: the site. `docs/conf.py` generates the tables of the reference optima page (`docs/optima.md`) from the sets' tables and `solutions/` folders, and `docs/index.md` includes `README.md`.
- `dev/development.md`: the checks, the site and the figure scripts.

The sets are about 40 MB of text. Do not read instance files in bulk: list a folder and read the first lines of one file.

## Commands

Run them from the repository root. The first three are the repository's tests and need only Python; the last builds the site with warnings as errors, into `build/docs/html`.

```bash
python3 -I tools/test_check_solution.py           # the checker's own tests
python3 -I tools/check_solution.py --all --quiet  # every .sol file passes, and every value has one
python3 -I docs/figures/make_figure.py --check    # the committed SVGs are what the script draws
uv run --only-group docs sphinx-build -W -b html docs build/docs/html
```

`.github/workflows/docs.yml` only builds and deploys the site: by hand, on a `v[0-9]*` tag, and on a push to `main` that changes `docs/`, `README.md`, a set folder, `pyproject.toml` or the workflow itself. It runs no tests, and never on a pull request or another branch, so these local checks are the CI, and a push to `main` publishes the site.

## What must not change silently

Other repositories and papers download these files at a pinned tag or commit, as the README tells every user to. The names, places and formats below are therefore an interface: never change one as a side effect of other work. When a task asks for such a change, change the docs page that defines it, the checker, its tests and `docs/conf.py` with it, and name the break in the commit message.

- **Instance files**: their names, folders and content. `.gitattributes` keeps instances, tables and paths byte for byte (`-text`), so no line-ending conversion, reformatting or whitespace cleanup.
- **Instance formats** as `docs/sets.md` defines them, with their numbering (from 0 in `.graph`, from 1 in `.sppcc` and `.vrp`) and each set's definition of a path's cost.
- **Tables**: the names `optimal.csv` and `optimal-ng<k>.csv`, `#` comment lines, then the header row `instance,optimal`, then one row per instance that has a value. Values have three decimals (spprclib's elementary ones are integers).
- **Paths**: the place and name `<set>/solutions/<instance>.<level>.sol`, the header lines `# instance:`, `# set:`, `# level:` and `# source:`, a `cost` line with exactly three decimals, and a `path` line with the vertex IDs from source to sink.
- **What a value means**: the cost of the cheapest path that visits at least one customer, whatever its sign. A value of 0.000 or above is a value too, with a path.
- **The checker's command line** (`FILE.sol ...`, `--all`, `--from DIR`, `--quiet`) and its exit status: `docs/paths.md` tells users to run it on their own solver's paths.

## Rules for the data

- A value is listed only when it is proven or confirmed: an elementary one is a proven optimum, and an ng one needs two different searches that agree, or one search that gives the proven elementary optimum. A value from one search only gets no row; `docs/optima.md` names those.
- A table's `#` comment says where its values come from, and a `.sol` file's `# source` line where its path does: tool, version, commit and options. Change them with the data.
- Every listed value has a `.sol` file, and a `.sol` file lies only beside a listed value. The exceptions are `WITHOUT_PATH` in `tools/check_solution.py` and the same list in `docs/paths.md`: change both together, and a test fails when the list is not exactly what the repository lacks.

## Pitfalls

- The site build fails on a table of another name or header row, a row for an instance that has no file, a `.sol` file beside no listed value or outside a `<set>/solutions/` folder, and a folder with tables that `SETS` in `docs/conf.py` does not list. So a row and its `.sol` file are added and removed together.
- A new set or format touches `SETS` in `docs/conf.py`, `INSTANCE_KINDS` in the checker, `.gitattributes`, the `paths:` filter in `docs.yml` and the docs pages.
- Hand-written copies of facts must follow the data. Instance counts: `README.md`, `CITATION.cff`, `.zenodo.json`, `docs/sets.md`. Value counts and missing values: `docs/optima.md` and the tables' `#` comments. The figure's caption and alt text: `README.md` and twice in `docs/index.md`.
- `README.md` is the site's landing page. Keep its markers `<!-- docs:start -->`, `<!-- figure:start -->` and `<!-- figure:end -->`. A link into `docs/` is relative; a link to anything else is a full URL, as a relative one breaks on the site.
- Never edit the SVGs and the PNGs in `docs/figures/` by hand. `make_figure.py` draws the SVGs from `roberti/E-n76-k14_a.vrp` and its elementary path, and `make_card.py` the two link cards from the light SVG: `optimal-path-card.png` for the site, and `github-card.png`, which is uploaded by hand as the repository's social preview. After a change to those two files or to a script, run `python3 -I docs/figures/make_figure.py`, then `python3 -I docs/figures/make_card.py`, which needs the Inter font, `uvx` and the cairo library.
- A `v[0-9]*` tag is a release: it deploys the site, and Zenodo archives it as a new version of the dataset (`.zenodo.json`, `CITATION.cff`). Do not create a tag unless asked.