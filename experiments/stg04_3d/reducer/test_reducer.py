"""The reducer and the reference pass, each against answers derived by hand (prep plan §3.6,
§3.7; Dots a0f8f7a item 2), then against each other on a synthetic snapshot, with one-sided
planted errors that the comparison must catch, and the dependency-independence check."""
import ast
import copy
import math
import os
import unittest
from unittest import mock

import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.common.compare import compare
from experiments.stg04_3d.fixtures import analytic as A
from experiments.stg04_3d.reducer import aperture, binding, cores, clumps, flows, halos, links
from experiments.stg04_3d.rebuild import history as ledger
from experiments.stg04_3d.reducer import pipeline
from experiments.stg04_3d.reference import energy, gasflow, groups, record, regions
from experiments.stg04_3d.reference import const as rconst
from experiments.stg04_3d.reference import extra as rextra
from experiments.stg04_3d.readers.hdf5 import cell_index
from experiments.stg04_3d.fixtures.analytic import LAUNCH, PROVENANCE, RUN, RUN_BYTES, T1_BYTES

BOTH = (lambda s: pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN)), lambda s: record.build(s, PROVENANCE, RUN))

BOTH_DIRECT = {"reducer": binding.self_energy_direct, "reference": energy.direct}


class SelfEnergy(unittest.TestCase):
    def test_uniform_sphere_both_paths(self):
        rng = np.random.default_rng(1)
        n, M, R = 1500, 1e6, 1.0
        p = A.uniform_sphere(rng, n, R)
        exp = A.sphere_W_expected(M, R, n)
        for name, f in BOTH_DIRECT.items():
            W = f(p, np.full(n, M / n), np.full(n, 1e-6), np.zeros(n, bool))
            self.assertAlmostEqual(W / exp, 1.0, delta=0.03, msg=name)

    def test_plummer_both_paths(self):
        rng = np.random.default_rng(2)
        n, M, a = 1500, 1e6, 0.5
        p = A.plummer(rng, n, a)
        exp = A.plummer_W(M, a)
        for name, f in BOTH_DIRECT.items():
            W = f(p, np.full(n, M / n), np.full(n, 1e-6), np.zeros(n, bool))
            self.assertAlmostEqual(W / exp, 1.0, delta=0.06, msg=name)

    def test_single_cube_cell(self):
        for name, f in BOTH_DIRECT.items():
            W = f(np.zeros((1, 3)), np.array([5.0]), np.array([0.1]), np.array([True]))
            self.assertAlmostEqual(W, -0.941 * A.G * 25 / 0.1, msg=name)

    def test_pair_softened_by_the_larger_width(self):
        p = np.array([[0, 0, 0], [0.3, 0, 0]])
        exp = -A.G * 2 * 3 / math.sqrt(0.09 + 0.4 ** 2)
        for name, f in BOTH_DIRECT.items():
            W = f(p, np.array([2.0, 3.0]), np.array([0.1, 0.4]), np.array([False, False]))
            self.assertAlmostEqual(W, exp, msg=name)

    def test_trees_match_direct_to_half_a_percent(self):
        rng = np.random.default_rng(3)
        n = 1200
        p = A.uniform_sphere(rng, n, 1.0)
        m, w, c = np.full(n, 1.0), np.full(n, 1e-3), np.zeros(n, bool)
        d = binding.self_energy_direct(p, m, w, c)
        self.assertAlmostEqual(binding.self_energy_tree(p, m, w, c) / d, 1, delta=0.005)
        self.assertAlmostEqual(energy.tree(p, m, w, c) / d, 1, delta=0.005)

    def test_binding_ignores_a_constant_added_to_the_stored_potential(self):
        s = A.snapshot(4)
        a = pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN))
        s.gas["potential"] = s.gas["potential"] + 1e6
        b = pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN))
        self.assertTrue(compare(a, b).agree)

    def test_bootstrap_error(self):
        rng = np.random.default_rng(5)
        n = 200
        p = A.uniform_sphere(rng, n, 1.0)
        out = binding.binding(p, rng.normal(0, 1, (n, 3)), np.ones(n), np.full(n, 1e-3),
                              np.zeros(n, bool), np.zeros(n), n_boot=20)
        self.assertGreater(out["proxy_se"], 0)


class Halos(unittest.TestCase):
    def test_r200_of_a_uniform_sphere_both_paths(self):
        # density 400 rho_mean inside Rs, nothing outside: R_200 = 2^(1/3) Rs, M_200 = M
        rng = np.random.default_rng(6)
        z, Rs, n = 22.0, 0.1, 2000
        rho = A.rho_mean(z)
        M = 400 * rho * 4 / 3 * math.pi * Rs ** 3
        p = A.uniform_sphere(rng, n, Rs)
        m = np.full(n, M / n)
        for name, (R, MM) in {"reducer": halos.r200(np.zeros(3), p, m, rho),
                              "reference": groups.r200_bisect(np.zeros(3), p, m, rho)}.items():
            self.assertAlmostEqual(R / (2 ** (1 / 3) * Rs), 1, delta=1e-6, msg=name)
            self.assertAlmostEqual(MM / M, 1, delta=1e-9, msg=name)

    def test_shrinking_sphere_finds_the_dense_centre(self):
        rng = np.random.default_rng(7)
        p = np.vstack([A.uniform_sphere(rng, 500, 0.05, (1, 1, 1)), A.uniform_sphere(rng, 500, 1.0, (1.4, 1, 1))])
        m = np.ones(1000)
        for name, c in {"reducer": halos.shrinking_sphere(p, m), "reference": groups.peak(p, m)}.items():
            self.assertLess(np.linalg.norm(c - 1), 0.05, name)       # within the dense sphere

    def test_fof_both_paths_and_periodic_wrap(self):
        rng = np.random.default_rng(8)
        box = 4.0
        a = A.uniform_sphere(rng, 60, 0.05, (1, 1, 1))
        b = A.uniform_sphere(rng, 50, 0.05, (0.0, 2, 2)) % box        # straddles x = 0
        bg = rng.random((200, 3)) * box
        p = np.vstack([a, b, bg])
        lab = halos.fof(p, box)
        gr = groups.fof_bfs(p, box)
        self.assertEqual(lab.max() + 1, 2)
        self.assertEqual(len(gr), 2)
        red = sorted(sorted(np.flatnonzero(lab == g).tolist()) for g in range(2))
        self.assertEqual(red, sorted(gr))
        self.assertEqual(sorted(len(g) for g in gr), [50, 60])

    def test_completeness(self):
        edges = np.array([1, 2, 4, 8, 16.0])
        masses = np.r_[np.full(50, 1.5), np.full(80, 3), np.full(40, 6), np.full(20, 12)]
        expect = np.array([100, 85, 42, 21.0])
        self.assertEqual(halos.completeness_limit(masses, expect, edges), 2.0)
        self.assertIsNone(halos.completeness_limit(masses, np.array([50, 80, 40, 20.0]), edges))


