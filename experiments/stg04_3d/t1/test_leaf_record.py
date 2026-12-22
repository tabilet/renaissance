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

    def placed(self, i, pos, rank, level=0):
        self.put(rank, "PLACED", i, *(h(x) for x in pos), rank, level)

    def flagset(self, rank, i, grid, idx, colour=1.0, density=1.0):
        self.put(rank, "FLAGSET", self.seq, i, *(h(x) for x in grid["left"]), h(grid["dx"]), *idx,
                 h(colour), h(density))
        self.flags[i] = True

    def call(self, level, cycle, grids, tracers, cell, ghost=None, parent=None, post_grids=None,
             time=0.0, posts=None):
        self.seq += 1
        s = self.seq
        by = {g["idx"]: g for g in grids}
        for r in range(self.n):
            self.put(r, "CALL", s, level, cycle, h(time), self.n, 8, 8, 8, h(THR), *(h(x) for x in DOMAIN[0]),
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
            self.put(o["rank"], "DECIDE", s, i, own, *(h(x) for x in raw), *(h(x) for x in w), how, leaf,
                     int(lg["rank"] != o["rank"]), h(gc), h(gd), int(self.flags.get(i, False)))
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
        for i, pos, rank in posts or []:
            self.put(rank, "POST", s, i, *(h(x) for x in pos), int(self.flags.get(i, False)), rank)

    def parsed(self):
        return {r: LR.parse_lines(self.lines[r], r) for r in range(self.n)}


def dump(ids, flags, pos=None):
    return {"id": list(ids), "flag": list(flags), "pos": pos if pos is not None else [(0.5, 0.5, 0.5)] * len(ids)}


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
           ghost=lambda i: ghost_pair if i == 7 else (float("nan"), float("nan")))
    t0 = ghost_tables(0)
    w.call(0, 0, t0, {7: (4, tracer_raw), 8: (2, (0.3, 0.5, 0.5)), 9: (1, (0.9, 0.5, 0.5))}, clean)
    w.check(1, 0.1)
    return w, {0: dump([7, 8, 9], [False] * 3), 1: dump([7, 8, 9], [False] * 3)}


