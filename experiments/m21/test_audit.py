"""Known-answer tests for experiments/m21/audit.py (plan.json verification)."""
import copy
import io
import math
import os
import pickle
import sys
import types
import unittest

import numpy as np

from experiments.m21 import audit as A


# --- tracker decoder ----------------------------------------------------------------------
def _fake_pickle(state, config_state, top=("experiments.m17.collapse", "SupportTracker")):
    """Pickle bytes naming M20's classes without importing them: temporary stand-in modules."""
    saved = {}
    made = []
    try:
        for mod, name in (top, ("experiments.m14.spatial", "Config")):
            if mod not in sys.modules:
                sys.modules[mod] = types.ModuleType(mod)
                made.append(mod)
            cls = type(name, (), {"__module__": mod})
            cls.__qualname__ = name
            saved[name] = cls
            setattr(sys.modules[mod], name, cls)
        c = saved["Config"].__new__(saved["Config"])
        c.__dict__.update(config_state)
        t = saved[top[1]].__new__(saved[top[1]])
        st = dict(state)
        st["c"] = c
        t.__dict__.update(st)
        return pickle.dumps(t, protocol=4)
    finally:
        for m in made:
            del sys.modules[m]


FC = dict(time=2., window_start=1., accumulated_sound_crossings=1.5, core_shells=20, core_radius=3., core_mass=4.,
          sound_crossing_time=.5, inner_max_mach=.1, inner_force_residual_rms=.01, inner_viscous_fraction_rms=0.,
          outer_infall_mach=2., outer_inward_flux=1., qualifies=True, tracked_inner_shells=10,
          tracked_inner_radius=2., tracked_inner_mass=3., test_edges=8)
STATE = dict(tracked=10, edges=8, window=dict(R_min=1.9, R_max=2.1), continuous=True, start=1., old=[],
             first_confirmed=FC)


class Decoder(unittest.TestCase):
    def test_valid(self):
        d = A.decode_tracker(_fake_pickle(STATE, dict(max_retained_radius_spread=.2)))
        self.assertEqual(d["tracked"], 10)
        self.assertEqual(d["first_confirmed"]["test_edges"], 8)
        self.assertEqual(d["config"]["max_retained_radius_spread"], .2)

    def test_other_class_refused(self):
        class Evil:
            def __reduce__(self):
                return (os.system, ("true",))
        with self.assertRaises(A.Refused):
            A.decode_tracker(pickle.dumps(Evil()))

    def test_wrong_top_class_refused(self):
        with self.assertRaises(A.Refused):
            A.decode_tracker(_fake_pickle(STATE, {}, top=("experiments.m14.spatial", "Other")))

    def test_schema_refused(self):
        bad = dict(STATE)
        bad.pop("old")
        with self.assertRaises(A.Refused):
            A.decode_tracker(_fake_pickle(bad, {}))


# --- A3 support on a synthetic core ----------------------------------------------------
def synthetic_core(N=60, core=30, perturb=1.):
    """Static shells in exact discrete hydrostatic balance (radiation-free, x2 = 0) inside
    `core`, with a cold, fast inflow outside so the rim is found where the inflow starts."""
    r = np.linspace(0., 6e11, N+1)
    r[0] = 0.
    rho = np.where(np.arange(N) < core, 1e-3, 1e-6)
    dm = rho*4*math.pi/3*(r[1:]**3-r[:-1]**3)
    m_edge = np.concatenate([[0.], np.cumsum(dm)])
    dual = np.concatenate([[.5*dm[0]], .5*(dm[:-1]+dm[1:]), [.5*dm[-1]]])
    p_out = 1e3
    p = np.zeros(N)
    nxt = p_out
    for i in range(N-1, -1, -1):
        e = i+1
        p[i] = nxt+A.G*m_edge[e]/r[e]**2*dual[e]/(4*math.pi*r[e]**2)
        nxt = p[i]
    ones = np.ones(N)
    s = dict(xa=ones*.9, x2=ones*0., xp=ones*.1, xm=ones*0., xe=ones*.1, y1=ones*0., y2=ones*0., eps=ones*0.)
    n = s["xa"]+s["xp"]+s["xe"]+A.HE
    s["T"] = p*A.MASS_PER_H/(n*rho*A.KB)*np.where(np.arange(N) < 10, perturb, 1.)
    v = np.zeros(N+1)
    v[core+1:] = -1e7
    s.update(r=r, v=v, dm=dm, m_edge=m_edge, dual=dual)
    meta = dict(p_out=p_out, numerics=dict(viscosity_quadratic=3., viscosity_linear=.9), self_gravity=True)
    return s, meta