class Flows(unittest.TestCase):
    def shell(self, rng, n=40000, r0=1.0, rho=10.0, v=50.0, thick=0.4):
        r = (rng.random(n) * ((r0 + thick) ** 3 - (r0 - thick) ** 3) + (r0 - thick) ** 3) ** (1 / 3)
        d = rng.normal(size=(n, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        vol = 4 / 3 * math.pi * ((r0 + thick) ** 3 - (r0 - thick) ** 3)
        return d * r[:, None], -v * d, np.full(n, rho * vol / n)

    def test_uniform_radial_inflow_both_paths(self):
        rng = np.random.default_rng(9)
        z, r0, rho, v, dr = 22.0, 1.0, 10.0, 50.0, 0.1
        p, vel, m = self.shell(rng, r0=r0, rho=rho, v=v)
        # Mdot_in = 4 pi r^2 rho (v - H r), in Msun/Myr
        exp = 4 * math.pi * r0 ** 2 * rho * (v - A.hubble(z) * r0) * A.KMS_KPC_MYR
        f = flows.shell_flux(p, vel, m, np.zeros(3), np.zeros(3), r0, dr, z)
        fin, fout, _ = gasflow.fluxes(p, vel, m, np.zeros(3), np.zeros(3), r0, dr, z)
        for name, got in (("reducer", f["in"]), ("reference", fin)):
            self.assertAlmostEqual(got / exp, 1, delta=0.02, msg=name)
        self.assertEqual(f["out"], 0.0)
        self.assertAlmostEqual(f["net"], f["in"])

    def test_cosmic_proportion_gives_eta_one(self):
        rng = np.random.default_rng(10)
        z = 22.0
        p, vel, m = self.shell(rng)
        ratio = 0.0493 / (0.3153 - 0.0493)
        gas = {"pos": p, "vel": vel, "mass": m * ratio}
        dm = {"pos": p, "vel": vel, "mass": m}
        f = flows.surface_fluxes(gas, dm, np.zeros(3), np.zeros(3), 1.0, 0.1, z)
        self.assertAlmostEqual(f["eta"], 1.0, places=9)
        self.assertAlmostEqual(f["residual"], 0.0, places=6)

    def test_translation_changes_no_inflow_measure(self):
        a = pipeline.reduce(A.snapshot(11), pipeline.Config(floor=PROVENANCE, run=RUN))
        b = pipeline.reduce(A.snapshot(11, v_shift=(30.0, -20.0, 5.0)), pipeline.Config(floor=PROVENANCE, run=RUN))
        keys = [k for k in a if k[0] == "host"]
        self.assertTrue(keys)
        for k in keys:
            for f in a[k]:
                if f.endswith(("_in", "_out")):
                    self.assertAlmostEqual(a[k][f], b[k][f], places=6, msg=(k, f))

    def test_moving_surface(self):
        # a static field crossed by a surface moving outward at v_s sees inflow v_s rho 4 pi r^2
        rng = np.random.default_rng(12)
        p, _, m = self.shell(rng, v=0.0)
        vel = np.zeros_like(p) - A.hubble(0.0) * p * 0    # z chosen so the Hubble term is small
        z, vs = 0.0, 40.0
        f = flows.shell_flux(p, vel - A.hubble(z) * p, m, np.zeros(3), np.zeros(3), 1.0, 0.1, z, v_s=vs)
        exp = 4 * math.pi * 10.0 * vs * A.KMS_KPC_MYR
        self.assertAlmostEqual(f["in"] / exp, 1, delta=0.02)

    def test_two_stream_incoming_weights(self):
        z = 0.0
        H = A.hubble(z)
        r0 = 1.0
        pos = np.array([[r0, 0, 0], [0, r0, 0], [0, 0, r0]])
        # peculiar radial velocities, Hubble term removed so v_r is exactly -10, -30, +20
        vr = np.array([-10.0, -30.0, 20.0])
        vel = pos * (vr - H * r0)[:, None]
        gas = {"pos": pos, "vel": vel, "mass": np.ones(3), "T": np.array([100.0, 500.0, 9999.0])}
        inc = flows.incoming_state(gas, np.zeros(3), np.zeros(3), r0, 0.1, z)
        self.assertAlmostEqual(inc["T"], (10 * 100 + 30 * 500) / 40)
        T, _ = gasflow.incoming(pos, vel, np.ones(3), gas["T"], np.zeros(3), np.zeros(3), r0, 0.1, z)
        self.assertAlmostEqual(T, (10 * 100 + 30 * 500) / 40)

    def test_potential_profiles(self):
        rng = np.random.default_rng(13)
        n, M, R = 20000, 1e7, 1.0
        p = A.uniform_sphere(rng, n, R)
        m = np.full(n, M / n)
        radii = np.array([0.3, 0.6, 1.5])
        exp = A.potential_uniform_sphere(M, R, radii)
        red = flows.potential_profile(np.zeros(3), p, m, radii, r_max=2.0)
        ref = [gasflow.phi_at(np.zeros(3), p, m, r, 2.0) for r in radii]
        np.testing.assert_allclose(red, exp, rtol=0.01)
        np.testing.assert_allclose(ref, exp, rtol=0.01)
        # point mass
        self.assertAlmostEqual(flows.potential_profile(np.zeros(3), np.zeros((1, 3)), [5.0], [2.0], 3.0)[0],
                               -A.G * 5 / 2)

    def test_deepening_potential_work(self):
        rng = np.random.default_rng(14)
        p = A.uniform_sphere(rng, 5000, 1.0)
        m = np.full(5000, 200.0)
        phi1 = flows.potential_function(np.zeros(3), p, m, 2.0)
        phi2 = flows.potential_function(np.zeros(3), p, 2 * m, 2.0)
        gp = A.uniform_sphere(rng, 300, 0.5)
        gm = np.ones(300)
        w = flows.work_term(gp, gm, np.zeros(3), phi2, phi1, 1.0, 2.0)
        r = np.linalg.norm(gp, axis=1)
        exp = float((gm * (A.potential_uniform_sphere(2e6, 1.0, r) - A.potential_uniform_sphere(1e6, 1.0, r))).sum()) / 2.0
        self.assertAlmostEqual(w / exp, 1, delta=0.02)


class Aperture(unittest.TestCase):
    def test_rotating_contracting_sphere_both_paths(self):
        rng = np.random.default_rng(15)
        z, n, ra = 22.0, 4000, 0.02
        H = A.hubble(z)
        d = A.uniform_sphere(rng, n, ra)
        Apec, om, bulk = -500.0, np.array([0, 0, 2000.0]), np.array([10.0, 0, 0])
        vel = bulk + Apec * d + np.cross(om, d)
        gas = {"pos": d + 0.5, "vel": vel, "mass": np.full(n, 1.0), "width": np.full(n, 1e-4),
               "T": np.full(n, 100.0), "nH": np.full(n, 1e3), "xH2": np.full(n, 1e-3),
               "xe": np.full(n, 1e-4), "level": np.full(n, 8), "phi": np.zeros(n)}
        rec = aperture.record(gas, np.full(3, 0.5), z, phi_c=PROVENANCE.phi_c)
        ref = gasflow.ap_quantities(gas, np.full(3, 0.5), z)
        for name, r in (("reducer", rec), ("reference", ref)):
            self.assertAlmostEqual(r["a"], Apec + H, delta=1.0, msg=name)
            self.assertLess(r["K_res"] / (0.5 * n * (Apec * ra) ** 2), 1e-3, name)
        I = np.array(rec["inertia"])
        # J = I omega up to the sample's small offset of its centre of mass from the centre
        np.testing.assert_allclose(rec["J"], I @ om, atol=1e-4 * np.linalg.norm(I @ om))
        mp = aperture.mapping(rec)
        self.assertAlmostEqual(mp["edge_speed"] / ((Apec + H) * ra), 1, delta=1e-3)
        self.assertFalse(mp["infeasible"])
        self.assertLess(mp["sigma2"], 1e-3 * (Apec * ra) ** 2)       # only sampling residue
        self.assertTrue(rec["finest"])
        self.assertIsNone(rec["centre_v"])

    def test_centre_iteration_and_failure(self):
        rng = np.random.default_rng(16)
        p = A.uniform_sphere(rng, 500, 0.01, (1, 1, 1))
        m = np.ones(500)
        for name, f in (("reducer", aperture.iterate_centre), ("reference", gasflow.ap_centre)):
            c, ok, it = f(p, m, np.array([1.005, 1, 1]))
            self.assertTrue(ok, name)
            self.assertLess(np.linalg.norm(c - 1), 0.002)
            c, ok, it = f(p, m, np.array([3.0, 3, 3]))
            self.assertFalse(ok, name)

    def test_infeasible_flag(self):
        rec = {"mass": 1.0, "a": 0.0, "a_peculiar": 100.0, "mr2": 1.0, "vr_mean": 0.0, "K_res": 0.0,
               "K_bulk_frame": 1.0, "inertia": np.eye(3).tolist(), "J": [0, 0, 0]}
        self.assertTrue(aperture.mapping(rec)["infeasible"])

    def test_sf5_flags(self):
        f = aperture.flags(True, {"E1": True}, False, None)
        self.assertEqual((f["present_at_first_save"], f["left_censored_E1"], f["left_censored_E2"],
                          f["no_backward_centre_velocity"]), (True, True, False, True))


class EnergyModel(unittest.TestCase):
    """Dots, 0054989 item 8: M13's uniform-sphere energies against the measured ones in the
    frame of the fitted proper slope, in both paths."""
    Z, RA = 22.0, 0.02

    def gas(self, d, vel, T=100.0):
        n = len(d)
        return {"pos": d + 0.5, "vel": vel, "mass": np.full(n, 1.0), "width": np.full(n, 1e-4),
                "T": np.full(n, T), "nH": np.full(n, 1e3), "xH2": np.full(n, 1e-3),
                "xe": np.full(n, 1e-4), "level": np.full(n, 8), "phi": np.zeros(n)}

    def both(self, g):
        c = np.full(3, 0.5)
        rec = aperture.record(g, c, self.Z, phi_c=PROVENANCE.phi_c)
        ref = rextra.aperture_full(g, c, self.Z, self.RA, phi_c=PROVENANCE.phi_c)
        return aperture.energy_check(rec), rextra.m13_check(ref, self.RA), rec

    def test_uniform_rotating_homologous_sphere_closes_on_the_injected_dispersion(self):
        rng = np.random.default_rng(31)
        n, sig = 20000, 30.0
        d = A.uniform_sphere(rng, n, self.RA)
        om = np.array([0, 0, 1500.0])
        vel = [5.0, 0, 0] + (-400.0) * d + np.cross(om, d) + rng.normal(0, sig, (n, 3))
        a, b, rec = self.both(self.gas(d, vel))
        for name, ck in (("reducer", a), ("reference", b)):
            self.assertAlmostEqual(ck["sigma2_closing"] / sig ** 2, 1.0, delta=0.05, msg=name)
            self.assertFalse(ck["flag_overcost"] or ck["flag_zero_span"] or ck["flag_singular_inertia"], name)
            self.assertLess(abs(ck["resid_W"]), 0.02, name)   # a uniform sphere's self-energy
        for k in a:
            self.assertAlmostEqual(a[k], b[k], delta=1e-9 * max(1.0, abs(a[k])), msg=k)

    def test_closing_dispersion_sensitivity(self):
        # with the bulk and spin terms held, sigma^2 moves by dK / (1.5 M) in both paths
        rng = np.random.default_rng(32)
        n = 8000
        d = A.uniform_sphere(rng, n, self.RA)
        g = self.gas(d, (-400.0) * d + rng.normal(0, 20.0, (n, 3)))
        c = np.full(3, 0.5)
        rec, ref = (aperture.record(g, c, self.Z, phi_c=PROVENANCE.phi_c),
                    rextra.aperture_full(g, c, self.Z, self.RA, phi_c=PROVENANCE.phi_c))
        for q, check in ((rec, aperture.energy_check), (ref, lambda x: rextra.m13_check(x, self.RA))):
            s0 = check(q)["sigma2_closing"]
            for dK in (-50.0, 120.0):
                s1 = check(dict(q, K_proper_frame=q["K_proper_frame"] + dK))["sigma2_closing"]
                self.assertAlmostEqual(s1 - s0, dK / (1.5 * n), places=9)

    def test_concentrated_homologous_cloud_overcosts_the_uniform_model(self):
        # the projection closes exactly (no residual motion), yet the uniform-sphere bulk term
        # 0.3 M (a r_a)^2 is more than the measured kinetic energy: sigma^2 < 0, flagged
        rng = np.random.default_rng(33)
        n = 5000
        u = rng.random(n) ** 3                       # mass concentrated toward the centre
        dirs = rng.normal(size=(n, 3))
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        d = dirs * (u * self.RA)[:, None]
        a, b, rec = self.both(self.gas(d, (-400.0) * d))
        self.assertLess(rec["K_res"], 0.05 * rec["K_proper_frame"])   # only the sample's offset
        for ck in (a, b):
            self.assertTrue(ck["flag_overcost"])
            self.assertLess(ck["sigma2_closing"], 0)

    def test_zero_span_and_singular_inertia_are_flagged(self):
        rng = np.random.default_rng(34)
        dirs = rng.normal(size=(200, 3))
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        a, b, _ = self.both(self.gas(dirs * self.RA / 2, rng.normal(0, 1, (200, 3))))
        self.assertTrue(a["flag_zero_span"] and b["flag_zero_span"])
        line = np.zeros((50, 3))
        line[:, 0] = np.linspace(-self.RA / 2, self.RA / 2, 50)
        a, b, _ = self.both(self.gas(line, rng.normal(0, 1, (50, 3))))
        self.assertTrue(a["flag_singular_inertia"] and b["flag_singular_inertia"])
        self.assertTrue(np.isnan(a["K_model_spin"]) and np.isnan(b["K_model_spin"]))


class SurfaceTerm(unittest.TestCase):
    """Dots, 0054989 item 8: the whole centred shell, in the frame of the mass within R_200."""

    def test_hand_value_from_the_whole_centred_shell(self):
        rng = np.random.default_rng(35)
        R, v, n = 1.0, 30.0, 4000
        r = rng.uniform(0.95 * R, 1.05 * R, n)
        dirs = rng.normal(size=(n, 3))
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        pos, vel = dirs * r[:, None], dirs * v
        m = np.full(n, 2.0)
        expect = 4 * math.pi * R ** 3 * (m.sum() * v * v) / (4 * math.pi * R * R * 0.1 * R)
        zero = np.zeros(n)
        cell = np.zeros(n, bool)
        self.assertAlmostEqual(binding.surface_term(pos, vel, m, zero, cell, np.zeros(3), R) / expect, 1, places=9)
        self.assertAlmostEqual(rextra.whole_shell_surface(pos, vel, m, zero, cell, np.zeros(3), R, np.zeros(3)) / expect,
                               1, places=9)
        inside = r <= R                               # the old one-sided input gave about half
        self.assertLess(binding.surface_term(pos[inside], vel[inside], m[inside], zero[inside], cell[inside],
                                             np.zeros(3), R) / expect, 0.6)

    def test_a_common_boost_changes_nothing_in_either_path(self):
        s = A.snapshot(23)
        b = A.snapshot(23, v_shift=(40.0, -25.0, 10.0))
        for build in BOTH:
            h0 = {k: v for k, v in build(s).items() if k[0] == "host"}
            h1 = {k: v for k, v in build(b).items() if k[0] == "host"}
            for k in h0:
                for f in ("surface", "K", "proxy", "r0.1_gas_in", "r0.1_gas_out", "r0.1_inc_e_kinetic"):
                    self.assertAlmostEqual(h1[k][f], h0[k][f], delta=1e-6 * abs(h0[k][f]) + 1e-9, msg=(build, f))


class Periodic(unittest.TestCase):
    """Dots, 0054989 item 8: a halo translated through the box faces gives the same records."""

    def shifted(self, s, cells):
        g = s.gas
        shape = s.grid_shape
        w = s.box / shape[0]
        sh = cells * w
        out = copy.deepcopy(s)
        out.dm["pos"] = (s.dm["pos"] + sh) % s.box
        for k in ("vel", "mass", "width", "T", "nH", "xH2", "xe", "level", "phi", "potential"):
            a = np.asarray(g[k])
            grid = a.reshape(shape + a.shape[1:])
            out.gas[k] = np.roll(grid, cells, axis=(0, 1, 2)).reshape(a.shape)
        out.tracers["pos"] = (np.asarray(s.tracers["pos"]) + sh) % s.box
        out.tracers["cell"] = cell_index(out.tracers["pos"], s.box, shape)
        return out, sh

    def test_halo_through_the_corner(self):
        s = A.snapshot(24)
        t, sh = self.shifted(s, 10)                   # the halo centre moves to the box corner
        for build in BOTH:
            a, b = build(s), build(t)
            ha = {k: v for k, v in a.items() if k[0] == "host"}
            hb = {k: v for k, v in b.items() if k[0] == "host"}
            self.assertEqual(set(ha), set(hb))
            for k in ha:
                self.assertEqual(ha[k]["dm_ids"], hb[k]["dm_ids"])
                np.testing.assert_allclose(np.mod(np.asarray(ha[k]["centre"]) + sh, s.box), hb[k]["centre"],
                                           atol=1e-9)
                for f in ("R200", "M200", "W", "K", "proxy", "surface", "offset", "r0.1_gas_in", "r0.2_dm_net",
                          "rho_dm_local", "shape_ba", "tide"):
                    self.assertAlmostEqual(ha[k][f], hb[k][f], delta=1e-7 * abs(ha[k][f]) + 1e-12, msg=(build, f))
            for kind in ("core", "labelled"):
                ca = sorted(round(v["mass"], 9) for k, v in a.items() if k[0] == kind)
                cb = sorted(round(v["mass"], 9) for k, v in b.items() if k[0] == kind)
                self.assertEqual(ca, cb, (build, kind))
            ua = {k: v["unit"] for k, v in a.items() if k[0] == "unit"}
            ub = {k: v["unit"] for k, v in b.items() if k[0] == "unit"}
            self.assertEqual(ua, ub, build)


class Masks(unittest.TestCase):
    def test_x_h2_conversion(self):
        self.assertAlmostEqual(float(cores.x_h2(0.152, 1.0)), 0.152 / (2 * 0.76))
        self.assertAlmostEqual(float(regions.h2_fraction(0.152, 1.0)), 0.152 / (2 * 0.76))

    def test_linking_case_a_two_cold_regions_in_one_component(self):
        s = A.snapshot(17)
        red = pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN))
        ref = record.build(s, PROVENANCE, RUN)
        for name, r in (("reducer", red), ("reference", ref)):
            cores_ = [k for k in r if k[0] == "core"]
            lab = [k for k in r if k[0] == "labelled"]
            self.assertEqual(len(cores_), 1, name)
            self.assertEqual(len(lab), 2, name)
            self.assertTrue(r[cores_[0]]["labelled"])
            m0, m1 = (set(r[k]["members"]) for k in lab)
            self.assertFalse(m0 & m1, name)                 # each its own members
            self.assertTrue(m0 and m1, name)

    # Dots, 0054989 item 1: plan 5.1's cuts are inclusive; at the density and H2 limits a
    # cell at 400 K passes both masks, 500 K only E1, 501 K neither. Answers by hand.
    BOUNDARY = [(400.0, True, True), (500.0, True, False), (501.0, False, False),
                (450.0, True, False), (399.9, True, True)]

    def boundary_snapshot(self, temps, nH=100.0, xh2=1e-4):
        n = 2 * len(temps) + 1
        shape = (n, 1, 1)
        idx = np.indices(shape).reshape(3, -1).T
        ng = n
        T = np.full(ng, 2000.0)
        nh = np.full(ng, 1.0)
        x = np.full(ng, 1e-6)
        for i, t in enumerate(temps):            # isolated cells at x = 1, 3, 5, ...
            T[2 * i + 1], nh[2 * i + 1], x[2 * i + 1] = t, nH, xh2
        gas = {"pos": (idx + 0.5) * 0.1, "vel": np.zeros((ng, 3)), "mass": np.ones(ng),
               "width": np.full(ng, 0.1), "T": T, "nH": nh, "xH2": x, "xe": np.full(ng, 1e-4),
               "level": np.full(ng, 8), "phi": np.zeros(ng), "potential": np.zeros(ng)}
        dm = {"pos": np.array([[0.05, 0.05, 0.05]]), "vel": np.zeros((1, 3)), "mass": np.ones(1),
              "id": np.array([1]), "width": np.full(1, 0.1)}
        return A.Snapshot(30.0, 100.0, 0.1 * n, dm, gas, {"id": [], "pos": [], "flag": [], "cell": []},
                          shape, run=RUN.identity())

    def masks_of(self, rec):
        cells = lambda kind: {k[1] for k in rec if k[0] == kind}
        return cells("core"), cells("labelled")

    def test_frozen_cuts_inclusive_in_both_paths(self):
        temps = [t for t, _, _ in self.BOUNDARY]
        s = self.boundary_snapshot(temps)
        for name, rec in (("reducer", pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN))), ("reference", record.build(s, PROVENANCE, RUN))):
            e1, lab = self.masks_of(rec)
            for i, (t, in_e1, in_lab) in enumerate(self.BOUNDARY):
                cell = 2 * i + 1
                self.assertEqual(cell in e1, in_e1, (name, t, "E1"))
                self.assertEqual(cell in lab, in_lab, (name, t, "label"))

    def test_density_and_abundance_limits_inclusive_in_both_paths(self):
        for nH, xh2, ok in ((100.0, 1e-4, True), (99.99, 1e-4, False), (100.0, 0.99e-4, False)):
            s = self.boundary_snapshot([400.0], nH, xh2)
            for name, rec in (("reducer", pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN))), ("reference", record.build(s, PROVENANCE, RUN))):
                e1, lab = self.masks_of(rec)
                self.assertEqual(1 in e1, ok, (name, nH, xh2))
                self.assertEqual(1 in lab, ok, (name, nH, xh2))

    def test_reducer_mask_functions_at_the_limits(self):
        T = np.array([400.0, 500.0, 501.0])
        one = np.full(3, 100.0), np.full(3, 1e-4)
        self.assertEqual(cores.e1_mask(one[0], T, one[1]).tolist(), [True, True, False])
        self.assertEqual(cores.label_mask(one[0], T, one[1]).tolist(), [True, False, False])

    def test_hot_bridge_splits_e1_in_both_paths(self):
        # the fixture's bridge at 1,000 K fails E1, so the block is two cores, each labelled
        s = A.snapshot(17, bridge_T=1000.0)
        for name, r in (("reducer", pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN))), ("reference", record.build(s, PROVENANCE, RUN))):
            self.assertEqual(len([k for k in r if k[0] == "core"]), 2, name)
            self.assertEqual(len([k for k in r if k[0] == "labelled"]), 2, name)
            self.assertTrue(all(r[k]["labelled"] for k in r if k[0] == "core"), name)

    def test_planted_strict_inequality_is_caught(self):
        # a one-sided T < 400 in the reducer's label is a disagreement on the boundary snapshot
        s = self.boundary_snapshot([400.0, 300.0])
        real = cores.label_mask
        with mock.patch("experiments.stg04_3d.reducer.cores.label_mask",
                        lambda nH, T, x, *a, **k: real(nH, T, x, *a, **k) & (np.asarray(T) < 400.0)):
            red = pipeline.reduce(s, pipeline.Config(floor=PROVENANCE, run=RUN))
        self.assertNotEqual(self.masks_of(red)[1], self.masks_of(record.build(s, PROVENANCE, RUN))[1])

    def test_label_components_against_flood_fill(self):
        rng = np.random.default_rng(18)
        mask = rng.random((9, 9, 9)) < 0.35
        a, na = cores.label_components(mask)
        b, nb = regions.flood(mask)
        self.assertEqual(na, nb)
        pa = {tuple(sorted(np.flatnonzero(a.reshape(-1) == k))) for k in range(1, na + 1)}
        pb = {tuple(sorted(np.flatnonzero(b.reshape(-1) == k))) for k in range(1, nb + 1)}
        self.assertEqual(pa, pb)

    def test_linking_case_b_three_units_no_majority(self):
        # members from three units, 4 / 3 / 3 of 10: no strict majority -> ambiguous, and
        # exactly those three units become unknown
        core = p1.LabelledCore(tuple(["u1"] * 4 + ["u2"] * 3 + ["u3"] * 3), 1.0)
        self.assertEqual(p1.core_status(core), ("ambiguous", None))
        out = p1.unit_outcomes(["u1", "u2", "u3", "u4"], [core])
        self.assertEqual({u for u, o in out.items() if o == p1.UNKNOWN}, {"u1", "u2", "u3"})
        self.assertEqual(out["u4"], p1.NEGATIVE)


