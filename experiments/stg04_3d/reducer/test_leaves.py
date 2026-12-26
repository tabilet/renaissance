"""Test 1 of the Paper II collection specification (e6313cc) and Dots' review of 5a58605 item 3:
active AMR leaves in both paths and in the validator's native reading, on small synthetic
hierarchies. Synthetic: no native AMR dump is read here."""
import copy
import unittest
import warnings

import numpy as np

from experiments.stg04_3d.common.compare import compare
from experiments.stg04_3d.fixtures import analytic as A
from experiments.stg04_3d.fixtures.analytic import LAUNCH, PROVENANCE, RUN, RUN_BYTES, T1_BYTES
from experiments.stg04_3d.readers import floor as floor_mod
from experiments.stg04_3d.readers.hdf5 import Snapshot
from experiments.stg04_3d.reducer import aperture, leaves, pipeline
from experiments.stg04_3d.reference import amr, record
from experiments.stg04_3d.rebuild import validate as V

N, W0, ROOT_LEVEL = 4, 0.1, 5
BOX = N * W0
BG = {"nH": 1.0, "T": 1000.0, "xH2": 1e-6, "xe": 1e-4, "phi": 0.0}
PARENT = {"nH": 50.0, "T": 800.0, "xH2": 1e-6, "xe": 2e-4, "phi": 0.0}
CHILD = {"nH": 200.0, "T": 350.0, "xH2": 2e-4, "xe": 3e-4, "phi": 0.0}


def root(i, j, k):
    return (i * N + j) * N + k


class Builder:
    """A root grid of 4^3 cells (0.1 kpc, level 5) with refinements appended, Enzo-style."""

    def __init__(self, w0=W0):
        idx = np.indices((N,) * 3).reshape(3, -1).T
        self.w0 = w0
        self.cells = [dict(BG, pos=(ijk + 0.5) * w0, width=w0, level=ROOT_LEVEL) for ijk in idx]

    def set(self, c, state):
        self.cells[c].update(state)

    def refine(self, c, child_state=None):
        """Refine cell c into 8 children (appended); returns their indices in octant order."""
        p = self.cells[c]
        w = p["width"] / 2
        out = []
        for o in np.indices((2, 2, 2)).reshape(3, -1).T:
            st = {k: p[k] for k in BG}
            if child_state is not None:
                st.update(child_state)
            self.cells.append(dict(st, pos=p["pos"] - p["width"] / 4 + o * w, width=w, level=p["level"] + 1))
            out.append(len(self.cells) - 1)
        return out

    def snapshot(self, tracer_pos=(), cells=None):
        n = len(self.cells)
        g = {k: np.array([c[k] for c in self.cells], float) for k in ("nH", "T", "xH2", "xe", "phi", "width")}
        g["pos"] = np.array([c["pos"] for c in self.cells], float)
        g["level"] = np.array([c["level"] for c in self.cells], int)
        g["mass"] = g["nH"] * g["width"] ** 3 * 1e3
        g["vel"] = np.zeros((n, 3))
        g["potential"] = np.zeros(n)
        g["species"] = A.species(g["xH2"], g["xe"])
        tp = np.array(tracer_pos, float).reshape(-1, 3)
        cell = A.deepest_cell(tp, g) if cells is None else np.asarray(cells, int)
        tr = {"id": np.arange(len(tp)) + 10, "pos": tp, "flag": np.zeros(len(tp), int), "cell": cell,
              "mass": np.full(len(tp), 1.0)}
        dm = {"pos": np.array([[0.05, 0.05, 0.05]]), "vel": np.zeros((1, 3)), "mass": np.ones(1),
              "id": np.array([1]), "width": np.full(1, self.w0)}
        return Snapshot(20.0, 150.0, N * self.w0, dm, g, tr, (N,) * 3, run=RUN.identity())


def both(snap):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return (pipeline.reduce(snap, pipeline.Config(floor=PROVENANCE, run=RUN)),
                record.build(snap, PROVENANCE, RUN))


def tracer(rec, i=0):
    return rec[("tracer", 10 + i)]


def members(rec, kind):
    return sorted(sorted(v["members"]) for k, v in rec.items() if k[0] == kind and v["members"])


