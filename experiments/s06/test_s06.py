import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from experiments.s06 import validate as v2
from experiments.s05.test_validate import fixture

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("s06_export", HERE/"export.py")
export = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(export)
_sspec = importlib.util.spec_from_file_location("s06_score", HERE/"score.py")
score = importlib.util.module_from_spec(_sspec)
_sspec.loader.exec_module(score)


def v2_fixture():
    p = copy.deepcopy(fixture())
    p["schema_version"] = 2
    for s in p["snapshots"]:
        s.update(L_shock_lsun=None, L_shock_status="unavailable_no_shock_model",
                 max_rel_energy_error=1e-5, run_energy_error_erg=1.0,
                 run_h1_nuclear_msun=-.0002, run_h1_mixing_msun=.0001)
    for d in p["intervals"]:
        d["central_h1_mixing_change_msun"] = d["central_h1_transport_change_msun"]
    return p


class V2Tests(unittest.TestCase):
    def test_pass_and_not_ignition(self):
        r = v2.validate(v2_fixture())
        self.assertTrue(r["pass"], r)
        self.assertEqual(r["status"], "synthetic_fixture_v2_contract_pass")
        self.assertFalse(r["ignition_assessed"])

    def test_v1_payload_is_refused(self):
        self.assertFalse(v2.validate(fixture())["pass"])

    def test_unavailable_shock_must_be_null(self):
        for bad in (0.0, 3.0):
            p = v2_fixture()
            p["snapshots"][1]["L_shock_lsun"] = bad
            self.assertIn("must be null", v2.validate(p)["errors"][0])
        p = v2_fixture()
        p["snapshots"][1]["L_shock_status"] = "modelled"
        self.assertFalse(v2.validate(p)["pass"])

    def test_status_is_required(self):
        p = v2_fixture()
        del p["snapshots"][0]["L_shock_status"]
        self.assertFalse(v2.validate(p)["pass"])

    def test_mixing_and_transport_must_agree(self):
        p = v2_fixture()
        p["intervals"][0]["central_h1_mixing_change_msun"] *= 1.01
        self.assertIn("mixing", v2.validate(p)["errors"][0])

    def test_energy_error_limit(self):
        p = v2_fixture()
        p["snapshots"][2]["max_rel_energy_error"] = 2e-3
        self.assertIn("exceeds", v2.validate(p)["errors"][0])

    def test_v1_identity_still_enforced(self):
        p = v2_fixture()
        p["snapshots"][1]["L_gravothermal_lsun"] += 100
        self.assertFalse(v2.validate(p)["pass"])

    def test_to_v1_does_not_mutate(self):
        p = v2_fixture()
        v2.to_v1(p)
        self.assertIsNone(p["snapshots"][0]["L_shock_lsun"])


TOTAL = "0.753 0.247 0.0"


def raw(mix="0.0"):
    lines = []
    for i in range(3):
        t, m = 10.0*i, 1.0+0.011*i
        if i:
            lines.append(f"INTERVAL {i} {t-10} {t} 0.011 0.0 0.0 0.0011 0.0011 0.0 0.0 {mix}")
        lines += [f"SNAPSHOT {i+1} {100*i} {t} {m} 0.0011 5.0 6.0 2.0 1.5 0.5 0.0 77.0",
                  f"DIAG {i+1} 1.0e-5 2.0e30 -1.0e-4 0.5e-4",
                  "SPECIES 3", "h1 he4 c12",
                  f"SHELL 0.1 1.0 2.0 1.0e6 0.0 0.0 {TOTAL}",
                  f"SHELL 0.5 2.0 2.0 1.0e6 0.0 0.0 {TOTAL}",
                  f"SHELL {m} 5.0 2.0 1.0e6 0.0 0.0 {TOTAL}", "END_SNAPSHOT"]
    return "\n".join(lines)+"\n"


