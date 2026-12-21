#!/usr/bin/env python3
"""Tests of check_solution.py on hand-made instances and paths.

    python3 -I tools/test_check_solution.py
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_solution as cs  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def graph_text(capacity=10, n_lines=""):
    # Source 0, customers 1 and 2, sink 3. Times: 0 -> 1 -> 2 arrives at 35,
    # within [30, 40]; 0 -> 2 arrives at 50, after it.
    return f"""c a hand-made instance
p T 4 6 2
v 0 0 100 0 {capacity}
v 1 0 20 4 {capacity}
v 2 30 40 5 {capacity}
v 3 0 100 0 {capacity}
e 0 0 1 -5.5 10
e 1 1 2 -3.25 25
e 2 0 2 -1 50
e 3 2 3 1 5
e 4 1 3 2 5
e 5 2 1 0.5 1
{n_lines}"""


def sppcc_text(matrix, weights, demands, capacity=10):
    n = len(weights)
    rows = "\n".join(" ".join(str(x) for x in row) for row in matrix)
    dem = "\n".join(f"{i + 1} {d}" for i, d in enumerate(demands))
    return f"""NAME : T path problem
COMMENT : (Number 1)
TYPE : SPPCC
DIMENSION : {n}
EDGE_WEIGHT_TYPE : EXPLICIT
EDGE_WEIGHT_FORMAT : FULL_MATRIX
EDGE_WEIGHT_SECTION
{rows}
NODE_WEIGHT_SECTION
{" ".join(str(w) for w in weights)}
CAPACITY : {capacity}
DEMAND_SECTION
{dem}
EOF
"""


# Depot 1, customers 2, 3, 4. With k = 2, ranking by d(v, j) + w(j):
# N(2) = {2, 3}, N(3) = {3, 2}, N(4) = {4, 2}.
SPPCC = sppcc_text(
    [[0, 10, 20, 30], [10, 0, 5, 9], [20, 5, 0, 7], [30, 9, 7, 0]],
    [100, -50, -40, -30],
    [0, 3, 3, 3],
)

# Depot 1 at (0, 0). d(1, 2) = 5, d(1, 3) = round(1.414) = 1,
# d(2, 3) = round(3.606) = 4, d(1, 4) = round(0.5) = 1 (half rounds up).
VRP = """NAME : T
COMMENT :
TYPE : CVRP
DIMENSION : 4
VEHICLES : 2
CAPACITY : 10
EDGE_WEIGHT_TYPE : EUC_2D
NODE_COORD_SECTION
1 0 0
2 3 4
3 1 1
4 0.5 0
DEMAND_SECTION
1 0
2 5
3 5
4 1
DEPOT_SECTION
1
-1
PROFIT_SECTION
1 2.5
2 4.25
3 1.0
4 0.5
"""


def has(errors, word):
    return any(word in e for e in errors)


class GraphPaths(unittest.TestCase):
    def test_feasible(self):
        cost, errors = cs.check_path(cs.GraphInstance(graph_text()), [0, 1, 2, 3], "elementary")
        self.assertEqual(errors, [])
        self.assertAlmostEqual(cost, -7.75)

    def test_time_window(self):
        _, errors = cs.check_path(cs.GraphInstance(graph_text()), [0, 2, 3], "elementary")
        self.assertTrue(has(errors, "window"), errors)

    def test_capacity(self):
        _, errors = cs.check_path(cs.GraphInstance(graph_text(capacity=8)), [0, 1, 2, 3], "elementary")
        self.assertTrue(has(errors, "capacity"), errors)

    def test_missing_arc(self):
        _, errors = cs.check_path(cs.GraphInstance(graph_text()), [0, 3], "elementary")
        self.assertTrue(has(errors, "no arc 0 -> 3"), errors)

    def test_ends(self):
        _, errors = cs.check_path(cs.GraphInstance(graph_text()), [1, 2, 3], "elementary")
        self.assertTrue(has(errors, "source"), errors)
        _, errors = cs.check_path(cs.GraphInstance(graph_text()), [0, 1, 2], "elementary")
        self.assertTrue(has(errors, "sink"), errors)

    def test_unknown_vertex(self):
        _, errors = cs.check_path(cs.GraphInstance(graph_text()), [0, 7, 3], "elementary")
        self.assertTrue(has(errors, "unknown vertex 7"), errors)

    def test_ng_from_file(self):
        # 0 1 2 1 3: with no n lines each set is the vertex alone, so the
        # cycle is ng-feasible (times aside: 1 is reached again at 36, after
        # its window), but not elementary.
        inst = cs.GraphInstance(graph_text(capacity=100))
        _, errors = cs.check_path(inst, [0, 1, 2, 1, 3], "ng2")
        self.assertFalse(has(errors, "ng-feasible"), errors)
        _, errors = cs.check_path(inst, [0, 1, 2, 1, 3], "elementary")
        self.assertTrue(has(errors, "not elementary"), errors)
        # With 1 in N(2), 1 is remembered at 2 and the cycle breaks ng-feasibility.
        inst = cs.GraphInstance(graph_text(capacity=100, n_lines="n 1 2\nn 2 1\n"))
        _, errors = cs.check_path(inst, [0, 1, 2, 1, 3], "ng2")
        self.assertTrue(has(errors, "not ng-feasible"), errors)

    def test_ng_size_must_match_file(self):
        _, errors = cs.check_path(cs.GraphInstance(graph_text()), [0, 1, 2, 3], "ng8")
        self.assertTrue(has(errors, "size 2"), errors)

    def test_bad_file(self):
        with self.assertRaises(cs.CheckError):
            cs.GraphInstance(graph_text().replace("p T 4 6 2", "p T 4 7 2"))
        with self.assertRaises(cs.CheckError):
            cs.GraphInstance(graph_text() + "e 6 0 1 1 1\n")


class SppccPaths(unittest.TestCase):
    def setUp(self):
        self.inst = cs.SppccInstance(SPPCC)

    def test_feasible(self):
        cost, errors = cs.check_path(self.inst, [1, 2, 3, 1], "elementary")
        self.assertEqual(errors, [])
        # w(1) + d(1,2) + w(2) + d(2,3) + w(3) + d(3,1): the depot counted once.
        self.assertAlmostEqual(cost, 45)

    def test_ng_sets(self):
        self.assertEqual(self.inst.ng_sets(2), {2: {2, 3}, 3: {3, 2}, 4: {4, 2}})
        self.assertEqual(self.inst.ng_sets(1), {2: {2}, 3: {3}, 4: {4}})

    def test_ng_ties_to_lower_id(self):
        # From 4: d(4,2) + w(2) = 19 - 50 = d(4,3) + w(3) = 9 - 40 = -31.
        inst = cs.SppccInstance(
            sppcc_text(
                [[0, 10, 20, 30], [10, 0, 5, 9], [20, 5, 0, 7], [30, 19, 9, 0]],
                [100, -50, -40, -30],
                [0, 3, 3, 3],
            )
        )
        self.assertEqual(inst.ng_sets(2)[4], {4, 2})

    def test_ng_feasible_cycle(self):
        # 3 is forgotten at 4, as 3 is not in N(4).
        cost, errors = cs.check_path(self.inst, [1, 3, 4, 3, 1], "ng2")
        self.assertEqual(errors, [])
        self.assertAlmostEqual(cost, 44)
        _, errors = cs.check_path(self.inst, [1, 3, 4, 3, 1], "elementary")
        self.assertTrue(has(errors, "not elementary"), errors)

    def test_ng_infeasible_cycle(self):
        # 2 is remembered at 3, as 2 is in N(3).
        _, errors = cs.check_path(self.inst, [1, 2, 3, 2, 1], "ng2")
        self.assertTrue(has(errors, "not ng-feasible"), errors)

    def test_capacity(self):
        _, errors = cs.check_path(self.inst, [1, 3, 4, 3, 2, 1], "ng2")
        self.assertTrue(has(errors, "capacity"), errors)

    def test_depot_inside(self):
        _, errors = cs.check_path(self.inst, [1, 2, 1, 3, 1], "ng2")
        self.assertTrue(has(errors, "before its end"), errors)

    def test_no_loop_arc(self):
        _, errors = cs.check_path(self.inst, [1, 2, 2, 1], "ng2")
        self.assertTrue(has(errors, "no arc 2 -> 2"), errors)


class VrpPaths(unittest.TestCase):
    def setUp(self):
        self.inst = cs.VrpInstance(VRP)

    def test_feasible(self):
        cost, errors = cs.check_path(self.inst, [1, 2, 3, 1], "elementary")
        self.assertEqual(errors, [])
        # 5 + 4 + 1 - (2.5 + 4.25 + 1.0)
        self.assertAlmostEqual(cost, 2.25)

    def test_rounding(self):
        self.assertEqual(self.inst.d(1, 3), 1)
        self.assertEqual(self.inst.d(2, 3), 4)
        self.assertEqual(self.inst.d(1, 4), 1)

    def test_capacity(self):
        _, errors = cs.check_path(self.inst, [1, 2, 3, 4, 1], "elementary")
        self.assertTrue(has(errors, "capacity"), errors)

    def test_bad_file(self):
        with self.assertRaises(cs.CheckError):
            cs.VrpInstance(VRP.replace("2 3 4\n", "2 3,5 4\n"))

    def test_ng_sets(self):
        # From 3: d(3,2) - p(2) = 4 - 4.25 is less than d(3,4) - p(4) = 1 - 0.5.
        self.assertEqual(self.inst.ng_sets(2), {2: {2, 3}, 3: {3, 2}, 4: {4, 3}})

    def test_ng_cycles(self):
        # 4 is forgotten at 3, as 4 is not in N(3); 3 is remembered at 4.
        cost, errors = cs.check_path(self.inst, [1, 4, 3, 4, 1], "ng2")
        self.assertEqual(errors, [])
        self.assertAlmostEqual(cost, -0.5)
        _, errors = cs.check_path(self.inst, [1, 3, 4, 3, 1], "ng2")
        self.assertTrue(has(errors, "not ng-feasible"), errors)

    def test_ng_ties_to_lower_id(self):
        # From 2: d(2,3) - p(3) = 4 - p and d(2,4) - p(4) = 5 - (p + 1) are
        # equal, but not always in floating point.
        for p in range(0, 2000, 7):
            text = VRP.replace("3 1.0\n", f"3 {p / 1000:.3f}\n").replace("4 0.5\n", f"4 {p / 1000 + 1:.3f}\n")
            self.assertEqual(cs.VrpInstance(text).ng_sets(2)[2], {2, 3}, p)


SOL = """# instance: {stem}
# set: {set}
# level: {level}
# source: hand-made
cost {cost}
path {path}
"""


class SolutionFiles(unittest.TestCase):
    """check_text on the repository's instances and tables."""

    def setUp(self):
        self.checker = cs.Checker(ROOT)

    def check(self, set_name, stem, level, cost, path, **header):
        fields = {"stem": stem, "set": set_name, "level": level, "cost": cost, "path": path}
        fields.update(header)
        return self.checker.check_text(SOL.format(**fields), set_name, stem, level)

    def test_roberti(self):
        cost, errors = self.check("roberti", "F-n45-k4_a", "elementary", "-13.714", "1 10 1")
        self.assertEqual(errors, [])
        self.assertAlmostEqual(cost, -13.714, places=3)

    def test_wrong_cost(self):
        _, errors = self.check("roberti", "F-n45-k4_a", "elementary", "-13.715", "1 10 1")
        self.assertTrue(has(errors, "the file says"), errors)

    def test_not_the_table_value(self):
        # A feasible path, rightly costed, that is not the optimum.
        cost, errors = self.check("roberti", "F-n45-k4_a", "elementary", "-8.715", "1 2 1")
        self.assertAlmostEqual(cost, -8.715)
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(has(errors, "the table says"), errors)

    def test_header_must_match_place(self):
        _, errors = self.check("roberti", "F-n45-k4_a", "elementary", "-13.714", "1 10 1", set="spprclib")
        self.assertTrue(has(errors, "place"), errors)

    def test_no_table_row(self):
        # G-n262-k25-316 has no ng 8 value.
        _, errors = self.check("spprclib", "G-n262-k25-316", "ng8", "0.000", "1 2 1")
        self.assertTrue(has(errors, "no reference value"), errors)

    def test_no_table(self):
        _, errors = self.check("roberti", "F-n45-k4_a", "ng12", "-13.714", "1 10 1")
        self.assertTrue(has(errors, "no table"), errors)

    def test_zero_value(self):
        # rcspp/ng8 C101 has 0.000, the cost of its cheapest path.
        cost, errors = self.check("rcspp/ng8", "C101", "elementary", "0.000", "0 57 54 53 56 58 60 64 66 101")
        self.assertEqual(errors, [])
        self.assertAlmostEqual(cost, 0, places=3)

    def test_positive_value(self):
        # roberti F-n72-k4_a has 0.005 at ng 16: no path costs less.
        cost, errors = self.check("roberti", "F-n72-k4_a", "ng16", "0.005", "1 15 2 12 1")
        self.assertEqual(errors, [])
        self.assertAlmostEqual(cost, 0.005)

    def test_no_customer(self):
        _, errors = self.check("rcspp/ng8", "C101", "elementary", "0.000", "0 101")
        self.assertTrue(has(errors, "visits no customer"), errors)
        _, errors = self.check("roberti", "F-n72-k4_a", "ng16", "0.005", "1 1")
        self.assertTrue(has(errors, "visits no customer"), errors)

    def test_rcspp_path(self):
        # C204 at ng 24: an elementary path of PathWyse 1.1.0.
        path = "0 93 89 7 98 94 92 3 4 91 90 86 88 84 82 85 76 71 70 73 79 80 49 65 68 41 48 101"
        cost, errors = self.check("rcspp/ng24", "C204", "elementary", "-154.001", path)
        self.assertEqual(errors, [])
        self.assertAlmostEqual(cost, -154.001, places=3)

    def test_spprclib_ng_path(self):
        # B-n45-k6-54 at ng 8: a path of PathWyse 1.1.0 that is ng-feasible, not elementary.
        path = "1 18 25 18 37 18 25 18 37 11 37 18 25 18 37 18 25 1"
        cost, errors = self.check("spprclib", "B-n45-k6-54", "ng8", "-135225.000", path)
        self.assertEqual(errors, [])
        self.assertAlmostEqual(cost, -135225)
        _, errors = self.check("spprclib", "B-n45-k6-54", "elementary", "-135225.000", path)
        self.assertTrue(has(errors, "not elementary"), errors)


