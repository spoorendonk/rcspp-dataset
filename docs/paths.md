# Optimal paths

Each reference value has a stored path that reaches it, to debug a solver against. Run the path through your solver's own feasibility and cost code:

- **rejected, or costed differently**: a resource, ng-set or cost bug.
- **accepted, but never found**: a dominance or search bug.

One value has no path: the elementary optimum of G-n262-k25-316 (spprclib). Where several paths are optimal, one is stored.

## Format (`.sol`)

`<set>/solutions/<instance>.<level>.sol`, where the level is `elementary` or `ng<k>`. For example, `rcspp/ng24/solutions/C204.elementary.sol`:

```text
# instance: C204
# set: rcspp/ng24
# level: elementary
# source: PathWyse 1.1.0 (PWBucket, --parallel 1, ...) via bucket-graph-spprc run_pathwyse.sh at 3ea578b
cost -154.001
path 0 93 89 7 98 94 92 3 4 91 90 86 88 84 82 85 76 71 70 73 79 80 49 65 68 41 48 101
```

- The four header lines are required, and the first three must match the file's folder and name; other `#` lines are comments.
- `cost` has three decimals.
- `path` runs from source to sink in the instance file's own IDs: from 0 to the last vertex for rcspp, from depot 1 back to depot 1 for spprclib and roberti.

## Checking paths

`tools/check_solution.py` needs only the Python standard library:

```bash
# every path in the repository, and that no path is missing
python3 -I tools/check_solution.py --all
# one file
python3 -I tools/check_solution.py spprclib/solutions/B-n45-k6-54.ng8.sol
# your own solver's paths, in a folder laid out as here (single files need --from too)
python3 -I tools/check_solution.py --all --from my-paths
```

It checks that the path:

- runs from source to sink along existing arcs and visits at least one customer;
- respects the capacity and, for rcspp, the time windows (waiting is allowed);
- is elementary or [ng-feasible](optima.md#ng-sets), as its level says;
- costs what the file and the reference table say, within 0.0005.

With `--from`, a missing file is no failure, but a file at a level with no reference value is. If a path's only failure is that it is cheaper than the table's value, please [open an issue](https://github.com/spoorendonk/rcspp-dataset/issues).
