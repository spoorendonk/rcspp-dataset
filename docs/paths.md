# Optimal paths

Beside a reference value there can be a path that reaches it, for debugging. When a solver misses a value, running the stored path through the solver's own feasibility and cost code tells a resource, ng-set or cost bug (the path is rejected or costed differently) from a dominance or search bug (it is accepted but never found). A path shows that the value is reached, not that nothing is cheaper: optimality rests on the source named in the table's header.

## Format (`.sol`)

One plain-text file per instance and level, `<set>/solutions/<instance>.<level>.sol`, where the level is `elementary` (the value in `optimal.csv`) or `ng<k>` (the value in `optimal-ng<k>.csv`):

```text
rcspp/ng24/solutions/C204.elementary.sol
spprclib/solutions/B-n45-k6-54.ng8.sol
roberti/solutions/F-n45-k4_a.elementary.sol
```

```text
# instance: C204
# set: rcspp/ng24
# level: elementary
# source: PathWyse 1.1.0 (PWBucket, --parallel 1, ...) via bucket-graph-spprc run_pathwyse.sh at 3ea578b
cost -154.001
path 0 93 89 7 98 94 92 3 4 91 90 86 88 84 82 85 76 71 70 73 79 80 49 65 68 41 48 101
```

- `# instance`, `# set` and `# level` repeat what the file's place says, and `# source` names the tool, version, commit and options that found the path. Other lines that start with `#` are comments.
- `cost` is the path's cost, with three decimals.
- `path` lists the vertices from source to sink, numbered as the instance file numbers them:
  - **rcspp**: from 0, as the `v` lines. A path starts at 0 and ends at the last vertex.
  - **spprclib**: from 1, as `DEMAND_SECTION`. A path starts and ends at node 1, the depot: `path 1 … 1`.
  - **roberti**: from 1, as `NODE_COORD_SECTION`. A path starts and ends at the depot of `DEPOT_SECTION` (node 1 in all 31 files).

  The closing depot is the depot counted once: it adds no weight, profit or demand, and it is no repeat for elementarity or ng-feasibility.

A file holds any one optimal path; ties are not listed. There is a file only beside a value listed in a table, and every listed value has one, whatever its sign, except this:

- **spprclib, elementary**: G-n262-k25-316.

Where the path of one level is also optimal at another, its file can be repeated there; the `# source` line then says so.

A path is ng-feasible with the ng sets N(v) when it never enters a vertex in its memory: the memory is empty at the source and becomes (M ∩ N(j)) ∪ {j} on entering j. For rcspp, N(v) is v and the vertices of its `n` line; for spprclib and roberti, the sets of [Reference optima](optima.md).

## Checking a path

`tools/check_solution.py` checks `.sol` files with the Python standard library only, independent of every solver:

```bash
python3 -I tools/check_solution.py --all                 # every .sol file in the repository, and that every value has one
python3 -I tools/check_solution.py spprclib/solutions/B-n45-k6-54.ng8.sol
python3 -I tools/check_solution.py --all --from DIR      # .sol files under DIR, laid out as here
python3 -I tools/test_check_solution.py                  # the checker's own tests
```

It reads the instance file and checks that the path starts and ends as above and visits at least one customer, that every arc exists, that the resource limits hold (on rcspp, the time windows, with the time at j max(t_i + time(i, j), a_j) ≤ b_j, and on every set the capacity), and that the path is elementary or ng-feasible as its level says. It recomputes the cost from the set's definition, and checks that it is within 0.0005 of the file's `cost` and of the table's value. `--all` is the repository's test: every `.sol` file in it passes, and every listed value has one, except those the checker lists as `WITHOUT_PATH`, the exceptions above.

## Checking your own solver's paths

Write your solver's optimal paths as `.sol` files under a folder of your own, laid out as here (`<set>/solutions/<instance>.<level>.sol`, with the header lines above), and check them all against this repository's instances and tables:

```bash
python3 -I tools/check_solution.py --all --from my-paths
```

`my-paths/spprclib/solutions/B-n45-k6-54.ng8.sol` is then checked as `spprclib/solutions/B-n45-k6-54.ng8.sol` would be. A file passes when it reads as the format says, its path is feasible at its level and it costs the table's value. Otherwise the message says what failed: the file cannot be read, the path breaks a rule, its cost is not what the file says, or it is feasible but its cost is not the reference value. A path costlier than the value is not optimal; one cheaper than it, at a level whose value is listed, contradicts the table, so please open an issue with the file. A level that has no value has nothing to compare with, and a file for it fails too. With `--from`, only the files that are there are checked: a value without a file, as where your solver finds no path of negative cost, is no failure.
