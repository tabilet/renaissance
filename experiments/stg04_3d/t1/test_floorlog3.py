"""The revision-3 floor log reader, increments 1 to 3 (t1/floorlog3.py), on synthetic logs."""
import os
import shutil
import subprocess
import tempfile
import unittest

from experiments.stg04_3d.t1 import floorlog3 as fl

G, TINY, C = 1.6667000000000001, 1e-20, 2.0
HEX = "ab" * 32


def start(r, t=0.5, cyc=0, detail=0):
    return f"START {r} {t!r} {cyc} 1 0 {G!r} {TINY!r} {detail}\n"


def grids(r, cyc, level=8, ng=2):
    return f"GRIDS {r} {level} {cyc} {ng} {HEX}\n"


def call(r, n, level=8, cyc=0, cells=(0, 0, 3, 0, 0, 2), t=1.0, tr=(0, 0, 0, 0), index=0):
    nd = cells[0] + cells[1] + cells[3] + cells[4]
    c = " ".join(str(x) for x in cells)
    k = " ".join(str(x) for x in tr)
    return (f"CALL {r} {n} {level} {cyc} {index} 0 0 0 4 4 4 10 10 10 3 3 3 {t!r} 0.01 {C!r} "
            f"{c} {nd} {sum(tr)} {k}\n")


def diff(r, n, ijk=(3, 3, 3), rho=1.0, e=1.0, pf=1.0, pu=1.0, p0=None, pmin=None, b=None, f=None):
    q0 = (G - 1.0) * rho * e
    q0 = TINY if q0 < TINY else q0
    qm = C * (G - 1.0) * rho * rho
    p0 = q0 if p0 is None else p0
    pmin = qm if pmin is None else pmin
    b = int(p0 < pmin) if b is None else b
    f = int(pf > pu) if f is None else f
    act = int(all(3 <= x < 7 for x in ijk))
    i, j, k = ijk
    return f"DIFF {r} {n} {i} {j} {k} {act} {pf!r} {pu!r} {rho!r} {e!r} {p0!r} {pmin!r} {b} {f}\n"


# a branch-only active cell (p0 < pmin, p_floored not above p_unfloored) and a final-only ghost
# cell (p0 >= pmin, p_floored above p_unfloored)
D_ACT = dict(ijk=(3, 3, 3), rho=1.0, e=1.0, pf=1.0, pu=1.0)
D_GHOST = dict(ijk=(0, 0, 0), rho=1.0, e=4.0, pf=3.0, pu=2.0)


def good(r):
    return (start(r) + grids(r, 0) + call(r, 1) + grids(r, 1) + call(r, 2, cyc=1)
            + f"WINDOW {r} 7 0 0.5 1.5 0 0 1\n"
            + "COUNT 7 0 0 2 0\nCOUNT 8 0 1 0 1\nCOUNT 8 1 1 0 1\nCHECK 1.5 2 2 0 3 0 0 0 1 0\n"
            + grids(r, 2) + call(r, 3, cyc=2, cells=(1, 0, 0, 0, 1, 0)) + diff(r, 3, **D_ACT)
            + diff(r, 3, **D_GHOST) + "COUNT 8 2 1 0 1\nCHECK 2.5 3 1 2 1 0 0 0 0 0\n")