class Links(unittest.TestCase):
    def test_merger_shares_main_progenitor_and_lost_link(self):
        ids = np.arange(10)
        prev = np.array([0, 0, 0, 0, 1, 1, 1, 2, 2, 2])
        now = np.array([0, 0, 0, 0, 0, 0, 1, -1, -1, 1])
        prog, desc = links.host_links(prev, now, ids, ids)
        self.assertEqual(prog[0], {0: 4 / 6, 1: 2 / 6})
        self.assertEqual(links.main_progenitor(prog[0]), (0, True))
        self.assertEqual(desc[0], 0)
        self.assertEqual(desc[1], 0)        # 2 of 3 is a strict majority
        self.assertIsNone(desc[2])          # 1 of 3 in a group: lost link
        self.assertEqual(links.main_progenitor({0: 0.5, 1: 0.5})[1], False)

    def test_core_split_and_merge(self):
        prev = {7: [1, 2, 3, 4, 5, 6], 8: [10, 11]}
        now = {1: [1, 2, 3, 4], 2: [5, 6], 3: [10, 11, 20]}
        ids, rec, nxt = links.core_links(prev, now, 100)
        self.assertEqual(ids[1], 7)          # the largest share keeps the ID
        self.assertEqual(ids[2], 100)        # the other piece gets a new ID ...
        self.assertEqual(rec[100], [7])      # ... recording its parent
        self.assertEqual(ids[3], 8)
        ids, rec, _ = links.core_links({7: [1, 2], 8: [3, 4, 5]}, {1: [1, 2, 3, 4, 5]}, 100)
        self.assertEqual(rec[ids[1]], [7, 8])

    def test_unit_assignment_smallest_ratio_on_overlap(self):
        u = links.assign_units(np.array([[0.5, 0, 0], [3.5, 0, 0]]), [[0, 0, 0], [1, 0, 0]], [1.0, 2.0])
        self.assertEqual(u.tolist(), [1, -1])  # 0.5/1 against 0.5/2


