"""Dots, b31a858 item 5: interior work, complete surface and aperture schemas in both paths,
unknown coverage at a failed aperture centre, the moving surfaces rebuilt after subsampling, a
populated 20 pc aperture with supply in the 30-dump fixture, and M13's closure with K_res and
the mass-weighted temperature."""
import unittest
import warnings

import numpy as np

from experiments.stg04_3d.fixtures import runs
from experiments.stg04_3d.fixtures.analytic import LAUNCH, PROVENANCE, RUN, RUN_BYTES, T1_BYTES
from experiments.stg04_3d.reducer import aperture, constants as c, surfaces
from experiments.stg04_3d.reference import extra, surf
from experiments.stg04_3d.rebuild import rebuild as rb, validate as V
from experiments.stg04_3d.rebuild.test_rebuild import FLOOR, fixture, host

A_KEY, B_KEY = 1000, 2500


def _shell(rng, n, R):
    d = rng.normal(size=(n, 3))
    return d / np.linalg.norm(d, axis=1)[:, None] * R


class InteriorWork(unittest.TestCase):
    """Two mass units of gas at 50 pc inside R = 0.1 kpc, the boundary shell empty, and a DM
    shell at 0.15 kpc added between the two dumps so Phi falls by 3 at the gas: the work is
    2 x (-3) / 1 = -6. The old shell-mass-times-dPhi(R) definition gives 0."""

    def setUp(self):
        rng = np.random.default_rng(1)
        self.gd = _shell(rng, 2, 0.05)
        self.gm = np.ones(2)
        m_dm = 3 * 0.15 / c.G
        self.dd_now = _shell(rng, 400, 0.15)
        self.dm_now = np.full(400, m_dm / 400)
        self.none = np.zeros((0, 3))

    def test_reducer(self):
        now = surfaces.profile(self.gd, self.gm, self.dd_now, self.dm_now)
        prev = surfaces.profile(self.gd, self.gm, self.none, np.zeros(0))
        r = np.linalg.norm(self.gd, axis=1)
        self.assertAlmostEqual(surfaces.work(r, self.gm, now, prev, 0.1, 1.0), -6.0, places=9)

    def test_reference(self):
        now = surf.binned(self.gd, self.gm, self.dd_now, self.dm_now)
        prev = surf.binned(self.gd, self.gm, self.none, np.zeros(0))
        r = np.linalg.norm(self.gd, axis=1)
        self.assertAlmostEqual(surf.interior_work(r, self.gm, now, prev, 0.1, 1.0), -6.0, places=9)

    def test_rebuild_from_profiles(self):
        now = surfaces.profile(self.gd, self.gm, self.dd_now, self.dm_now)
        prev = surfaces.profile(self.gd, self.gm, self.none, np.zeros(0))
        self.assertAlmostEqual(rb.profile_work(now, prev, 0.1, 1.0), -6.0, places=9)

    def test_gas_exactly_at_each_fixed_radius_is_inside_it(self):
        # Dots, acf95f1 item 7: one unit at exactly 0.05, 0.1 and 0.2 kpc, and a DM shell added
        # at 0.19 kpc between the dumps; nonzero work at all three radii, alike in all three codes
        gd = np.array([[0.05, 0, 0], [0, 0.1, 0], [0, 0, 0.2]])
        gm = np.ones(3)
        rng = np.random.default_rng(2)
        dd = _shell(rng, 400, 0.19)
        m = 0.19 / c.G                               # Phi falls by 1 inside 0.19
        dmm = np.full(400, m / 400)
        r = np.linalg.norm(gd, axis=1)
        want = {0.05: -1.0, 0.1: -2.0, 0.2: -2.0 - 0.19 / 0.2}
        for R, w in want.items():
            now, prev = surfaces.profile(gd, gm, dd, dmm), surfaces.profile(gd, gm, self.none, np.zeros(0))
            self.assertAlmostEqual(surfaces.work(r, gm, now, prev, R, 1.0), w, places=9, msg=R)
            self.assertAlmostEqual(rb.profile_work(now, prev, R, 1.0), w, places=9, msg=R)
            now, prev = surf.binned(gd, gm, dd, dmm), surf.binned(gd, gm, self.none, np.zeros(0))
            self.assertAlmostEqual(surf.interior_work(r, gm, now, prev, R, 1.0), w, places=9, msg=R)

    def test_the_fixed_radii_are_bin_edges(self):
        for r in (0.05, 0.1, 0.2):
            self.assertIn(r, list(surfaces.EDGES))
            self.assertIn(r, list(surf.BINS))


