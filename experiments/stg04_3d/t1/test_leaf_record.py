"""HS-20 to HS-22 (source notes §35): the decision record's reader and independent check, on
synthetic records written here the way the diagnostic build writes them, and each case's
failures. Synthetic: nothing compiled or run."""
import copy
import math
import os
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.t1 import leaf_record as LR

DOMAIN = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
THR = 1e-3


def h(x):
    return "nan" if isinstance(x, float) and math.isnan(x) else float(x).hex()


def G(idx, level, rank, parent, left, right, dx):
    return {"idx": idx, "level": level, "rank": rank, "parent": parent, "left": tuple(left),
            "right": tuple(right), "dx": dx}


class Writer:
    """Writes per-rank records from a scenario, deciding with the oracle, so a test can break one
    thing at a time. A call: level, cycle, grids (the enumeration), tracers {id: (own, raw)},
    `cell(grid, index) -> (colour, density)`, optional `ghost(id)` and `parent(id)` pairs, an
    optional post table and POST positions."""

    def __init__(self, nranks):
        self.n = nranks
        self.lines = {r: [] for r in range(nranks)}
        self.since = {r: 0 for r in range(nranks)}
        self.seq = 0
        self.flags = {}

    def put(self, r, *words):
        self.lines[r].append(" ".join(str(w) for w in words))
        self.since[r] += 1

    def check(self, cycle, time):
        for r in range(self.n):
            self.lines[r].append(f"CHECK {cycle} {h(time)} {self.seq} {self.since[r]}")
            self.since[r] = 0

    def placed(self, i, pos, rank, tile, level=0):
        self.put(rank, "PLACED", i, *(h(x) for x in pos), rank, level, *(h(x) for x in tile["left"]),
                 *(h(x) for x in tile["right"]))

    def flagset(self, rank, i, pos, grid, idx, covers=(), colour=1.0, density=1.0):
        self.put(rank, "FLAGSET", self.seq, i, *(h(x) for x in pos), grid["level"], *(h(x) for x in grid["left"]),
                 *(h(x) for x in grid["right"]), h(grid["dx"]), *idx, h(colour), h(density), len(covers))
        for c in covers:
            self.put(rank, "COVER", *(h(x) for x in c["left"]), *(h(x) for x in c["right"]))
        self.flags[i] = True

    def call(self, level, cycle, grids, tracers, cell, ghost=None, parent=None, post_grids=None,
             time=0.0, posts=None):
        self.seq += 1
        s = self.seq
        by = {g["idx"]: g for g in grids}
        phase = "rebuild" if post_grids is not None else "output"
        for r in range(self.n):
            self.put(r, "CALL", s, phase, level, cycle, h(time), self.n, 8, 8, 8, h(THR), *(h(x) for x in DOMAIN[0]),
                     *(h(x) for x in DOMAIN[1]))
            for g in grids:
                self.put(r, "GRID", s, g["idx"], g["level"], g["rank"], g["parent"], *(h(x) for x in g["left"]),
                         *(h(x) for x in g["right"]), h(g["dx"]))
        answers = []
        for i, (own, raw) in sorted(tracers.items()):
            o = by[own]
            self.put(o["rank"], "ROSTER", s, own, i, int(self.flags.get(i, False)))
        for i, (own, raw) in sorted(tracers.items()):
            o = by[own]
            w = tuple(LR.tracer_leaf.wrap(raw, DOMAIN))
            leaf, how = LR.oracle_leaf(grids, own, level, w)
            if leaf is None:
                self.put(o["rank"], "WAIT", s, i, own, *(h(x) for x in raw), *(h(x) for x in w))
                continue
            lg = by[leaf]
            gc, gd = ghost(i) if ghost else (float("nan"), float("nan"))
            gidx = LR.ghost_index(o, raw, 3)
            if math.isnan(gc) or LR.holds(o, w) or gidx is None:
                gc, gd, gh, gidx = float("nan"), float("nan"), 0, (0, 0, 0)
            else:
                gh = 1
            self.put(o["rank"], "DECIDE", s, i, own, *(h(x) for x in raw), *(h(x) for x in w), how, leaf,
                     int(lg["rank"] != o["rank"]), h(gc), h(gd), gh, *gidx, 3, int(self.flags.get(i, False)))
            idx = LR.cell_index(lg, w)
            c, d = cell(lg, idx)
            v = LR.affected(c, d, THR, 8, 8)
            pc, pd = parent(i) if parent else (float("nan"), float("nan"))
            answers.append((lg["rank"], i, leaf, idx, c, d, v, pc, pd))
            if v:
                self.flags[i] = True
        for rank, i, leaf, idx, c, d, v, pc, pd in answers:
            self.put(rank, "ANSWER", s, i, leaf, *idx, h(c), h(d), int(v), h(pc), h(pd))
        if post_grids is not None:
            for r in range(self.n):
                for g in post_grids:
                    self.put(r, "POSTGRID", s, g["idx"], g["level"], g["rank"], g["parent"],
                             *(h(x) for x in g["left"]), *(h(x) for x in g["right"]), h(g["dx"]))
        for i, pos, rank, grid in posts or []:
            self.put(rank, "POST", s, i, *(h(x) for x in pos), int(self.flags.get(i, False)), rank, grid)

    def parsed(self):
        return {r: LR.parse_lines(self.lines[r], r) for r in range(self.n)}


def dump(ids, flags, pos=None, time=0.0):
    return {"id": list(ids), "flag": list(flags), "pos": pos if pos is not None else [(0.5, 0.5, 0.5)] * len(ids),
            "time": time}


# -- the HS-20 geometry on 2 ranks: root tiles split at x = 0.5, level-1 grids too, level 2 on the left

ROOTS2 = [G(0, 0, 0, -1, (0, 0, 0), (0.5, 1, 1), 1 / 16), G(1, 0, 1, -1, (0.5, 0, 0), (1, 1, 1), 1 / 16)]