class Ledger(unittest.TestCase):
    def test_hand_case(self):
        F = ledger.Fate
        iv = ledger.Interval({"a": F("event"), "b": F("merger", "used up"), "c": F("loss", "lost link"),
                              "d": F("linked"), "e": F("linked")}, entrants=2, dt_myr=1.1, volume=8.0,
                             entrant_events=1)
        out = ledger.ledger(iv)
        self.assertEqual((out["A"], out["C"], out["events"]), (5, 4, 1))
        self.assertAlmostEqual(out["h"], 0.25)
        self.assertAlmostEqual(out["censoring"], 0.2)
        self.assertAlmostEqual(out["rate_per_myr"], -math.log(0.75) / 1.1)
        self.assertEqual(out["losses"], {"lost link": 1})
        self.assertEqual(out["mergers"], {"used up": 1})
        self.assertAlmostEqual(out["site_rate"], 2 / (8.0 * 1.1))

    def test_empty_sets_are_unavailable(self):
        out = ledger.ledger(ledger.Interval({}))
        self.assertEqual((out["h"], out["censoring"]), (ledger.UNAVAILABLE, ledger.UNAVAILABLE))
        out = ledger.ledger(ledger.Interval({"a": ledger.Fate("loss", "missed dump")}))
        self.assertEqual(out["h"], ledger.UNAVAILABLE)
        self.assertEqual(out["censoring"], 1.0)

    def test_h_one_gives_no_rate(self):
        self.assertIsNone(ledger.ledger(ledger.Interval({"a": ledger.Fate("event")}))["rate_per_myr"])

    def test_unresolved_order_carried_both_ways(self):
        out = ledger.ledger(ledger.Interval({"a": ledger.Fate("merger", "at risk", unresolved_order=True),
                                             "b": ledger.Fate("linked")}))
        a, b = out["assignments"]
        self.assertEqual((a["events"], b["events"]), (0, 1))

    def test_merger_rules(self):
        S = ledger
        self.assertEqual(S.descendant_status([S.USED_UP, S.UNKNOWN]), S.USED_UP)     # S-M2
        self.assertEqual(S.descendant_status([S.AT_RISK, S.UNKNOWN]), S.UNKNOWN)     # S-M3
        self.assertEqual(S.descendant_status([S.AT_RISK, S.AT_RISK]), S.AT_RISK)     # S-M4

    def test_occupation_fractions_are_separate(self):
        o = ledger.occupation([True, False, False, False], [5.0, 2.0, None, 9.5], 10.0, 1.0)
        self.assertEqual((o["S-O1"], o["S-O2"], o["S-O3"]), (0.25, 0.75, 0.25))

    def test_brackets(self):
        b = ledger.bracket([False, False, True, True])
        self.assertEqual((b["lower"], b["upper"], b["left_censored"]), (1, 2, False))
        self.assertTrue(ledger.bracket([True, True])["left_censored"])
        b = ledger.bracket([False, None, True])
        self.assertTrue(b["widened"])
        b = ledger.bracket([None, False, False, None])
        self.assertTrue(b["right_censored"])
        self.assertEqual(b["coverage"], (1, 2, [0, 3]))