class ReaderV3(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def write(self, texts):
        for f in os.listdir(self.d):
            os.remove(os.path.join(self.d, f))
        for r, t in enumerate(texts):
            with open(os.path.join(self.d, f"floor_log.{r:04d}.txt"), "w") as f:
                f.write(t)

    def refused(self, texts, word, **kw):
        self.write(texts)
        with self.assertRaises(ValueError) as e:
            fl.read_floor_log(self.d, len(texts), **kw)
        self.assertIn(word, str(e.exception))

    def test_a_good_log_on_two_ranks(self):
        self.write([good(0), good(1)])
        got = fl.read_floor_log(self.d, 2, expect={"dual": 1, "multispecies": 0, "gamma": G, "tiny": TINY},
                                production=True)
        self.assertEqual(got["checks"], [(1.5, 2), (2.5, 3)])
        self.assertEqual((got["calls"], got["diffs"]), (6, 4))
        self.assertEqual(got["cells"]["both_active"], 12)
        self.assertEqual(got["cells"]["branch_active"], 2)
        self.assertEqual(got["cells"]["final_ghost"], 2)

    def test_each_diff_line_is_recomputed_from_its_own_values(self):
        g = good(0)
        a, gh = diff(0, 3, **D_ACT), diff(0, 3, **D_GHOST)
        # Dots' 11:36 UTC case: one cell twice, once active and once ghost, with contradictory bits
        self.refused([g.replace(gh, diff(0, 3, ijk=(3, 3, 3), rho=1.0, e=1.0, pf=2.0, pu=1.0, b=0, f=1))],
                     "twice")
        self.refused([g.replace(a, diff(0, 3, **dict(D_ACT, pf=2.0), f=0))], "own comparisons")
        self.refused([g.replace(a, diff(0, 3, **D_ACT, b=0))], "own comparisons")
        self.refused([g.replace(a, diff(0, 3, **D_ACT, p0=0.5))], "p0 or pmin")
        self.refused([g.replace(a, diff(0, 3, **D_ACT, pmin=1.0))], "p0 or pmin")
        self.refused([g.replace(a, diff(0, 3, **dict(D_ACT, rho=-1.0)))], "not positive")
        self.refused([g.replace(a, diff(0, 3, **dict(D_ACT, ijk=(3, 3, 10))))], "outside the allocation")
        bad_flag = diff(0, 3, **D_ACT).replace(" 3 3 3 1 ", " 3 3 3 0 ")
        self.refused([g.replace(a, bad_flag)], "active flag")
        self.refused([g.replace(a, diff(0, 3, **dict(D_ACT, pf=2.0)))], "not a difference")

    def test_diff_lines_must_match_their_calls_counts(self):
        g = good(0)
        self.refused([g.replace(diff(0, 3, **D_GHOST), diff(0, 3, **dict(D_GHOST, ijk=(3, 4, 3))))],
                     "do not match")
        self.refused([g.replace(diff(0, 3, **D_GHOST), "")], "owes")
        self.refused([g.replace("CHECK 1.5 2 2 0 3 0 0 0 1 0\n", "CHECK 1.5 2 2 0 3 0 0 0 1 0\n" + diff(0, 2, **D_ACT))],
                     "owed by no CALL")

    def test_impossible_cell_totals_are_refused(self):
        g = good(0)
        self.refused([g.replace(call(0, 1), call(0, 1, cells=(0, 0, 65, 0, 0, 0)))], "more cells")
        self.refused([g.replace(call(0, 1), call(0, 1, cells=(0, 0, 0, 0, 0, 937)))], "more cells")
        self.refused([g.replace(call(0, 1), call(0, 1).replace(" 10 10 10 3 3 3 ", " 10 10 6 3 3 3 "))],
                     "does not fit")

    def test_the_call_counter_is_strictly_consecutive(self):
        self.refused([good(0).replace(call(0, 2, cyc=1), call(0, 4, cyc=1))], "call counter")

    def test_every_call_has_its_levels_grid_list(self):
        g = good(0)
        self.refused([g.replace(grids(0, 1), "")], "no GRIDS")
        self.refused([g.replace(call(0, 1), call(0, 1, index=2))], "no GRIDS")
        self.refused([good(0), good(1).replace(grids(1, 2), grids(1, 2, ng=3))], "GRIDS lines differ")

    def test_every_key_agrees_with_the_call_site(self):
        g = good(0)
        self.refused([g.replace("COUNT 8 1 1 0 1", "COUNT 8 1 2 0 1")], "call site counted 2")
        self.refused([g.replace("COUNT 8 1 1 0 1\nCHECK 1.5 2 2 0 3", "CHECK 1.5 2 2 0 2")], "no COUNT")
        self.refused([g.replace("COUNT 8 0 1 0 1\nCOUNT 8 1 1 0 1", "COUNT 8 1 1 0 1\nCOUNT 8 0 1 0 1")],
                     "out of order")
        self.refused([g.replace("COUNT 7 0 0 2 0", "COUNT 7 0 1 2 1")], "CALL lines, COUNT says")

    def test_the_check_counts_the_stretch(self):
        self.refused([good(0).replace("CHECK 2.5 3 1 2 1", "CHECK 2.5 3 1 1 1")], "CHECK counts")

    def test_the_ranks_and_the_run_must_agree(self):
        self.refused([good(0), good(1).replace("CHECK 2.5 3", "CHECK 2.75 3")], "CHECK sequences differ")
        self.refused([good(0), good(1).replace(start(1), start(1).replace(" 1 0 ", " 0 0 ", 1))],
                     "START histories differ")
        self.refused([good(0), good(0)], "malformed START")
        self.refused([good(0), good(1)], "gamma", expect={"gamma": 1.4})
        self.refused([good(0)], "multispecies", expect={"multispecies": 2})
        self.refused([good(0).replace(start(0), start(0).replace(f"{G!r}", "nan"))], "Gamma")
        self.write([good(0)])
        with self.assertRaises(ValueError):
            fl.read_floor_log(self.d, 2)                  # a missing rank

    def test_a_restart_joins_at_a_check_and_drops_what_followed(self):
        g = [good(r) + grids(r, 3) + call(r, 4, cyc=3) + start(r, 1.5, 2) + grids(r, 2) + call(r, 1, cyc=2)
             + "COUNT 8 2 1 0 1\nCHECK 2.5 3 1 0 1 0 0 0 0 0\n" for r in range(2)]
        self.write(g)
        got = fl.read_floor_log(self.d, 2)
        self.assertEqual(got["checks"], [(1.5, 2), (2.5, 3)])
        self.assertEqual(got["dropped"][0], {"checks": 1, "calls": 2})
        self.refused([good(0) + start(0, 1.75, 2)], "names no CHECK")

    def test_malformed_and_unfinished_lines_are_refused(self):
        self.refused([good(0)[:-1]], "unterminated")
        self.refused([good(0).replace("CHECK 1.5 2", "CHECK nan 2")], "not finite")
        self.refused([good(0).replace("CHECK 1.5 2", "CHECK  1.5 2")], "empty field")
        self.refused([good(0) + "FLOOR 1 2 3\n"], "unknown line")
        self.refused([good(0).replace("START 0 0.5 0", "START 0 0.5 3")], "cycle 0")

    def tracer_log(self, tags, tr=(1, 0, 1, 1), counts=None, detail=0, trs=""):
        body = (start(0, detail=detail) + grids(0, 0) + call(0, 1, tr=tr) + trs
                + call(0, 2, t=1.25, tr=tr) + trs.replace("TR 0 1 ", "TR 0 2 ") + "COUNT 8 0 2 0 2\n")
        body += "".join(tags)
        na, ng, nu = counts or (sum(t.startswith("RAISED_A") for t in tags),
                                sum(t.startswith("RAISED_G") for t in tags),
                                sum(t.startswith("UNRESOLVED") for t in tags))
        return body + f"CHECK 1.5 2 2 0 1 {na} {ng} {nu} 0 0\n"

    def test_tracer_classes_and_their_first_times(self):
        self.write([self.tracer_log(["RAISED_A 3 7 1.0\n", "RAISED_A 3 9 1.25\n", "RAISED_G 3 8 1.0\n",
                                     "UNRESOLVED 3 7 1.0\n", "UNRESOLVED 3 9 1.25\n"])])
        got = fl.read_floor_log(self.d, 1)
        self.assertEqual(got["first"]["RAISED_A"], {(3, 7): 1.0, (3, 9): 1.25})
        self.assertEqual(got["first"]["UNRESOLVED"], {(3, 7): 1.0, (3, 9): 1.25})
        self.assertEqual(got["tracers"], {"active_hit": 2, "active_nonhit": 0, "ghost_hit": 2, "ghost_held": 2})

    ALL = ["RAISED_A 3 7 1.0\n", "RAISED_G 3 8 1.0\n", "UNRESOLVED 3 9 1.0\n"]

    def test_the_summaries_must_agree_with_the_calls(self):
        self.refused([self.tracer_log([])], "missing for calls of that class")
        self.refused([self.tracer_log(self.ALL[:2])], "UNRESOLVED lines missing")
        self.refused([self.tracer_log(self.ALL, tr=(1, 1, 0, 0))], "without calls of that class")
        self.refused([self.tracer_log(["RAISED_A 3 7 1.25\n"] + self.ALL[1:])], "not the earliest call")
        one = (start(0) + grids(0, 0) + call(0, 1, tr=(1, 0, 0, 0)) + call(0, 2, t=1.25, tr=(0, 1, 0, 0))
               + "COUNT 8 0 2 0 2\nRAISED_A 3 7 1.25\nCHECK 1.5 2 2 0 1 1 0 0 0 0\n")
        self.refused([one], "at no call with that class")

    def test_tracer_lines_are_checked(self):
        self.refused([self.tracer_log(["RAISED_A 3 9 1.0\n", "RAISED_A 3 7 1.0\n"] + self.ALL[1:])], "out of order")
        self.refused([self.tracer_log(["RAISED_G 3 8 1.0\n", "RAISED_A 3 7 1.0\n"])], "misplaced")
        self.refused([self.tracer_log(["RAISED_A 3 7 1.1\n"])], "no CALL of the stretch")
        self.refused([self.tracer_log(self.ALL, counts=(2, 1, 1))], "tracer counts")
        self.refused([self.tracer_log(["RAISED_A 3 7 1.0\n", "RAISED_A 3 8 1.0\n", "RAISED_A 3 9 1.0\n"]
                                      + self.ALL[1:])], "more distinct tracers than hits")
        self.refused([self.tracer_log([]).replace(" 3 1 0 1 1\n", " 3 1 0 1 2\n", 1)], "do not add up")
        self.refused([self.tracer_log(self.ALL) + "STRAY 0 3 3 7 1.5 0.5 0.5\n"], "stray")
        self.refused([self.tracer_log(self.ALL, detail=1, trs=self.TRS.replace("3 7 A", "3 7 AN"))],
                     "unknown class")

    TRS = "TR 0 1 3 7 A 3 3 3\nTR 0 1 3 8 H 0 0 0\nTR 0 1 3 9 G 9 9 9\n"

    def test_the_detail_stream_matches_each_call(self):
        self.write([self.tracer_log(self.ALL, detail=1, trs=self.TRS)])
        got = fl.read_floor_log(self.d, 1)
        self.assertEqual(got["first"], {"RAISED_A": {(3, 7): 1.0}, "RAISED_G": {(3, 8): 1.0},
                                        "UNRESOLVED": {(3, 9): 1.0}})
        self.refused([self.tracer_log(self.ALL, detail=1, trs=self.TRS)], "detail", production=True)
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.replace("3 9 G", "3 9 N"))], "active class")
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.replace("3 9 G", "3 9 A"))], "active class")
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.replace("3 9 G 9 9 9", "3 7 G 9 9 9"))],
                     "repeated tracer")
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.replace("3 8 H", "3 8 G"))], "do not match")
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.split("TR 0 1 3 9")[0])], "owes")

    def test_the_summaries_must_equal_the_detail_streams_earliest_times(self):
        # Dots, Jan 2 13:50 UTC, item 1: the fixture that passed with empty summaries
        self.refused([self.tracer_log([], detail=1, trs=self.TRS)], "missing for calls")
        T = self.ALL
        self.refused([self.tracer_log(["RAISED_A 3 6 1.0\n"] + T[1:], detail=1, trs=self.TRS)],
                     "not the detail stream's")                         # a substituted ID
        self.refused([self.tracer_log(T[:1] + ["RAISED_G 3 9 1.0\n", "UNRESOLVED 3 8 1.0\n"],
                                      detail=1, trs=self.TRS)], "not the detail stream's")   # wrong class
        # a later valid call time: 3 9 is G only at the second call, but its line says the first
        two = (start(0, detail=1) + grids(0, 0) + call(0, 1, tr=(1, 0, 2, 0)) + self.TRS.replace(
            "3 9 G 9 9 9", "3 9 H 9 9 9") + call(0, 2, t=1.25, tr=(1, 0, 1, 1))
            + self.TRS.replace("TR 0 1 ", "TR 0 2 ") + "COUNT 8 0 2 0 2\n"
            + "RAISED_A 3 7 1.0\nRAISED_G 3 8 1.0\nRAISED_G 3 9 1.0\nUNRESOLVED 3 9 1.25\n"
            + "CHECK 1.5 2 2 0 1 1 2 1 0 0\n")
        self.write([two])
        self.assertEqual(fl.read_floor_log(self.d, 1)["first"]["UNRESOLVED"], {(3, 9): 1.25})
        self.refused([two.replace("UNRESOLVED 3 9 1.25", "UNRESOLVED 3 9 1.0")], "at no call with that class")
        # a later valid call time that only the detail stream refutes: two ghost-held tracers at
        # both calls, one summarized at the second call
        trs = self.TRS + "TR 0 1 3 10 G 9 9 8\n"
        tags = ["RAISED_A 3 7 1.0\n", "RAISED_G 3 8 1.0\n", "UNRESOLVED 3 9 1.0\n", "UNRESOLVED 3 10 1.25\n"]
        self.write([self.tracer_log(tags, tr=(1, 0, 1, 2))])       # detail off: accepted
        fl.read_floor_log(self.d, 1)
        self.refused([self.tracer_log(tags, tr=(1, 0, 1, 2), detail=1, trs=trs)], "not the detail stream's")

        self.refused([self.tracer_log([], detail=0, trs=self.TRS)], "owed by no CALL")

    def test_an_unclosed_tail_is_counted(self):
        self.write([good(0) + grids(0, 3) + call(0, 4, cyc=3)])
        self.assertEqual(fl.read_floor_log(self.d, 1)["tail_calls"], [1])