def ghost_tables(level):
    l1 = [G(0, 1, 0, -1, (0.25, 0.25, 0.25), (0.5, 0.75, 0.75), 1 / 32),
          G(1, 1, 1, -1, (0.5, 0.25, 0.25), (0.75, 0.75, 0.75), 1 / 32),
          G(2, 2, 0, 0, (0.375, 0.375, 0.375), (0.5, 0.625, 0.625), 1 / 64)]
    if level == 1:
        return l1
    full = copy.deepcopy(ROOTS2)
    for g in l1:
        g = dict(g, idx=g["idx"] + 2, parent=(0 if g["idx"] == 0 else 1) if g["level"] == 1 else 2)
        full.append(g)
    return full


def clean(g, idx):
    return 0.0, 1.0


def ghost_run(w=None, ghost_pair=(0.5, 1.0), tracer_raw=(0.495, 0.5, 0.5)):
    w = w or Writer(2)
    w.check(0, 0.0)
    w.call(1, 0, ghost_tables(1), {7: (1, tracer_raw), 8: (0, (0.3, 0.5, 0.5))}, clean,
           ghost=lambda i: ghost_pair if i == 7 else (float("nan"), float("nan")), post_grids=ghost_tables(1))
    t0 = ghost_tables(0)
    w.call(0, 0, t0, {7: (4, tracer_raw), 8: (2, (0.3, 0.5, 0.5)), 9: (1, (0.9, 0.5, 0.5))}, clean)
    w.check(1, 0.1)
    return w, {0: dump([7, 8, 9], [False] * 3), 1: dump([7, 8, 9], [False] * 3, time=0.1)}


class Reader(unittest.TestCase):
    def test_hex_floats_round_trip_exactly(self):
        x = 0.1 + 0.2
        rec = LR.parse_lines([f"PLACED 5 {x.hex()} {(1.0).hex()} {(0.5).hex()} 0 0 " + " ".join(["0x1p-1"] * 6)], 0)[0]
        self.assertEqual(rec["x"], x)

    def test_malformed_lines_fail(self):
        tile = " " + " ".join(["0x1p-1"] * 6)
        for bad in ("PLACED 5 0x1p+0 0x1p+0 0 0" + tile, "PLACED 5 0.5 0x1p+0 0x1p+0 0 0" + tile,
                    "PLACED x 0x1p+0 0x1p+0 0x1p+0 0 0" + tile, "BOGUS 1", "PLACED 5 inf 0x1p+0 0x1p+0 0 0" + tile,
                    "DECIDE 1 7 1 " + " ".join(["0x1p-1"] * 6) + " sideways 2 1 nan nan 0"):
            with self.assertRaises(LR.RecordError, msg=bad):
                LR.parse_lines([bad], 0)

    def test_a_missing_rank_file_fails(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "t1leaf.0000.txt"), "w") as f:
                f.write("")
            with self.assertRaises(LR.RecordError):
                LR.read(d, 2)

    def test_the_predicate_uses_the_operand_type(self):
        # just below 1e-3 in double, but equal to float32(1e-3) once stored as a float32
        c = 0.00099999999
        self.assertEqual(np.float32(c), np.float32(1e-3))
        self.assertTrue(LR.affected(c, 1.0, 1e-3, 4, 4))
        self.assertFalse(LR.affected(c, 1.0, 1e-3, 8, 8))
        self.assertIsNone(LR.affected(float("nan"), 1.0, 1e-3, 8, 8))