class Support(unittest.TestCase):
    def test_hydrostatic_core_passes(self):
        s, meta = synthetic_core()
        d = A.support_inputs(s, meta, None)
        m = A.support_metrics(s["r"], s["v"], s["dm"], *d, tracked=10, edges=8)
        self.assertLess(m["inner_force_residual_rms"], 1e-10)
        self.assertEqual(m["core_shells"], 30)
        ok, req = A.support_decision(m, 60)
        self.assertTrue(ok, req)

    def test_perturbed_core_fails(self):
        s, meta = synthetic_core(perturb=3.)
        d = A.support_inputs(s, meta, None)
        m = A.support_metrics(s["r"], s["v"], s["dm"], *d, tracked=10, edges=8)
        ok, req = A.support_decision(m, 60)
        self.assertFalse(req["force_residual"])
        self.assertFalse(ok)


# --- A5 stop inventory -------------------------------------------------------------------
def final_state(N, k, v_outer, e_bound=True):
    r = np.linspace(1e13, 1e17, N+1)
    dm = np.full(N, 1e33)
    m_edge = 1e35+np.concatenate([[0.], np.cumsum(dm)])
    v = np.zeros(N+1)
    v[k:] = v_outer
    ones = np.ones(N)
    s = dict(r=r, v=v, dm=dm, m_edge=m_edge, xa=ones, x2=ones*0., xp=ones*0., xm=ones*0., xe=ones*0.,
             y1=ones*0., y2=ones*0., T=ones*100., eps=ones*0.)
    s["u"] = 1.5*A.KB*s["T"]*(1+A.HE)/A.MASS_PER_H
    if not e_bound:
        s["u"] = s["u"]+1e20
    meta = dict(k=k, self_gravity=True, host=dict(setting="none", halo=None), sink_mass=float(m_edge[k]))
    return s, meta


def result_for(s, k, cls):
    fb = dict(bound_infalling=0., bound_outflowing=0., unbound=0.)
    if cls:
        fb[cls] = 1.
    return dict(mass_g=float(s["m_edge"][-1]), inflow=dict(final_budget=fb, reason="supply_end"))


def hist_for(k, N):
    row = dict(t=1., t_since_sink=1., steps=1, k=k, sink_mass=0., wall=0., budget=dict(bound_infalling=0.))
    return dict(inflow=[row])


class StopInventory(unittest.TestCase):
    def case(self, N, k, v, bound=True, cls=None):
        s, meta = final_state(N, k, v, bound)
        return A.a5_phase("x", s, meta, result_for(s, k, cls), hist_for(k, N))

    def test_p1_only(self):
        x = self.case(8, 7, -1e5, cls="bound_infalling")
        self.assertEqual((x["P1"], x["P2"], x["both"]), (True, False, False))
        self.assertEqual(x["outer"]["binding_verdict"], "audited")

    def test_p2_only(self):
        x = self.case(8, 4, 1e5)
        self.assertEqual((x["P1"], x["P2"]), (False, True))

    def test_both(self):
        x = self.case(8, 7, 1e5, cls="bound_outflowing")
        self.assertTrue(x["both"])
        self.assertEqual(x["outer"]["velocity_class"], "outward")

    def test_unbound_contradicts_bound_record(self):
        x = self.case(8, 7, -1e5, bound=False, cls="bound_infalling")
        self.assertEqual(x["outer"]["binding_verdict"], "contradicted")

    def test_empty(self):
        x = self.case(8, 8, 0.)
        self.assertTrue(x["empty_grid"] and x["both"])


