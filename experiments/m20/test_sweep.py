"""M20 sweep driver and scorer (sweep-plan.json). Code checks on short runs and synthetic records
only; none is physical evidence."""
import io
import json
import os
import pickle
import tempfile
import unittest
from unittest import mock

import numpy as np

from experiments.m17 import collapse as c17
from experiments.m19 import collapse as cl19, run as rn
from experiments.m20 import sweep as sw, sweepscore as sc

MSUN, PC = sw.MSUN, sw.PC


def small(point="base", N=64, scale=1., machine="cloud"):
    """A plan-shaped spec at a test resolution (the plan's walls kept)."""
    return dict(sw._spec(point, N=2048, scale=scale, machine=machine), N=N)


class Plan(unittest.TestCase):
    def test_points_and_runs(self):
        with open(sw.PLAN) as fh:
            plan = json.load(fh)
        pts = plan["points"]
        names = [k for g in ("one_at_a_time", "m13_states", "host") for k in pts[g]
                 if k not in ("note", "not_run")]
        self.assertEqual(sorted(names), sorted(sw.POINTS))
        self.assertEqual(len(sw.POINTS), 20)
        self.assertEqual(list(plan["convergence_subset"]["points"]), list(sw.CONVERGENCE_POINTS))
        self.assertEqual(list(plan["sensitivity_subset"]["points"]), list(sw.SENSITIVITY_POINTS))
        self.assertEqual(len(sw.RUNS), 32)
        host = plan["runs_and_limits"]["host"]
        for machine in sw.MACHINES:
            mine = [n for n, s in sw.RUNS.items() if s["machine"] == machine]
            self.assertIn(f"({len(mine)} runs", host[machine])
        self.assertEqual(sw.RUNS["base"]["machine"], sw.RUNS["base_control"]["machine"])
        for p in sw.CONVERGENCE_POINTS:
            self.assertEqual(sw.RUNS[f"{p}_3072"]["seed_wall_hours"], 72)
            self.assertEqual(sw.RUNS[f"{p}_1024"]["seed_wall_hours"], 48)
        self.assertEqual(sw.RUNS["n1e5_x10"]["hm_ff_scale"], 10.)

    def test_clouds(self):
        env = sw._envelopes()
        b = env["boundary_reported"]
        self.assertAlmostEqual(sw.free_fall_time("base")/rn.MYR, b["t_ff_myr"], delta=1e-12)
        for name, n in (("n1e3", 1e3), ("n1e5", 1e5), ("base", b["n_H_cm3"])):
            c = sw.cloud_values(name)
            ratio = (c["radius_pc"]/b["radius_pc"])**-3*c["mass_msun"]/b["mass_msun"]
            self.assertAlmostEqual(ratio*b["n_H_cm3"]/n, 1., delta=1e-12)
        for name, M in (("M4750", 4750.), ("M76000", 76000.)):
            c = sw.cloud_values(name)
            self.assertEqual(c["mass_msun"], M)
            self.assertAlmostEqual(sw.free_fall_time(name), sw.free_fall_time("base"), delta=1e-9*sw.free_fall_time("base"))
        self.assertEqual(sw.cloud_values("T600")["T"], 600.)
        self.assertEqual(sw.cloud_values("v2p5")["v_kms"], -2.5)
        alts = {a["name"]: a["envelope_state"] for a in env["matched_envelope_alternatives"]}
        for name in sw.M13_STATES:
            c, a = sw.cloud_values(name), alts[name]
            self.assertEqual((c["mass_msun"], c["radius_pc"], c["T"], c["v_kms"], c["x2"], c["xe"]),
                             (a["mass_msun"], a["radius_pc"], a["T_K"], a["radial_velocity_kms"], a["x_H2"], a["x_e"]))
        s = sw.start("n1e3", 64)
        self.assertAlmostEqual(np.sum(s["dm"])/(19000*MSUN), 1., delta=1e-12)
        self.assertAlmostEqual(s["r"][-1]/(sw.cloud_values("n1e3")["radius_pc"]*PC), 1., delta=1e-12)

    def test_halo_masses_inside_clouds(self):
        """The plan's numbers, computed from the halo definitions at drafting."""
        want = {("base_acting", "base"): 1612, ("base_acting_c10", "base"): 9719,
                ("base_acting_m1e7", "base"): 3567, ("n1e3_acting", "n1e3"): 7077,
                ("n1e5_acting", "n1e5"): 357}
        for (point, cloud), m in want.items():
            h = sw.host(sw.RUNS[point]).halo
            got = h.mass(sw.cloud_values(cloud)["radius_pc"]*PC)/MSUN
            self.assertEqual(round(got), m)
        self.assertEqual(sw.host(sw.RUNS["base_control"]).setting, "control")
        self.assertIsNone(sw.host(sw.RUNS["base"]).halo)