class Common(unittest.TestCase):
    def test_a_well_formed_record_passes(self):
        w, dumps = ghost_run()
        _, rows, p = LR.common(w.parsed(), dumps)
        self.assertEqual(p, [])
        self.assertEqual(len(rows), 5)

    def broken(self, mutate, dumps_mutate=None):
        w, dumps = ghost_run()
        mutate(w.lines)
        if dumps_mutate:
            dumps_mutate(dumps)
        try:
            _, _, p = LR.common(w.parsed(), dumps)
        except LR.RecordError as e:
            p = [str(e)]
        return p

    def test_a_cut_record_fails(self):
        def cut(L):
            k = max(n for n, x in enumerate(L[0]) if x.startswith("ANSWER 1 "))
            del L[0][k]                              # one line lost, the CHECK counts unchanged
        p = self.broken(cut)
        self.assertTrue(any("CHECK counts" in x for x in p), p)

    def test_lines_after_the_last_check_fail(self):
        p = self.broken(lambda L: L[0].append("COVER " + " ".join(["0x1p-1"] * 6)))
        self.assertTrue(any("after the last CHECK" in x for x in p), p)

    def test_an_omitted_eligible_tracer_fails(self):
        def drop(L):
            for r in L:
                L[r] = [x for x in L[r] if not x.startswith("DECIDE 1 7 ") and not x.startswith("ANSWER 1 7 ")]
                L[r] = _recount(L[r])
        self.assertTrue(any("neither decided nor deferred" in x for x in self.broken(drop)))

    def test_a_decision_replaced_by_a_wait_fails(self):
        def wait(L):
            for r in L:
                out = []
                for x in L[r]:
                    if x.startswith("DECIDE 1 7 "):
                        f = x.split()
                        out.append(" ".join(["WAIT"] + f[1:10]))
                    elif not x.startswith("ANSWER 1 7 "):
                        out.append(x)
                L[r] = _recount(out)
        p = self.broken(wait)
        self.assertTrue(any("deferred though grid" in x for x in p), p)

    def test_an_answer_from_the_wrong_rank_fails(self):
        def move(L):
            a = next(x for x in L[0] if x.startswith("ANSWER 1 7 "))
            L[0] = _recount([x for x in L[0] if x != a])
            k = next(n for n, x in enumerate(L[1]) if x.startswith("DECIDE 1 7 "))
            L[1].insert(k + 1, a)
            L[1] = _recount(L[1])
        self.assertTrue(any("answered by rank 1" in x for x in self.broken(move)))

    def test_a_ghost_cell_index_fails(self):
        def ghost(L):
            L[0] = [x.replace("ANSWER 1 7 2 7 ", "ANSWER 1 7 2 8 ") for x in L[0]]
        p = self.broken(ghost)
        self.assertTrue(any("is not the active cell" in x for x in p), p)

    def test_a_wrong_leaf_fails(self):
        def leaf(L):
            L[1] = [(" ".join(x.split()[:11] + ["0"] + x.split()[12:]) if x.startswith("DECIDE 1 7 ") else x)
                    for x in L[1]]
        p = self.broken(leaf)
        self.assertTrue(any("oracle" in x for x in p), p)

    def test_a_wrong_wrap_fails(self):
        w = Writer(2)
        w.check(0, 0.0)
        t0 = ghost_tables(0)
        w.call(0, 0, t0, {7: (4, (0.495, 0.5, 0.5)), 8: (2, (0.3, 0.5, 0.5)), 9: (1, (1.01, 0.5, 0.5))}, clean)
        w.check(1, 0.0)
        L = w.lines
        L[1] = [(x.replace((0.01 + 0 * 1.01).hex(), (1.01 - 1.0).hex() + "0", 1) if x.startswith("DECIDE 1 9 ") else x)
                for x in L[1]]
        good = LR.common(w.parsed(), {0: dump([7, 8, 9], [False] * 3), 1: dump([7, 8, 9], [False] * 3)})[2]
        self.assertEqual(good, [])
        f = next(x for x in L[1] if x.startswith("DECIDE 1 9 ")).split()
        f[7] = (0.01).hex()                       # 1.01 - 1.0 is not 0.01 in binary
        L[1] = [(" ".join(f) if x.startswith("DECIDE 1 9 ") else x) for x in L[1]]
        p = LR.common(w.parsed(), {0: dump([7, 8, 9], [False] * 3), 1: dump([7, 8, 9], [False] * 3)})[2]
        self.assertTrue(any("wrap" in x for x in p), p)

    def test_a_disagreeing_returned_value_fails(self):
        def value(L):
            L[0] = [(" ".join(x.split()[:9] + ["1"] + x.split()[10:]) if x.startswith("ANSWER 1 7 ") else x)
                    for x in L[0]]
        self.assertTrue(any("the predicate gives" in x for x in self.broken(value)))

    def test_dump_flags_that_differ_from_the_replay_fail(self):
        p = self.broken(lambda L: None, lambda d: d[1]["flag"].__setitem__(0, True))
        self.assertTrue(any("flags differ" in x for x in p), p)

    def flagset_run(self, after_check=False, covers=None, pos=(0.9, 0.5, 0.5), colour=1.0, extra_dump=False):
        """A FLAGSET on the right root tile (rank 1) between two output decisions, before or after
        the CHECK that follows the first."""
        w = Writer(2)
        t0 = ghost_tables(0)
        tr = {7: (4, (0.495, 0.5, 0.5)), 8: (2, (0.3, 0.5, 0.5)), 9: (1, (0.9, 0.5, 0.5))}
        w.check(0, 0.0)
        w.call(0, 0, t0, tr, clean)
        kids = [g for g in t0 if g["parent"] == 1]
        g = t0[1]
        idx = LR.cell_index(g, pos)
        if after_check:
            w.check(1, 0.1)
        w.flagset(1, 9, pos, g, idx, covers=kids if covers is None else covers, colour=colour)
        if not after_check:
            w.check(1, 0.1)
        w.call(0, 1, t0, tr, clean)
        w.check(2, 0.2)
        dumps = {0: dump([7, 8, 9], [False] * 3),
                 1: dump([7, 8, 9], [False, False, not after_check], time=0.1),
                 2: dump([7, 8, 9], [False, False, True], time=0.2)}
        if extra_dump:
            dumps[3] = dump([7, 8, 9], [True, True, True], time=0.3)
        return w, dumps

    def test_a_flagset_is_replayed_on_its_side_of_the_dump(self):
        for after in (False, True):
            w, dumps = self.flagset_run(after_check=after)
            self.assertEqual(LR.common(w.parsed(), dumps)[2], [], after)
            dumps[1]["flag"][2] = not dumps[1]["flag"][2]          # the wrong side of the dump
            self.assertTrue(LR.common(w.parsed(), dumps)[2], after)

    def test_a_flagset_off_its_grid_or_under_a_cover_or_clean_fails(self):
        for kw, text in (({"covers": []}, "covers"), ({"pos": (0.7, 0.5, 0.5)}, "uncovered"),
                         ({"colour": 0.0}, "predicate")):
            w, dumps = self.flagset_run(**kw)
            p = LR.common(w.parsed(), dumps)[2]
            self.assertTrue(any(text in x for x in p), (kw, p))

    def test_an_unchecked_dump_fails(self):
        w, dumps = self.flagset_run(extra_dump=True)
        p = LR.common(w.parsed(), dumps)[2]
        self.assertTrue(any("without a CHECK" in x for x in p), p)

    def test_repeated_ids_or_unequal_vectors_in_a_dump_fail(self):
        for bad in ({"id": [7, 8, 9, 9], "flag": [False, False, False, False]},
                    {"id": [7, 8, 9], "flag": [False, False]}):
            w, dumps = self.flagset_run()
            dumps[2] = dict(bad, time=0.2)
            p = LR.common(w.parsed(), dumps)[2]
            self.assertTrue(any("repeated" in x or "flags" in x for x in p), p)

    def test_two_dumps_at_one_cycle_fail_through_the_stage_adapter(self):
        from experiments.stg04_3d.t1 import stages
        w, dumps = self.flagset_run()
        read = [{"cycle": c, "time": d["time"], "path": f"DD{c:04d}", "tracers": {k: d[k] for k in ("id", "flag", "pos")}}
                for c, d in sorted(dumps.items())]
        self.assertEqual(LR.common(w.parsed(), stages.leaf_dumps(read))[2], [])
        twice = read + [dict(read[1], path="RD0000")]           # a second dump at cycle 1
        p = LR.common(w.parsed(), stages.leaf_dumps(twice))[2]
        self.assertTrue(any("two dumps read at cycle 1" in x for x in p), p)

    def test_a_nonfinite_dump_time_fails(self):
        w, dumps = self.flagset_run()
        dumps[1]["time"] = float("nan")
        self.assertTrue(any("is not its CHECK" in x for x in LR.common(w.parsed(), dumps)[2]))

    def test_a_flagset_from_the_wrong_rank_fails(self):
        w, dumps = self.flagset_run()
        k = next(n for n, x in enumerate(w.lines[1]) if x.startswith("FLAGSET "))
        moved = w.lines[1][k:k + 2]                       # the FLAGSET and its one COVER line
        del w.lines[1][k:k + 2]
        k0 = max(n for n, x in enumerate(w.lines[0]) if x.startswith("ANSWER 1 "))
        w.lines[0][k0 + 1:k0 + 1] = moved
        w.lines[0], w.lines[1] = _recount(w.lines[0]), _recount(w.lines[1])
        p = LR.common(w.parsed(), dumps)[2]
        self.assertTrue(any("written by rank 0" in x for x in p), p)

    def test_flagsets_before_the_cycle_0_dump(self):
        def run(colour, flagged):
            w = Writer(2)
            t0 = ghost_tables(0)
            tr = {7: (4, (0.495, 0.5, 0.5)), 8: (2, (0.3, 0.5, 0.5)), 9: (1, (0.9, 0.5, 0.5))}
            w.call(0, 0, t0, tr, clean)                        # an initial decision, sequence 1
            w.flagset(1, 9, (0.9, 0.5, 0.5), t0[1], LR.cell_index(t0[1], (0.9, 0.5, 0.5)),
                      covers=[g for g in t0 if g["parent"] == 1], colour=colour)
            w.call(0, 0, t0, tr, clean)                        # sequence 2, then the cycle-0 dump
            w.check(0, 0.0)
            w.call(0, 0, t0, tr, clean)
            w.check(1, 0.1)
            dumps = {0: dump([7, 8, 9], [False, False, flagged]), 1: dump([7, 8, 9], [False, False, flagged], time=0.1)}
            return LR.common(w.parsed(), dumps)[2]
        self.assertEqual(run(1.0, True), [])
        self.assertTrue(any("predicate is false" in x for x in run(0.0, True)))
        self.assertTrue(any("before the cycle-0 dump" in x for x in run(1.0, False)))

    def test_a_dump_time_other_than_its_check_fails(self):
        w, dumps = self.flagset_run()
        dumps[2]["time"] = 0.25
        self.assertTrue(any("is not its CHECK" in x for x in LR.common(w.parsed(), dumps)[2]))

    def test_a_check_without_a_fresh_decision_fails(self):
        w = Writer(2)
        t0 = ghost_tables(0)
        tr = {7: (4, (0.495, 0.5, 0.5)), 8: (2, (0.3, 0.5, 0.5)), 9: (1, (0.9, 0.5, 0.5))}
        w.check(0, 0.0)
        w.call(0, 0, t0, tr, clean)
        w.check(1, 0.1)
        w.check(2, 0.2)                                   # no decision between the two dumps
        dumps = {0: dump([7, 8, 9], [False] * 3), 1: dump([7, 8, 9], [False] * 3, time=0.1),
                 2: dump([7, 8, 9], [False] * 3, time=0.2)}
        self.assertTrue(any("no decision since" in x for x in LR.common(w.parsed(), dumps)[2]))

    def test_a_dump_after_a_rebuild_decision_only_fails(self):
        w = Writer(2)
        t0 = ghost_tables(0)
        tr = {7: (4, (0.495, 0.5, 0.5)), 8: (2, (0.3, 0.5, 0.5)), 9: (1, (0.9, 0.5, 0.5))}
        w.check(0, 0.0)
        w.call(0, 0, t0, tr, clean, post_grids=t0)        # a rebuild call, no output decision after it
        w.check(1, 0.1)
        dumps = {0: dump([7, 8, 9], [False] * 3), 1: dump([7, 8, 9], [False] * 3, time=0.1)}
        self.assertTrue(any("output-phase" in x for x in LR.common(w.parsed(), dumps)[2]))

    def test_a_bad_table_fails(self):
        def overlap(L):
            for r in L:
                L[r] = [x.replace(f"GRID 1 1 1 1 -1 {(0.5).hex()}", f"GRID 1 1 1 1 -1 {(0.45).hex()}") for x in L[r]]
        self.assertTrue(any("overlap" in x for x in self.broken(overlap)))