# --- A6 arrival --------------------------------------------------------------------------
class Arrival(unittest.TestCase):
    GM = A.G*1e35
    r0, r1 = 1e17, 10*A.AU

    def tiny(self):
        return A.Halo(dict(profile="nfw", m200=1e-30, r200=1e20, concentration=2.))

    def test_kepler_inward_matches_integrator(self):
        v0 = -1e5
        t = A.kepler_time(self.r0, v0, self.GM, self.r1)
        x = A.halo_arrival(self.r0, v0, self.GM, self.tiny(), self.r1)
        self.assertEqual(x["outcome"], "arrives")
        self.assertLess(abs(x["travel_s"]/t-1), 1e-6)

    def test_kepler_outward_returning(self):
        v0 = .5*math.sqrt(2*self.GM/self.r0)
        t = A.kepler_time(self.r0, v0, self.GM, self.r1)
        x = A.halo_arrival(self.r0, v0, self.GM, self.tiny(), self.r1)
        self.assertGreater(t, A.kepler_time(self.r0, -v0, self.GM, self.r1))
        self.assertLess(abs(x["travel_s"]/t-1), 1e-6)

    def test_escaping(self):
        v0 = 1.01*math.sqrt(2*self.GM/self.r0)
        self.assertIsNone(A.kepler_time(self.r0, v0, self.GM, self.r1))

    def test_halo_refines_and_conserves(self):
        h = A.Halo(dict(profile="nfw", m200=2e39, r200=3.9e20, concentration=2.))
        x = A.halo_arrival(self.r0, -1e5, self.GM, h, self.r1)
        self.assertEqual(x["outcome"], "arrives")
        self.assertLessEqual(x["energy_error"], 1e-8)
        self.assertLessEqual(x["last_change"], 1e-6)
        self.assertLess(x["travel_s"], A.kepler_time(self.r0, -1e5, self.GM, self.r1))


# --- A7 sink series ------------------------------------------------------------------------
def row(steps, t, k, m, wall=0.):
    return dict(t=t, t_since_sink=t, steps=steps, k=k, sink_mass=m, wall=wall)


class SinkSeries(unittest.TestCase):
    def test_allowance_accumulation(self):
        rng = np.random.default_rng(1)
        dm = rng.uniform(1e29, 1e31, 5000)
        m, rows = 0., []
        for i, x in enumerate(dm):           # naive running sum: rounding accumulates
            m += x
            if i % 100 == 99:
                rows.append(row(i, float(i), i+1, m))
        rows.insert(0, row(0, 0., 1, float(dm[0])))
        creation = dict(shells=1, sink_mass=float(dm[0]), t=0.)
        probs, wi, wc, cc = A.sink_checks(rows, dm, creation)
        self.assertEqual(probs, [])
        self.assertLessEqual(wc, 1.)

    def test_allowance_catches_a_missing_shell(self):
        dm = np.full(10, 1e30)
        rows = [row(0, 0., 2, 2e30), row(5, 1., 6, 5e30)]
        probs, _, _, _ = A.sink_checks(rows, dm, dict(shells=2, sink_mass=2e30, t=0.))
        self.assertTrue(any(p[0] == "interval" for p in probs))

    def test_exact_when_nothing_added(self):
        self.assertEqual(A.allowance(0, 1e33), 0.)

    def test_cumulative_reference_is_the_saved_creation_mass(self):
        # the saved creation mass differs from the rounded fsum of its shells by one ulp-scale amount:
        # the creation check sees the difference within its allowance, and the cumulative check measures
        # every later mass from the saved creation mass, exactly at n = 0
        dm = np.array([1e30, 3e30+1e15, 7e29, 5e30, 2e30])
        cre = math.fsum(dm[:3].tolist())
        m0 = float(np.nextafter(cre, math.inf))
        m1 = math.fsum([m0, dm[3]])
        rows = [row(0, 0., 3, m0), row(1, 1., 4, m1)]
        probs, wi, wc, cc = A.sink_checks(rows, dm, dict(shells=3, sink_mass=m0, t=0.))
        self.assertEqual(probs, [])
        self.assertTrue(cc["within"])
        self.assertGreater(cc["difference"], 0.)
        self.assertEqual(wc, 0.)
        # a first row that differs from the saved creation mass at n = 0 fails, however small the gap
        rows = [row(0, 0., 3, cre), row(1, 1., 4, m1)]
        probs, _, _, _ = A.sink_checks(rows, dm, dict(shells=3, sink_mass=m0, t=0.))
        self.assertTrue(probs)

    def test_creation_time_mismatch(self):
        dm = np.full(4, 1e30)
        rows = [dict(row(0, 0., 1, 1e30), t=5.)]
        probs, _, _, _ = A.sink_checks(rows, dm, dict(shells=1, sink_mass=1e30, t=4.))
        self.assertTrue(any(p[0] == "first row" for p in probs))

    def test_duplicates(self):
        a = row(5, 1., 3, 1.)
        b = dict(a, wall=9.)
        rows, bad = A.dedupe([a, b])
        self.assertEqual((len(rows), bad), (1, []))
        c = dict(a, sink_mass=2.)
        rows, bad = A.dedupe([a, c])
        self.assertEqual(len(bad), 1)

    def test_interpolation(self):
        rows = [row(0, 0., 1, 0.), row(1, 10., 2, 100.)]
        self.assertEqual(A.interpolate(rows, 2.5)[0], 25.)
        self.assertEqual(A.interpolate(rows, 10.)[0], 100.)
        self.assertIsNone(A.interpolate(rows, 11.)[0])


