# Reference optima

% docs/conf.py appends the rest of this page at every build, from the sets'
% optimal*.csv files and solutions/ folders: a summary, then a table per set.

A value is the cost of the cheapest path that visits at least one customer, whatever its sign, to three decimals (spprclib costs are integers):

- **elementary** (`optimal.csv`): over the paths that visit no customer twice.
- **ng k** (`optimal-ng<k>.csv`): over the ng-feasible paths, with ng sets of size k.

The files have the columns `instance,optimal`; their `#` comments give the source and settings in full.

## ng sets

- **rcspp**: given in the instance file, each vertex with at most k others. The files of `ng8`, `ng16` and `ng24` also differ in their duals, so each folder has its own elementary optima.
- **spprclib, roberti**: customer v and the k − 1 other customers j with the cheapest arc (v, j), ties to the lower ID. The arc's cost includes the node it enters: d(v, j) + w(j) for spprclib, d(v, j) minus the profit of j for roberti. The depot is in no set.

A path is ng-feasible when it never enters a vertex in its memory M. M is empty at the source and becomes (M ∩ N(j)) ∪ {j} on entering j, where N(j) is the ng set of j.

## Values that are not negative

Most rcspp values are 0.000, as the column generation had converged; the exact costs are between −0.000008 and 0, from rounded duals. F-n72-k4_a of roberti is 0.005 at ng 16, ng 24 and elementary. A solver that looks only for negative paths may find none there; let it return its best path whatever the sign (`--theta 1e18` in bucket-graph-spprc).

C204, R204, R208 and RC204 of `rcspp/ng24` were captured before convergence, and their values are negative.

## Sources

Elementary values are proven optima. An ng value is listed when two different searches agree on it, or when the elementary optimum, an upper bound on every ng optimum, settles it.

| Values | Source |
|---|---|
| spprclib, elementary | Jepsen, Petersen and Spoorendonk (2008), Table 1 |
| rcspp, elementary | [PathWyse](https://github.com/idea-idsia/pathwyse) 1.1.0 |
| roberti, elementary | PathWyse 1.1.0; [bucket-graph-spprc](https://github.com/spoorendonk/bucket-graph-spprc) for F-n135-k7_a, M-n121-k7_a and M-n121-k7_b |
| ng | bucket-graph-spprc, many confirmed by PathWyse 1.1.0 |
| ng 24 of M-n121-k7-260 and M-n200-k17-12 (spprclib) | PathWyse 1.1.0, equal to the elementary optimum |
| ng 24 of F-n135-k7_a and M-n121-k7_a (roberti) | the elementary optimum, which the ng 16 value already equals |

No value is listed for:

- **G-n262-k25-316** (spprclib), at any ng size: unsolved.
- **P-n101-k4-174** (spprclib), ng 24: −19847 from one search only.
- **M-n121-k7_b** (roberti), ng 16 and ng 24: not confirmed.
- **R208** (rcspp/ng24), ng 24: −47.176 from one search only.