def _recount(lines):
    out, n = [], 0
    for x in lines:
        if x.startswith("CHECK "):
            f = x.split()
            f[-1] = str(n)
            out.append(" ".join(f))
            n = 0
        else:
            out.append(x)
            n += 1
    return out


class GhostSource(unittest.TestCase):
    def runs(self, **kw):
        a, da = ghost_run(**kw)
        return {2: (a.parsed(), da)}

    def test_the_witnessed_discordance_passes(self):
        r = LR.ghost_source(self.runs(), ranks=(2,))
        self.assertTrue(r["verdict"], r["problems"])
        self.assertEqual(r["per_ranks"][2]["witnesses"], 1)
        self.assertEqual(r["per_ranks"][2]["remote"], 1)

    def test_a_clean_ghost_cell_is_not_a_witness(self):
        r = LR.ghost_source(self.runs(ghost_pair=(0.0, 1.0)), ranks=(2,))
        self.assertFalse(r["verdict"])
        self.assertTrue(any("not tested" in x for x in r["problems"]))

    def test_a_flag_that_followed_the_ghost_cell_fails(self):
        w, dumps = ghost_run()
        dumps[1]["flag"][0] = True
        r = LR.ghost_source({2: (w.parsed(), dumps)}, ranks=(2,))
        self.assertFalse(r["verdict"])

    def test_a_discordance_at_another_interface_is_not_the_witness(self):
        # the same decision with the tracer's own grid starting elsewhere than the seam
        w, dumps = ghost_run()
        r = LR.ghost_source({2: (w.parsed(), dumps)}, ranks=(2,), seam=0.25)
        self.assertFalse(r["verdict"])
        self.assertTrue(any("not tested" in x for x in r["problems"]), r["problems"])

    def test_a_wrong_ghost_index_fails(self):
        w, dumps = ghost_run()
        w.lines[1] = [(" ".join(x.split()[:16] + ["-2"] + x.split()[17:]) if x.startswith("DECIDE 1 7 ") else x)
                      for x in w.lines[1]]               # gi: the second ghost cell, not the first
        r = LR.ghost_source({2: (w.parsed(), dumps)}, ranks=(2,))
        self.assertFalse(r["verdict"])
        self.assertTrue(any("allocated ghost cell" in x for x in r["problems"]), r["problems"])

    def test_a_ghost_pair_from_an_active_cell_fails(self):
        w, dumps = ghost_run()
        # tracer 8 is held by its own grid: claim a ghost read for it
        w.lines[0] = [(" ".join(x.split()[:13] + [(0.5).hex(), (1.0).hex(), "1", "0", "0", "0"] + x.split()[19:])
                       if x.startswith("DECIDE 1 8 ") else x) for x in w.lines[0]]
        r = LR.ghost_source({2: (w.parsed(), dumps)}, ranks=(2,))
        self.assertFalse(r["verdict"])

    def test_a_missing_rank_count_fails(self):
        a, da = ghost_run()
        self.assertFalse(LR.ghost_source({2: (a.parsed(), da)})["verdict"])


