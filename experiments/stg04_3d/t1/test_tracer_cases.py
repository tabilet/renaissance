"""Step 6's judges (evaluate.tracer_leaf_static, tracer_leaf_moving) on synthetic dumps with the
compiled cases' hierarchy: a 16^3 root, level 1 on [0.25, 0.75)^3, level 2 on [0.375, 0.5) x
[0.375, 0.625)^2, and the phi box [lo, hi) in x by cell centre. The expected flags are worked
out here by region and cell centre, separately from the judge's own leaf lookup."""
import unittest

import numpy as np

from experiments.stg04_3d.t1 import collect, evaluate as E

PHI_C = 1e-3
REGIONS = [((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), 1 / 16),
           ((0.25, 0.25, 0.25), (0.75, 0.75, 0.75), 1 / 32),
           ((0.375, 0.375, 0.375), (0.5, 0.625, 0.625), 1 / 64)]


def hierarchy(lo, hi, rho=1.3, tasks=(0, 0, 0)):
    grids = []
    for level, (left, right, dx) in enumerate(REGIONS):
        left, right = np.array(left), np.array(right)
        n = tuple(int(round(w)) for w in (right - left) / dx)
        cx = left[0] + (np.arange(n[0]) + 0.5) * dx
        inbox = ((cx >= lo) & (cx < hi)).astype(float)[:, None, None] * np.ones(n)
        leaf = np.ones(n, bool)
        if level + 1 < len(REGIONS):
            cl, cr, _ = REGIONS[level + 1]
            c = [left[d] + (np.arange(n[d]) + 0.5) * dx for d in range(3)]
            X, Y, Z = np.meshgrid(*c, indexing="ij")
            leaf = ~((X >= cl[0]) & (X < cr[0]) & (Y >= cl[1]) & (Y < cr[1]) & (Z >= cl[2])
                     & (Z < cr[2]))
        grids.append({"id": level + 1, "level": level, "task": tasks[level], "left": left,
                      "right": right,
                      "dx": np.full(3, dx), "leaf": leaf,
                      "fields": {"Density": np.full(n, rho), "Floor_Colour": rho * inbox}})
    return grids


def expected(pos, lo, hi, level=None):
    """By hand: the finest region holding each tracer, and its cell centre's x against [lo, hi)."""
    out = np.zeros(len(pos), bool)
    for lev, (left, right, dx) in enumerate(REGIONS):
        if level is not None and lev != level:
            continue
        inside = np.all((pos >= left) & (pos < right), axis=1)
        cx = (np.floor(pos[inside, 0] / dx) + 0.5) * dx
        out[inside] = (cx >= lo) & (cx < hi)
    return out


def lattice(spacing=1 / 32, offset=0.25):
    a = (np.arange(int(1 / spacing)) + offset) * spacing
    X, Y, Z = np.meshgrid(a, a, a, indexing="ij")
    return np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)


def dump(grids, pos, flag, cycle, time, stored=None):
    """stored: the grid ids the particles are stored on (default: their leaf grids)."""
    gid, cell = collect.tracer_cells(grids, pos)
    sg = gid.copy() if stored is None else np.asarray(stored)
    task = {g["id"]: g.get("task", -1) for g in grids}
    st = np.array([task.get(int(i), -1) for i in sg])
    return {"cycle": cycle, "time": time, "grids": grids,
            "tracers": {"id": np.arange(len(pos), dtype=np.int64), "pos": pos,
                        "flag": np.asarray(flag, bool), "grid": gid, "cell": cell,
                        "stored_grid": sg, "stored_task": st}}