class ParentAndChild(unittest.TestCase):
    def build(self, parent, child):
        b = Builder()
        c = root(1, 1, 1)
        b.set(c, parent)
        kids = b.refine(c, child)
        t = b.cells[kids[5]]["pos"] + 0.01           # inside one child, off its centre
        return b, b.snapshot([t]), c, kids[5]

    def test_a_clean_child_gives_the_child_in_every_field_mask_and_membership(self):
        b, s, parent, kid = self.build(PARENT, CHILD)
        for name, rec in zip(("reducer", "reference"), both(s)):
            r = tracer(rec)
            self.assertEqual(r["cell"], kid, name)
            for f, v in CHILD.items():
                self.assertEqual(r[f], v, (name, f))
            self.assertEqual((r["e1"], r["label"], r["level"]), (True, True, ROOT_LEVEL + 1), name)
            self.assertEqual(r["leaf"], [1, 3, 2, 3], name)            # depth 1, its lattice index
            self.assertEqual(members(rec, "core"), [[10]], name)
            self.assertEqual(members(rec, "labelled"), [[10]], name)
            core = next(v for k, v in rec.items() if k[0] == "core")
            self.assertEqual(core["n_cells"], 8, name)                 # the children, not the parent
        red, ref = both(s)
        self.assertTrue(compare(red, ref, rtol=1e-9, atol=1e-12).agree)

    def test_reversed_states_give_no_mask(self):
        _, s, _, _ = self.build(CHILD, PARENT)                         # the parent would pass
        for name, rec in zip(("reducer", "reference"), both(s)):
            r = tracer(rec)
            self.assertEqual((r["e1"], r["label"], r["nH"]), (False, False, 50.0), name)
            self.assertFalse([k for k in rec if k[0] in ("core", "labelled")], name)

    def test_a_copied_parent_value_is_detected(self):
        b, s, parent, kid = self.build(PARENT, CHILD)
        bad = copy.deepcopy(s)
        bad.tracers["cell"] = np.array([parent])                       # the adapter names the parent
        red, ref = both(bad)
        self.assertEqual(tracer(red)["nH"], PARENT["nH"])               # the reducer reads it
        self.assertEqual(tracer(ref)["cell"], kid)                      # the reference walks to the child
        self.assertFalse(compare(red, ref).agree)
        # both paths copying the parent: the native reading from position still fails them,
        # though no mask total changes
        e = V.expectations([s], LAUNCH, T1_BYTES, RUN_BYTES, decisions=(), horizons=())[0]
        both_wrong = copy.deepcopy(both(s)[1])
        both_wrong[("tracer", 10)].update({"cell": parent, **{k: PARENT[k] for k in ("nH", "T", "xH2", "xe")}})
        probs = V.check_dump(both_wrong, e)
        self.assertTrue([p for c, p in probs if c == "P1" and "not the native leaf" in p], probs)
        self.assertFalse([p for c, p in probs if "mask" in p and "hold" in p])