# -- HS-21: a root tile pushes tracers past x = 1 into the left tile's child, removed at that rebuild

def seam_tables(n):
    if n == 1:
        roots = [G(0, 0, 0, -1, (0, 0, 0), (1, 1, 1), 1 / 16)]
    else:
        roots = [G(0, 0, 0, -1, (0, 0, 0), (0.5, 1, 1), 1 / 16), G(1, 0, 1, -1, (0.5, 0, 0), (1, 1, 1), 1 / 16)]
    child = G(len(roots), 1, 0, 0, (0, 0, 0), (0.125, 1, 1), 1 / 32)
    return roots, roots + [child]


CHILD = {"level": 1, "left": (0.0, 0.0, 0.0), "right": (0.125, 1.0, 1.0)}


def seam_cell(g, idx):
    # the colour box x in [0, 0.03125), y in [0, 0.53125) on the child
    if g["level"] == 1:
        y0 = idx[1] * g["dx"]
        return (1.0 if idx[0] == 0 and y0 < 0.53125 else 0.0), 1.0
    return 0.0, 1.0


def seam_run(n, crossings=True, parent_pair=(0.5, 1.0)):
    """Cycle 0: the child made by the first rebuild; cycle 1: tracers cross x = 1 and the
    child is removed by that cycle's level-0 rebuild; cycle 2: after it. Each cycle ends with
    the output decision and a dump."""
    roots, full = seam_tables(n)
    w = Writer(n)
    own = len(roots) - 1                     # the right tile (or the one root grid)
    before = {1: (own, (0.99, 0.25, 0.5)), 2: (own, (0.99, 0.546875, 0.5)), 3: (own, (0.7, 0.5, 0.5))}
    raw = {1: (1.004, 0.25, 0.5), 2: (1.004, 0.546875, 0.5)}
    after_pos = {i: (x - 1.0, y, z) for i, (x, y, z) in raw.items()}
    pp = lambda i: parent_pair if n == 1 else (float("nan"),) * 2
    w.call(0, 0, roots, before, seam_cell, post_grids=full)              # the initial rebuild makes the child
    w.call(0, 0, full, before, seam_cell)
    w.check(0, 0.0)
    if crossings:
        cross = {1: (own, raw[1]), 2: (own, raw[2]), 3: (own, (0.7, 0.5, 0.5))}
        posts = [(i, after_pos[i], 0, 0) for i in (1, 2)]
        moved = {1: (0, after_pos[1]), 2: (0, after_pos[2]), 3: (own, (0.7, 0.5, 0.5))}
    else:
        cross, posts, moved = before, None, before
    w.call(0, 0, full, before, seam_cell, post_grids=full)                # cycle 0's rebuild keeps it
    w.call(0, 0, full, before, seam_cell)
    w.check(1, 0.01)
    w.call(0, 1, full, cross, seam_cell, parent=pp, ghost=lambda i: parent_pair, post_grids=roots, posts=posts)
    w.call(0, 1, roots, moved, seam_cell)
    w.check(2, 0.02)
    dumps = {0: dump([1, 2, 3], [False] * 3), 1: dump([1, 2, 3], [False] * 3, time=0.01),
             2: dump([1, 2, 3], [crossings, False, False], time=0.02)}
    return w, dumps