# --- A9 control ----------------------------------------------------------------------------
class Control(unittest.TestCase):
    def base(self):
        h = dict(seed=[dict(t=0., steps=0, x=1., wall=.1), dict(t=1., steps=10, x=2., wall=.2)],
                 inflow=[dict(t=1., steps=0, k=3, wall=.3), dict(t=2., steps=5, k=4, wall=.4),
                         dict(t=2., steps=5, k=4, wall=.5)])
        r = dict(seed=dict(mass_msun=1.), inflow=dict(reason="supply_end", wall_s=1., creation={}, steps=5,
                                                     t_since_sink_s=1., sink_mass_msun=2., supply_end_s=1.,
                                                     final_budget={}, ledger_worst=0.))
        return r, h

    def test_timing_only_differences_equal(self):
        r, h = self.base()
        r2, h2 = copy.deepcopy(r), copy.deepcopy(h)
        for rows in h2.values():
            for x in rows:
                x["wall"] += 7
        r2["inflow"]["wall_s"] = 99.
        r2["seed_wall_s"] = 5.
        x = A.a9_control(r, r2, h, h2)
        self.assertTrue(x["equal"], x)
        self.assertEqual(x["history"]["seed_shared"], 2)

    def test_missing_row_not_full_equality(self):
        r, h = self.base()
        h2 = copy.deepcopy(h)
        h2["inflow"].pop(1)
        x = A.a9_control(r, copy.deepcopy(r), h, h2)
        self.assertFalse(x["equal"])
        self.assertFalse(x["history"]["full_equality"])


# --- Figure 4 ------------------------------------------------------------------------------
class Figure4(unittest.TestCase):
    def test_ranks(self):
        yr = A.YEAR
        m = A.MSUN

        def series(t_lo, t_hi):
            return [row(0, 0., 1, 0.), row(1, t_lo*yr, 2, 50*m), row(2, t_hi*yr, 3, 150*m)]
        f = A.figure4(dict(slow=series(80, 120), mid=series(40, 60), fast=series(10, 12), near=series(45, 70)))
        rk = f["ranked"]
        self.assertEqual(rk["slow"]["rank_interval"], [1, 1])
        self.assertEqual(rk["fast"]["rank_interval"], [4, 4])
        self.assertEqual(rk["mid"]["rank_interval"], [2, 3])
        self.assertEqual(rk["near"]["rank_interval"], [2, 3])
        self.assertTrue(rk["mid"]["unresolved"])
        self.assertAlmostEqual(rk["slow"]["time_s"], 100*yr)
        self.assertEqual(rk["slow"]["bracket"], [100/120, 100/80])


