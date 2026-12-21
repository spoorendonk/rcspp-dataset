# Reference optima

Each folder has tables with the columns `instance,optimal`. Lines that start with `#` are comments and say where the values come from.

A value is the cost of the cheapest path that visits at least one customer, whatever its sign, to three decimals:

- **`optimal.csv`**: the elementary optimum, over the paths that visit no vertex twice. For rcspp, each of `ng8`, `ng16` and `ng24` has its own table, as its files have their own duals.
- **`optimal-ng<k>.csv`**: the optimum of the ng-route relaxation with ng sets of size k, over the ng-feasible paths.

The rcspp values are non-negative by construction, and here all 0.000, except those of the four files named below: a file holds the duals of the last column-generation round at its level, where no path of negative cost is left and the paths in the optimal basis cost 0. The duals in a file are rounded, so a stored path's cost, summed exactly, is between -0.000008 and 0 there. A solver that looks only for paths of negative cost, as in column generation, can therefore rightly end with "no negative path" on these files; that agrees with the value 0.000 but does not find the path. To get a path, let the solver return its best one whatever the sign, as `bgspprc-solve --theta 1e18` does. The same holds for F-n72-k4_a of roberti, whose value is 0.005 at ng 16, at ng 24 and elementary.

The rcspp files give their ng sets. For spprclib and roberti the ng set of a customer v is v and the k - 1 other customers j with the cheapest arc (v, j), ties to the lower ID; the depot is in no set. The cost of an arc here includes the node it enters: d(v, j) + w(j) for spprclib, and d(v, j) minus the profit of j for roberti. These are the sets that `bgspprc-solve --ng k` of [bucket-graph-spprc](https://github.com/spoorendonk/bucket-graph-spprc) builds.

A value is listed only when it is proven or confirmed: the elementary ones are proven optima, and an ng one is listed when two different searches agree on it, or when one search gives a value equal to the proven elementary optimum, which no ng optimum is above. Two roberti values at ng 24 rest on that bound alone: F-n135-k7_a and M-n121-k7_a have an ng 16 value equal to their elementary optimum, and the ng 24 optimum lies between the two. The number of instances with a value:

| Instances | elementary | ng 8 | ng 16 | ng 24 |
|---|---:|---:|---:|---:|
| spprclib (45) | 45 | 44 | 44 | 43 |
| roberti (31) | 31 | 31 | 30 | 30 |
| rcspp/ng8 (56) | 56 | 56 | | |
| rcspp/ng16 (56) | 56 | | 56 | |
| rcspp/ng24 (56) | 56 | | | 55 |

No elementary optimum is missing. What is missing of the ng ones:

- **rcspp, ng 24**: R208 has a value from one search only, -47.176.
- **spprclib**: G-n262-k25-316 is unsolved at every size, and P-n101-k4-174 at ng 24 has a value from one search only, -19847.
- **roberti**: M-n121-k7_b at ng 16 and 24 has no confirmed value.

C204, R204, R208 and RC204 at ng 24 were captured before the column generation had converged, so each has a path of negative cost.

The 0.000 values of rcspp, and F-n72-k4_a of roberti at ng 16 and 24, were solved again for their paths with bucket-graph-spprc and `--theta 1e18`: at each ng size two different searches agree on the cost, and the elementary paths cost what PathWyse 1.1.0 finds, to three decimals.

Sources: the spprclib elementary optima are from Jepsen, Petersen and Spoorendonk (2008), Table 1. The roberti ones are proven by [PathWyse](https://github.com/idea-idsia/pathwyse) 1.1.0, run by bucket-graph-spprc, for 28 instances, and by bucket-graph-spprc with `--dynamic-ng` for F-n135-k7_a, M-n121-k7_a and M-n121-k7_b. The rcspp ones are from PathWyse 1.1.0, run by bucket-graph-spprc. The ng optima were computed with bucket-graph-spprc, except M-n121-k7-260 and M-n200-k17-12 of spprclib at ng 24, which are from PathWyse 1.1.0 alone, and F-n135-k7_a and M-n121-k7_a of roberti at ng 24, which are their elementary optimum by the bound above. The others of spprclib at ng 8 and 24 agree with PathWyse 1.1.0, and so do those of roberti, except F-n135-k7_a and M-n121-k7_a at ng 16: PathWyse did not finish on them, and they rest on two searches of bucket-graph-spprc.

Every value, table by table, is on the [tables page](tables.md).