class Seam(unittest.TestCase):
    def runs(self, **kw):
        out = {}
        for n in (1, 2):
            w, d = seam_run(n, **kw)
            out[n] = (w.parsed(), d)
        return out

    def judge(self, w1=None, w2=None):
        runs = {}
        for n, w in ((1, w1), (2, w2)):
            ww, d = seam_run(n)
            runs[n] = ((w or ww).parsed(), d)
        return LR.removed_child_seam(runs, CHILD, ranks=(1, 2))

    def test_crossings_decided_on_the_child_before_its_removal_pass(self):
        r = LR.removed_child_seam(self.runs(), CHILD, ranks=(1, 2))
        self.assertTrue(r["verdict"], r["problems"])
        self.assertEqual(r["per_ranks"][1]["queries"], 0)
        self.assertGreater(r["per_ranks"][2]["queries"], 0)
        self.assertEqual(r["per_ranks"][2]["removal_cycle"], 1)
        self.assertEqual(r["per_ranks"][2]["root_times"][0], (0, 0.0))

    def test_a_removal_without_crossings_is_not_tested(self):
        r = LR.removed_child_seam(self.runs(crossings=False), CHILD, ranks=(1, 2))
        self.assertFalse(r["verdict"])
        self.assertTrue(any("not tested" in x for x in r["problems"]), r["problems"])

    def test_a_child_removed_at_another_rebuild_fails(self):
        w, _ = seam_run(1)
        for r in w.lines:                       # cycle 0's rebuild (call 3) now drops the child
            w.lines[r] = _recount([x for x in w.lines[r] if not (x.startswith("POSTGRID 3 1 1 "))])
        r = self.judge(w1=w)
        self.assertFalse(r["verdict"])
        self.assertTrue(any("calls remove the child" in x for x in r["problems"]), r["problems"])

    def test_an_omitted_prior_postgrid_fails(self):
        w, _ = seam_run(1)
        for r in w.lines:
            w.lines[r] = _recount([x for x in w.lines[r] if not x.startswith("POSTGRID 3 ")])
        r = self.judge(w1=w)
        self.assertFalse(r["verdict"])
        self.assertTrue(any("without its POSTGRID" in x for x in r["problems"]), r["problems"])

    def test_a_duplicate_post_fails(self):
        w, _ = seam_run(2)
        k = next(n for n, x in enumerate(w.lines[0]) if x.startswith("POST 5 1 "))
        w.lines[0].insert(k, w.lines[0][k])
        w.lines[0] = _recount(w.lines[0])
        r = self.judge(w2=w)
        self.assertTrue(any("two POST lines" in x for x in r["problems"]), r["problems"])

    def test_a_post_that_alters_only_its_rank_fails(self):
        w, _ = seam_run(2)
        w.lines[0] = [(" ".join(x.split()[:7] + ["1"] + x.split()[8:]) if x.startswith("POST 5 1 ") else x)
                      for x in w.lines[0]]
        r = self.judge(w2=w)
        self.assertFalse(r["verdict"])
        self.assertTrue(any("not the finest rebuilt grid" in x for x in r["problems"]), r["problems"])

    def test_a_wrong_post_position_fails(self):
        w, _ = seam_run(2)
        w.lines[0] = [(x.replace((1.004 - 1.0).hex(), (0.004).hex()) if x.startswith("POST 5 1 ") else x)
                      for x in w.lines[0]]
        r = self.judge(w2=w)
        self.assertFalse(r["verdict"])
        self.assertTrue(any("after the transfer" in x for x in r["problems"]), r["problems"])

    def test_a_clean_parent_gives_no_discordant_witness(self):
        r = LR.removed_child_seam(self.runs(parent_pair=(0.0, 1.0)), CHILD, ranks=(1, 2))
        self.assertFalse(r["verdict"])


# -- HS-22: tracers at exactly x = 1, decided across the seam on the left child

def face_run(n, stored=1.0, extra_placed=False, tile=None, stored_on=None):
    roots, full = seam_tables(n)
    own = len(roots) - 1
    w = Writer(n)
    pos = [(1.0, 0.25, 0.5), (1.0, 0.75, 0.5)]
    for i, p in zip((11, 12), pos):
        w.placed(i, p, roots[own]["rank"], roots[tile if tile is not None else own])
    if extra_placed:
        w.placed(13, (1.0, 0.5, 0.5), roots[own]["rank"], roots[own])
    w.check(0, 0.0)
    for s in (1, 2):
        w.call(0, s - 1, full, {11: (own, pos[0]), 12: (own, pos[1])}, seam_cell)
        w.check(s, 0.01 * s)
    d0 = dump([11, 12], [False, False], [pos[0], pos[1]])
    # the cycle-0 dump's stored owners: grid ids as the dump numbers them, one per table grid
    gid = roots[own]["idx"] + 1 if stored_on is None else stored_on + 1
    d0.update(stored_grid=[gid, roots[own]["idx"] + 1], stored_task=[roots[own]["rank"]] * 2,
              grids=[{"id": g["idx"] + 1, "level": g["level"], "left": g["left"], "right": g["right"],
                      "task": g["rank"]} for g in full])
    later = dump([11, 12], [True, False], [(stored, 0.25, 0.5), pos[1]], time=0.01)
    return w, {0: d0, 1: later, 2: dict(copy.deepcopy(later), time=0.02)}, pos