class Reader(unittest.TestCase):
    def test_hex_floats_round_trip_exactly(self):
        x = 0.1 + 0.2
        rec = LR.parse_lines([f"PLACED 5 {x.hex()} {(1.0).hex()} {(0.5).hex()} 0 0"], 0)[0]
        self.assertEqual(rec["x"], x)

    def test_malformed_lines_fail(self):
        for bad in ("PLACED 5 0x1p+0 0x1p+0 0 0", "PLACED 5 0.5 0x1p+0 0x1p+0 0 0", "PLACED x 0x1p+0 0x1p+0 0x1p+0 0 0",
                    "BOGUS 1", "PLACED 5 inf 0x1p+0 0x1p+0 0 0",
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
        p = self.broken(lambda L: L[0].append("PLACED 99 0x1p-1 0x1p-1 0x1p-1 0 0"))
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
        w.check(1, 0.1)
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

    def test_a_flagset_is_replayed(self):
        w = Writer(2)
        w.check(0, 0.0)
        t0 = ghost_tables(0)
        w.flagset(1, 9, t0[1], (6, 8, 8))
        w.call(0, 0, t0, {7: (4, (0.495, 0.5, 0.5)), 8: (2, (0.3, 0.5, 0.5)), 9: (1, (0.9, 0.5, 0.5))}, clean)
        w.check(1, 0.1)
        dumps = {0: dump([7, 8, 9], [False] * 3), 1: dump([7, 8, 9], [False, False, True])}
        self.assertEqual(LR.common(w.parsed(), dumps)[2], [])
        dumps[1]["flag"][2] = False
        self.assertTrue(LR.common(w.parsed(), dumps)[2])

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


def seam_run(n, remove_at=2, crossings=True, parent_pair=(0.5, 1.0)):
    roots, full = seam_tables(n)
    w = Writer(n)
    w.check(0, 0.0)
    own = len(roots) - 1                     # the right tile (or the one root grid)
    tr = {1: (own, (1.004, 0.25, 0.5)), 2: (own, (1.004, 0.546875, 0.5)), 3: (own, (0.7, 0.5, 0.5))}
    if not crossings:
        tr = {1: (own, (0.99, 0.25, 0.5)), 2: (own, (0.99, 0.546875, 0.5)), 3: (own, (0.7, 0.5, 0.5))}
    flags = {}
    for s in (1, 2, 3):
        post = roots if s == remove_at else full
        posts = None
        if s == remove_at and crossings:
            rank = 0
            posts = [(1, (1.004 - 1.0, 0.25, 0.5), rank), (2, (1.004 - 1.0, 0.546875, 0.5), rank)]
        tables = full if s <= remove_at else roots
        trs = tr if s == remove_at else {1: (own if s < remove_at or not crossings else 0, (0.99, 0.25, 0.5)),
                                        2: (own, (0.99, 0.546875, 0.5)), 3: (own, (0.7, 0.5, 0.5))}
        if s > remove_at and crossings:
            trs = {1: (0, (0.004, 0.25, 0.5)), 2: (0, (0.004, 0.546875, 0.5)), 3: (own, (0.7, 0.5, 0.5))}
        w.call(0, s - 1, tables, trs, seam_cell, parent=lambda i: parent_pair if n == 1 else (float("nan"),) * 2,
               ghost=lambda i: parent_pair, post_grids=post if s <= remove_at + 1 else roots, posts=posts)
        w.check(s, 0.01 * s)
        flags = dict(w.flags)
    dumps = {c: dump([1, 2, 3], [False] * 3) for c in range(0, 4)}
    for c in range(remove_at, 4):
        dumps[c] = dump([1, 2, 3], [True, False, False])
    return w, dumps


class Seam(unittest.TestCase):
    def runs(self, **kw):
        out = {}
        for n in (1, 2):
            w, d = seam_run(n, **kw)
            out[n] = (w.parsed(), d)
        return out

    def test_crossings_decided_on_the_child_before_its_removal_pass(self):
        r = LR.removed_child_seam(self.runs(), CHILD, ranks=(1, 2))
        self.assertTrue(r["verdict"], r["problems"])
        self.assertEqual(r["per_ranks"][1]["queries"], 0)
        self.assertGreater(r["per_ranks"][2]["queries"], 0)

    def test_a_removal_without_crossings_is_not_tested(self):
        r = LR.removed_child_seam(self.runs(crossings=False), CHILD, ranks=(1, 2))
        self.assertFalse(r["verdict"])
        self.assertTrue(any("not tested" in x or "POST" in x for x in r["problems"]), r["problems"])

    def test_a_child_removed_at_another_rebuild_fails(self):
        w, d = seam_run(1)
        L = w.lines
        # the child also vanishes after call 1: two removal calls, or one without the crossings
        for r in L:
            out, seen = [], False
            for x in L[r]:
                if x.startswith("POSTGRID 1 1 1 "):
                    continue
                out.append(x)
            L[r] = _recount(out)
        r = LR.removed_child_seam({1: (w.parsed(), d), 2: (seam_run(2)[0].parsed(), seam_run(2)[1])}, CHILD,
                                  ranks=(1, 2))
        self.assertFalse(r["verdict"])

    def test_a_wrong_post_position_fails(self):
        w, d = seam_run(2)
        L = w.lines
        L[0] = [(x.replace((1.004 - 1.0).hex(), (0.004).hex()) if x.startswith("POST 2 1 ") else x) for x in L[0]]
        r = LR.removed_child_seam({1: (seam_run(1)[0].parsed(), seam_run(1)[1]), 2: (w.parsed(), d)}, CHILD,
                                  ranks=(1, 2))
        self.assertFalse(r["verdict"])
        self.assertTrue(any("after the transfer" in x for x in r["problems"]), r["problems"])

    def test_a_clean_parent_gives_no_discordant_witness(self):
        r = LR.removed_child_seam(self.runs(parent_pair=(0.0, 1.0)), CHILD, ranks=(1, 2))
        self.assertFalse(r["verdict"])


# -- HS-22: tracers at exactly x = 1, decided across the seam on the left child

def face_run(n, stored=1.0, extra_placed=False):
    roots, full = seam_tables(n)
    own = len(roots) - 1
    w = Writer(n)
    pos = [(1.0, 0.25, 0.5), (1.0, 0.75, 0.5)]
    for i, p in zip((11, 12), pos):
        w.placed(i, p, own if n > 1 else 0)
    if extra_placed:
        w.placed(13, (1.0, 0.5, 0.5), 0)
    w.check(0, 0.0)
    for s in (1, 2):
        w.call(0, s - 1, full, {11: (own, pos[0]), 12: (own, pos[1])}, seam_cell)
        w.check(s, 0.01 * s)
    d0 = dump([11, 12], [False, False], [pos[0], pos[1]])
    later = dump([11, 12], [True, False], [(stored, 0.25, 0.5), pos[1]])
    return w, {0: d0, 1: later, 2: copy.deepcopy(later)}, pos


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

    def test_the_wrong_expected_verdict_fails(self):
        w, d, pos = face_run(1)
        r = LR.right_face({1: (w.parsed(), d)}, pos, (False, False), ranks=(1,))
        self.assertFalse(r["verdict"])


if __name__ == "__main__":
    unittest.main()