FINE = 1.0 / 64


def window(r, lv, cyc, t0, t1, ne, us, ok=1):
    """A WINDOW line and its WINDOW_U lines, one per id in `us`."""
    out = f"WINDOW {r} {lv} {cyc} {t0!r} {t1!r} {ne} {len(us)} {ok}\n"
    return out + "".join(f"WINDOW_U {r} {lv} {cyc} 19 {i} {t0!r} {t1!r}\n" for i in us)


def detail(r, lv, cyc, union, finest, entries):
    """A window's detail lines: the unit domain, the union, the finest grids, the entries."""
    def box(k, b):
        return f"WINDOW_B {r} {lv} {cyc} {k} " + " ".join(repr(float(x)) for x in b[0] + b[1]) + "\n"
    out = f"WINDOW_D {r} {lv} {cyc} {len(union)} {len(finest)}\n" + box("D", ([0, 0, 0], [1, 1, 1]))
    out += "".join(box("U", b) for b in union) + "".join(box("F", b) for b in finest)
    for i, p, q in entries:
        out += (f"WINDOW_E {r} {lv} {cyc} 19 {i} " + " ".join(repr(float(x)) for x in p + q)
                + f" {FINE!r} {FINE!r} {FINE!r}\n")
    return out


def wlog(r, body, nw, nwu, detail_on=0):
    return start(r, t=0.0, detail=detail_on) + body + f"CHECK 1.5 2 0 0 0 0 0 0 {nw} {nwu}\n"