class RightFace(unittest.TestCase):
    def test_right_face_tracers_pass(self):
        runs = {}
        for n in (1, 2):
            w, d, pos = face_run(n)
            runs[n] = (w.parsed(), d)
        r = LR.right_face(runs, pos, (True, False), ranks=(1, 2))
        self.assertTrue(r["verdict"], r["problems"])

    def test_a_moved_stored_position_fails(self):
        w, d, pos = face_run(1, stored=float(np.nextafter(1.0, 0.0)))
        r = LR.right_face({1: (w.parsed(), d)}, pos, (True, False), ranks=(1,))
        self.assertFalse(r["verdict"])
        self.assertTrue(any("stored at" in x for x in r["problems"]), r["problems"])

    def test_an_extra_placed_tracer_fails(self):
        w, d, pos = face_run(1, extra_placed=True)
        r = LR.right_face({1: (w.parsed(), d)}, pos, (True, False), ranks=(1,))
        self.assertFalse(r["verdict"])

    def test_a_tracer_put_on_another_tile_of_the_same_rank_fails(self):
        # two root tiles on rank 0: the PLACED line names the left one, the transfer gives the right
        roots = [G(0, 0, 0, -1, (0, 0, 0), (0.5, 1, 1), 1 / 16), G(1, 0, 0, -1, (0.5, 0, 0), (1, 1, 1), 1 / 16)]
        child = G(2, 1, 0, 0, (0, 0, 0), (0.125, 1, 1), 1 / 32)
        full = roots + [child]
        w = Writer(1)
        pos = [(1.0, 0.25, 0.5), (1.0, 0.75, 0.5)]
        w.placed(11, pos[0], 0, roots[0])                  # the wrong tile, same rank and position
        w.placed(12, pos[1], 0, roots[1])
        w.check(0, 0.0)
        for s in (1, 2):
            w.call(0, s - 1, full, {11: (1, pos[0]), 12: (1, pos[1])}, seam_cell)
            w.check(s, 0.01 * s)
        d0 = dump([11, 12], [False, False], pos)
        d0.update(stored_grid=[2, 2], stored_task=[0, 0],
                  grids=[{"id": g["idx"] + 1, "level": g["level"], "left": g["left"], "right": g["right"],
                          "task": 0} for g in full])
        later = dump([11, 12], [True, False], pos, time=0.01)
        r = LR.right_face({1: (w.parsed(), {0: d0, 1: later, 2: dict(later, time=0.02)})}, pos, (True, False),
                          ranks=(1,))
        self.assertFalse(r["verdict"])
        self.assertTrue(any("the transfer gives" in x for x in r["problems"]), r["problems"])

    def test_a_tracer_stored_on_another_grid_in_the_first_dump_fails(self):
        w, d, pos = face_run(2, stored_on=0)
        r = LR.right_face({2: (w.parsed(), d)}, pos, (True, False), ranks=(2,))
        self.assertFalse(r["verdict"])
        self.assertTrue(any("not on its tile" in x for x in r["problems"]), r["problems"])

    def test_the_wrong_expected_verdict_fails(self):
        w, d, pos = face_run(1)
        r = LR.right_face({1: (w.parsed(), d)}, pos, (False, False), ranks=(1,))
        self.assertFalse(r["verdict"])


class StrictDumpRoute(unittest.TestCase):
    """HS-20 to HS-22's dumps from OutputLog through the collector and the stage's own route,
    with two logged files at one cycle."""

    def test_two_logged_dumps_at_one_cycle_reach_the_check(self):
        from experiments.stg04_3d.t1 import collect, stages, run as runmod
        w, dumps = Common().flagset_run()
        with tempfile.TemporaryDirectory() as tmp:
            run = os.path.join(tmp, "runs", "tracer_right_face", "diag-r2")
            os.makedirs(run)
            rows = [("DD0000/DD0000", 0, 0.0), ("DD0001/DD0001", 1, 0.1), ("RD0000/RD0000", 1, 0.1),
                    ("DD0002/DD0002", 2, 0.2)]
            for rel, _, _ in rows:
                os.makedirs(os.path.join(run, os.path.dirname(rel)), exist_ok=True)
                open(os.path.join(run, rel), "w").close()
            with open(os.path.join(run, "OutputLog"), "w") as f:
                for rel, c, t in rows:
                    f.write(f"DATASET WRITTEN {rel} {c} {t!r} 0\n")
            self.assertEqual(len(collect.dump_paths(run)), 3)          # the usual route merges cycle 1
            self.assertEqual(len(collect.strict_dump_paths(run)), 4)
            by_path = {os.path.normpath(os.path.join(run, rel)): c for rel, c, _ in rows}
            real_read, real_out = collect.read_dump, runmod.OUT

            def fake_read(p, diag=False):
                c = by_path[p]
                d = dumps[c]
                return {"path": p, "cycle": c, "time": d["time"], "grids": [],
                        "tracers": {k: d[k] for k in ("id", "flag", "pos")}}
            collect.read_dump, runmod.OUT = fake_read, tmp
            try:
                got = stages.leaf_dumps(stages.strict_dumps_of("tracer_right_face", "diag", 2))
            finally:
                collect.read_dump, runmod.OUT = real_read, real_out
        self.assertEqual([x["cycle"] for x in got], [0, 1, 1, 2])
        p = LR.common(w.parsed(), got)[2]
        self.assertTrue(any("two dumps read at cycle 1" in x for x in p), p)

    def test_a_row_listed_twice_fails(self):
        from experiments.stg04_3d.t1 import collect
        with tempfile.TemporaryDirectory() as run:
            os.makedirs(os.path.join(run, "DD0000"))
            open(os.path.join(run, "DD0000", "DD0000"), "w").close()
            with open(os.path.join(run, "OutputLog"), "w") as f:
                f.write("DATASET WRITTEN DD0000/DD0000 0 0.0 0\n" * 2)
            with self.assertRaises(ValueError):
                collect.strict_dump_paths(run)


