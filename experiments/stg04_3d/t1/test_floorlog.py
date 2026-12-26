"""Tests for t1/floorlog.py on hand-written logs (the format of stg04-floor-log.diff)."""
import os
import tempfile
import unittest

from experiments.stg04_3d.t1 import floorlog as F

GOOD0 = """START 0 0
CHECK 0 0 0 0 0
FLOOR 0.5 0.25 10 4 2.0 3 0 0
FLOOR 0.75 0.25 8 2 1.0 1 0 0
RAISED 7 0.75
RAISED 9 0.5
CHECK 1 4 2 2 0
CHECK 2 8 0 0 0
"""
GOOD1 = """START 0 0
CHECK 0 0 0 0 0
FLOOR 0.5 0.25 6 0 0 0 0 0
CHECK 1 4 1 0 0
FLOOR 1.5 0.25 6 3 1.5 2 0 0
RAISED 7 1.5
RAISED 11 1.5
CHECK 2 8 1 2 0
"""


def _write(d, logs):
    for r, txt in enumerate(logs):
        with open(os.path.join(d, f"floor_log.{r:04d}.txt"), "w") as f:
            f.write(txt)


class FloorLogTest(unittest.TestCase):
    def read(self, logs, dumps=None):
        with tempfile.TemporaryDirectory() as d:
            _write(d, logs)
            return F.read_floor_log(d, len(logs), dumps=dumps)

    def bad(self, logs, needle, dumps=None):
        with self.assertRaises(ValueError) as cm:
            self.read(logs, dumps)
        self.assertIn(needle, str(cm.exception))

    def test_good_union(self):
        L = self.read([GOOD0, GOOD1],
                      dumps=[{"cycle": 0, "time": 0}, {"cycle": 4, "time": 1},
                             {"cycle": 8, "time": 2}])
        self.assertEqual(L["checks"], [(0, 0.0), (4, 1.0), (8, 2.0)])
        self.assertEqual(L["stretches"][1]["raised"], {7: 0.75, 9: 0.5})
        self.assertEqual(L["stretches"][1]["nfloor"], 3)
        self.assertEqual(F.first_raised(L), {7: 0.75, 9: 0.5, 11: 1.5})
        self.assertEqual([list(a) for a in F.raised_by_dump(L)], [[], [7, 9], [7, 9, 11]])
        self.assertEqual(L["dropped"], 0)

    def test_missing_rank(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, [GOOD0])
            with self.assertRaises(ValueError):
                F.read_floor_log(d, 2)

    def test_check_counts(self):
        self.bad([GOOD0.replace("CHECK 1 4 2 2 0", "CHECK 1 4 2 1 0")], "counts")
        self.bad([GOOD0.replace("CHECK 1 4 2 2 0", "CHECK 1 4 3 2 0")], "counts")

    def test_ranks_disagree(self):
        self.bad([GOOD0, GOOD1.replace("CHECK 2 8 1 2 0", "CHECK 2 9 1 2 0")], "differ")

    def test_dumps_mismatch(self):
        self.bad([GOOD0], "do not match", dumps=[{"cycle": 0, "time": 0}, {"cycle": 4, "time": 1}])

    def test_raised_order_and_time(self):
        self.bad([GOOD0.replace("RAISED 7 0.75\nRAISED 9 0.5", "RAISED 9 0.5\nRAISED 7 0.75")],
                 "out of order")
        self.bad([GOOD0.replace("RAISED 9 0.5", "RAISED 9 0.6")], "no FLOOR")
        self.bad([GOOD0.replace("RAISED 9 0.5\n", "RAISED 9 0.5\nFLOOR 0.8 0.25 1 0 0 0 0 0\n")],
                 "after this stretch's RAISED")

    def test_stray_counted(self):
        L = self.read([GOOD0.replace("FLOOR 0.75 0.25 8 2 1.0 1 0 0", "FLOOR 0.75 0.25 8 2 1.0 1 2 0")])
        self.assertEqual(L["stretches"][1]["stray"], 2)
        self.bad([GOOD0.replace("FLOOR 0.75 0.25 8 2 1.0 1 0 0", "FLOOR 0.75 0.25 8 2 1.0 1 -1 0")],
                 "below")
        self.bad([GOOD0.replace("FLOOR 0.75 0.25 8 2 1.0 1 0 0", "FLOOR 0.75 0.25 8 2 1.0 1 0")],
                 "malformed")

    def test_hits_without_raised(self):
        txt = GOOD0.replace("RAISED 7 0.75\nRAISED 9 0.5\n", "").replace("CHECK 1 4 2 2 0",
                                                                         "CHECK 1 4 2 0 0")
        self.bad([txt], "no RAISED")

    def test_impossible_floor(self):
        self.bad([GOOD0.replace("FLOOR 0.5 0.25 10 4 2.0 3 0 0", "FLOOR 0.5 0.25 10 11 2.0 3 0 0")],
                 "impossible")
        self.bad([GOOD0.replace("FLOOR 0.5 0.25 10 4 2.0 3 0 0", "FLOOR 0.5 0.25 10 4 0 3 0 0")],
                 "impossible")
        # tracers in raised ghost cells only: allowed
        txt = GOOD0.replace("FLOOR 0.5 0.25 10 4 2.0 3 0 0", "FLOOR 0.5 0.25 10 0 0 3 0 0")
        self.assertEqual(self.read([txt])["stretches"][1]["raised"], {7: 0.75, 9: 0.5})
        self.bad([GOOD0.replace("FLOOR 0.5 0.25 10 4 2.0 3 0 0", "FLOOR nan 0.25 10 4 2.0 3 0 0")],
                 "not finite")

    def test_times_in_their_stretch(self):
        self.bad([GOOD0.replace("FLOOR 0.75", "FLOOR 1.0").replace("RAISED 7 0.75",
                                                                  "RAISED 7 1.0")],
                 "not before the CHECK")
        self.bad([GOOD0.replace("FLOOR 0.5 0.25", "FLOOR -0.5 0.25").replace("RAISED 9 0.5",
                                                                            "RAISED 9 -0.5")],
                 "comes before")

    def test_unclosed_tail_is_dropped_and_counted(self):
        L = self.read([GOOD0 + "FLOOR 2.5 0.25 4 1 1.0 0 0 0\n"])
        self.assertEqual(L["dropped"], 1)

    def test_lines_before_start_or_garbage(self):
        self.bad(["CHECK 0 0 0 0 0\n"], "before the first START")
        self.bad([GOOD0 + "HELLO\n"], "malformed")
        self.bad(["START 0 0\n"], "no CHECK")

    def test_restart_replaces_after_its_dump(self):
        crashed = GOOD0 + "FLOOR 2.5 0.25 4 1 1.0 1 0 0\n"
        restarted = crashed + """START 1 4
FLOOR 1.25 0.25 5 2 1.0 1 0 0
RAISED 9 1.25
CHECK 2 8 1 1 0
"""
        L = self.read([restarted])
        self.assertEqual(L["checks"], [(0, 0.0), (4, 1.0), (8, 2.0)])
        self.assertEqual(L["stretches"][2]["raised"], {9: 1.25})
        # the first segment's stretch to cycle 8 (empty) and its tail (one FLOOR) are dropped
        self.assertEqual(L["dropped"], 1)

    def test_restart_must_name_a_check(self):
        self.bad([GOOD0 + "START 1.5 6\nCHECK 2 8 0 0 0\n"], "names no earlier CHECK")

    def test_cells(self):
        txt = """START 0 0
CHECK 0 0 0 0 0
FLOOR 0.5 0.25 2 1 2.0 0 0 2
CELL 0.5 0.1 0.1 0.1 1 8.0 1.0 2.0
CELL 0.5 0.3 0.1 0.1 0 8.0 1.0 2.0
CHECK 1 4 1 0 2
"""
        self.assertTrue(self.read([txt])["cells"])
        self.bad([txt.replace("0.1 0.1 0 8.0", "0.1 0.1 1 8.0")], "active cells")
        self.bad([txt.replace("8.0 1.0 2.0\nCHECK", "8.0 3.0 2.0\nCHECK")], "impossible CELL")
        self.bad([txt.replace("CELL 0.5 0.3 0.1 0.1 0 8.0 1.0 2.0\n", "")], "cut short")
        self.bad([txt.replace("CHECK 1 4 1 0 2", "FLOOR 0.6 0.25 2 1 2.0 0 0 0\nCHECK 1 4 2 0 2")],
                 "with and without CELL")

    def test_floor_before_first_dump(self):
        self.bad(["START 0 0\nFLOOR 0 0.25 1 0 0 0 0 0\nCHECK 0 0 1 0 0\n"],
                 "not before the CHECK")


if __name__ == "__main__":
    unittest.main()