class Driver(unittest.TestCase):
    def test_reproduces_m19_none_2048(self):
        """Plan code.driver_fixes: at the baseline the driver reproduces M19's none_2048
        trajectory to 1e-9 relative over its first 2,000 steps (no limit retry occurs)."""
        a, _ = sw.build(sw.RUNS["base"])
        b = cl19.build(cl19.pilot_cloud(2048, density="uniform"), host=rn.host("none"))
        for _ in range(2000):
            a.step()
            b.step()
        self.assertEqual((a.steps, a.T_retries), (2000, 0))
        self.assertLessEqual(abs(a.t-b.t), 1e-9*b.t)
        for f in sw.HOSTCHECK_FIELDS:
            x, y = getattr(a, f), getattr(b, f)
            np.testing.assert_allclose(x, y, rtol=1e-9, atol=0, err_msg=f)

    def test_snapshot_restore_is_complete(self):
        m, _ = sw.build(small("base_acting"))
        for _ in range(30):
            m.step()
        twin = sw.Collapse.load(_roundtrip(m))
        snap = m._snapshot()
        dt = m.timestep()
        m.step(dt)
        m._restore(snap)
        m.step(dt)
        twin.step(dt)
        for a in m._ARRAYS:
            np.testing.assert_array_equal(getattr(m, a), getattr(twin, a), err_msg=a)
        for a in m._SCALARS:
            self.assertEqual(getattr(m, a), getattr(twin, a), a)

    def test_accepted_step_temperature_limit(self):
        """Dots' R1 fixture: fixed-density cooling. M19 accepts a 25% drop on its first step;
        the sweep's step is undone and halved until the change is within the limit."""
        r = np.linspace(0., 1e12, 33)
        dm = c17.VOL*np.diff(r**3)*1e-12
        ph = cl19.Physics(hydro=False, chemistry=False, lines=False, kappa_planck=1., kappa_rosseland=1e-4)
        old = cl19.Collapse(r, np.zeros(33), dm, T=1e4, x2=0., xe=1., physics=ph)
        new = sw.Collapse(r, np.zeros(33), dm, T=1e4, x2=0., xe=1., physics=ph)
        dt = old.timestep()
        old.step(dt)
        self.assertGreater(old.dT_frac, .2)
        taken = new.step(dt)
        self.assertLessEqual(new.dT_frac, new.nu.max_fractional_T_change)
        self.assertGreater(new.T_retries, 0)
        self.assertEqual(taken, dt*.5**new.T_retries)
        self.assertEqual(new.steps, 1)
        self.assertLess(abs(new.energy()["total"]/new.E0-1), 1e-9)

    def test_binding_uses_the_true_halo_potential(self):
        """Dots' R4: with the halo acting the initial baseline gas is all bound by escape
        energy; M19's shifted psi leaves part of it unbound. Gas-only binding has no halo term."""
        m, _ = sw.build(small("base_acting", N=256))
        e, vc = m.specific_energy()
        eg, _ = m.gas_specific_energy()
        rc = .5*(m.r[:-1]+m.r[1:])
        h = m.host.halo
        np.testing.assert_allclose(e, eg+h.psi(rc)+h.phi0(), rtol=1e-12)
        e19, _ = cl19.Collapse.specific_energy(m)
        np.testing.assert_allclose(e19, eg+h.psi(rc), rtol=1e-12)
        M = float(np.sum(m.dm))
        self.assertEqual(m.bound_infalling_mass(), float(np.sum(m.dm[(e < 0) & (vc < 0)])))
        self.assertAlmostEqual(m.bound_infalling_mass()/M, 1., delta=1e-12)
        self.assertLess(float(np.sum(m.dm[(e19 < 0) & (vc < 0)]))/M, 1.)
        for point in ("base", "base_control"):
            n, _ = sw.build(small(point, N=256))
            e1, _ = n.specific_energy()
            e2, _ = n.gas_specific_energy()
            np.testing.assert_array_equal(e1, e2)

    def test_budget_closes(self):
        m, _ = sw.build(small("base_acting"))
        M0 = float(np.sum(m.dm))
        m.create_sink(.3*PC)
        self.assertGreater(m.k, 0)
        for _ in range(20):
            m.step()
        b = sw.budget(m, M0)
        self.assertLess(b["closure"], 1e-12)
        self.assertGreater(b["sink"], 0.)