UNION = [([0.5, 0.5, 0.5], [0.75, 0.75, 0.75])]
INSIDE = [([0.5, 0.5, 0.5], [0.625, 0.625, 0.625])]


class Window(unittest.TestCase):
    """Increment 3 (§2.5): the coarse-held time window."""
    setUp, write, refused = ReaderV3.setUp, ReaderV3.write, ReaderV3.refused

    def test_windows_on_two_ranks_and_the_earliest_interval(self):
        body = lambda r: (window(r, 0, 0, 0.0, 0.5, 3, [7, 9]) + window(r, 1, 0, 0.0, 0.25, 0, [])
                          + window(r, 0, 1, 0.5, 1.0, 2, [9]))
        self.write([wlog(0, body(0), 3, 3), wlog(1, body(1), 3, 3)])
        got = fl.read_floor_log(self.d, 2)
        self.assertEqual(got["window_u"], {(19, 7): 0.0, (19, 9): 0.0})
        self.assertEqual((got["windows"], got["uncontained"]), (3, 0))

    def test_window_lines_are_checked(self):
        w = window(0, 0, 0, 0.0, 0.5, 3, [7, 9])
        self.refused([wlog(0, w, 1, 1)], "window counts")
        self.refused([wlog(0, w, 2, 2)], "window counts")
        self.refused([wlog(0, w.split("WINDOW_U 0 0 0 19 9")[0], 1, 1)], "owes")
        self.refused([wlog(0, w.replace("WINDOW_U 0 0 0 19 9", "WINDOW_U 0 0 1 19 9"), 1, 2)], "not its WINDOW")
        self.refused([wlog(0, w.replace(" 19 9 ", " 19 7 "), 1, 2)], "twice in one window")
        self.refused([wlog(0, window(0, 0, 0, 0.0, 0.5, 3, [7], ok=0), 1, 1)], "hold together")
        self.refused([wlog(0, window(0, 0, 0, 0.5, 0.5, 3, [7]), 1, 1)], "hold together")
        self.refused([wlog(0, w + w, 2, 4)], "a second WINDOW")
        self.refused([wlog(0, w.replace("WINDOW_U", "WINDOW_X"), 1, 2)], "owes")
        self.refused([start(0) + "COUNT 8 0 0 0 0\n" + w + "CHECK 1.5 2 0 0 1 0 0 0 1 2\n"], "after the stretch's COUNT")
        self.refused([wlog(0, w, 1, 2), wlog(1, window(1, 0, 0, 0.0, 0.5, 3, [7, 9], ok=1).replace(
            "WINDOW 1 0 0", "WINDOW 1 1 0").replace("WINDOW_U 1 0 0", "WINDOW_U 1 1 0"), 1, 2)],
                     "WINDOW sequences")
        self.refused([wlog(0, w + detail(0, 0, 0, UNION, [], []), 1, 2)], "without detail")

    def test_a_tracer_that_changes_rank_keeps_its_earliest_interval(self):
        r0 = window(0, 0, 0, 0.0, 0.5, 1, []) + window(0, 0, 1, 0.5, 1.0, 1, [9])
        r1 = window(1, 0, 0, 0.0, 0.5, 1, [9]) + window(1, 0, 1, 0.5, 1.0, 0, [])
        self.write([wlog(0, r0, 2, 1), wlog(1, r1, 2, 1)])
        self.assertEqual(fl.read_floor_log(self.d, 2)["window_u"], {(19, 9): 0.0})

    def test_a_restart_repeats_the_windows_after_its_check(self):
        first = start(0, 0.0, 0) + window(0, 0, 0, 0.0, 0.5, 1, [7]) + "CHECK 0.5 1 0 0 0 0 0 0 1 1\n"
        lost = window(0, 0, 1, 0.5, 1.0, 1, [8])              # after the check: dropped
        again = start(0, 0.5, 1) + window(0, 0, 1, 0.5, 1.0, 1, []) + "CHECK 1.0 2 0 0 0 0 0 0 1 0\n"
        self.write([first + lost + again])
        got = fl.read_floor_log(self.d, 1)
        self.assertEqual(got["window_u"], {(19, 7): 0.0})
        self.assertEqual(got["checks"], [(0.5, 1), (1.0, 2)])
        # a replayed window from before the restart's START (Dots, Jan 2 19:50 UTC, item 2)
        replay = start(0, 0.5, 1) + window(0, 0, 0, 0.0, 0.5, 1, []) + "CHECK 1.0 2 0 0 0 0 0 0 1 0\n"
        self.refused([first + replay], "before its segment's START")

    def test_each_window_has_its_steps_interval(self):
        w = window(0, 0, 0, 0.0, 0.5, 1, [])
        # two ranks with different intervals for the same step
        self.refused([wlog(0, w, 1, 0), wlog(1, window(1, 0, 0, 0.25, 0.5, 1, []), 1, 0)],
                     "WINDOW sequences")
        # a rank with no grid of the level writes the step's interval, with no entries
        self.write([wlog(0, w, 1, 0), wlog(1, window(1, 0, 0, 0.0, 0.5, 0, []), 1, 0)])
        fl.read_floor_log(self.d, 2)
        self.refused([wlog(0, window(0, 0, 0, 0.0, 0.0, 0, []), 1, 0)], "hold together")
        self.refused([wlog(0, window(0, 0, 0, 1.0, 2.0, 0, []), 1, 0)], "ends after its CHECK")
        # successive steps of a level: later cycles, later and non-overlapping intervals
        self.refused([wlog(0, w + window(0, 0, 1, 0.25, 0.75, 0, []), 2, 0)], "does not follow")
        self.refused([wlog(0, window(0, 0, 1, 0.0, 0.5, 0, []) + window(0, 0, 0, 0.5, 1.0, 0, []), 2, 0)],
                     "does not follow")
        self.write([wlog(0, w + window(0, 0, 1, 0.5, 1.0, 0, []) + window(0, 1, 0, 0.0, 0.25, 0, [])
                         + window(0, 1, 1, 0.25, 0.5, 0, []), 4, 0)])   # nested subcycles
        self.assertEqual(fl.read_floor_log(self.d, 1)["windows"], 4)

    def test_two_runs_windows_compared(self):
        a = wlog(0, window(0, 0, 0, 0.0, 0.5, 2, [7, 9]) + window(0, 0, 1, 0.5, 1.0, 2, [9]), 2, 3)
        self.write([a])
        ra = fl.read_floor_log(self.d, 1)
        self.assertEqual(fl.compare_windows(ra, ra), [])
        # the same earliest times (a tie at t0 for 7 and 9), but 9 not U in the second step
        self.write([wlog(0, window(0, 0, 0, 0.0, 0.5, 2, [7, 9]) + window(0, 0, 1, 0.5, 1.0, 2, []), 2, 2)])
        rb = fl.read_floor_log(self.d, 1)
        self.assertEqual(ra["window_u"], rb["window_u"])
        self.assertEqual(fl.compare_windows(ra, rb), ["window (0, 1): 1 U only in the first, 0 only in the second"])
        # a later first interval for 7 (the stopped arm's difference, had it occurred)
        self.write([wlog(0, window(0, 0, 0, 0.0, 0.5, 2, [9]) + window(0, 0, 1, 0.5, 1.0, 2, [7, 9]), 2, 3)])
        rc = fl.read_floor_log(self.d, 1)
        self.assertIn("1 tracers' earliest U intervals differ", fl.compare_windows(ra, rc))

    def test_every_coarse_hydro_key_has_its_window(self):
        # Dots, Jan 2 19:50 UTC, item 3: the same window removed from every rank, totals adjusted
        g = [good(r).replace(f"WINDOW {r} 7 0 0.5 1.5 0 0 1\n", "").replace(
            "CHECK 1.5 2 2 0 3 0 0 0 1 0", "CHECK 1.5 2 2 0 3 0 0 0 0 0") for r in range(2)]
        self.refused(g, "no window at keys [(7, 0)]")
        # a coarse call on one rank only still needs the window on every rank
        g1 = good(1).replace("COUNT 7 0 0 2 0\n", "").replace("CHECK 1.5 2 2 0 3 ", "CHECK 1.5 2 2 0 2 ")
        self.write([good(0), g1])
        fl.read_floor_log(self.d, 2)

    def oracle(self, entries, us, union=UNION, finest=INSIDE, ok=1):
        body = window(0, 0, 0, 0.0, 0.5, len(entries), us, ok) + detail(0, 0, 0, union, finest, entries)
        return wlog(0, body, 1, len(us), detail_on=1)

    def test_the_oracle_recomputes_each_entry(self):
        far = (1, [0.2, 0.2, 0.2], [0.21, 0.2, 0.2])            # far from the union
        near = (2, [0.45, 0.6, 0.6], [0.5 - FINE, 0.6, 0.6])    # one finest cell short: touches
        clear = (3, [0.4, 0.6, 0.6], [0.5 - FINE - 1e-3, 0.6, 0.6])
        wrap = (4, [0.95, 0.05, 0.05], [1.02, 0.05, 0.05])      # an image meets a box at the origin
        long_ = (5, [0.1, 0.1, 0.1], [1.1, 0.1, 0.1])           # a displacement as long as the domain
        bad = (6, [0.1, 0.1, 0.1], [float("nan"), 0.1, 0.1])    # not finite
        origin = UNION + [([0.0, 0.0, 0.0], [0.03125, 0.1, 0.1])]
        self.write([self.oracle([far, near, clear, wrap, long_, bad], [2, 4, 5, 6], union=origin)])
        self.assertEqual(set(fl.read_floor_log(self.d, 1)["window_u"]), {(19, 2), (19, 4), (19, 5), (19, 6)})
        self.refused([self.oracle([far, near], [1, 2])], "not the oracle's")
        self.refused([self.oracle([far, near], [])], "missed")
        self.refused([self.oracle([(4, [0.95, 0.05, 0.05], [1.02, 0.05, 0.05])], [4])], "not the oracle's")   # no box at the origin: the wrap meets nothing

    def test_two_grids_that_share_a_face(self):
        seam = [([0.5, 0.5, 0.5], [0.75, 0.75, 0.75]), ([0.75, 0.5, 0.5], [1.0, 0.75, 0.75])]
        finest = [([0.7, 0.5, 0.5], [0.8, 0.625, 0.625])]      # across the seam, inside the union
        across = (1, [0.74, 0.6, 0.6], [0.76, 0.6, 0.6])
        below = (2, [0.9, 0.4 - FINE, 0.6], [0.9, 0.4 - FINE, 0.6])
        self.write([self.oracle([across, below], [1, 2], union=seam, finest=finest, ok=0)])
        self.assertEqual(fl.read_floor_log(self.d, 1)["uncontained"], 1)   # one grid must hold it
        inside = [([0.76, 0.5, 0.5], [0.8, 0.625, 0.625])]
        self.write([self.oracle([across, below], [1], union=seam, finest=inside)])
        self.assertEqual(set(fl.read_floor_log(self.d, 1)["window_u"]), {(19, 1)})

    def test_a_finest_grid_outside_the_union_makes_every_entry_u(self):
        far = (1, [0.2, 0.2, 0.2], [0.21, 0.2, 0.2])
        out = [([0.7, 0.7, 0.7], [0.8, 0.8, 0.8])]
        self.write([self.oracle([far], [1], finest=out, ok=0)])
        self.assertEqual(fl.read_floor_log(self.d, 1)["uncontained"], 1)
        self.refused([self.oracle([far], [], finest=out, ok=1)], "containment")
        self.refused([self.oracle([far], [1], finest=INSIDE, ok=0)], "containment")

    def test_detail_lines_are_checked(self):
        far = (1, [0.2, 0.2, 0.2], [0.21, 0.2, 0.2])
        good_ = self.oracle([far, (2, [0.3, 0.3, 0.3], [0.3, 0.3, 0.3])], [])
        self.write([good_])
        fl.read_floor_log(self.d, 1)
        self.refused([good_.replace("WINDOW_E 0 0 0 19 2", "WINDOW_E 0 0 0 19 1")], "twice among")
        self.refused([good_.replace("WINDOW_D 0 0 0 1 1", "WINDOW_D 0 0 0 2 1")], "out of order or too many")
        self.refused([good_.replace("WINDOW_D 0 0 0 1 1", "WINDOW_D 0 0 0 1 0")], "owes 2 WINDOW_E")
        self.refused([good_.split("WINDOW_E 0 0 0 19 2")[0] + "CHECK 1.5 2 0 0 0 0 0 0 1 0\n"], "owes")
        self.refused([good_.replace(f" {FINE!r} {FINE!r} {FINE!r}\nWINDOW_E", f" 0.0 {FINE!r} {FINE!r}\nWINDOW_E")],
                     "not positive")
        self.refused([good_.replace("WINDOW_B 0 0 0 U 0.5 0.5 0.5 0.75", "WINDOW_B 0 0 0 U 0.5 0.5 0.5 0.25")],
                     "reversed")