class ExportTests(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"s05_export.dat"
            f.write_text(text)
            return export.parse(f)

    def test_shock_is_unavailable_and_diag_is_carried(self):
        snaps, ints = self.parse(raw("0.25"))
        self.assertIsNone(snaps[0]["L_shock_lsun"])
        self.assertEqual(snaps[1]["max_rel_energy_error"], 1e-5)
        self.assertEqual(snaps[1]["run_h1_mixing_msun"], 0.5e-4)
        self.assertEqual(ints[0]["central_h1_mixing_change_msun"], 0.25)

    def test_missing_mixing_or_diag_is_an_error(self):
        with self.assertRaises(ValueError):
            self.parse(raw("").replace(" \n", "\n"))
        with self.assertRaises(ValueError):
            self.parse("\n".join(l for l in raw().splitlines() if not l.startswith("DIAG"))+"\n")


def track(n=81):
    """Invented track: the marks fall at known masses."""
    rows = []
    for i in range(n):
        m = 20.0+i
        rows.append({"model_number": i, "star_mass": m, "pp": 0.0, "cno": (m-40.5)/10,
                     "s05_L_nuclear_net_lsun": (m-20)/40, "s05_L_intrinsic_lsun": 1.0,
                     "s05_h1_central_msun": 0.0753*(1-max(0, m-50.25)*1e-3),
                     "s05_R_core": 1.0+abs(m-60), "s05_max_rel_E_err_Ldt": 1e-5})
    return rows


class ScoreTests(unittest.TestCase):
    def test_marks_at_known_masses(self):
        m = score.marks(track())
        for k, v in (("cno_over_pp", 40.5), ("share_0.5", 40), ("share_0.9", 56),
                     ("share_1.0", 60), ("fuel_1e-3", 51.25)):
            self.assertAlmostEqual(m[k], v, places=9)
        self.assertEqual(m["radius_min"]["mass_msun"], 60)

    def test_condition_met_at_the_first_row_is_not_a_crossing(self):
        self.assertIsNone(score.marks([r for r in track() if r["star_mass"] >= 70])["cno_over_pp"])

    def test_converge_limit_and_missing_mark(self):
        b = score.marks(track())
        self.assertTrue(score.converge(b, b, b)["pass"])
        c = dict(b, **{"share_0.9": 56*(1+0.07)})
        r = score.converge(b, c, b)
        self.assertFalse(r["pass"])
        self.assertAlmostEqual(r["u_second_term_fraction"], 0.21)
        self.assertFalse(score.converge(b, dict(b, share_1_0=None, **{"share_1.0": None}), b)["pass"])

    def test_reserved_window_is_closed_and_no_extrapolation(self):
        rows = [dict(r, s05_R_core=10.0, s05_L_intrinsic_lsun=1e5) for r in track()]
        r = score.op03(rows, "fiducial")
        self.assertEqual(r["late"]["status"], "reserved, not opened")
        self.assertIn("anchors", score.op03(rows, "fiducial", True)["late"])
        early = score.op03(rows, "fiducial")["early"]
        self.assertTrue(all(i["dex"] is None for i in early["anchors"]))
        self.assertFalse(early["pass"])

    def test_bookkeeping_uses_the_mixing_term(self):
        rows = [{"s05_max_rel_E_err_Ldt": 1e-5, "s05_h1_central_msun": 0.0753-1e-4*i,
                 "s05_run_dh1_nuc_msun": -2e-4*i, "s05_run_dh1_mix_msun": 1e-4*i} for i in range(3)]
        self.assertTrue(score.bookkeeping(rows)["central_h1_pass"])
        rows[2]["s05_run_dh1_mix_msun"] *= 1.01
        self.assertFalse(score.bookkeeping(rows)["central_h1_pass"])
        rows[1]["s05_max_rel_E_err_Ldt"] = 2e-3
        self.assertFalse(score.bookkeeping(rows)["energy_pass"])

    def test_trial2_plan_history(self):
        p = json.loads((HERE/"plan-trial2.json").read_text())
        self.assertAlmostEqual(score.planned_mass(1000, p), 1.1025, places=12)
        self.assertAlmostEqual(score.planned_mass(250, p), 250*3.675e-3, places=12)
        self.assertLess(p["burst_mdot_msun_yr"], 4e-3)

    def test_trial_fails_on_any_unmet_check(self):
        plan = {"period_yr": 1000, "burst_duration_yr": 250, "burst_mdot_msun_yr": 3.675e-3,
                "quiet_mdot_msun_yr": 2.45e-4, "stop_mass_msun": 100.0}
        rows = []
        for r in track():
            r = dict(r, star_age=(r["star_mass"]-20)/1.1025e-3, num_retries=1,
                     s05_run_dh1_nuc_msun=0.0, s05_run_dh1_mix_msun=0.0)
            r["star_mass"] = 20+score.planned_mass(r["star_age"], plan)
            rows.append(r)
        rows[-1]["star_mass"] = 100.0 if rows[-1]["star_mass"] < 100 else rows[-1]["star_mass"]
        ok = score.trial(rows, dict(plan, stop_mass_msun=rows[-1]["star_mass"]-1e-9))
        self.assertTrue(ok["checks"]["reaches"])
        self.assertFalse(score.trial(rows, dict(plan, stop_mass_msun=1e3))["pass"])
        bad = [dict(r) for r in rows]
        bad[5]["s05_max_rel_E_err_Ldt"] = 0.5
        self.assertFalse(score.trial(bad, plan)["checks"]["energy"])

    def test_sensitivity_limit_missing_mark_and_early_stop(self):
        b = score.marks(track())
        run = lambda m, final=100.0: score.sensitivity(b, {"x": m}, {"x": final}, 0.20, 100.0)["pass"]
        self.assertTrue(run(dict(b, **{"share_0.9": 56*1.19})))
        self.assertFalse(run(dict(b, **{"share_0.9": 56*1.21})))
        self.assertFalse(run(dict(b, **{"fuel_1e-3": None})))
        self.assertFalse(run(b, 99.9))
        self.assertFalse(score.sensitivity(b, {}, {}, 0.20, 100.0)["pass"])

    def test_sensitivity_inputs_differ_from_q0_only_as_declared(self):
        def lines(name):
            return set((HERE/"mesa"/name).read_text().splitlines())
        changed = lambda a, b: {l.split("=")[0].strip() for l in lines(a) ^ lines(b)}
        self.assertEqual(changed("inlist_seed", "inlist_seed_entropy"), {"pre_ms_T_c"})
        self.assertEqual(changed("inlist_q0", "inlist_q_entropy"), {"save_model_filename"})
        for base, new, p in (("inlist_seed", "inlist_seed_deut", "initial_"),
                             ("inlist_q0", "inlist_q_deut", "accretion_")):
            got = changed(base, new) - {"save_model_filename"}
            self.assertEqual(got, {p+k for k in ("h1", "h2", "he3", "he4")})
            x = sum(float(l.split("=")[1].replace("d", "e")) for l in lines(new)
                    if l.split("=")[0].strip() in got)
            self.assertAlmostEqual(x, 1.0, places=12)

    def test_interp_is_logarithmic(self):
        rows = [{"star_mass": 1.0, "x": 1.0}, {"star_mass": 2.0, "x": 100.0}]
        self.assertAlmostEqual(score.interp(rows, 1.5, "x"), 1.0)

    def test_retried_row_is_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"history.data"
            f.write_text("model_number star_mass\n1 1.0\n2 2.0\n2 3.0\n")
            self.assertEqual([r["star_mass"] for r in score.read_history(f)], [1.0, 3.0])


class PlanTests(unittest.TestCase):
    def test_plan_is_self_consistent(self):
        p = json.loads((HERE/"plan.json").read_text())
        t = p["trial"]
        mean = (t["burst_mdot_msun_yr"]*t["burst_duration_yr"]
                + t["quiet_mdot_msun_yr"]*(t["period_yr"]-t["burst_duration_yr"]))/t["period_yr"]
        self.assertAlmostEqual(mean, t["mean_mdot_msun_yr"], places=12)
        self.assertEqual(sum(1 for r in p["runs"]), 6)


if __name__ == "__main__":
    unittest.main()