class Static(unittest.TestCase):
    def setUp(self):
        self.pos = lattice()
        self.g = hierarchy(0.41, 0.6)
        self.flag = expected(self.pos, 0.41, 0.6)
        self.d0 = dump(self.g, self.pos, np.zeros(len(self.pos)), 0, 0.0)   # not judged

    def test_exact_flags_pass_and_the_case_tests_every_level(self):
        r = E.tracer_leaf_static([self.d0, dump(self.g, self.pos, self.flag, 4, 0.0625),
                                  dump(self.g, self.pos, self.flag, 9, 0.125)], PHI_C)
        self.assertTrue(r["verdict"], r)
        last = r["samples"][-1]
        self.assertEqual(sorted(last["levels"]), [0, 1, 2])
        self.assertGreater(last["root_in_leaf_out"], 0)

    def test_decisions_from_the_covered_root_cell_fail(self):
        root = expected(self.pos, 0.41, 0.6, level=0)
        r = E.tracer_leaf_static([self.d0, dump(self.g, self.pos, root, 4, 0.0625)], PHI_C)
        self.assertFalse(r["verdict"])
        self.assertTrue(r["wrongly_flagged"] and r["missed"])

    def test_one_missed_or_one_extra_flag_fails(self):
        for i in (int(np.argmax(self.flag)), int(np.argmin(self.flag))):
            f = self.flag.copy()
            f[i] = ~f[i]
            r = E.tracer_leaf_static([self.d0, dump(self.g, self.pos, f, 4, 0.0625)], PHI_C)
            self.assertFalse(r["verdict"])
            self.assertEqual(r["n_bad"], 1)

    def test_a_box_that_tests_nothing_fails(self):
        g = hierarchy(0.0, 0.25)        # only the root decides, and its edges are dyadic
        f = expected(self.pos, 0.0, 0.25)
        r = E.tracer_leaf_static([self.d0, dump(g, self.pos, f, 4, 0.0625)], PHI_C)
        self.assertFalse(r["verdict"])
        self.assertIn("did not test", r["why"])

    def test_no_judged_dump_or_a_lost_tracer_fails(self):
        self.assertFalse(E.tracer_leaf_static([dump(self.g, self.pos, self.flag, 0, 0.0)],
                                              PHI_C)["verdict"])
        p = self.pos.copy()
        p[0] = (1.5, 0.5, 0.5)
        self.assertFalse(E.tracer_leaf_static([self.d0, dump(self.g, p, self.flag, 4, 0.1)],
                                              PHI_C)["verdict"])
        # no baseline, or a tracer missing against it
        self.assertFalse(E.tracer_leaf_static([dump(self.g, self.pos, self.flag, 4, 0.1)],
                                              PHI_C)["verdict"])
        short = dump(self.g, self.pos[1:], self.flag[1:], 4, 0.1)
        r = E.tracer_leaf_static([self.d0, short], PHI_C)
        self.assertIn("missing", r["why"])


def moving_run(times=(0.0, 0.0625, 0.125, 0.1875), spread=0.02, ranks=1, speed=1.0):
    """Tracers and the box carried along x at velocity 1, the box widening each sample as
    the front diffuses; flags sticky over what each sample's leaf cells pass."""
    pos0 = lattice()
    flag = np.zeros(len(pos0), bool)
    out = []
    for k, t in enumerate(times):
        lo, hi = 0.41 + t, 0.6 + t + spread * k
        pos = pos0.copy()
        pos[:, 0] = (pos[:, 0] + speed * t) % 1.0
        g = hierarchy(lo, hi, tasks=(0, 0, 0) if ranks == 1 else (0, 1, 2 % ranks))
        if k:
            flag = flag | expected(pos, lo, hi)
        out.append(dump(g, pos, flag.copy(), 3 * k, t))
    return out