class Clumps(unittest.TestCase):
    def test_sigo_outside_halos(self):
        n = 10
        rho = np.zeros((n, n, n))
        rho[2:4, 2:4, 2:4] = 10.0
        idx = np.indices(rho.shape).reshape(3, -1).T
        pos = (idx + 0.5) * 1.0
        mass = np.where(rho.reshape(-1) > 0, 1e4, 1.0)
        found = clumps.find(rho, mass, pos, 5.0)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["gas_mass"], 8e4)
        ok, n_dm = clumps.sigo(found[0], np.array([[3.0, 3, 3]]), np.array([1e3]), [], [], 1.0)
        self.assertTrue(ok)
        ok, _ = clumps.sigo(found[0], np.zeros((0, 3)), np.zeros(0), [np.array([3.0, 3, 3])], [5.0], 1.0)
        self.assertFalse(ok)


# ------------------------------------------------------------- the two paths together

TOL = {"W": (1e-9, 0), "proxy": (1e-9, 0), "E": (1e-9, 0), "K": (1e-9, 0), "R200": (1e-6, 0),
       "M200": (1e-6, 0), "centre": (1e-9, 1e-12)}


class BothPaths(unittest.TestCase):
    def setUp(self):
        self.snap = A.snapshot(19)

    def test_agree_on_every_key_and_field(self):
        c = compare(pipeline.reduce(self.snap, pipeline.Config(floor=PROVENANCE, run=RUN)), record.build(self.snap, PROVENANCE, RUN), rtol=1e-6, atol=1e-9,
                    tolerances=TOL)
        self.assertTrue(c.agree, (c.only_left[:5], c.only_right[:5], c.differ[:5]))

    def test_tracer_units_at_a_decision_date(self):
        red = pipeline.reduce(self.snap, pipeline.Config(floor=PROVENANCE, run=RUN))
        units = [k for k in red if k[0] == "unit"]
        self.assertEqual(len(units), len(self.snap.tracers["id"]))
        self.assertTrue(any(red[k]["unit"] >= 0 for k in units))

    def planted(self, patch_target, new):
        with mock.patch(patch_target, new):
            red = pipeline.reduce(self.snap, pipeline.Config(floor=PROVENANCE, run=RUN))
            ref = record.build(self.snap, PROVENANCE, RUN)
        return compare(red, ref, rtol=1e-6, atol=1e-9, tolerances=TOL)

    def test_planted_wrong_unit_factor_in_reference(self):
        self.assertFalse(self.planted("experiments.stg04_3d.reference.const.GRAV", rconst.GRAV * 1.01).agree)

    def test_planted_wrong_unit_factor_in_reducer(self):
        self.assertFalse(self.planted("experiments.stg04_3d.reducer.constants.KMS_TO_KPC_PER_MYR",
                                      1.0227e-3 * 1.02).agree)

    def test_planted_shifted_centre_in_reducer(self):
        real = halos.shrinking_sphere
        c = self.planted("experiments.stg04_3d.reducer.halos.shrinking_sphere",
                         lambda *a, **k: real(*a, **k) + 0.003)
        self.assertTrue(any(f == "centre" for _, f, _, _ in c.differ))

    def test_planted_off_by_one_mask_cut_in_reference(self):
        from experiments.stg04_3d.reference import amr
        real = amr.Hierarchy.regions
        c = self.planted("experiments.stg04_3d.reference.amr.Hierarchy.regions",
                         lambda self, m: real(self, np.roll(np.asarray(m), 1)))
        self.assertFalse(c.agree)

    def test_planted_dropped_key(self):
        red = pipeline.reduce(self.snap, pipeline.Config(floor=PROVENANCE, run=RUN))
        ref = record.build(self.snap, PROVENANCE, RUN)
        k = next(k for k in ref if k[0] == "labelled")
        del ref[k]
        c = compare(red, ref)
        self.assertEqual(c.only_left, [k])


