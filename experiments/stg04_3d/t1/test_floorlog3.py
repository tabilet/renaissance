"""The revision-3 floor log reader, increments 1 and 2 (t1/floorlog3.py), on synthetic logs."""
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
            + "COUNT 7 0 0 2 0\nCOUNT 8 0 1 0 1\nCOUNT 8 1 1 0 1\nCHECK 1.5 2 2 0 3 0 0 0\n"
            + grids(r, 2) + call(r, 3, cyc=2, cells=(1, 0, 0, 0, 1, 0)) + diff(r, 3, **D_ACT)
            + diff(r, 3, **D_GHOST) + "COUNT 8 2 1 0 1\nCHECK 2.5 3 1 2 1 0 0 0\n")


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
        self.refused([g.replace("CHECK 1.5 2 2 0 3 0 0 0\n", "CHECK 1.5 2 2 0 3 0 0 0\n" + diff(0, 2, **D_ACT))],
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
             + "COUNT 8 2 1 0 1\nCHECK 2.5 3 1 0 1 0 0 0\n" for r in range(2)]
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
        return body + f"CHECK 1.5 2 2 0 1 {na} {ng} {nu}\n"

    def test_tracer_classes_and_their_first_times(self):
        self.write([self.tracer_log(["RAISED_A 3 7 1.0\n", "RAISED_A 3 9 1.25\n", "RAISED_G 3 8 1.0\n",
                                     "UNRESOLVED 3 7 1.25\n"])])
        got = fl.read_floor_log(self.d, 1)
        self.assertEqual(got["first"]["RAISED_A"], {(3, 7): 1.0, (3, 9): 1.25})
        self.assertEqual(got["first"]["UNRESOLVED"], {(3, 7): 1.25})
        self.assertEqual(got["tracers"], {"active_hit": 2, "active_nonhit": 0, "ghost_hit": 2, "ghost_held": 2})

    def test_tracer_lines_are_checked(self):
        self.refused([self.tracer_log(["RAISED_A 3 9 1.0\n", "RAISED_A 3 7 1.0\n"])], "out of order")
        self.refused([self.tracer_log(["RAISED_G 3 8 1.0\n", "RAISED_A 3 7 1.0\n"])], "misplaced")
        self.refused([self.tracer_log(["RAISED_A 3 7 1.1\n"])], "no CALL of the stretch")
        self.refused([self.tracer_log(["RAISED_A 3 7 1.0\n"], counts=(2, 0, 0))], "tracer counts")
        self.refused([self.tracer_log(["RAISED_A 3 7 1.0\n", "RAISED_A 3 8 1.0\n", "RAISED_A 3 9 1.0\n"])],
                     "more distinct tracers than hits")
        self.refused([self.tracer_log([]).replace(" 3 1 0 1 1\n", " 3 1 0 1 2\n", 1)], "do not add up")
        self.refused([self.tracer_log([]) + "STRAY 0 3 3 7 1.5 0.5 0.5\n"], "stray")

    TRS = "TR 0 1 3 7 A 3 3 3\nTR 0 1 3 8 H 0 0 0\nTR 0 1 3 9 G 9 9 9\n"

    def test_the_detail_stream_matches_each_call(self):
        self.write([self.tracer_log([], detail=1, trs=self.TRS)])
        fl.read_floor_log(self.d, 1)
        self.refused([self.tracer_log([], detail=1, trs=self.TRS)], "detail", production=True)
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.replace("3 9 G", "3 9 N"))], "active class")
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.replace("3 9 G", "3 9 A"))], "active class")
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.replace("3 9 G 9 9 9", "3 7 G 9 9 9"))],
                     "repeated tracer")
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.replace("3 8 H", "3 8 G"))], "do not match")
        self.refused([self.tracer_log([], detail=1, trs=self.TRS.split("TR 0 1 3 9")[0])], "owes")
        self.refused([self.tracer_log([], detail=0, trs=self.TRS)], "owed by no CALL")

    def test_an_unclosed_tail_is_counted(self):
        self.write([good(0) + grids(0, 3) + call(0, 4, cyc=3)])
        self.assertEqual(fl.read_floor_log(self.d, 1)["tail_calls"], [1])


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
        self.assertEqual(r.stdout.count(" ok\n"), 14, r.stdout)


if __name__ == "__main__":
    unittest.main()
