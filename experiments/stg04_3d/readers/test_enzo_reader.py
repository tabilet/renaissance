"""The Enzo snapshot reader (readers/enzo.py, source notes §37) on synthetic dumps in Enzo's layout:
a parameter file, a text hierarchy and HDF5 groups (through a fake h5py, since the reader takes
the module as an argument). An 8^3 root in two or eight tiles with ghost zones, a level-1 grid of
4^3 cells over the root cells [2, 4)^3, the nine species and the floor colour, dark matter and
tracers. Checked: units against hand values, assembly and order, temperatures, tracer leaves, and
each refusal."""
import copy
import math
import os
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.readers import enzo as E
from experiments.stg04_3d.reducer import leaves

NG = 3
UUID = "6f1c2d3e-0000-4000-8000-000000000001"
IDENT = {"simulation_uuid": UUID, "run_id": "pancake-t1", "build_sha256": "b" * 64, "ic_sha256": "c" * 64}


class FakeH5:
    def __init__(self, files):
        self.files = files

    def File(self, path, mode="r"):
        if path not in self.files:
            raise OSError(path)
        files = self.files

        class F(dict):
            def close(self):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        return F(files[path])


PARAMS = {"ComovingCoordinates": "1", "CosmologyCurrentRedshift": "3.000000",
          "CosmologyInitialRedshift": "20", "CosmologyOmegaMatterNow": "1",
          "CosmologyHubbleConstantNow": "0.5", "CosmologyComovingBoxSize": "64",
          "TopGridDimensions": "8 8 8", "RefineBy": "2", "DomainLeftEdge": "0 0 0",
          "DomainRightEdge": "1 1 1", "LeftFaceBoundaryCondition": "3 3 3",
          "RightFaceBoundaryCondition": "3 3 3", "Gamma": "1.6667", "Mu": "0.6",
          "HydrogenFractionByMass": "0.755000", "MultiSpecies": "2", "DualEnergyFormalism": "1",
          "InitialTime": "1.25", "InitialCycleNumber": "17", "MetaDataSimulationUUID": UUID,
          "MetaDataDatasetUUID": "dset-1", "HydroMethod": "0", "EOSType": "0", "FloorHistory": "1"}
PRODUCTION = E.Mode(2, 1, True)


def species(rng, shape, h2=1e-6):
    X = 0.755
    sp = {"HII": np.full(shape, 1e-4 * X), "H2I": np.full(shape, h2), "H2II": np.full(shape, 1e-12),
          "HM": np.full(shape, 1e-12), "HeI": np.full(shape, 1 - X), "HeII": np.zeros(shape),
          "HeIII": np.zeros(shape), "De": np.full(shape, 1e-4 * X)}
    sp["HI"] = X - sp["HII"] - sp["H2I"] - sp["H2II"] - sp["HM"]
    return sp