HERE = os.path.dirname(os.path.abspath(__file__))
PATCH = os.path.join(HERE, "..", "enzo-patch", "proposed", "stg04-floor-log-v3.diff")
HARNESS = os.path.join(HERE, "..", "enzo-patch", "tests", "test_owner.C")


def added_file(diff, name):
    """A new file's text from a unified diff that adds it whole."""
    out, on = [], False
    for ln in open(diff):
        if ln.startswith("diff "):
            on = ln.rstrip().endswith("/" + name)
            continue
        if on and ln.startswith("+") and not ln.startswith("+++"):
            out.append(ln[1:])
    if not out:
        raise ValueError(f"{name} is not added by {diff}")
    return "".join(out)


@unittest.skipUnless(shutil.which("g++"), "needs a C++ compiler")
class OwnerRule(unittest.TestCase):
    """The patch's own ownership rule (Stg04FloorLogOwner.h, taken from the diff), compiled with the
    standalone harness: faces, neighbouring values, a wrong holder, zero and two owners, the domain's
    faces, a ghost index and a non-finite position."""

    def test_the_patchs_ownership_rule(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "Stg04FloorLogOwner.h"), "w") as f:
            f.write(added_file(PATCH, "Stg04FloorLogOwner.h"))
        exe = os.path.join(d, "owner")
        subprocess.run(["g++", "-O2", "-I", d, HARNESS, "-o", exe], check=True)
        r = subprocess.run([exe], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(r.stdout.count(" ok\n"), 40, r.stdout)


if __name__ == "__main__":
    unittest.main()
