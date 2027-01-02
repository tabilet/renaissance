"""The revision-3 floor log reader, increment 1 (t1/floorlog3.py), on synthetic logs."""
import os
import tempfile
import unittest

from experiments.stg04_3d.t1 import floorlog3 as fl

CFG = "1 0 1.6667000000000001"


def call(r, n, level=8, cyc=0, cells=(0, 0, 3, 0, 0, 2), t=1.0):
    nd = cells[0] + cells[1] + cells[3] + cells[4]
    c = " ".join(str(x) for x in cells)
    return f"CALL {r} {n} {level} {cyc} 0 0 0 0 4 4 4 {t!r} 0.01 0.5 {c} {nd}\n"


def diff(r, n, act=1, b=1, f=0):
    return f"DIFF {r} {n} 1 1 1 {act} 2.0 1.0 1.0 1.0 1.0 1.5 {b} {f}\n"


def good(r):
    return (f"START {r} 0.5 0 {CFG}\n" + call(r, 1) + call(r, 2, cyc=1)
            + "COUNT 7 0 0 2 0\nCOUNT 8 0 1 0 1\nCOUNT 8 1 1 0 1\nCHECK 1.5 2 2 0 3\n"
            + call(r, 3, cyc=2, cells=(1, 0, 0, 0, 1, 0)) + diff(r, 3) + diff(r, 3, act=0, b=0, f=1)
            + "COUNT 8 2 1 0 1\nCHECK 2.5 3 1 2 1\n")


class ReaderV3(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def write(self, texts):
        for f in os.listdir(self.d):
            os.remove(os.path.join(self.d, f))
        for r, t in enumerate(texts):
            with open(os.path.join(self.d, f"floor_log.{r:04d}.txt"), "w") as f:
                f.write(t)

    def refused(self, texts, word):
        self.write(texts)
        with self.assertRaises(ValueError) as e:
            fl.read_floor_log(self.d, len(texts))
        self.assertIn(word, str(e.exception))

    def test_a_good_log_on_two_ranks(self):
        self.write([good(0), good(1)])
        got = fl.read_floor_log(self.d, 2)
        self.assertEqual(got["checks"], [(1.5, 2), (2.5, 3)])
        self.assertEqual((got["calls"], got["diffs"]), (6, 4))
        self.assertEqual(got["cells"]["both_active"], 12)
        self.assertEqual(got["cells"]["branch_active"], 2)
        self.assertEqual(got["cells"]["final_ghost"], 2)

    def test_diff_lines_must_match_their_calls_counts(self):
        g = good(0)
        self.refused([g.replace(diff(0, 3, act=0, b=0, f=1), diff(0, 3, act=1, b=0, f=1))], "do not match")
        self.refused([g.replace(diff(0, 3, act=0, b=0, f=1), "")], "owes")
        self.refused([g.replace(diff(0, 3), diff(0, 3, b=1, f=1))], "not a difference")
        self.refused([g.replace("CHECK 1.5 2 2 0 3\n", "CHECK 1.5 2 2 0 3\n" + diff(0, 2))], "owed by no CALL")

    def test_the_call_counter_is_strictly_consecutive(self):
        self.refused([good(0).replace(call(0, 2, cyc=1), call(0, 4, cyc=1))], "call counter")

    def test_every_key_agrees_with_the_call_site(self):
        g = good(0)
        self.refused([g.replace("COUNT 8 1 1 0 1", "COUNT 8 1 2 0 1")], "call site counted 2")
        self.refused([g.replace("COUNT 8 1 1 0 1\nCHECK 1.5 2 2 0 3", "CHECK 1.5 2 2 0 2")], "no COUNT")
        self.refused([g.replace("COUNT 8 0 1 0 1\nCOUNT 8 1 1 0 1", "COUNT 8 1 1 0 1\nCOUNT 8 0 1 0 1")], "out of order")
        self.refused([g.replace("COUNT 7 0 0 2 0", "COUNT 7 0 1 2 1")], "CALL lines, COUNT says")

    def test_the_check_counts_the_stretch(self):
        self.refused([good(0).replace("CHECK 2.5 3 1 2 1", "CHECK 2.5 3 1 1 1")], "CHECK counts")

    def test_the_ranks_must_agree(self):
        self.refused([good(0), good(1).replace("CHECK 2.5 3", "CHECK 2.75 3")], "CHECK sequences differ")
        self.refused([good(0), good(1).replace(f"START 1 0.5 0 {CFG}", "START 1 0.5 0 0 0 1.6667000000000001")],
                     "START histories differ")
        self.refused([good(0), good(0)], "malformed START")
        self.write([good(0)])
        with self.assertRaises(ValueError):
            fl.read_floor_log(self.d, 2)                  # a missing rank

    def test_a_restart_joins_at_a_check_and_drops_what_followed(self):
        g = [good(r) + call(r, 4, cyc=3) + f"START {r} 1.5 2 {CFG}\n" + call(r, 1, cyc=2)
             + "COUNT 8 2 1 0 1\nCHECK 2.5 3 1 0 1\n" for r in range(2)]
        self.write(g)
        got = fl.read_floor_log(self.d, 2)
        self.assertEqual(got["checks"], [(1.5, 2), (2.5, 3)])
        self.assertEqual(got["dropped"][0], {"checks": 1, "calls": 2})
        self.refused([good(0) + f"START 0 1.75 2 {CFG}\n"], "names no CHECK")

    def test_malformed_and_unfinished_lines_are_refused(self):
        self.refused([good(0)[:-1]], "unterminated")
        self.refused([good(0).replace("CHECK 1.5 2", "CHECK nan 2")], "not finite")
        self.refused([good(0) + "FLOOR 1 2 3\n"], "unknown line")
        self.refused([good(0).replace(f"START 0 0.5 0", "START 0 0.5 3")], "cycle 0")

    def test_an_unclosed_tail_is_counted(self):
        self.write([good(0) + call(0, 4, cyc=3)])
        self.assertEqual(fl.read_floor_log(self.d, 1)["tail_calls"], [1])


if __name__ == "__main__":
    unittest.main()