class Dump:
    """A synthetic dump; edit .grids, .params or .particles before .write()."""

    def __init__(self, tiles=2, seed=3):
        rng = np.random.default_rng(seed)
        self.rng = rng
        self.params = dict(PARAMS)
        self.grids = []
        n = 8
        if tiles == 2:
            boxes = [((0, 0, 0), (4, 8, 8)), ((4, 0, 0), (8, 8, 8))]
        else:
            boxes = [((i, j, k), (i + 4, j + 4, k + 4)) for i in (0, 4) for j in (0, 4) for k in (0, 4)]
        gid = 1
        for lo, hi in boxes:
            self.grids.append(self._grid(gid, 0, np.array(lo) / n, np.array(hi) / n,
                                         np.array(hi) - np.array(lo), ghosts=True))
            gid += 1
        self.grids.append(self._grid(gid, 1, np.full(3, 0.25), np.full(3, 0.5), np.full(3, 4), ghosts=False))
        # dark matter and tracers, each on the finest grid holding it (as Enzo keeps them)
        plist = [((0.1, 0.2, 0.3), 1, 100, -99999.0), ((0.05, 0.9, 0.5), 3, 7, 1.0),
                 ((0.8, 0.1, 0.1), 3, 8, -99999.0), ((0.30, 0.40, 0.26), 3, 9, 1.0),
                 ((0.49, 0.26, 0.45), 1, 101, -99999.0)]
        self.particles = {}
        for pos, typ, pid, ct in plist:
            p = np.array(pos)
            g = max((g for g in self.grids if ((p >= g["left"]) & (p < g["right"])).all()), key=lambda g: g["level"])
            e = self.particles.setdefault(g["id"], {"pos": [], "type": [], "id": [], "ct": []})
            e["pos"].append(pos)
            e["type"].append(typ)
            e["id"].append(pid)
            e["ct"].append(ct)
        for e in self.particles.values():
            e["pos"] = np.array(e["pos"], float)

    def _grid(self, gid, level, left, right, dims, ghosts):
        rng = self.rng
        g = NG if ghosts else 0
        full = tuple(int(d) + 2 * g for d in dims)
        shape = tuple(reversed(full))                 # stored (z, y, x)
        f = {"Density": rng.random(shape) + 0.5, "x-velocity": rng.random(shape) - 0.5,
             "y-velocity": rng.random(shape) - 0.5, "z-velocity": rng.random(shape) - 0.5,
             "GasEnergy": rng.random(shape) * 1e-6 + 1e-7}
        v2 = f["x-velocity"] ** 2 + f["y-velocity"] ** 2 + f["z-velocity"] ** 2
        f["TotalEnergy"] = f["GasEnergy"] + 0.5 * v2
        sp = species(rng, shape)
        for k, name in E.SPECIES.items():
            f[name] = sp[k] * f["Density"]
        f["Floor_Colour"] = f["Density"] * rng.random(shape) * 1e-3
        return {"id": gid, "level": level, "left": left, "right": right, "dims": np.asarray(dims), "ghost": g,
                "fields": f}

    def write(self, d, drop_group=None, extra_hier="", extra_group=None, extra_file=False, payload_on=None,
              dup_into_second=False):
        self.path = os.path.join(d, "DD0001", "data0001")
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w") as f:
            for k, v in self.params.items():
                f.write(f"{k} = {v}\n")
        here = os.path.dirname(self.path)
        files = {os.path.join(here, "data0001.cpu0000"): {}}
        for g in self.grids:
            files.setdefault(os.path.join(here, g.get("file", "data0001.cpu0000")), {})
        h5 = files[os.path.join(here, "data0001.cpu0000")]
        if extra_group:
            h5[extra_group] = {}
        if extra_file:
            files[os.path.join(os.path.dirname(self.path), "data0001.cpu0007")] = {}
        for fp, content in files.items():
            # the data file on disk stands for its groups, which the fake h5py serves: its bytes are
            # a digest of every array, so any change to the data changes the file
            import hashlib
            h = hashlib.sha256()
            for gname in sorted(content):
                for k in sorted(content[gname]):
                    h.update(gname.encode() + k.encode() + np.ascontiguousarray(content[gname][k]).tobytes())
            with open(fp, "w") as f:
                f.write(h.hexdigest())
        with open(self.path + ".hierarchy", "w") as f:
            for g in self.grids:
                p = self.particles.get(g["id"])
                npart = len(p["id"]) if p else 0
                dims = g["dims"] + 2 * g["ghost"]
                si = [g["ghost"]] * 3
                ei = [g["ghost"] + int(x) - 1 for x in g["dims"]]
                f.write(f"\nGrid = {g['id']}\nTask = 0\nGridRank = 3\n"
                        f"GridDimension = {' '.join(map(str, dims))}\n"
                        f"GridStartIndex = {' '.join(map(str, si))}\n"
                        f"GridEndIndex = {' '.join(map(str, ei))}\n"
                        f"GridLeftEdge = {' '.join(repr(float(x)) for x in g['left'])}\n"
                        f"GridRightEdge = {' '.join(repr(float(x)) for x in g['right'])}\n"
                        f"BaryonFileName = ./{g.get('file', 'data0001.cpu0000')}\nNumberOfParticles = {npart}\n"
                        "Pointer: Grid[1]->NextGridThisLevel = 0\n")
                if g["id"] == drop_group:
                    continue
                grp = dict(g["fields"])
                if p:
                    for i, a in enumerate("xyz"):
                        grp[f"particle_position_{a}"] = np.asarray(p["pos"], float)[:, i]
                        grp[f"particle_velocity_{a}"] = np.full(npart, 0.1 * (i + 1))
                    grp["particle_mass"] = np.full(npart, p.get("mass", 2.0))
                    grp["particle_index"] = np.asarray(p["id"], np.int64)
                    grp["particle_type"] = np.asarray(p["type"], int)
                    grp["creation_time"] = np.asarray(p["ct"], float)
                if g["id"] == payload_on and not p:      # a payload under a zero count
                    grp["particle_index"] = np.array([5], np.int64)
                files[os.path.join(here, g.get("file", "data0001.cpu0000"))][f"Grid{g['id']:08d}"] = grp
            f.write(extra_hier)
        if dup_into_second:                                     # grid 1's group copied into the second file
            files[os.path.join(here, "data0001.cpu0001")]["Grid00000001"] = \
                files[os.path.join(here, "data0001.cpu0000")]["Grid00000001"]
        return self.path, FakeH5(files)

    def active(self, g, name):
        a = g["fields"][name]
        s = g["ghost"]
        if s:
            a = a[s:-s, s:-s, s:-s]
        return a.transpose(2, 1, 0)