class IDBounds(unittest.TestCase):
    """The diagnostic diff's ID and particle-count checks, extracted from the diff, compiled and
    run on their boundaries (skipped where no C++ compiler is installed)."""

    def test_boundaries(self):
        import re
        import shutil
        import subprocess
        cxx = shutil.which("g++") or shutil.which("c++")
        if cxx is None:
            self.skipTest("no C++ compiler here")
        here = os.path.dirname(os.path.dirname(os.path.abspath(LR.__file__)))
        with open(os.path.join(here, "enzo-patch", "stg04-t1-diagnostics.diff")) as f:
            added = "\n".join(l[1:] for l in f.read().splitlines() if l.startswith("+") and not l.startswith("+++"))
        body = re.search(r"/\* T1-ID-BEGIN \*/(.*?)/\* T1-ID-END \*/", added, re.S).group(1)
        main = r"""
#include <stdio.h>
#include <limits.h>
int main() {
  long long two53 = 9007199254740992LL, i32 = 2147483647LL, next = -7;
  printf("%d %d %d %d %d\n", T1LeafIDFits(two53), T1LeafIDFits(two53 + 1), T1LeafIDFits(-two53),
         T1LeafIDFits(LLONG_MAX), T1LeafIDFits(LLONG_MIN));
  /* 64-bit PINT: IDs up to 2^53, counter up to LLONG_MAX */
  int a = T1LeafNextIDs(two53 - 2, 0, 2, two53, LLONG_MAX, &next); printf("%d %lld ", a, next);
  a = T1LeafNextIDs(two53 - 1, 0, 2, two53, LLONG_MAX, &next); printf("%d\n", a);
  a = T1LeafNextIDs(LLONG_MAX, 0, 2, two53, LLONG_MAX, &next); printf("%d\n", a);
  /* 32-bit PINT: the last valid counter, next + count = 2^31 - 1, then one past it */
  next = -7;
  a = T1LeafNextIDs(2147483644LL, 0, 2, i32, i32, &next); printf("%d %lld ", a, next);
  next = -7;
  a = T1LeafNextIDs(2147483645LL, 0, 2, i32, i32, &next); printf("%d %lld ", a, next);
  a = T1LeafNextIDs(-1, 2147483645LL, 2, i32, i32, &next); printf("%d %lld ", a, next);
  next = -7;
  a = T1LeafNextIDs(-1, 2147483646LL, 2, i32, i32, &next); printf("%d %lld\n", a, next);
  /* the particle count rules the first ID when it is larger; extremes refused */
  a = T1LeafNextIDs(-1, 5, 2, two53, LLONG_MAX, &next); printf("%d %lld ", a, next);
  a = T1LeafNextIDs(-1, LLONG_MAX, 2, two53, LLONG_MAX, &next); printf("%d\n", a);
  return 0;
}
"""
        with tempfile.TemporaryDirectory() as d:
            src, exe = os.path.join(d, "ids.cc"), os.path.join(d, "ids")
            with open(src, "w") as f:
                f.write(body + main)
            subprocess.run([cxx, "-O2", "-Wall", "-o", exe, src], check=True, capture_output=True)
            out = subprocess.run([exe], check=True, capture_output=True, text=True).stdout.split("\n")
        self.assertEqual(out[0], "1 0 1 0 0")                       # 2^53 fits; 2^53 + 1 and the extremes do not
        self.assertEqual(out[1], f"1 {2**53 - 1} 0")                 # last ID exactly 2^53 allowed; 2^53 + 1 refused
        self.assertEqual(out[2], "0")                                # a top of LLONG_MAX refused, no overflow
        # 32-bit: IDs 2^31 - 3 and 2^31 - 2, count 2^31 - 1 (the last valid counter); one past
        # it refused with next left unchanged (nothing placed); the same through the particle count
        self.assertEqual(out[3], f"1 {2**31 - 3} 0 -7 1 {2**31 - 3} 0 -7")
        self.assertEqual(out[4], "1 5 0")


class NativeWriter(unittest.TestCase):
    """The diagnostic diff's record writer against this reader: every line kind it writes,
    with the field count the reader expects, and glibc's %a output parsed exactly."""

    def writer_lines(self):
        import re
        here = os.path.dirname(os.path.dirname(os.path.abspath(LR.__file__)))
        with open(os.path.join(here, "enzo-patch", "stg04-t1-diagnostics.diff")) as f:
            added = "\n".join(l[1:] for l in f.read().splitlines() if l.startswith("+") and not l.startswith("+++"))
        # each T1LeafWrite call's format: the C string pieces up to the first argument
        out = {}
        for m in re.finditer(r'T1LeafWrite\(((?:"(?:[^"\\]|\\.)*"|\s|[A-Z]+SYM)+)', added):
            parts = re.findall(r'"((?:[^"\\]|\\.)*)"|([A-Z]+SYM)', m.group(1))
            fmt = "".join(s if not sym else "d" for s, sym in parts)   # ISYM, PISYM: an integer
            kind = fmt.split()[0]
            out.setdefault(kind, set()).add(fmt)
        return out

    def test_every_line_kind_has_the_reader_s_fields(self):
        import re
        lines = self.writer_lines()
        kinds = set(lines) | {"GRID"}
        self.assertTrue({"CALL", "ROSTER", "DECIDE", "ANSWER", "WAIT", "FLAGSET", "COVER", "POST", "PLACED",
                         "CHECK"} <= kinds, lines.keys())
        for kind, fmts in lines.items():
            if kind == "%s":                    # GRID and POSTGRID share one format
                kind = "GRID"
            for fmt in fmts:
                fields = fmt.replace("\\n", "").split()[1:]
                self.assertEqual(len(fields), len(LR.FIELDS[kind]), (kind, fmt))
                for name, f in zip(LR.FIELDS[kind], fields):
                    if name in LR.INTS:
                        self.assertTrue(f == "%d" or f.isdigit(), (kind, name, fmt))
                    elif name in LR.STRS:
                        self.assertEqual(f, "%s", (kind, name))
                    else:
                        self.assertIn(f, ("%a", "nan"), (kind, name, fmt))

    def test_glibc_hex_floats_parse_exactly(self):
        for text, x in (("0x1p+0", 1.0), ("0x0p+0", 0.0), ("-0x0p+0", -0.0), ("0x1.999999999999ap-4", 0.1),
                        ("-0x1.8p+1", -3.0), ("0x1p-1074", 5e-324), ("0x1.fffffffffffffp+1023", 1.7976931348623157e308)):
            self.assertEqual(LR._value("x", text), x)
        for bad in ("-nan", "inf", "0X1P+0", "1.0"):
            with self.assertRaises(LR.RecordError):
                LR._value("x", bad)


if __name__ == "__main__":
    unittest.main()