class Figure4Ties(unittest.TestCase):
    def test_exact_tie_shares_a_position(self):
        yr, m = A.YEAR, A.MSUN
        s = [row(0, 0., 1, 0.), row(1, 40*yr, 2, 50*m), row(2, 60*yr, 3, 150*m)]
        f = A.figure4(dict(a=s, b=[dict(x) for x in s]))
        self.assertEqual(f["exact_ties"], [["a", "b"]])
        self.assertEqual(f["ranked"]["a"]["display_rank"], f["ranked"]["b"]["display_rank"])


# --- qualification and label rebuild ----------------------------------------------------------
def q_state(n=6, k=0):
    r = np.linspace(1., 2., n+1)
    return {f: np.ones(n+1) if f != "r" else r for f in A.STATE_FIELDS}, dict(k=k)


def q_result(N=2048, seed_reason="confirmed_support", wall=10.):
    return dict(spec=dict(N=N), seed_wall_s=wall, t_ff_s=1., deadline_s=3., seed_wall_limit_s=172800,
                inflow_wall_limit_s=86400, inflow=dict(steps=10, wall_s=1., reason="supply_end"),
                seed_reason=seed_reason)


def q_hist(ledger=1e-4, steps=100, t=1.):
    return dict(seed=[dict(ledger=ledger, steps=steps, t=t)],
                inflow=[dict(ledger=ledger, t_since_sink=.5)])


class Qualification(unittest.TestCase):
    def test_qualified(self):
        q = A.qualify_run(q_result(), q_hist(), dict(time=1.), q_state(), q_state(), 1.)
        self.assertEqual(q["seed_reason"], "confirmed_support")
        self.assertTrue(q["seed_qualifies"] and q["inflow"]["qualifies"])

    def test_failed_ledger(self):
        q = A.qualify_run(q_result(), q_hist(ledger=2e-2), dict(time=1.), q_state(), q_state(), 1.)
        self.assertFalse(q["seed_qualifies"])
        self.assertFalse(q["inflow"]["qualifies"])

    def test_non_finite_and_crossing(self):
        s, m = q_state()
        bad = dict(s, T=np.array([1., 1., np.nan, 1., 1., 1., 1.]))
        self.assertFalse(A.qualify_run(q_result(), q_hist(), dict(time=1.), (bad, m), q_state(), 1.)["seed_qualifies"])
        crossed = dict(s, r=np.array([1., 1.2, 1.1, 1.3, 1.4, 1.5, 1.6]))
        q = A.qualify_run(q_result(), q_hist(), dict(time=1.), (crossed, m), q_state(), 1.)
        self.assertFalse(q["ordered"])
        self.assertFalse(q["seed_qualifies"])

    def test_deadlines_from_limits(self):
        q = A.qualify_run(q_result(wall=172800.), q_hist(), None, None, q_state(), 1.)
        self.assertEqual(q["seed_reason"], "deadline_wall")
        q = A.qualify_run(q_result(N=3072, wall=172800.), q_hist(), None, None, q_state(), 1.)
        self.assertIsNone(q["seed_reason"])           # 48 h is short of the 72 h limit at N = 3,072
        q = A.qualify_run(q_result(), q_hist(t=3.), None, None, q_state(), 1.)
        self.assertEqual(q["seed_reason"], "deadline_time")
        q = A.qualify_run(q_result(), q_hist(steps=10_000_000), None, None, q_state(), 1.)
        self.assertEqual(q["seed_reason"], "deadline_steps")


def lab(p="x", reason="confirmed_support", qual=True, inflow=True):
    q = dict(seed_reason=reason, seed_qualifies=qual)
    if inflow is not None:
        q["inflow"] = dict(qualifies=inflow)
    return {p: q}