class Independence(unittest.TestCase):
    """Dots a0f8f7a item 2: the two paths share no project code but the HDF5 reader,
    checked on their transitive dependency trees."""
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # the reader, and the run's floor provenance it reads beside the dumps (readers/floor.py:
    # T1's frozen threshold and digests, an input both paths take, not a reduction)
    ALLOWED = {"experiments.stg04_3d.readers.hdf5", "experiments.stg04_3d.readers",
               "experiments.stg04_3d.readers.floor"}

    def deps(self, package):
        seen, todo = set(), [f"experiments.stg04_3d.{package}.{f[:-3]}"
                             for f in os.listdir(os.path.join(self.ROOT, package))
                             if f.endswith(".py") and not f.startswith("test_")]
        while todo:
            mod = todo.pop()
            if mod in seen:
                continue
            seen.add(mod)
            rel = mod.replace("experiments.stg04_3d.", "").replace(".", os.sep)
            path = os.path.join(self.ROOT, rel + ".py")
            if not os.path.exists(path):
                path = os.path.join(self.ROOT, rel, "__init__.py")
                if not os.path.exists(path):
                    seen.discard(mod)          # an imported name, not a module
                    continue
            with open(path) as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("experiments"):
                    todo.append(node.module)
                    todo.extend(f"{node.module}.{a.name}" for a in node.names)
                elif isinstance(node, ast.Import):
                    todo.extend(a.name for a in node.names if a.name.startswith("experiments"))
        return {m for m in seen if m.startswith("experiments.stg04_3d")}

    def test_no_shared_project_code_but_the_reader(self):
        red, ref = self.deps("reducer"), self.deps("reference")
        own = lambda s, pkg: {m for m in s if not m.startswith(f"experiments.stg04_3d.{pkg}")}
        shared = own(red, "reducer") & own(ref, "reference")
        self.assertLessEqual(shared, self.ALLOWED, shared)
        self.assertFalse({m for m in red if m.startswith("experiments.stg04_3d.reference")})
        self.assertFalse({m for m in ref if m.startswith("experiments.stg04_3d.reducer")})
        for pkg, s in (("reducer", red), ("reference", ref)):
            self.assertFalse({m for m in own(s, pkg) if m.startswith("experiments.stg04_3d.common")}, pkg)


