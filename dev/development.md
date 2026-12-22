# Development

Run before a push:

```bash
# the checker's own tests
python3 -I tools/test_check_solution.py
# every .sol file
python3 -I tools/check_solution.py --all --quiet
# the committed SVGs are what their script draws
python3 -I docs/figures/make_figure.py --check
# the docs site, warnings as errors
uv run --only-group docs sphinx-build -W -b html docs build/docs/html
```

- `docs/conf.py` generates the tables on the reference optima page from the `optimal*.csv` files and `solutions/` folders.
- `.github/workflows/docs.yml` deploys the site on a push to `main` that changes its sources, on a release tag, or by hand. It runs no tests.
- `docs/figures/make_figure.py` draws the figure, logo and favicon; `docs/figures/make_card.py` then draws the link cards from it: `optimal-path-card.png` for the site and `github-card.png`, which is uploaded by hand as the repository's social preview. Run both after a change to either.