class Labels(unittest.TestCase):
    def test_failed_qualification_is_unlabelled(self):
        L = A.rebuild_label("x", lab(qual=False), (0., 0.), {}, [], True)
        self.assertEqual((L["label"], L["qualifiers"]), (None, ["unqualified: scored quantities not reported"]))
        self.assertEqual(A.label_diff(L, dict(label="seed", qualifiers=[])), "contradicted")

    def test_order_and_waiver(self):
        L = A.rebuild_label("x", lab(), (.5, .05), {}, [], True)
        self.assertEqual((L["label"], L["qualifiers"]), ("seed", ["waiver-dependent", "resolution checked on the subset only"]))
        self.assertEqual(A.printed_label(L), "seed, waiver-dependent")
        L = A.rebuild_label("x", lab(), (.5, .5), {}, [], True)
        self.assertEqual((L["label"], L["qualifiers"]), ("model-limited", []))
        L = A.rebuild_label("x", lab(reason="deadline_wall"), None, {}, [], False)
        self.assertEqual((L["label"], L["qualifiers"]), ("no seed by deadline", ["censored at deadline_wall"]))

    def test_resolution_and_inflow(self):
        conv = dict(x=dict(evaluable=True, within=False))
        L = A.rebuild_label("x", lab(), (0., 0.), conv, ["x"], True)
        self.assertEqual(L["label"], "resolution-limited")
        conv = dict(x=dict(evaluable=True, within=True, inflow=dict(within=False)))
        L = A.rebuild_label("x", lab(), (0., 0.), conv, ["x"], False)
        self.assertEqual(L["qualifiers"], ["supply end censored (lower bound)", "inflow not converged"])
        L = A.rebuild_label("x", lab(inflow=False), (0., 0.), {}, [], True)
        self.assertIn("inflow unqualified", L["qualifiers"])

    def test_changed_qualifier_is_contradicted(self):
        L = A.rebuild_label("x", lab(), (0., 0.), {}, [], True)
        self.assertEqual(A.label_diff(L, dict(label="seed", qualifiers=["resolution checked on the subset only"])), "audited")
        self.assertEqual(A.label_diff(L, dict(label="seed", qualifiers=["inflow not converged"])), "contradicted")
        self.assertEqual(A.label_diff(L, dict(label="seed", qualifiers=["waiver-dependent",
                                                                        "resolution checked on the subset only"])), "contradicted")

    def test_pending_a4(self):
        L = A.rebuild_label("x", lab(), None, {}, [], True)
        self.assertEqual(A.label_diff(L, dict(label="seed", qualifiers=["waiver-dependent",
                                                                        "resolution checked on the subset only"])), "pending A4")
        self.assertEqual(A.label_diff(L, dict(label="seed", qualifiers=["inflow unqualified"])), "contradicted")

    def test_convergence(self):
        Q = {**lab("p"), **lab("p_3072")}
        c = A.convergence_rebuild("p", Q, dict(p=(1., 1.), p_3072=(1.1, 1.3)), {})
        self.assertTrue(c["evaluable"])
        self.assertFalse(c["within"])


class Precedence(unittest.TestCase):
    def test_order(self):
        comps = dict(a=A.part(True), b=A.part("not auditable", "x"), c=A.part(True, None))
        self.assertEqual(A.summary_of(comps)["verdict"], "not auditable")
        comps["d"] = A.part(False)
        self.assertEqual(A.summary_of(comps)["verdict"], "contradicted")
        q = A.summary_of(dict(a=A.part("audited with a qualifier", "why")))
        self.assertEqual(q["qualifier"], "a: why")
        self.assertEqual(A.vq(True, "why"), dict(verdict="audited with a qualifier", qualifier="why"))