class Moving(unittest.TestCase):
    def setUp(self):
        self.run = moving_run()

    def test_passes_on_every_rank_count(self):
        r = E.tracer_leaf_moving({1: self.run, 2: moving_run(ranks=2), 8: moving_run(ranks=8)},
                                 PHI_C, end={"end_time": 0.1875})
        self.assertTrue(r["verdict"], r)
        v = r["per_ranks"][8]
        self.assertGreater(v["new_after_first"], 0)
        self.assertGreater(v["crossed_with_new_rank"], 0)
        self.assertAlmostEqual(v["mean_path"], v["expected_path"], places=12)

    def test_stationary_tracers_fail(self):
        # flags set and boxes moved as before, but the tracers never move
        r = E.tracer_leaf_moving({1: moving_run(speed=0.0)}, PHI_C)
        self.assertFalse(r["verdict"])

    def test_a_missing_tracer_fails(self):
        run = moving_run()
        tr = run[2]["tracers"]
        for k in ("id", "pos", "flag", "grid", "cell"):
            tr[k] = tr[k][1:]
        r = E.tracer_leaf_moving({1: run}, PHI_C)
        self.assertIn("missing", r["why"])

    def test_more_ranks_need_a_measured_rank_change(self):
        run = moving_run(ranks=8)
        for d in run:
            for g in d["grids"]:
                g["task"] = 0                    # everything stayed on one rank
            d["tracers"]["stored_task"] = np.zeros_like(d["tracers"]["stored_task"])
        r = E.tracer_leaf_moving({8: run}, PHI_C)
        self.assertFalse(r["verdict"])
        self.assertIn("ranks", r["why"])

    def test_a_tracer_still_stored_on_its_old_grid_is_no_witness(self):
        # the same positions and flags, but every tracer stays stored where it began
        run = moving_run(ranks=8)
        first = run[0]["tracers"]["stored_grid"].copy()
        for d in run:
            tr = d["tracers"]
            tr["stored_grid"] = first.copy()
            task = {g["id"]: g["task"] for g in d["grids"]}
            tr["stored_task"] = np.array([task[int(i)] for i in first])
        r = E.tracer_leaf_moving({8: run}, PHI_C)
        self.assertFalse(r["verdict"])
        self.assertGreater(r["values"]["stored_off_leaf_max"], 0)

    def test_sample_times_must_agree_across_rank_counts(self):
        other = moving_run(ranks=2)
        other[2]["time"] += 1e-6
        r = E.tracer_leaf_moving({1: self.run, 2: other}, PHI_C)
        self.assertIn("different times", r["why"])

    def test_a_miss_fails(self):
        run = moving_run()
        aff, _, _ = E.leaf_affected(run[-1], PHI_C)
        i = int(np.argmax(aff))
        run[-1]["tracers"]["flag"][i] = False
        r = E.tracer_leaf_moving({1: run}, PHI_C)
        self.assertFalse(r["verdict"])
        self.assertIn(i, r["missed"])

    def test_a_lost_flag_fails(self):
        run = moving_run()
        i = int(np.argmax(run[1]["tracers"]["flag"]))
        self.assertTrue(run[1]["tracers"]["flag"][i])
        # at the last dump that tracer sits outside the box, unflagged: no miss, a lost flag
        run[-1]["tracers"]["pos"][i] = (0.05, 0.05, 0.05)
        run[-1]["tracers"]["flag"][i] = False
        r = E.tracer_leaf_moving({1: run}, PHI_C)
        self.assertFalse(r["verdict"])
        self.assertIn("lost", r["why"])

    def test_rank_counts_must_agree(self):
        other = moving_run(ranks=8)
        aff, _, _ = E.leaf_affected(other[-1], PHI_C)
        other[-1]["tracers"]["flag"][int(np.argmin(aff | other[-1]["tracers"]["flag"]))] = True
        r = E.tracer_leaf_moving({1: self.run, 8: other}, PHI_C)
        self.assertFalse(r["verdict"])
        r = E.tracer_leaf_moving({1: self.run, 2: moving_run(times=(0.0, 0.0625, 0.1, 0.1875),
                                                             ranks=2)}, PHI_C)
        self.assertFalse(r["verdict"])

    def test_a_failed_or_short_run_fails(self):
        self.assertFalse(E.tracer_leaf_moving({1: self.run, 2: moving_run(ranks=2)}, PHI_C,
                                              oks={1: True, 2: False})["verdict"])
        self.assertFalse(E.tracer_leaf_moving({1: self.run}, PHI_C,
                                              end={"end_time": 0.5})["verdict"])
        self.assertFalse(E.tracer_leaf_moving({1: self.run[:2]}, PHI_C)["verdict"])

    def test_no_new_flags_fails(self):
        run = moving_run()
        union = run[-1]["tracers"]["flag"].copy()
        for d in run[1:]:
            d["tracers"]["flag"] = union.copy()      # everything flagged from the first sample
        r = E.tracer_leaf_moving({1: run}, PHI_C)
        self.assertFalse(r["verdict"])
        self.assertIn("did not move", r["why"])


class Stored(unittest.TestCase):
    """collect.stored_owners on a fake yt dataset: each grid's own particle records."""

    class G:
        def __init__(self, gid, ids, types, fname):
            self.id, self.filename = gid, fname
            self.NumberOfParticles = len(ids)
            self._d = {"particle_index": np.asarray(ids), "particle_type": np.asarray(types)}

        def __getitem__(self, key):
            return type("Q", (), {"d": self._d[key[1]]})()

    def test_owners_from_the_grids_records(self):
        ds = type("D", (), {})()
        ds.index = type("I", (), {"grids": [
            self.G(1, [5, 2, 9], [3, 3, 1], "DD0001/DD0001.cpu0000"),
            self.G(2, [7, 3], [3, 3], "DD0001/DD0001.cpu0003"),
            self.G(3, [], [], "DD0001/DD0001.cpu0001")]})()
        grid, task = collect.stored_owners(ds, [2, 3, 5, 7, 8])
        self.assertEqual(grid.tolist(), [1, 2, 1, 2, -1])      # 9 is not a tracer; 8 is nowhere
        self.assertEqual(task.tolist(), [0, 3, 0, 3, -1])
        ds.index.grids.append(self.G(4, [5], [3], "DD0001/DD0001.cpu0002"))
        with self.assertRaises(ValueError):
            collect.stored_owners(ds, [2, 3, 5, 7])


if __name__ == "__main__":
    unittest.main()