class LevelsAndFaces(unittest.TestCase):
    def test_a_level_8_child_and_its_unrefined_neighbour(self):
        b = Builder()
        c = root(2, 2, 2)
        kids = b.refine(c)
        kid = b.refine(kids[0])[7]
        deep = b.refine(kid, CHILD)[0]                                  # level 8, depth 3
        t_deep = b.cells[deep]["pos"]
        t_nb = b.cells[root(2, 2, 1)]["pos"]                            # the unrefined neighbour
        s = b.snapshot([t_deep, t_nb])
        for name, rec in zip(("reducer", "reference"), both(s)):
            self.assertEqual((tracer(rec, 0)["cell"], tracer(rec, 0)["level"]), (deep, 8), name)
            self.assertEqual(tracer(rec, 0)["nH"], CHILD["nH"], name)
            self.assertEqual((tracer(rec, 1)["cell"], tracer(rec, 1)["level"]), (root(2, 2, 1), 5), name)
            self.assertEqual(tracer(rec, 1)["nH"], BG["nH"], name)

    def test_a_coarse_cell_joins_the_fine_cells_on_its_face(self):
        b = Builder()
        coarse = root(1, 1, 1)
        b.set(coarse, CHILD)
        kids = b.refine(root(2, 1, 1), BG)                              # the +x neighbour, refined
        face = [k for k in kids if b.cells[k]["pos"][0] < b.cells[root(2, 1, 1)]["pos"][0]]
        far = [k for k in kids if k not in face]
        for k in face:
            b.cells[k].update(CHILD)                                     # four children on the shared face
        b.cells[far[0]].update(CHILD)                                    # and one behind them
        s = b.snapshot([b.cells[coarse]["pos"], b.cells[face[2]]["pos"], b.cells[far[0]]["pos"]])
        for name, rec in zip(("reducer", "reference"), both(s)):
            self.assertEqual(members(rec, "core"), [[10, 11, 12]], name)
            core = next(v for k, v in rec.items() if k[0] == "core")
            self.assertEqual(core["n_cells"], 6, name)

    def test_an_edge_or_a_corner_alone_does_not_join(self):
        for other in (root(2, 2, 1), root(2, 2, 2)):                     # edge, then corner
            b = Builder()
            b.set(root(1, 1, 1), CHILD)
            b.set(other, CHILD)
            s = b.snapshot([b.cells[root(1, 1, 1)]["pos"], b.cells[other]["pos"]])
            for name, rec in zip(("reducer", "reference"), both(s)):
                self.assertEqual(members(rec, "core"), [[10], [11]], (name, other))
        # an edge between a coarse cell and a fine child alone does not join either
        b = Builder()
        b.set(root(1, 1, 1), CHILD)
        kids = b.refine(root(2, 2, 1), BG)
        corner_kid = min(kids, key=lambda k: b.cells[k]["pos"][0] + b.cells[k]["pos"][1])
        b.cells[corner_kid].update(CHILD)
        s = b.snapshot([b.cells[root(1, 1, 1)]["pos"], b.cells[corner_kid]["pos"]])
        for name, rec in zip(("reducer", "reference"), both(s)):
            self.assertEqual(members(rec, "core"), [[10], [11]], name)

    def test_the_periodic_seam_joins_coarse_and_fine(self):
        b = Builder()
        b.set(root(3, 1, 1), CHILD)                                      # at the +x box face
        kids = b.refine(root(0, 1, 1), BG)                               # across the seam, refined
        seam = [k for k in kids if b.cells[k]["pos"][0] < W0 / 2]
        b.cells[seam[0]].update(CHILD)
        t = [b.cells[root(3, 1, 1)]["pos"], b.cells[seam[0]]["pos"], b.cells[seam[0]]["pos"] + [BOX, 0, 0]]
        s = b.snapshot(t[:2])
        for name, rec in zip(("reducer", "reference"), both(s)):
            self.assertEqual(members(rec, "core"), [[10, 11]], name)
        # a tracer given just outside the box finds the same leaf through the seam
        s2 = b.snapshot([t[2] - [1e-6, 0, 0]], cells=[seam[0]])
        for name, rec in zip(("reducer", "reference"), both(s2)):
            self.assertEqual(tracer(rec)["cell"], seam[0], name)


class Sums(unittest.TestCase):
    def test_covered_parents_add_no_volume_or_mass(self):
        b = Builder()
        kids = b.refine(root(1, 1, 1), CHILD)
        b.refine(kids[0])
        s = b.snapshot([])
        g = s.gas
        for act in (leaves.Leaves(g, BOX, s.grid_shape).active, amr.Hierarchy(g, BOX, s.grid_shape).leaf,
                    V.native_leaves(s)):
            self.assertAlmostEqual(float((g["width"][act] ** 3).sum()), BOX ** 3, places=12)
        lv = leaves.Leaves(g, BOX, s.grid_shape)
        self.assertEqual(int((~lv.active).sum()), 2)
        np.testing.assert_array_equal(lv.active, amr.Hierarchy(g, BOX, s.grid_shape).leaf)
        np.testing.assert_array_equal(lv.active, V.native_leaves(s))

    def test_the_aperture_excludes_the_covered_parent(self):
        b = Builder()
        c = root(1, 1, 1)
        b.set(c, PARENT)
        b.refine(c, CHILD)
        s = b.snapshot([])
        red, ref = both(s)
        core = next(v for k, v in red.items() if k[0] == "core")
        want = float(s.gas["mass"][len(s.gas["mass"]) - 8:].sum())      # the eight children only
        self.assertAlmostEqual(core["mass"], want, places=12)
        lv = leaves.Leaves(s.gas, BOX, s.grid_shape)
        ga = pipeline._active_gas(s.gas, lv.active)
        centre = s.gas["pos"][c]
        q = aperture.record(dict(ga, pos=pipeline.around(ga["pos"], centre, BOX)), centre, 20.0, r_a=0.06,
                            phi_c=PROVENANCE.phi_c)
        inside = np.linalg.norm(pipeline.minimum_image(ga["pos"] - centre, BOX), axis=1) <= 0.06
        self.assertAlmostEqual(q["mass"], float(ga["mass"][inside].sum()), places=12)
        self.assertTrue(compare(red, ref, rtol=1e-9, atol=1e-12).agree)