class A4Check(unittest.TestCase):
    def setUp(self):
        self.plan = dict(independence=dict(a4_helper=dict(dependencies={"m.py": "h"}, requires="scipy 1.18.1; numpy")))
        self.results = dict(a=dict(seed_reason="confirmed_support",
                                   seed=dict(model_limited_mass_fraction=.2, m20_rule=dict(model_limited_mass_fraction=0.))),
                            b=dict(seed_reason="deadline_wall"))
        run = dict(m19_fraction=.2, m20_fraction=0., m19_largest_share={}, m20_largest_share={}, rules_abc={})
        self.a4 = dict(helper="m21 a4 v2: x", plan_sha256="P", dependencies={"m.py": "h"}, scipy="1.18.1", runs=dict(a=run))

    def test_valid(self):
        v = A.a4_validate(self.a4, self.plan, "P", self.results, {"m.py": "h"})
        self.assertTrue(v["usable"], v)

    def test_missing_recorded_value_is_not_a_match(self):
        r = copy.deepcopy(self.results)
        r["a"]["seed"]["m20_rule"] = None
        v = A.a4_validate(self.a4, self.plan, "P", r, {"m.py": "h"})
        self.assertFalse(v["usable"])
        self.assertEqual(v["status"], "invalid")

    def test_coverage_hash_and_version(self):
        a4 = copy.deepcopy(self.a4)
        a4["runs"] = {}
        self.assertFalse(A.a4_validate(a4, self.plan, "P", self.results, {"m.py": "h"})["usable"])
        self.assertFalse(A.a4_validate(self.a4, self.plan, "Q", self.results, {"m.py": "h"})["usable"])
        self.assertFalse(A.a4_validate(self.a4, self.plan, "P", self.results, {"m.py": "other"})["usable"])
        a4 = dict(self.a4, scipy="1.17.0")
        self.assertFalse(A.a4_validate(a4, self.plan, "P", self.results, {"m.py": "h"})["usable"])

    def test_first_helper_output_is_superseded(self):
        a4 = copy.deepcopy(self.a4)
        del a4["helper"]
        for v in a4["runs"].values():
            del v["m19_largest_share"]
        v = A.a4_validate(a4, self.plan, "P", self.results, {"m.py": "h"})
        self.assertEqual((v["status"], v["usable"]), ("superseded", False))


class A4Rules(unittest.TestCase):
    """The helper's range tests and waiver, written from the plan text (no SciPy needed)."""
    def setUp(self):
        from experiments.m21 import audit_opacity as O
        self.O = O

    def test_ranges_and_waiver(self):
        O = self.O
        self.assertEqual(O.out_of_range(5000., "m19"), [])
        self.assertEqual(O.out_of_range(10080., "m19"), ["cia"])
        self.assertEqual(O.out_of_range(10081., "m19"), ["hm_ff", "cia"])
        self.assertEqual(O.out_of_range(10081., "m20"), ["cia"])
        self.assertEqual(O.out_of_range(1000., "m20"), ["hm_ff"])          # the waiver covers only the hot side
        self.assertEqual(O.out_of_range(300., "m19"), ["hm_ff", "cia"])
        self.assertEqual(O.out_of_range(7000., "m19"), [])

    def test_limitations_with_stub_fits(self):
        O = self.O
        n = 4
        s = {f: np.ones(n) for f in ("xa", "x2", "xp", "xm", "y1", "y2")}
        s["xe"] = np.full(n, 1e-4)
        s["T"] = np.array([5000., 20000., 20000., 300.])
        meta = dict(k=0, hm_ff_scale=1., physics=dict(cia_rosseland_scale=1.))
        shares = {5000.: dict(hm_ff=.5, cia=.5), 20000.: dict(hm_ff=.3, cia=.005), 300.: dict(hm_ff=.001, cia=.2)}

        class Fits:
            @staticmethod
            def means(nj, Tj, c, **kw):
                return dict(share_P=shares[Tj], share_R={})
        old = O.shell_inputs
        O.shell_inputs = lambda *a: (0, np.full(n, 1e4), np.array([1., 1., .001, 1.]))
        try:
            why, big, ext = O.limitations(s, meta, range(n), Fits, None)
        finally:
            O.shell_inputs = old
        self.assertEqual(why["m19"], [[], ["d:hm_ff"], [], ["d:cia"]])     # shell 2 is optically thin
        self.assertEqual(why["m20"], [[], [], [], ["d:cia"]])
        self.assertEqual(big["m19"]["hm_ff"][:2], (.3, 1))
        self.assertEqual(big["m20"]["cia"][:2], (.2, 3))
        self.assertEqual(big["m20"]["hm_ff"][:2], (.001, 3))           # cold-side H- free-free still counts
        self.assertEqual(ext["max_T"], 20000.)


class Rounding(unittest.TestCase):
    def test_within_half_unit(self):
        self.assertTrue(A.within(42.5, 43, 1))
        self.assertFalse(A.within(42.4999, 43, 1))
        self.assertEqual(A.unit_of("1.6e21"), 1e20)
        self.assertEqual(A.unit_of("36500"), 100.)
        self.assertEqual(A.unit_of("1.32"), .01)


if __name__ == "__main__":
    unittest.main()