class Closure(unittest.TestCase):
    """e0f3414 lines 184-188: K = 10 with bulk plus spin 6 and K_res 4 closes exactly."""

    def rec(self):
        r_a, M = aperture.R_A_KPC, 1.0
        a = np.sqrt(6 / (0.3 * M)) / r_a
        return {"mass": M, "a": a, "J": [0.0, 0.0, 0.0], "inertia_singular": False, "K_proper_frame": 10.0,
                "K_res": 4.0, "E_thermal": 2.0, "T_mw": 300.0, "T_peak": 900.0, "W_gas": -1.0,
                "radial_span": 0.01, "vr_mean": 1.0}

    def test_both_paths_close_with_k_res(self):
        for check in (aperture.energy_check(self.rec()), extra.m13_check(self.rec(), aperture.R_A_KPC)):
            self.assertAlmostEqual(check["resid_K"], 0.0, places=12)
            self.assertAlmostEqual(check["sigma2_closing"], 4.0 / 1.5, places=12)
            self.assertAlmostEqual(check["sigma2"], 8.0 / 3.0, places=12)

    def test_mass_weighted_temperature_is_primary(self):
        q = self.rec()
        q["E_thermal"] = q["mass"] * c.thermal_specific_energy(300.0)
        for check in (aperture.energy_check(q), extra.m13_check(q, aperture.R_A_KPC)):
            self.assertAlmostEqual(check["resid_thermal"], 0.0, places=12)
            self.assertLess(check["resid_thermal_peak"], -1.0)       # the peak T is a sensitivity


class Schemas(unittest.TestCase):
    def test_every_surface_carries_all_species_momenta_and_energies(self):
        red, ref = fixture()
        for run in (red, ref):
            h = host(run, 12, A_KEY)
            for tag in ("r0.05", "r0.1", "r0.2", "R200", "ap"):
                for f in V.surface_fields():
                    self.assertIn(f"{tag}_{f}", h, (tag, f))
            self.assertIn("ap_dm_in", h)
            self.assertIn("ap_E_external", h)
            self.assertIn("profile", h)
            for r in ("r0.05", "r0.1", "r0.2"):
                self.assertIn(r + "_M_dm_enc", h)
                self.assertIn(r + "_in_K_res", h)

    def test_the_fixture_aperture_is_populated_with_supply(self):
        red, _ = fixture()
        h = host(red, 12, A_KEY)
        self.assertTrue(h["ap_converged"])
        # the count and mass derived from the native active leaves within r_a of the saved centre
        # (Dots' review of 859f9ee, item 3), not a threshold
        snap = runs.sequence(30)[12]
        act = V.native_leaves(snap)
        d = np.asarray(snap.gas["pos"], float)[act] - np.asarray(h["ap_centre"], float)
        d -= snap.box * np.floor(d / snap.box + 0.5)
        inside = np.sqrt((d ** 2).sum(1)) <= aperture.R_A_KPC
        self.assertEqual(h["ap_n_cells"], int(inside.sum()))
        self.assertAlmostEqual(h["ap_mass"], float(np.asarray(snap.gas["mass"], float)[act][inside].sum()),
                               delta=1e-9 * h["ap_mass"])
        self.assertGreater(h["ap_gas_in"], 0.0)
        self.assertTrue(h["ap_finest"])
        self.assertEqual(h["ap_shell"]["dr"], 0.005)

    def test_the_dm_centred_sensitivity_and_core_apertures_and_tracer_state(self):
        red, ref = fixture()
        for run in (red, ref):
            self.assertIn("apdm_mass", host(run, 12, A_KEY))
            # the DM-centred sensitivity moves with the DM centre (Dots, acf95f1 item 7)
            h = host(run, 12, A_KEY)
            for f in V.surface_fields():
                self.assertIn("apdm_" + f, h)
            self.assertIn("apdm_centre_v", h)
            self.assertIn("apdm_centre_v", host(run, 0, A_KEY)["unavailable"])
            for r in ("r0.05", "r0.1", "r0.2"):
                self.assertEqual(h[r + "_shell"]["dr"], 0.02)       # the fixed shells' raw records
            core = next(v for k, v in run[12]["records"].items() if k[0] == "core")
            self.assertGreater(core["cap_n_cells"], 0)
            tr = next(v for k, v in run[12]["records"].items() if k[0] == "tracer")
            for f in ("pos", "nH", "T", "xH2", "xe"):
                self.assertIn(f, tr)

    def test_a_failed_centre_is_unknown_coverage(self):
        red, ref = fixture()
        for run in (red, ref):
            b = host(run, 12, B_KEY)
            self.assertFalse(b["ap_converged"])
            self.assertTrue(b["unavailable"]["ap_gas_in"].startswith("aperture centre failed"))
            self.assertNotIn("ap_gas_in", b)
        g = V.Gate()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            V.validate(red, V.expectations(runs.sequence(30), LAUNCH, T1_BYTES, RUN_BYTES), g, "reducer")
        self.assertTrue(any(k == ("host", B_KEY) for _, _, k, _ in g.unknown_coverage))