def mode_of(dump):
    ms = int(dump.params["MultiSpecies"])
    return E.Mode(ms, int(dump.params["DualEnergyFormalism"]), dump.params.get("FloorHistory") == "1",
                  production=ms == 2)


def read(dump, mode=None, **kw):
    with tempfile.TemporaryDirectory() as d:
        path, h5 = dump.write(d, **kw)
        return E.read_snapshot(path, h5, IDENT, mode or mode_of(dump))


class Units(unittest.TestCase):
    def test_hand_values(self):
        u = E.units(PARAMS)
        self.assertAlmostEqual(u["density"] / (1.8788e-29 * 0.25 * 64), 1, places=12)
        self.assertAlmostEqual(u["length"] / (3.0857e24 * 64 / 0.5 / 4), 1, places=12)
        self.assertAlmostEqual(u["velocity"] / (1.22475e7 * 64 * math.sqrt(21)), 1, places=12)
        self.assertAlmostEqual(u["time"] / (2.519445e17 / 0.5 / 21 ** 1.5), 1, places=12)
        self.assertAlmostEqual(u["temperature"] / (1.81723e6 * 64 ** 2 * 21), 1, places=12)


class Assembly(unittest.TestCase):
    def check(self, tiles):
        dump = Dump(tiles=tiles)
        s = read(dump)
        u = E.units(PARAMS)
        n = 512
        self.assertEqual(s.grid_shape, (8, 8, 8))
        self.assertEqual(len(s.gas["mass"]), n + 64)
        self.assertEqual(s.cycle, 17)
        self.assertAlmostEqual(s.z, 3.0)
        self.assertAlmostEqual(s.box, 64 / 0.5 / 4 * 1000, places=6)
        self.assertAlmostEqual(s.t_myr, 1.25 * u["time"] / E.MYR_S, places=9)
        # every root cell from its own tile, at its own C-order place
        w = s.box / 8
        for g in dump.grids[:-1]:
            rho = dump.active(g, "Density")
            lo = np.rint(g["left"] * 8).astype(int)
            for (i, j, k) in [(0, 0, 0), tuple(np.array(rho.shape) - 1), (1, 2, 3)]:
                gi, gj, gk = lo + (i, j, k)
                flat = (gi * 8 + gj) * 8 + gk
                self.assertAlmostEqual(s.gas["mass"][flat],
                                       rho[i, j, k] * u["density"] * (u["length"] / 8) ** 3 / E.MSUN, places=6)
                np.testing.assert_allclose(s.gas["pos"][flat], (np.array([gi, gj, gk]) + 0.5) * w)
                self.assertEqual(s.gas["level"][flat], 0)
        # the refined grid's cells after the root, C order within
        child = dump.grids[-1]
        rho = dump.active(child, "Density")
        self.assertAlmostEqual(s.gas["mass"][n + (1 * 4 + 2) * 4 + 3],
                               rho[1, 2, 3] * u["density"] * (u["length"] / 16) ** 3 / E.MSUN, places=6)
        self.assertTrue((s.gas["level"][n:] == 1).all())
        # what the reducer requires of the order holds: root first, eight children per covered parent
        lv = leaves.Leaves(s.gas, s.box, s.grid_shape)
        self.assertEqual(int(lv.active.sum()), n - 8 + 64)
        # velocities and fractions
        vx = dump.active(child, "x-velocity")
        self.assertAlmostEqual(s.gas["vel"][n, 0], vx[0, 0, 0] * u["velocity"] / 1e5, places=6)
        h2 = dump.active(child, "H2I_Density") / rho
        self.assertAlmostEqual(s.gas["xH2"][n], h2[0, 0, 0] / (2 * 0.755), places=12)
        self.assertAlmostEqual(s.gas["nH"][n], 0.755 * rho[0, 0, 0] * u["density"] / E.MH, places=3)
        fc = dump.active(child, "Floor_Colour") / rho
        self.assertAlmostEqual(s.gas["phi"][n], fc[0, 0, 0], places=12)
        self.assertIn("potential", s.unavailable)
        self.assertTrue(np.isnan(s.gas["potential"]).all())
        # a written potential stays unavailable for physical use, never read as physical
        d2 = Dump()
        for g in d2.grids:
            g["fields"]["Grav_Potential"] = np.ones_like(g["fields"]["Density"])
        s2 = read(d2)
        self.assertEqual(s2.unavailable["potential"], E.POTENTIAL_UNCONVERTED)
        self.assertTrue(np.isnan(s2.gas["potential"]).all())

    def test_two_tiles(self):
        self.check(2)

    def test_eight_tiles(self):
        self.check(8)

    def test_totals_conserve_the_stored_mass(self):
        dump = Dump()
        s = read(dump)
        u = E.units(PARAMS)
        tot = sum(float(dump.active(g, "Density").sum()) for g in dump.grids[:-1]) * (u["length"] / 8) ** 3
        self.assertAlmostEqual(s.gas["mass"][:512].sum() / (tot * u["density"] / E.MSUN), 1, places=12)