class Coverage(unittest.TestCase):
    def test_values_without_path(self):
        # Equal, not only a subset: a listed value that has a file by now is
        # taken off the list.
        self.assertEqual(cs.Checker(ROOT).values_without_file(), cs.WITHOUT_PATH)

    def test_missing_files_are_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "a" / "b"
            (folder / "solutions").mkdir(parents=True)
            (folder / "optimal.csv").write_text("# c\ninstance,optimal\nX,0.000\nY,-1.000\n")
            (folder / "optimal-ng8.csv").write_text("instance,optimal\nX,0.000\nY,-1.000\n")
            (folder / "solutions" / "X.elementary.sol").touch()
            (folder / "solutions" / "X.ng8.sol").touch()
            (folder / "solutions" / "Y.ng8.sol").touch()
            self.assertEqual(cs.Checker(tmp).values_without_file(), {("a/b", "elementary"): {"Y"}})


class CommandLine(unittest.TestCase):
    """main() with --all --from on a directory of its own."""

    def run_all(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in files.items():
                path = Path(tmp) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = cs.main(["--all", "--from", tmp])
            return status, out.getvalue()

    def sol(self, cost):
        return SOL.format(stem="F-n45-k4_a", set="roberti", level="elementary", cost=cost, path="1 10 1")

    def test_pass(self):
        status, out = self.run_all({"roberti/solutions/F-n45-k4_a.elementary.sol": self.sol("-13.714")})
        self.assertEqual(status, 0, out)

    def test_fail(self):
        status, out = self.run_all({"roberti/solutions/F-n45-k4_a.elementary.sol": self.sol("-13.000")})
        self.assertEqual(status, 1, out)

    def test_misplaced_file(self):
        status, out = self.run_all({"roberti/F-n45-k4_a.elementary.sol": self.sol("-13.714")})
        self.assertEqual(status, 1, out)

    def test_missing_file(self):
        # The missing file fails, and the one after it is still checked.
        folder = ROOT / "roberti" / "solutions"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = cs.main([str(folder / "none.ng8.sol"), str(folder / "F-n45-k4_a.elementary.sol")])
        self.assertEqual(status, 1)
        self.assertIn("1 of 2 .sol files pass", out.getvalue())

    def test_no_files(self):
        status, out = self.run_all({})
        self.assertEqual(status, 1, out)

    def test_value_without_file(self):
        # --all on a repository of one instance with two values and one file.
        # The value without a file fails, unless WITHOUT_PATH lists it.
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "s"
            (folder / "solutions").mkdir(parents=True)
            (folder / "T.vrp").write_text(VRP)
            (folder / "optimal.csv").write_text("instance,optimal\nT,2.250\n")
            (folder / "optimal-ng2.csv").write_text("instance,optimal\nT,2.250\n")
            sol = SOL.format(stem="T", set="s", level="elementary", cost="2.250", path="1 2 3 1")
            (folder / "solutions" / "T.elementary.sol").write_text(sol)
            for listed, want in (({}, 1), ({("s", "ng2"): {"T"}}, 0)):
                out = io.StringIO()
                with (
                    mock.patch.object(cs, "WITHOUT_PATH", listed),
                    mock.patch.object(cs, "ROOT", Path(tmp)),
                    contextlib.redirect_stdout(out),
                ):
                    status = cs.main(["--all"])
                self.assertEqual(status, want, out.getvalue())
                self.assertIn("1 of 1 .sol files pass", out.getvalue())
                self.assertEqual("s/optimal-ng2.csv: the value of T has no .sol file" in out.getvalue(), want == 1)


class SolutionText(unittest.TestCase):
    def test_parse(self):
        sol = cs.parse_solution(SOL.format(stem="X", set="s", level="ng8", cost="-1.500", path="1 2 1"))
        self.assertEqual(sol["path"], [1, 2, 1])
        self.assertEqual(sol["cost"], -1.5)

    def test_three_decimals(self):
        with self.assertRaises(cs.CheckError):
            cs.parse_solution(SOL.format(stem="X", set="s", level="ng8", cost="-1.5", path="1 2 1"))

    def test_missing_header(self):
        text = SOL.format(stem="X", set="s", level="ng8", cost="-1.500", path="1 2 1")
        with self.assertRaises(cs.CheckError):
            cs.parse_solution(text.replace("# source: hand-made\n", ""))

    def test_unknown_line(self):
        text = SOL.format(stem="X", set="s", level="ng8", cost="-1.500", path="1 2 1")
        with self.assertRaises(cs.CheckError):
            cs.parse_solution(text + "load 3\n")


if __name__ == "__main__":
    unittest.main()
