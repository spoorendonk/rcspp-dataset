# Instance sets

## Layout

```text
rcspp/
  ng8/     56 .graph files, optimal.csv, optimal-ng8.csv
  ng16/    56 .graph files, optimal.csv, optimal-ng16.csv
  ng24/    56 .graph files, optimal.csv, optimal-ng24.csv
spprclib/  45 .sppcc files, optimal.csv, optimal-ng{8,16,24}.csv
roberti/   31 .vrp files, optimal.csv, optimal-ng{8,16,24}.csv
tools/     check_solution.py, which checks the optimal paths, and its tests
```

Each set folder can have a `solutions/` folder with optimal paths beside the reference values (see [Optimal paths](paths.md)).

## rcspp

RCSPP instances with time windows, vehicle capacity and vertex neighbourhoods, introduced in Petersen and Spoorendonk (2025).

### Instance generation

Instances are generated as pricing problems of the root nodes when solving the Solomon instances for the Vehicle Routing Problem with Time Windows (VRPTW) using column generation.

- **Origin**: The 56 original Solomon VRPTW instances are divided into six classes:
  - **R1, R2**: Random customer distribution (short/long time windows)
  - **C1, C2**: Clustered customer distribution (short/long time windows)
  - **RC1, RC2**: Mixed random and clustered distribution (short/long time windows)

For each Solomon instance three RCSPP instances are generated based on the "neighborhood size". The name convention N*X*, where *X* ∈ {8, 16, 24}, denotes the maximum size of a customer's neighborhood. The folders `ng8`, `ng16` and `ng24` hold them.

### Neighborhood construction

- Neighbourhoods are dynamically grown up to the specified maximum size during the column generation process.
- At each iteration, neighbourhoods of vertices are adjusted to remove cycles, maintaining the maximum allowed size.
- When an optimal (zero-cost) path is found in the subproblem, the column generation has reached a valid lower bound and neighbourhoods get trimmed to just those vertices on the currently optimal path.
- This grow-and-trim process repeats until either:
   - The maximum neighborhood size is reached, or
   - No negative-cost path can be found (the current neighbourhoods are considered high quality).

All published instances are captured after the trimming process, within a time limit of 3600 seconds for solving the root node.

### Format (`.graph`)

Each `.graph` file is in a DIMACS like format and contains the following sections:

1. **Header (p)**: Problem instance name, number of vertices, number of edges, and neighborhood size (8, 16 or 24).
2. **Vertices (v)**: Each vertex is defined with attributes `(id, a, b, d, Q)` where:
   - `id`: Vertex ID
   - `a`: Time window start
   - `b`: Time window end
   - `d`: Demand
   - `Q`: Capacity
3. **Edges (e)**: Each edge specifies `(id, source, target, cost, time)` where:
   - `id`: Edge ID
   - `source`: Source vertex ID
   - `target`: Target vertex ID
   - `cost`: Edge cost
   - `time`: Travel time
4. **Neighbors (n)** (optional): For each vertex, a list of allowed subsequent vertices in the neighborhood. The maximum neighborhood size matches the instance type (8, 16, or 24).
5. **Comments (c)**: Comments are ignored.

IDs start at 0. Vertex 0 is the source and the last vertex the sink, both the depot. An edge is directed, and a path along it takes up the demand of its target.

## spprclib

The 45 instances of Jepsen, Petersen and Spoorendonk (2008): pricing problems of CVRP instances of the A, B, E, G, M and P series, with one capacity. A file is named after its CVRP instance and the number in its `COMMENT` line.

### Format (`.sppcc`)

TSPLIB-like, with the keywords `NAME`, `COMMENT`, `TYPE : SPPCC`, `DIMENSION`, `EDGE_WEIGHT_TYPE : EXPLICIT`, `EDGE_WEIGHT_FORMAT : FULL_MATRIX` and `CAPACITY`, and the sections:

- `EDGE_WEIGHT_SECTION`: the full matrix of arc weights d(i, j).
- `NODE_WEIGHT_SECTION`: one weight w(i) per node.
- `DEMAND_SECTION`: lines `id demand`, IDs from 1.

Node 1 is the depot. The cost of a path is the sum of d(i, j) over its arcs plus the sum of w(i) over the nodes on it, the depot counted once. Its load, the sum of the demands on it, is at most `CAPACITY`.

## roberti

The 31 instances that Roberto Roberti generated for Jepsen, Petersen, Spoorendonk and Pisinger (2014), where they are Set 3: pricing problems from the column generation algorithm of Baldacci, Mingozzi and Roberti (2011) on CVRP instances of the E, F, M and P series, with one capacity. The `a` files (17) were taken in the middle of the column generation and the `b` files (14) near its end.

### Format (`.vrp`)

TSPLIB's CVRP format, with the keywords `NAME`, `COMMENT`, `TYPE : CVRP`, `DIMENSION`, `VEHICLES`, `CAPACITY` and `EDGE_WEIGHT_TYPE : EUC_2D`, and the sections:

- `NODE_COORD_SECTION`: lines `id x y`.
- `DEMAND_SECTION`: lines `id demand`.
- `DEPOT_SECTION`: the depot's ID, then `-1`.
- `PROFIT_SECTION`: lines `id profit`, the dual value of the node.

IDs start at 1. The distance d(i, j) is the Euclidean one rounded to the nearest integer, as TSPLIB defines `EUC_2D`. The cost of a path is the sum of d(i, j) over its arcs minus the sum of the profits of the nodes on it, the depot counted once. Its load is at most `CAPACITY`.

Demands are integers and profits have three decimals, so every cost is a multiple of 0.001: multiplied by 1000, an instance is all integers.

Jepsen et al. (2014) also imposed a lower bound on the load, max{min_i d_i, sum_i d_i - (K - 1) Q}, with K the file's `VEHICLES` and Q its `CAPACITY`. This dataset does not: an instance here is the problem as defined above, without that bound, and the optima listed are for it. They equal the optima published there on 15 of the 31 instances and are within 0.001 of them on three more. On the other 13, of which 11 are `b` files, they are below the published ones, as leaving out the bound allows.