class Temperature(unittest.TestCase):
    def test_multispecies_and_mu(self):
        dump = Dump()
        s = read(dump)
        u = E.units(PARAMS)
        g = dump.grids[-1]
        rho, e = dump.active(g, "Density")[0, 0, 0], dump.active(g, "GasEnergy")[0, 0, 0]
        sp = {k: dump.active(g, v)[0, 0, 0] for k, v in E.SPECIES.items()}
        p = (1.6667 - 1) * rho * e
        n = 0.25 * (sp["HeI"] + sp["HeII"] + sp["HeIII"]) + sp["HI"] + sp["HII"] + sp["De"] \
            + sp["HM"] + 0.5 * (sp["H2I"] + sp["H2II"])
        n0 = n - sp["HM"] - 0.5 * (sp["H2I"] + sp["H2II"])          # Grid_ComputePressure's count
        nh2 = 0.5 * (sp["H2I"] + sp["H2II"])
        g1 = 1 + (nh2 + n0) / (nh2 * 2.5 + n0 / (1.6667 - 1))      # little H2: the 5/2 branch, as Enzo
        self.assertAlmostEqual(s.gas["T"][512] / (u["temperature"] * p * (g1 - 1) / (1.6667 - 1) / n), 1,
                               places=12)
        # MultiSpecies 0: rho / Mu
        dump.params["MultiSpecies"] = "0"
        s0 = read(dump)
        self.assertAlmostEqual(s0.gas["T"][512] / (u["temperature"] * p * 0.6 / rho), 1, places=12)
        self.assertIn("species", s0.unavailable)

    def test_the_h2_gamma_correction(self):
        sp = {k: np.array([v]) for k, v in {"HI": 0.3, "HII": 0.0, "HeI": 0.245, "HeII": 0.0, "HeIII": 0.0,
                                            "De": 0.0, "HM": 0.0, "H2I": 0.4, "H2II": 0.0}.items()}
        rho, e, gamma, tu = np.array([1.0]), np.array([2e-4]), 5 / 3, 1e7
        p0 = (gamma - 1) * rho * e
        n = 0.25 * 0.245 + 0.3
        nh2 = 0.2
        temp = float(tu * p0[0] / (n + nh2))
        x = 6100 / temp
        g2 = 0.5 * (5 + 2 * x * x * math.exp(x) / (math.exp(x) - 1) ** 2) if x < 10 else 2.5
        g1 = 1 + (nh2 + n) / (nh2 * g2 + n / (gamma - 1))
        p = E._pressure(e, rho, gamma, sp, 2, tu)
        self.assertAlmostEqual(float(p[0]) / float(p0[0] * (g1 - 1) / (gamma - 1)), 1, places=12)
        self.assertNotAlmostEqual(float(p[0]) / float(p0[0]), 1, places=3)
        # little H2: no correction
        sp["H2I"] = np.array([1e-6])
        self.assertAlmostEqual(float(E._pressure(e, rho, gamma, sp, 2, tu)[0] / p0[0]),
                               (1 + (5e-7 + n) / (5e-7 * 2.5 + n / (gamma - 1)) - 1) / (gamma - 1), places=12)

    def test_without_dual_energy_the_kinetic_part_is_removed(self):
        dump = Dump()
        dump.params["DualEnergyFormalism"] = "0"
        s = read(dump)
        dump.params["DualEnergyFormalism"] = "1"
        s1 = read(dump)
        np.testing.assert_allclose(s.gas["T"], s1.gas["T"], rtol=1e-9)