class FaceOwnership(unittest.TestCase):
    """Dots' review of 859f9ee, item 1: one half-open rule in all three readings, on a dyadic
    fixture where face coordinates are exact."""

    def test_exact_faces_and_their_neighbouring_coordinates(self):
        b = Builder(w0=0.125)
        c = root(1, 1, 1)
        kids = b.refine(c)
        s = b.snapshot([])
        g, box = s.gas, N * 0.125
        lv, h = leaves.Leaves(g, box, s.grid_shape), amr.Hierarchy(g, box, s.grid_shape)
        act = V.native_leaves(s)
        face = 0.1875                                   # the interior x face between the children
        lower = np.nextafter(face, 0.0)
        for x, side in ((face, 1), (lower, 0), (np.nextafter(face, 1.0), 1), (0.125, 0),
                        (np.nextafter(0.125, 0.0), None)):
            p = np.array([x, 0.17, 0.17])
            got = {int(lv.leaf_of(p)[0]), int(h.find(p)), V.native_leaf_of(p, s, act)[0]}
            self.assertEqual(len(got), 1, (x, got))
            cell = got.pop()
            if side is None:
                self.assertEqual(cell, root(0, 1, 1))   # below the parent's own lower face
            else:
                self.assertIn(cell, kids)
                self.assertEqual(int(g["pos"][cell][0] > face), side, x)

    def test_duplicate_omitted_or_misordered_cells_are_refused(self):
        b = Builder()
        kids = b.refine(root(1, 1, 1))
        s = b.snapshot([])
        dup = copy.deepcopy(s)
        dup.gas["pos"][kids[1]] = dup.gas["pos"][kids[0]]            # eight entries, one octant twice
        omit = copy.deepcopy(s)
        keep = np.array([i for i in range(len(s.gas["mass"])) if i != kids[3]])
        for k, v in s.gas.items():
            omit.gas[k] = ({n: a[keep] for n, a in v.items()} if k == "species" else np.asarray(v)[keep])
        order = copy.deepcopy(s)
        order.gas["pos"][[2, 5]] = order.gas["pos"][[5, 2]]          # two root cells swapped
        for name, bad in (("duplicate", dup), ("omitted", omit), ("order", order)):
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    leaves.Leaves(bad.gas, BOX, s.grid_shape)
                with self.assertRaises(ValueError):
                    amr.Hierarchy(bad.gas, BOX, s.grid_shape)


