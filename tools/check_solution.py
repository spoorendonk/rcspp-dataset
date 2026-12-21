#!/usr/bin/env python3
"""Check the optimal paths (.sol files) of this dataset, independently of any solver.

A .sol file lies in a `solutions/` folder beside the instances of its set and is
named `<instance>.<level>.sol`, the level `elementary` or `ng<k>`:

    # instance: C204
    # set: rcspp/ng24
    # level: elementary
    # source: <tool, version, commit, options>
    cost -154.001
    path 0 93 89 ... 101

The checker reads the instance file (.graph, .sppcc or .vrp) and checks that the
path starts and ends where the set's paths do, that every arc exists, that the
resource limits hold (time windows and capacity), and that the path is
elementary or, at level ng<k>, ng-feasible with the set's ng sets of size k. It
recomputes the cost and compares it with the file's `cost` line and with the
reference table of the level (optimal.csv or optimal-ng<k>.csv). A value there is
the cost of the cheapest path that visits at least one customer, whatever its
sign.

    tools/check_solution.py FILE.sol [FILE.sol ...]
    tools/check_solution.py --all             every .sol file in the repository,
                                              and that every value has one
    tools/check_solution.py --all --from DIR  every one under DIR, laid out alike

Exit status 0 when every file passes, 1 when one fails, --all finds none, or
--all without --from finds a value that has no file and is not in WITHOUT_PATH.
Standard library only.
"""