def _roundtrip(model):
    import io
    buf = io.BytesIO()
    model.save(buf)
    buf.seek(0)
    return buf


class FakeTracker(c17.SupportTracker):
    """Confirms support after five steps with made-up but well-formed fields (driver test only)."""

    def update(self, model, dt):
        super().update(model, dt)
        if self.first_confirmed is None and model.steps >= 5:
            self.first_confirmed = dict(
                time=model.t, window_start=0., accumulated_sound_crossings=1., core_shells=5,
                core_mass=float(np.sum(model.dm[:5])), core_radius=float(model.r[5]), sound_crossing_time=1.,
                inner_max_mach=0., inner_force_residual_rms=0., inner_viscous_fraction_rms=0.,
                outer_infall_mach=1., outer_inward_flux=1., tracked_inner_shells=5,
                tracked_inner_mass=float(np.sum(model.dm[:5])), tracked_inner_radius=float(model.r[5]))


class RunLoop(unittest.TestCase):
    def test_seed_deadline_resume_and_identity(self):
        with tempfile.TemporaryDirectory() as d:
            spec = small()
            r = sw.run("base", d, spec=spec, max_steps=20, log=io.StringIO())
            self.assertEqual(r["seed_reason"], "deadline_steps")
            self.assertIsNone(r["inflow"])
            for f in sc.FILES+("checkpoint.pkl", "initial.npz"):
                self.assertTrue(os.path.exists(os.path.join(d, f)), f)
            r2 = sw.run("base", d, spec=spec, resume=True, max_steps=40, log=io.StringIO())
            self.assertEqual((r2["resumes"], r2["seed_steps"]), (1, 40))
            with self.assertRaises(SystemExit):
                sw.run("base", d, spec=small("base_acting"), resume=True, max_steps=60, log=io.StringIO())
            with self.assertRaises(SystemExit):
                sw.run("n1e3", d, spec=spec, resume=True, max_steps=60, log=io.StringIO())
            with self.assertRaises(SystemExit):
                sw.run("base", d, spec=spec, max_steps=60, log=io.StringIO())

    def test_resume_matches_straight_run(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            spec = small("base_acting")
            sw.run("base_acting", a, spec=spec, max_steps=30, log=io.StringIO())
            sw.run("base_acting", b, spec=spec, max_steps=15, log=io.StringIO())
            sw.run("base_acting", b, spec=spec, resume=True, max_steps=30, log=io.StringIO())
            x = sw.Collapse.load(os.path.join(a, "final_state.npz"))
            y = sw.Collapse.load(os.path.join(b, "final_state.npz"))
            for f in sw.HOSTCHECK_FIELDS:
                np.testing.assert_array_equal(getattr(x, f), getattr(y, f), err_msg=f)

    def test_ended_run_is_never_resumed(self):
        with tempfile.TemporaryDirectory() as d:
            spec = small()
            with mock.patch.object(sw, "DEADLINE_FREE_FALL", 1e-9):
                r = sw.run("base", d, spec=spec, log=io.StringIO())
                self.assertEqual(r["seed_reason"], "deadline_time")
                with open(os.path.join(d, "checkpoint.pkl"), "rb") as fh:
                    self.assertEqual(pickle.load(fh)["ended"], "deadline_time")
                with self.assertRaises(SystemExit):
                    sw.run("base", d, spec=spec, resume=True, log=io.StringIO())

    def test_seed_then_inflow(self):
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(c17, "SupportTracker", FakeTracker), \
                mock.patch.object(sw, "SINK_RADIUS", .3*PC):
            spec = small("base_acting")
            r = sw.run("base_acting", d, spec=spec, inflow_max_steps=50, log=io.StringIO())
            self.assertEqual(r["seed_reason"], "confirmed_support")
            self.assertEqual(r["seed"]["shells"], 5)
            self.assertIn("m20_rule", r["seed"])
            self.assertTrue(os.path.exists(os.path.join(d, sc.SEED_FILE)))
            inflow = r["inflow"]
            self.assertEqual(inflow["reason"], "deadline_steps")
            self.assertEqual(inflow["steps"], 50)
            self.assertIsNone(inflow["supply_end_s"])
            self.assertGreater(inflow["supply_end_lower_bound_s"], 0.)
            self.assertGreater(inflow["creation"]["shells"], 5)
            self.assertLess(inflow["final_budget"]["closure"], 1e-12)
            with open(os.path.join(d, "history.json")) as fh:
                h = json.load(fh)
            self.assertEqual(h["seed"][-1]["steps"], r["seed_steps"])
            self.assertEqual(h["inflow"][-1]["steps"], 50)
            # a test-sized inflow stop is diagnostic, so the run may continue
            r2 = sw.run("base_acting", d, spec=spec, resume=True, inflow_max_steps=80, log=io.StringIO())
            self.assertEqual((r2["inflow"]["steps"], r2["resumes"]), (80, 1))
            self.assertEqual(r2["seed"], r["seed"])

    def test_supply_end_when_the_sink_takes_every_shell(self):
        """Sweep amendment 4: yixin's base_acting_m1e7 crashed here (IndexError in M17's inflow_rates)."""
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(c17, "SupportTracker", FakeTracker), \
                mock.patch.object(sw, "SINK_RADIUS", 1e30):
            r = sw.run("base_acting", d, spec=small("base_acting"), inflow_max_steps=50, log=io.StringIO())
            inflow = r["inflow"]
            self.assertEqual(inflow["reason"], "supply_end")
            self.assertEqual(inflow["creation"]["shells"], small("base_acting")["N"]-1)
            self.assertIsNotNone(inflow["supply_end_s"])
            with open(os.path.join(d, "history.json")) as fh:
                rows = json.load(fh)["inflow"]
            self.assertTrue(rows and all(v is None for row in rows for v in row["mdot"].values()))
            model = sw.Collapse.load(os.path.join(d, "final_state.npz"))
            model.k = model.dm.size-2
            self.assertEqual(sw.inflow_rates(model), model.inflow_rates(sw.RADII))

    def test_resume_across_amendment_4(self):
        with tempfile.TemporaryDirectory() as d:
            spec = small()
            sw.run("base", d, spec=spec, max_steps=20, log=io.StringIO())
            ckpt = os.path.join(d, "checkpoint.pkl")
            with open(ckpt, "rb") as fh:
                saved = pickle.load(fh)
            prior = sw.prior_code_hashes()
            self.assertNotEqual(prior, sw.code_hashes())
            self.assertEqual(set(k for k in prior if prior[k] != sw.code_hashes()[k]), set(sw.AMENDMENT4_PRIOR))
            with open(ckpt, "wb") as fh:
                pickle.dump(dict(saved, code=dict(prior, **{"m20/opacity.py": "0"*64})), fh)
            with self.assertRaises(SystemExit):
                sw.run("base", d, spec=spec, resume=True, max_steps=40, log=io.StringIO())
            with open(ckpt, "wb") as fh:
                pickle.dump(dict(saved, code=prior), fh)
            r = sw.run("base", d, spec=spec, resume=True, max_steps=40, log=io.StringIO())
            self.assertEqual((r["resumes"], r["seed_steps"]), (1, 40))
            self.assertEqual(r["code"], sw.code_hashes())
            self.assertEqual(r["code_crossings"], [dict(amendment=4, resume=1, phase="seed", steps=20)])

    def test_hostcheck(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            info = sw.hostcheck(a, steps=20, N=64)
            sw.hostcheck(b, steps=20, N=64)
            self.assertGreater(info["peak_rss_mb"], 0.)
            self.assertGreater(info["ms_per_step"], 0.)
            self.assertTrue(sw.hostcompare(a, b)["agree"])
            m = sw.Collapse.load(os.path.join(b, "hostcheck.npz"))
            m.T[3] *= 1+1e-6
            m.save(os.path.join(b, "hostcheck.npz"))
            self.assertFalse(sw.hostcompare(a, b)["agree"])


def rec(name, *, reason="confirmed_support", mass=.05, radius=2e11, m19=0., m20=0., qualifies=True,
        supply_end=1e10, inflow_q=True):
    seed = None if reason != "confirmed_support" else dict(
        mass_msun=mass, radius_cm=radius, rho_c=1., T_c=1e5, support_time_s=1., model_limited_mass_fraction=m19,
        m20_rule=dict(model_limited_mass_fraction=m20))
    inflow = None if seed is None else dict(
        reason="supply_end" if supply_end else "deadline_time", qualifies=inflow_q, sink_mass_msun=100.,
        supply_end_s=supply_end, supply_end_lower_bound_s=None if supply_end else 1e10)
    return dict(run=name, seed_reason=reason, seed_qualifies=qualifies, resumes=0, T_retries=0, seed=seed,
                inflow=inflow)


def hist(sink_rate=1.):
    t = np.linspace(0, 2e4, 50)*sw.YEAR
    return dict(seed=[dict(steps=i*1000, t=float(i), n_c=1.+i, T_c=100.+i, x2_c=.1, xe_c=.1) for i in range(5)],
                inflow=[dict(t_since_sink=float(x), sink_mass=float(sink_rate*x/sw.YEAR*sw.MSUN)) for x in t])


def records(**over):
    R = {name: rec(name) for name in sw.RUNS}
    H = {name: hist() for name in sw.RUNS}
    for name, kw in over.items():
        R[name] = rec(name, **kw)
    return R, H


class Scoring(unittest.TestCase):
    def test_labels_in_order(self):
        R, H = records(T200=dict(reason="deadline_wall"), T600=dict(m20=.2, m19=.3), v0=dict(m19=.5),
                       n1e3_3072=dict(mass=.1), M4750=dict(qualifies=False), v2p5=dict(supply_end=None))
        out = sc.score_records(R, H)["points"]
        self.assertEqual(out["T200"]["label"], "no seed by deadline")
        self.assertEqual(out["T600"]["label"], "model-limited")
        self.assertEqual(out["v0"]["label"], "seed")
        self.assertIn("waiver-dependent", out["v0"]["qualifiers"])
        self.assertEqual(out["n1e3"]["label"], "resolution-limited")
        self.assertIsNone(out["M4750"]["label"])
        self.assertIn("supply end censored (lower bound)", out["v2p5"]["qualifiers"])
        self.assertIn("resolution checked on the subset only", out["base_acting_m1e7"]["qualifiers"])
        self.assertEqual(out["base"]["label"], "seed")

    def test_fnd04_deadline_is_not_resolution_limited(self):
        """A subset point whose N = 2,048 or 3,072 run has no seed by deadline is never labelled
        resolution-limited: at 2,048 it is 'no seed by deadline', at 3,072 'not evaluable'."""
        R, H = records(n1e5=dict(reason="deadline_wall"), base_3072=dict(reason="deadline_wall"))
        s = sc.score_records(R, H)
        self.assertEqual(s["points"]["n1e5"]["label"], "no seed by deadline")
        self.assertEqual(s["points"]["base"]["label"], "seed")
        self.assertIn("convergence not evaluable", s["points"]["base"]["qualifiers"])
        self.assertFalse(s["convergence"]["base"]["evaluable"])

    def test_convergence_inflow_and_sensitivity(self):
        R, H = records(base_acting_c10_x10=dict(mass=.06))
        H["base_3072"] = hist(sink_rate=1.5)
        s = sc.score_records(R, H)
        c = s["convergence"]["base"]
        self.assertTrue(c["within"])
        self.assertAlmostEqual(c["inflow"]["sink_mass_100yr"], .5, places=12)
        self.assertFalse(c["inflow"]["within"])
        self.assertIn("inflow not converged", s["points"]["base"]["qualifiers"])
        self.assertTrue(s["sensitivity"]["n1e5"]["passes"])
        self.assertFalse(s["sensitivity"]["base_acting_c10"]["passes"])
        self.assertAlmostEqual(s["sensitivity"]["base_acting_c10"]["by_run"]["x10"]["mass"], .2, places=12)

    def test_control_check_on_shared_history(self):
        """FND-05: compared on shared rows, not on end reason or step count."""
        R, H = records()
        H["base_control"]["seed"] = H["base_control"]["seed"][:3]
        c = sc.score_records(R, H)["control"]
        self.assertEqual(c["shared_rows"], 3)
        self.assertEqual(c["worst_relative"]["n_c"], 0.)

    def test_validation(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(sc.validate(d), ["no SHA256SUMS beside the run directories"])
            runs = {"base": small()}
            sub = os.path.join(d, "base")
            with mock.patch.object(c17, "SupportTracker", FakeTracker), mock.patch.object(sw, "SINK_RADIUS", .3*PC):
                sw.run("base", sub, spec=runs["base"], inflow_max_steps=5, log=io.StringIO())
            with open(os.path.join(d, "SHA256SUMS"), "w") as fh:
                for f in sc.FILES+(sc.SEED_FILE,):
                    fh.write(f"{sw.sha256(os.path.join(sub, f))}  base/{f}\n")
            self.assertEqual(sc.validate(d, runs), [])
            self.assertTrue(sc.validate(d, {"base": small(N=128)}))
            path = os.path.join(sub, "result.json")
            with open(path) as fh:
                result = json.load(fh)
            for code, ok in ((dict(sw.code_hashes(), **{"m20/sweep.py": "0"*64}), False), (sw.prior_code_hashes(), True)):
                with open(path, "w") as fh:
                    json.dump(dict(result, code=code), fh)
                with open(os.path.join(d, "SHA256SUMS"), "w") as fh:
                    for f in sc.FILES+(sc.SEED_FILE,):
                        fh.write(f"{sw.sha256(os.path.join(sub, f))}  base/{f}\n")
                self.assertEqual(sc.validate(d, runs) == [], ok)
            with open(os.path.join(sub, "tracker.pkl"), "ab") as fh:
                fh.write(b"x")
            self.assertEqual(sc.validate(d, runs), ["base: tracker.pkl does not match SHA256SUMS"])


if __name__ == "__main__":
    unittest.main()