class SavedGeometry(unittest.TestCase):
    """Dots' review of 859f9ee, item 2: the saved locator and every component, tracerless ones
    included, checked against the native reading, with both record copies wrong alike."""

    def setUp(self):
        b = Builder()
        b.set(root(1, 1, 1), CHILD)                                  # a component with a tracer
        for c in (root(3, 0, 0), root(3, 0, 1)):                     # a tracerless one, two cells
            b.set(c, CHILD)
        kids = b.refine(root(2, 2, 2), CHILD)
        self.s = b.snapshot([b.cells[root(1, 1, 1)]["pos"], b.cells[kids[2]]["pos"]])
        self.e = V.expectations([self.s], LAUNCH, T1_BYTES, RUN_BYTES, decisions=(), horizons=())[0]
        self.red, self.ref = both(self.s)

    def test_the_records_pass(self):
        for rec in (self.red, self.ref):
            # (this small fixture seeds 2 tracers, not the run's 300: that check is not this test's)
            self.assertFalse([p for c, p in V.check_dump(rec, self.e) if c in ("P1", "replay")
                              and "the run seeded" not in p])

    def test_a_shared_wrong_locator_fails(self):
        rec = copy.deepcopy(self.red)
        rec[("tracer", 11)]["leaf"] = [0, 2, 2, 2]                   # the covered parent's locator
        probs = V.check_dump(rec, self.e)
        self.assertTrue([p for c, p in probs if c == "replay" and "leaf" in p], probs)

    def test_a_shared_split_of_a_tracerless_component_fails(self):
        for rec in (copy.deepcopy(self.red), copy.deepcopy(self.ref)):
            key = next(k for k, v in rec.items() if k[0] == "core" and not v["members"])
            v = rec.pop(key)
            a, b = (dict(v, n_cells=1, mass=v["mass"] / 2) for _ in range(2))
            rec[key], rec[("core", root(3, 0, 1))] = a, b
            probs = V.check_dump(rec, self.e)
            # the mask totals and the tracer partition still agree; the component identities do not
            self.assertFalse([p for c, p in probs if "components hold" in p])
            self.assertFalse([p for c, p in probs if "partition" in p])
            self.assertTrue([p for c, p in probs if c == "P1" and "components (key and active cells)" in p], probs)

    def test_both_paths_save_the_native_cell_membership(self):
        for rec in (self.red, self.ref):
            v = rec[("core", root(3, 0, 0))]
            self.assertEqual(v["cells"], floor_mod.cells_digest([(0, 3, 0, 0), (0, 3, 0, 1)]))

    def test_a_shared_same_key_count_and_mass_reassignment_fails(self):
        # Dots' review of 705ce13, item 1: two tracerless two-cell components, one across the
        # periodic seam (cells 0 and 48), one at cells 30 and 31, all cells of one mass; both
        # records exchange the non-minimum cells (48 and 31), so each component keeps its key,
        # count and mass, the mask totals and the tracer partition are unchanged
        b = Builder()
        b.set(root(1, 1, 1), CHILD)
        for c in (root(0, 0, 0), root(3, 0, 0), root(1, 3, 2), root(1, 3, 3)):
            b.set(c, CHILD)
        s = b.snapshot([b.cells[root(1, 1, 1)]["pos"]])
        e = V.expectations([s], LAUNCH, T1_BYTES, RUN_BYTES, decisions=(), horizons=())[0]
        red, ref = both(s)
        self.assertEqual(sorted(k[1] for k in red if k[0] == "core"), [0, 21, 30])
        wrong = {0: [(0, 0, 0, 0), (0, 1, 3, 3)], 30: [(0, 1, 3, 2), (0, 3, 0, 0)]}
        for rec in (red, ref):
            self.assertFalse([p for c, p in V.check_dump(rec, e) if c in ("P1", "replay")
                              and "the run seeded" not in p])
            for key, locs in wrong.items():
                rec[("core", key)]["cells"] = floor_mod.cells_digest(locs)
            probs = V.check_dump(rec, e)
            self.assertFalse([p for c, p in probs if "components hold" in p or "partition" in p
                              or "key and active cells" in p or "mass" in p], probs)
            self.assertEqual(sorted(p for c, p in probs if c == "P1" and "cell membership" in p),
                             ["core 0: its cell membership is not the native one",
                              "core 30: its cell membership is not the native one"])
        # the two copies agree with each other, so only the native reading catches it
        self.assertEqual(red[("core", 0)]["cells"], ref[("core", 0)]["cells"])

    def test_a_dump_too_large_for_the_oracle_is_uncovered_not_passed(self):
        # Dots' review of 705ce13, item 3: the bounded oracle records the refusal and the gate
        # reports the geometry claims as uncovered
        old = V.ORACLE_MAX_WORK
        try:
            V.ORACLE_MAX_WORK = 10
            self.assertIn("work", V.oracle_refusal(self.s))
            e = V.expectations([self.s], LAUNCH, T1_BYTES, RUN_BYTES, decisions=(), horizons=())[0]
        finally:
            V.ORACLE_MAX_WORK = old
        self.assertEqual(e["geometry"]["status"], "refused")
        self.assertIsNone(e["mask_cells"])
        self.assertIsNone(e["tracer_rows"])
        g = V.Gate()
        V.validate([{"t": e["t"], "cycle": e["cycle"], "records": self.red}], [e], g, "reducer")
        for c in V.GEOMETRY_CLAIMS:
            self.assertEqual(g.status[c], "fail" if g.problems[c] else "uncovered", c)
            self.assertFalse(g.passed[c], c)
        self.assertTrue(g.uncovered["P1"])
        # T2's root grid alone is over the cell cap
        self.assertGreater(128 ** 3, V.ORACLE_MAX_CELLS)

    def test_the_oracle_refuses_unbounded_inputs(self):
        old = V.ORACLE_MAX_CELLS
        try:
            V.ORACLE_MAX_CELLS = 10
            with self.assertRaises(ValueError):
                V.native_leaves(self.s)
        finally:
            V.ORACLE_MAX_CELLS = old


class Malformed(unittest.TestCase):
    def test_a_hierarchy_that_does_not_tile_is_refused(self):
        b = Builder()
        kids = b.refine(root(1, 1, 1))
        s = b.snapshot([])
        orphan = copy.deepcopy(s)
        orphan.gas["pos"][kids[0]] += [0.2, 0, 0]                        # a child with no parent
        with self.assertRaises(ValueError):
            leaves.Leaves(orphan.gas, BOX, s.grid_shape)
        with self.assertRaises(ValueError):
            amr.Hierarchy(orphan.gas, BOX, s.grid_shape)
        odd = copy.deepcopy(s)
        odd.gas["width"][kids[0]] = W0 / 3
        with self.assertRaises(ValueError):
            leaves.Leaves(odd.gas, BOX, s.grid_shape)


if __name__ == "__main__":
    unittest.main()