class Particles(unittest.TestCase):
    def test_tracers_and_dark_matter(self):
        dump = Dump()
        s = read(dump)
        u = E.units(PARAMS)
        order = np.argsort(s.tracers["id"])
        ids = s.tracers["id"][order]
        self.assertEqual(ids.tolist(), [7, 8, 9])
        self.assertEqual(s.tracers["flag"][order].tolist(), [1, 0, 1])
        cells = s.tracers["cell"][order]
        # tracer 9 at (0.30, 0.40, 0.26) is in the child grid: level-1 index (0.30-0.25)*16 = 0, 2, 0
        self.assertEqual(cells[2], 512 + (0 * 4 + 2) * 4 + 0)
        # tracer 7 at (0.05, 0.9, 0.5): root cell (0, 7, 4)
        self.assertEqual(cells[0], (0 * 8 + 7) * 8 + 4)
        lv = leaves.Leaves(s.gas, s.box, s.grid_shape)
        self.assertTrue(lv.active[cells].all())
        self.assertEqual(sorted(s.dm["id"].tolist()), [100, 101])
        i101 = int(np.flatnonzero(s.dm["id"] == 101)[0])
        self.assertAlmostEqual(s.dm["mass"][i101], 2.0 * u["density"] * (u["length"] / 16) ** 3 / E.MSUN, places=3)
        self.assertAlmostEqual(s.dm["width"][i101], s.box / 16)
        np.testing.assert_allclose(s.dm["vel"][i101], np.array([0.1, 0.2, 0.3]) * u["velocity"] / 1e5)
        self.assertEqual(s.run["simulation_uuid"], UUID)
        self.assertEqual(s.run["run_id"], "pancake-t1")
        self.assertEqual(s.run["build_sha256"], "b" * 64)