class Rebuilt(unittest.TestCase):
    def rebuilt(self, keep=None):
        red, _ = fixture()
        run = red if keep is None else rb.subsample(red, keep)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return red, rb.rebuild(run, 18.0, 16.0, FLOOR)

    def test_full_cadence_rebuild_matches_the_records(self):
        red, res = self.rebuilt()
        for j in (5, 12, 25):
            b, h = res[("backward", red[j]["t"], A_KEY)], host(red, j, A_KEY)
            for f in ("ap_gas_in", "ap_gas_out", "ap_dm_in", "R200_gas_in", "R200_dm_out"):
                self.assertAlmostEqual(b[f], h[f], delta=1e-9 * max(1.0, abs(h[f])), msg=(j, f))
            prev = host(red, j - 1, A_KEY)
            dt = red[j]["t"] - red[j - 1]["t"]
            for r in ("r0.05", "r0.1", "r0.2"):
                R = float(r[1:])
                # (a) the binned formula against an independent calculation of the same
                # discretization, from the reducer's own potential of a profile
                now, before = h["profile"], prev["profile"]
                e = np.asarray(now["edges"], float)
                gm, gr = np.asarray(now["gas_m"], float), np.asarray(now["gas_r"], float)
                sel = (e[1:] <= R * (1 + 1e-12)) & (gm > 0)
                dphi = lambda x: surfaces.phi_from_profile(now, x) - surfaces.phi_from_profile(before, x)
                same = float(np.dot(gm[sel], dphi(gr[sel]))) / dt
                self.assertAlmostEqual(b[r + "_work"], same, delta=1e-9 * abs(same))
                # (b) against the per-element work, within a bound for this formula (Dots' review
                # of 705ce13, item 2): between consecutive shell radii of the two profiles the
                # potential difference is -G (A / max(x, 1e-30) + B), monotone in x, so over a
                # bin its largest departure from its value at the bin's mean radius is at the
                # bin's ends, the shell radii inside it, or the 1e-30 floor. Each bin's mass
                # times that departure, summed, bounds the per-element minus the binned work.
                # A fixture-only check, not a science tolerance.
                shells = np.concatenate([np.asarray(p[f + "_r"], float)[np.asarray(p[f + "_m"], float) > 0]
                                         for p in (now, before) for f in ("gas", "dm")])
                env = 0.0
                for lo, hi, m, rm in zip(e[:-1][sel], e[1:][sel], gm[sel], gr[sel]):
                    pts = np.concatenate([[lo, hi], shells[(shells >= lo) & (shells <= hi)],
                                          [1e-30] if lo <= 1e-30 <= hi else []])
                    env += m * float(np.max(np.abs(dphi(pts) - dphi(np.array([rm]))[0])))
                env /= dt
                self.assertLessEqual(abs(b[r + "_work"] - h[r + "_work"]), env, (j, r))

    def test_work_and_aperture_supply_rebuilt_after_subsampling(self):
        keep = sorted(set(range(0, 30, 4)) | {6, 19, 26, 29})
        red, res = self.rebuilt(keep)
        b = res[("backward", red[19]["t"], A_KEY)]
        h = host(red, 19, A_KEY)
        self.assertNotAlmostEqual(b["r0.1_work"], h["r0.1_work"], delta=1e-6 * abs(h["r0.1_work"]))
        prev = keep[keep.index(19) - 1]
        dt = red[19]["t"] - red[prev]["t"]
        want = rb.profile_work(h["profile"], host(red, prev, A_KEY)["profile"], 0.1, dt)
        self.assertAlmostEqual(b["r0.1_work"], want)
        self.assertIn("ap_gas_in", b)


if __name__ == "__main__":
    unittest.main()