import argparse
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The tables give three decimals (spprclib's elementary one integers), so a
# value is within half a unit of the third decimal of the cost it rounds; the
# rest absorbs floating-point error in the sums.
TOLERANCE = 0.0005 + 1e-6

LEVEL_RE = re.compile(r"^(elementary|ng([1-9][0-9]*))$")
COST_RE = re.compile(r"^-?[0-9]+\.[0-9]{3}$")
HEADER_KEYS = ("instance", "set", "level", "source")

# The listed values that have no .sol file, by set and level: README, "Optimal
# paths". A path added for one of them is taken off both lists.
WITHOUT_PATH = {("spprclib", "elementary"): {"G-n262-k25-316"}}


class CheckError(Exception):
    """A file that cannot be read as the format says."""


# --- Instances ---------------------------------------------------------------


class Instance:
    """What the checker needs of an instance, whatever its file format.

    A path runs from `source` to `sink` (the same vertex on the tour formats).
    The cost of a path is node_cost(source) plus, for each arc (i, j), the arc's
    cost and node_cost(j), except that a tour's closing depot adds no node cost:
    it is the depot counted once. The load is the sum of demand(j) over the
    vertices on the path, likewise without the closing depot, and must not
    exceed capacity(j) at any vertex after the source. (The source's demand is
    0 in every instance of the dataset.)
    """

    kind = ""
    source = 0
    sink = 0
    vertices = frozenset()

    def arc(self, i, j):
        """(cost, time) of arc (i, j), or None when the instance has no such arc."""
        raise NotImplementedError

    def node_cost(self, v):
        return 0.0

    def demand(self, v):
        raise NotImplementedError

    def capacity(self, v):
        raise NotImplementedError

    def time_window(self, v):
        """(a, b), or None when the instance has no time windows."""
        return None

    def ng_sets(self, k):
        """{v: N(v)}; a vertex with no entry has only itself in its ng set."""
        raise NotImplementedError


def _data_lines(text):
    for raw in text.splitlines():
        line = raw.strip()
        if line:
            yield line


class GraphInstance(Instance):
    """rcspp `.graph`: vertices from 0, source 0, sink the last vertex."""

    kind = "graph"

    def __init__(self, text):
        header = None
        verts = {}
        self.arcs = {}
        self.neighbours = {}
        n_edges = 0
        for line in _data_lines(text):
            tok = line.split()
            tag = tok[0]
            if tag == "c":
                continue
            try:
                if tag == "p":
                    header = (tok[1], int(tok[2]), int(tok[3]), int(tok[4]))
                elif tag == "v":
                    vid = int(tok[1])
                    if vid in verts:
                        raise CheckError(f"vertex {vid} is given twice")
                    verts[vid] = tuple(float(x) for x in tok[2:6])
                    if len(verts[vid]) != 4:
                        raise CheckError(f"vertex line '{line}' has not 5 fields")
                elif tag == "e":
                    i, j = int(tok[2]), int(tok[3])
                    if (i, j) in self.arcs:
                        raise CheckError(f"arc {i} -> {j} is given twice")
                    self.arcs[(i, j)] = (float(tok[4]), float(tok[5]))
                    n_edges += 1
                elif tag == "n":
                    vid = int(tok[1])
                    self.neighbours.setdefault(vid, set()).update(int(x) for x in tok[2:])
                else:
                    raise CheckError(f"unknown line '{line}'")
            except (IndexError, ValueError) as exc:
                raise CheckError(f"cannot read line '{line}'") from exc
        if header is None:
            raise CheckError("no 'p' line")
        self.name, n_vertices, n_edges_declared, self.ng_size = header
        if sorted(verts) != list(range(n_vertices)):
            raise CheckError(f"the 'v' lines are not the vertices 0..{n_vertices - 1}")
        if n_edges != n_edges_declared:
            raise CheckError(f"{n_edges} 'e' lines, the 'p' line says {n_edges_declared}")
        for i, j in self.arcs:
            if i not in verts or j not in verts:
                raise CheckError(f"arc {i} -> {j} has an unknown vertex")
        self.verts = verts
        self.vertices = frozenset(verts)
        self.source = 0
        self.sink = n_vertices - 1

    def arc(self, i, j):
        return self.arcs.get((i, j))

    def demand(self, v):
        return self.verts[v][2]

    def capacity(self, v):
        return self.verts[v][3]

    def time_window(self, v):
        return self.verts[v][0], self.verts[v][1]

    def ng_sets(self, k):
        if k != self.ng_size:
            raise CheckError(f"level ng{k}, but the file's ng sets are of size {self.ng_size}")
        return self.neighbours


def _tsplib_sections(text):
    """Split a TSPLIB-like file into its keywords and its sections' numbers."""
    keywords = {}
    sections = {}
    current = None
    for line in _data_lines(text):
        if re.match(r"[A-Za-z_]", line):
            if ":" in line:
                key, _, value = line.partition(":")
                keywords[key.strip()] = value.strip()
                current = None
            else:
                word = line.split()[0]
                if word == "EOF":
                    break
                current = sections.setdefault(word, [])
                current.extend(line.split()[1:])
        elif current is not None:
            current.extend(line.split())
        else:
            raise CheckError(f"numbers outside a section: '{line}'")
    return keywords, sections


def _int_keyword(keywords, key):
    try:
        return int(keywords[key])
    except (KeyError, ValueError) as exc:
        raise CheckError(f"no integer {key}") from exc


def _pairs(tokens, n, section, cast):
    """`id value` lines with ids 1..n, as {id: value}."""
    if len(tokens) != 2 * n:
        raise CheckError(f"{section} has {len(tokens)} numbers, not {2 * n}")
    out = {}
    for t in range(0, len(tokens), 2):
        vid = int(tokens[t])
        if vid in out or not 1 <= vid <= n:
            raise CheckError(f"{section}: id {vid} unknown or given twice")
        out[vid] = cast(tokens[t + 1])
    return out


class SppccInstance(Instance):
    """spprclib `.sppcc`: nodes from 1, node 1 the depot and both ends of a path."""

    kind = "sppcc"

    def __init__(self, text):
        keywords, sections = _tsplib_sections(text)
        try:
            n = _int_keyword(keywords, "DIMENSION")
            self.cap = float(keywords["CAPACITY"])
            matrix = [float(x) for x in sections["EDGE_WEIGHT_SECTION"]]
            weights = [float(x) for x in sections["NODE_WEIGHT_SECTION"]]
            self.demands = _pairs(sections["DEMAND_SECTION"], n, "DEMAND_SECTION", float)
        except (KeyError, ValueError) as exc:
            raise CheckError(f"missing or unreadable keyword or section: {exc}") from exc
        if len(matrix) != n * n:
            raise CheckError(f"EDGE_WEIGHT_SECTION has {len(matrix)} numbers, not {n * n}")
        if len(weights) != n:
            raise CheckError(f"NODE_WEIGHT_SECTION has {len(weights)} numbers, not {n}")
        self.n = n
        self.matrix = matrix
        self.weights = weights
        self.vertices = frozenset(range(1, n + 1))
        self.source = self.sink = 1

    def d(self, i, j):
        return self.matrix[(i - 1) * self.n + (j - 1)]

    def arc(self, i, j):
        return (self.d(i, j), 0.0) if i != j else None

    def node_cost(self, v):
        return self.weights[v - 1]

    def demand(self, v):
        return self.demands[v]

    def capacity(self, v):
        return self.cap

    def ng_sets(self, k):
        # README, "Reference optima": v and the k - 1 other customers j with
        # the cheapest d(v, j) + w(j), ties to the lower id; the depot is in no
        # set.
        sets = {}
        customers = sorted(self.vertices - {self.source})
        for v in customers:
            ranked = sorted((self.d(v, j) + self.node_cost(j), j) for j in customers if j != v)
            sets[v] = {v} | {j for _, j in ranked[: k - 1]}
        return sets


class VrpInstance(Instance):
    """roberti `.vrp`: nodes from 1, the DEPOT_SECTION's node both ends of a path."""

    kind = "vrp"

    def __init__(self, text):
        keywords, sections = _tsplib_sections(text)
        if keywords.get("EDGE_WEIGHT_TYPE") != "EUC_2D":
            raise CheckError("EDGE_WEIGHT_TYPE is not EUC_2D")
        try:
            n = _int_keyword(keywords, "DIMENSION")
            self.cap = float(keywords["CAPACITY"])
            coord = sections["NODE_COORD_SECTION"]
            self.demands = _pairs(sections["DEMAND_SECTION"], n, "DEMAND_SECTION", float)
            self.profits = _pairs(sections["PROFIT_SECTION"], n, "PROFIT_SECTION", float)
            depots = [int(x) for x in sections["DEPOT_SECTION"]]
            if len(coord) != 3 * n:
                raise CheckError(f"NODE_COORD_SECTION has {len(coord)} numbers, not {3 * n}")
            self.xy = {}
            for t in range(0, len(coord), 3):
                self.xy[int(coord[t])] = (float(coord[t + 1]), float(coord[t + 2]))
        except (KeyError, ValueError) as exc:
            raise CheckError(f"missing or unreadable keyword or section: {exc}") from exc
        if sorted(self.xy) != list(range(1, n + 1)):
            raise CheckError(f"NODE_COORD_SECTION is not the nodes 1..{n}")
        if len(depots) != 2 or depots[1] != -1 or depots[0] not in self.xy:
            raise CheckError("DEPOT_SECTION is not one depot followed by -1")
        self.vertices = frozenset(self.xy)
        self.source = self.sink = depots[0]

    def d(self, i, j):
        # TSPLIB's EUC_2D: the Euclidean distance rounded to the nearest integer.
        (xi, yi), (xj, yj) = self.xy[i], self.xy[j]
        return float(math.floor(math.hypot(xi - xj, yi - yj) + 0.5))

    def arc(self, i, j):
        return (self.d(i, j), 0.0) if i != j else None

    def node_cost(self, v):
        return -self.profits[v]

    def demand(self, v):
        return self.demands[v]

    def capacity(self, v):
        return self.cap

    def ng_sets(self, k):
        # README, "Reference optima": v and the k - 1 other customers j with
        # the cheapest d(v, j) - profit(j), ties to the lower id; the depot is
        # in no set. Ranked in thousandths, as profits have three decimals, so
        # that floating-point error breaks no tie.
        sets = {}
        customers = sorted(self.vertices - {self.source})
        profit = {j: round(1000 * self.profits[j]) for j in customers}
        for v in customers:
            ranked = sorted((1000 * int(self.d(v, j)) - profit[j], j) for j in customers if j != v)
            sets[v] = {v} | {j for _, j in ranked[: k - 1]}
        return sets


INSTANCE_KINDS = {".graph": GraphInstance, ".sppcc": SppccInstance, ".vrp": VrpInstance}


def read_instance(path):
    path = Path(path)
    return INSTANCE_KINDS[path.suffix](path.read_text())


# --- Paths -------------------------------------------------------------------


def check_path(inst, path, level):
    """Check `path` on `inst` at `level`; return (recomputed cost, list of errors)."""
    errors = []
    unknown = [v for v in path if v not in inst.vertices]
    if unknown:
        return None, [f"unknown vertex {unknown[0]}"]
    if len(path) < 2:
        return None, ["a path needs at least two vertices"]
    if path[0] != inst.source:
        errors.append(f"starts at {path[0]}, not at the source {inst.source}")
    if path[-1] != inst.sink:
        errors.append(f"ends at {path[-1]}, not at the sink {inst.sink}")
    inner = path[1:-1]
    if not inner:
        errors.append("visits no customer")
    for v in (inst.source, inst.sink):
        if v in inner:
            errors.append(f"passes {v} (source or sink) before its end")
            break

    tour = inst.source == inst.sink
    cost = inst.node_cost(path[0])
    load = inst.demand(path[0])
    tw = inst.time_window(path[0])
    t = tw[0] if tw else 0.0
    cap_broken = tw_broken = False
    for pos in range(1, len(path)):
        i, j = path[pos - 1], path[pos]
        arc = inst.arc(i, j)
        if arc is None:
            errors.append(f"no arc {i} -> {j} (position {pos})")
            continue
        closing = tour and pos == len(path) - 1
        cost += arc[0] + (0.0 if closing else inst.node_cost(j))
        if not closing:
            load += inst.demand(j)
        if load > inst.capacity(j) + 1e-9 and not cap_broken:
            errors.append(f"load {load:g} over the capacity {inst.capacity(j):g} at {j} (position {pos})")
            cap_broken = True
        tw = inst.time_window(j)
        if tw is not None:
            t = max(t + arc[1], tw[0])
            if t > tw[1] + 1e-9 and not tw_broken:
                errors.append(f"time {t:g} after the window [{tw[0]:g}, {tw[1]:g}] of {j} (position {pos})")
                tw_broken = True

    match = LEVEL_RE.match(level)
    if not match:
        errors.append(f"unknown level '{level}'")
    elif match.group(2) is None:
        seen = {path[0]}
        for pos, v in enumerate(inner, start=1):
            if v in seen:
                errors.append(f"not elementary: {v} again at position {pos}")
                break
            seen.add(v)
    else:
        try:
            ng = inst.ng_sets(int(match.group(2)))
        except CheckError as exc:
            errors.append(str(exc))
        else:
            memory = set()
            for pos, v in enumerate(inner, start=1):
                if v in memory:
                    errors.append(f"not ng-feasible: {v} again at position {pos} while in memory")
                    break
                memory = (memory & ng.get(v, set())) | {v}
    return cost, errors


# --- .sol files and tables ---------------------------------------------------


def parse_solution(text):
    """{'instance', 'set', 'level', 'source', 'cost', 'cost_text', 'path'} of a .sol text."""
    out = {}
    for line in _data_lines(text):
        if line.startswith("#"):
            key, sep, value = line[1:].partition(":")
            key = key.strip()
            if sep and key in HEADER_KEYS:
                if key in out:
                    raise CheckError(f"'# {key}:' twice")
                out[key] = value.strip()
            continue
        word, _, rest = line.partition(" ")
        if word in ("cost", "path"):
            if word in out:
                raise CheckError(f"'{word}' twice")
            if word == "cost":
                rest = rest.strip()
                if not COST_RE.match(rest):
                    raise CheckError(f"cost '{rest}' is not a number with three decimals")
                out["cost_text"] = rest
                out["cost"] = float(rest)
            else:
                try:
                    out["path"] = [int(x) for x in rest.split()]
                except ValueError as exc:
                    raise CheckError(f"path '{rest}' is not a list of vertex ids") from exc
        else:
            raise CheckError(f"unknown line '{line}'")
    for key in HEADER_KEYS:
        if not out.get(key):
            raise CheckError(f"no '# {key}:'")
    if "cost" not in out:
        raise CheckError("no 'cost'")
    if not out.get("path"):
        raise CheckError("no 'path'")
    return out


def read_table(path):
    """{instance: value} of an `instance,optimal` table; lines with # are comments."""
    rows = {}
    lines = [line for line in _data_lines(Path(path).read_text()) if not line.startswith("#")]
    if not lines or lines[0] != "instance,optimal":
        raise CheckError(f"{path} does not start with 'instance,optimal'")
    for line in lines[1:]:
        name, _, value = line.partition(",")
        rows[name] = float(value)
    return rows


def table_name(level):
    return "optimal.csv" if level == "elementary" else f"optimal-{level}.csv"


def compare_costs(recomputed, sol_cost, table_value):
    errors = []
    if abs(recomputed - sol_cost) > TOLERANCE:
        errors.append(f"the path costs {recomputed:.6f}, the file says {sol_cost:.3f}")
    if abs(recomputed - table_value) > TOLERANCE:
        errors.append(f"the path costs {recomputed:.6f}, the table says {table_value:g}")
    return errors


class Checker:
    """Checks .sol files against the instances and tables of the repository at `root`.

    The .sol files lie under `sol_root`, laid out as in the repository
    (<set>/solutions/<instance>.<level>.sol); by default that is `root` itself.
    """

    def __init__(self, root=ROOT, sol_root=None):
        self.root = Path(root).resolve()
        self.sol_root = Path(sol_root).resolve() if sol_root else self.root
        self.instances = {}
        self.tables = {}

    def _cached(self, cache, path, reader):
        if path not in cache:
            cache[path] = reader(path)
        return cache[path]

    def check_file(self, sol_path):
        """List of errors of one .sol file (empty when it passes) and its recomputed cost."""
        sol_path = Path(sol_path).resolve()
        if not sol_path.is_relative_to(self.sol_root):
            return None, [f"not under {self.sol_root}"]
        name = sol_path.name
        if sol_path.parent.name != "solutions" or not name.endswith(".sol") or name.count(".") < 2:
            return None, ["not a <set>/solutions/<instance>.<level>.sol path"]
        stem, level = name[: -len(".sol")].rsplit(".", 1)
        set_name = sol_path.parent.parent.relative_to(self.sol_root).as_posix()
        try:
            text = sol_path.read_text()
        except (OSError, UnicodeDecodeError) as exc:
            return None, [f"cannot read it: {exc}"]
        return self.check_text(text, set_name, stem, level)

    def check_text(self, text, set_name, stem, level):
        """check_file of the text of <set_name>/solutions/<stem>.<level>.sol."""
        set_dir = self.root / set_name
        if set_name in ("", ".") or not set_dir.is_dir():
            return None, [f"no set '{set_name}' in the repository"]
        try:
            sol = parse_solution(text)
        except CheckError as exc:
            return None, [str(exc)]
        errors = []
        for key, want in (("instance", stem), ("set", set_name), ("level", level)):
            if sol[key] != want:
                errors.append(f"'# {key}: {sol[key]}', but the file's place says '{want}'")
        found = [set_dir / (stem + ext) for ext in INSTANCE_KINDS if (set_dir / (stem + ext)).is_file()]
        if len(found) != 1:
            return None, errors + [f"{len(found)} instance files named {stem} in {set_name}"]
        try:
            inst = self._cached(self.instances, found[0], read_instance)
        except CheckError as exc:
            return None, errors + [f"{found[0].name}: {exc}"]
        recomputed, path_errors = check_path(inst, sol["path"], level)
        errors += path_errors
        table_path = set_dir / table_name(level)
        if not table_path.is_file():
            return recomputed, errors + [f"no table {table_name(level)} in {set_name}"]
        try:
            table = self._cached(self.tables, table_path, read_table)
        except (CheckError, ValueError) as exc:
            return recomputed, errors + [str(exc)]
        if stem not in table:
            errors.append(f"no reference value for {stem} in {set_name}/{table_name(level)}")
        elif recomputed is not None:
            errors += compare_costs(recomputed, sol["cost"], table[stem])
        return recomputed, errors

    def all_files(self):
        """Every .sol file, one outside a solutions/ folder too, which then fails."""
        return sorted(self.sol_root.glob("**/*.sol"))

    def values_without_file(self):
        """{(set, level): instances} of the tables' values with no .sol file in the repository."""
        missing = {}
        for table in sorted(self.root.glob("**/optimal*.csv")):
            level = "elementary" if table.name == "optimal.csv" else table.stem[len("optimal-") :]
            stems = {
                stem
                for stem in self._cached(self.tables, table, read_table)
                if not (table.parent / "solutions" / f"{stem}.{level}.sol").is_file()
            }
            if stems:
                missing[table.parent.relative_to(self.root).as_posix(), level] = stems
        return missing


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", nargs="*", type=Path, help=".sol files to check")
    parser.add_argument("--all", action="store_true", help="check every .sol file in the repository, and that every value has one (or every .sol file under --from)")
    parser.add_argument(
        "--from",
        dest="sol_root",
        type=Path,
        metavar="DIR",
        help="the .sol files lie under DIR, laid out as in the repository, not in it",
    )
    parser.add_argument("--quiet", "-q", action="store_true", help="print only the failures and the summary")
    args = parser.parse_args(argv)
    if args.all == bool(args.files):
        parser.error("give .sol files or --all, not both or neither")
    checker = Checker(ROOT, args.sol_root)
    files = checker.all_files() if args.all else args.files
    if not files:
        print(f"no .sol files under {checker.sol_root}")
        return 1
    failed = 0
    for path in files:
        recomputed, errors = checker.check_file(path)
        shown = Path(path).resolve()
        if shown.is_relative_to(checker.sol_root):
            shown = shown.relative_to(checker.sol_root)
        if errors:
            failed += 1
            print(f"FAIL {shown}")
            for err in errors:
                print(f"     {err}")
        elif not args.quiet:
            print(f"ok   {shown}  {recomputed:.3f}")
    print(f"{len(files) - failed} of {len(files)} .sol files pass")
    unlisted = 0
    if args.all and args.sol_root is None:
        try:
            missing = checker.values_without_file()
        except (CheckError, ValueError) as exc:
            print(f"FAIL {exc}")
            return 1
        for (set_name, level), stems in missing.items():
            for stem in sorted(stems - WITHOUT_PATH.get((set_name, level), set())):
                unlisted += 1
                print(f"FAIL {set_name}/{table_name(level)}: the value of {stem} has no .sol file")
    return 1 if failed or unlisted else 0


if __name__ == "__main__":
    sys.exit(main())