class Refusals(unittest.TestCase):
    def refuse(self, dump, text, **kw):
        with self.assertRaises(ValueError) as cm:
            read(dump, **kw)
        self.assertIn(text, str(cm.exception))

    def test_tiles_overlapping_or_leaving_a_gap(self):
        d = Dump()
        d.grids[1]["left"] = np.array([0.375, 0, 0])
        d.grids[1]["dims"] = np.array([5, 8, 8])
        d.grids[1]["fields"] = Dump()._grid(2, 0, d.grids[1]["left"], d.grids[1]["right"], [5, 8, 8], True)["fields"]
        self.refuse(d, "exactly once")
        d = Dump()
        d.grids[1]["left"] = np.array([0.625, 0, 0])
        d.grids[1]["dims"] = np.array([3, 8, 8])
        d.grids[1]["fields"] = Dump()._grid(2, 0, d.grids[1]["left"], d.grids[1]["right"], [3, 8, 8], True)["fields"]
        self.refuse(d, "exactly once")

    def test_off_lattice_and_odd_widths(self):
        d = Dump()
        d.grids[-1]["left"] = np.full(3, 0.26)
        d.grids[-1]["right"] = np.full(3, 0.51)
        self.refuse(d, "lattice")
        d = Dump()
        d.grids[-1]["right"] = np.full(3, 0.625)
        self.refuse(d, "power of two")

    def test_a_missing_group_or_a_wrong_shape(self):
        self.refuse(Dump(), "lacks ['Grid00000003']", drop_group=3)
        d = Dump()
        d.grids[-1]["fields"]["Density"] = d.grids[-1]["fields"]["Density"][:3]
        self.refuse(d, "dataset shape")

    def test_fields_differ_between_grids_or_a_required_field_is_missing(self):
        d = Dump()
        del d.grids[0]["fields"]["Floor_Colour"]
        self.refuse(d, "lacks")
        d = Dump()
        d.grids[1]["fields"]["Temperature"] = np.ones_like(d.grids[1]["fields"]["Density"])
        self.refuse(d, "holds fields")

    def test_particles(self):
        d = Dump()
        d.particles[2]["id"] = [7]
        self.refuse(d, "appears twice")
        d = Dump()
        d.particles[2]["type"] = [2]
        self.refuse(d, "neither dark matter nor tracer")

    def test_another_run_or_layout(self):
        d = Dump()
        d.params["MetaDataSimulationUUID"] = "someone-else"
        self.refuse(d, "simulation UUID")
        d = Dump()
        d.params["RightFaceBoundaryCondition"] = "1 1 1"
        self.refuse(d, "periodic")
        d = Dump()
        d.params["RefineBy"] = "4"
        self.refuse(d, "RefineBy")
        d = Dump()
        d.params["ComovingCoordinates"] = "0"
        self.refuse(d, "comoving")
        d = Dump()
        del d.params["HydrogenFractionByMass"]
        self.refuse(d, "HydrogenFractionByMass")

    def test_groups_and_files_reconciled_both_ways(self):
        self.refuse(Dump(), "does not place there", extra_group="Grid00000099")
        self.refuse(Dump(), "no grid names", extra_file=True)

    def test_a_listed_data_file_outside_the_pinned_layout(self):
        d = Dump()
        d.grids[1]["file"] = "other.cpu0001"               # named by the hierarchy, not `<dump>.cpu*`
        self.refuse(d, "outside the pinned layout")

    def test_a_group_copied_into_a_second_named_file(self):
        d = Dump()
        d.grids[1]["file"] = "data0001.cpu0001"           # grid 2 lives in a second rank file
        with tempfile.TemporaryDirectory() as t:
            path, h5 = d.write(t, dup_into_second=True)
            with self.assertRaises(ValueError) as cm:
                E.read_snapshot(path, h5, IDENT, mode_of(d))
        self.assertIn("does not place there", str(cm.exception))
        with tempfile.TemporaryDirectory() as t:          # the same layout without the copy reads
            path, h5 = d.write(t)
            E.read_snapshot(path, h5, IDENT, mode_of(d))

    def test_a_zero_count_with_particle_data(self):
        d = Dump(tiles=8)
        empty = [g["id"] for g in d.grids if g["id"] not in d.particles]
        self.refuse(d, "says no particles", payload_on=empty[0])

    def test_invalid_values(self):
        d = Dump()
        d.grids[0]["fields"]["Density"][4, 4, 4] = np.nan
        self.refuse(d, "not finite")
        d = Dump()
        d.grids[0]["fields"]["Density"][4, 4, 4] = -1.0
        self.refuse(d, "not positive")
        d = Dump()
        d.grids[0]["fields"]["GasEnergy"][4, 4, 4] = 0.0
        self.refuse(d, "internal energy")
        d = Dump()
        d.grids[0]["fields"]["Density"] = d.grids[0]["fields"]["Density"].astype(np.int64)
        self.refuse(d, "floating-point")
        d = Dump()
        first = next(iter(d.particles))
        d.particles[first]["pos"][0, 0] = np.inf
        self.refuse(d, "not finite")
        for bad in (np.inf, -np.inf, np.nan):                # a sticky flag that is not finite
            d = Dump()
            k = next(g for g, p in d.particles.items() if 3 in p["type"])
            d.particles[k]["ct"][d.particles[k]["type"].index(3)] = bad
            self.refuse(d, "not finite")
        d = Dump()
        d.grids[0]["fields"]["HII_Density"][4, 4, 4] = -1e-9
        self.refuse(d, "negative species")
        d = Dump()
        d.particles[first]["mass"] = 0.0
        self.refuse(d, "mass that is not positive")
        d = Dump()
        d.particles[first]["id"] = [-3] + list(d.particles[first]["id"][1:])
        self.refuse(d, "native range")

    def test_overlapping_children(self):
        d = Dump()
        twin = copy.deepcopy(d.grids[-1])
        twin["id"] = 99
        twin["left"], twin["right"] = np.full(3, 0.3125), np.full(3, 0.5625)
        d.grids.append(twin)
        self.refuse(d, "overlap")

    def test_the_wrong_mode(self):
        d = Dump()
        with self.assertRaises(ValueError) as cm:
            read(d, mode=E.Mode(2, 0, True))
        self.assertIn("are not the run's", str(cm.exception))
        d = Dump()
        d.params["HydroMethod"] = "2"
        self.refuse(d, "unsupported")
        with self.assertRaises(ValueError):           # production never without species
            E.Mode(0, 1, True).check()
        d = Dump()
        d.params["MultiSpecies"] = "0"
        with self.assertRaises(ValueError):
            read(d, mode=E.Mode(0, 1, True, production=True))

    def test_a_grid_listed_twice(self):
        d = Dump()
        self.refuse(d, "twice", extra_hier="\nGrid = 1\nGridDimension = 1 1 1\nGridStartIndex = 0 0 0\n"
                    "GridEndIndex = 0 0 0\nGridLeftEdge = 0 0 0\nGridRightEdge = 1 1 1\nNumberOfParticles = 0\n")


if __name__ == "__main__":
    unittest.main()