if __name__ == "__main__":
    unittest.main()


class NoChemistry(unittest.TestCase):
    """A test dump without species (the T1 pancake): masks, cores and labels are unknown on both
    paths, never false, even in a cold dense cell holding tracers (Dots' review of 4fa1679, item 3)."""

    def setUp(self):
        import dataclasses
        snap = A.snapshot(19)
        gas = dict(snap.gas, xH2=np.full(len(snap.gas["mass"]), np.nan), xe=np.full(len(snap.gas["mass"]), np.nan))
        gas.pop("species", None)
        self.snap = dataclasses.replace(snap, gas=gas, unavailable={"species": "no chemistry in this test dump"})
        self.with_chem = snap

    def test_unknown_on_both_paths(self):
        red = pipeline.reduce(self.snap, pipeline.Config(floor=PROVENANCE, run=RUN))
        ref = record.build(self.snap, PROVENANCE, RUN)
        full = pipeline.reduce(self.with_chem, pipeline.Config(floor=PROVENANCE, run=RUN))
        self.assertTrue(any(k[0] == "core" for k in full))          # the same dump with chemistry has cores
        for out in (red, ref):
            self.assertFalse(out[("chemistry", 0)]["available"])
            self.assertFalse(any(k[0] in ("core", "labelled") for k in out))
            trs = [v for k, v in out.items() if k[0] == "tracer"]
            self.assertTrue(trs)
            for v in trs:
                for f in ("e1", "label", "xH2", "xe"):
                    self.assertNotIn(f, v)
                    self.assertIn(f, v["unavailable"])
        # a cold dense cell's tracer: E1 there with chemistry, unknown without
        cold = [k for k, v in full.items() if k[0] == "tracer" and v["e1"]]
        self.assertTrue(cold)
        self.assertNotIn("e1", red[cold[0]])
        for out in (red, ref):
            for k, v in out.items():
                if k[0] == "host":
                    self.assertFalse([f for f in v if "xH2" in f or "_xe_" in f], k)
        self.assertTrue(compare(red, ref, rtol=1e-6, atol=1e-9, tolerances=TOL).agree)

    def test_claimed_chemistry_must_be_finite(self):
        import dataclasses
        bad = dataclasses.replace(self.snap, unavailable={})
        with self.assertRaises(ValueError):
            pipeline.reduce(bad, pipeline.Config(floor=PROVENANCE, run=RUN))
        with self.assertRaises(ValueError):
            record.build(bad, PROVENANCE, RUN)
