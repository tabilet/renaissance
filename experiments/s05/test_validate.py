import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.s05 import validate as v


def fixture(kind="synthetic_fixture"):
    p = {"schema_version": 1, "artifact_kind": kind,
         "provenance": {**{k: "test fixture" for k in v.PROVENANCE_TEXT},
                        **{k: "a" * 64 for k in v.ID_HASHES}},
         "initial": {"time_yr": 0, "mass_msun": 1.0},
         "final": {"time_yr": 20, "mass_msun": 1.2},
         "maximum_snapshot_gap_yr": 10, "central_region_mass_msun": .2,
         "snapshots": [], "intervals": []}
    for i in range(3):
        t, m = i*10, 1.0+i*.1
        profile = [
            {"m_outer_msun": M, "radius_outer_rsun": r,
             "rho_g_cm3": 1/r, "temperature_K": 1e6/r,
             "mass_fractions": {"h1": x, "he4": 1-x},
             "dx_h1_dt_nuclear_per_yr": -1e-4 if j < 2 else 0,
             "epsilon_nuclear_net_erg_g_s": 3 if j < 2 else 0}
            for j, (M,r,x) in enumerate(((.1,.1,.75-i*.0005), (.2,.2,.75-i*.0005),(m,2,.75)))
        ]
        net = .2*3*v.MSUN_G/v.LSUN_ERG_S
        p["snapshots"].append({"time_yr": t, "mass_msun": m, "radius_rsun": 2,
                               "mdot_msun_yr": .01,
                               "L_intrinsic_lsun": net+2, "L_shock_lsun": 5,
                               "L_gravothermal_lsun": 2.5,
                               "L_other_internal_lsun": -.5,
                               "L_nuclear_net_lsun": net, "profile": profile})
        if i < 2:
            p["intervals"].append({"start_time_yr": t, "end_time_yr": t+10,
                                   "accreted_mass_msun": .1,
                                   "mdot_msun_yr_min": .01, "mdot_msun_yr_max": .01,
                                   "central_h1_nuclear_rate_msun_yr_min": -2e-5,
                                   "central_h1_nuclear_rate_msun_yr_max": -2e-5,
                                   "central_h1_nuclear_change_msun": -.0002,
                                   "central_h1_transport_change_msun": .0001})
    return p


def preignition(nuclear=0., transport=0., rate_min=0., rate_max=0.):
    """No burning anywhere in the profiles; optionally declare invented burning."""
    p = fixture("engine_output")
    for s in p["snapshots"]:
        s["L_nuclear_net_lsun"], s["L_intrinsic_lsun"] = 0, 2
        for shell in s["profile"]:
            shell.update(dx_h1_dt_nuclear_per_yr=0, epsilon_nuclear_net_erg_g_s=0,
                         mass_fractions={"h1": .75, "he4": .25})
    for d in p["intervals"]:
        d.update(central_h1_nuclear_rate_msun_yr_min=rate_min,
                 central_h1_nuclear_rate_msun_yr_max=rate_max,
                 central_h1_nuclear_change_msun=nuclear,
                 central_h1_transport_change_msun=transport)
    return p


def run_main(module, *args):
    out = io.StringIO()
    with patch("sys.argv", ["prog", *map(str, args)]), contextlib.redirect_stdout(out):
        code = module.main()
    return code, json.loads(out.getvalue())


class ValidationTests(unittest.TestCase):
    def test_pass_labeled_synthetic_and_not_ignition(self):
        res = v.validate(fixture())
        self.assertEqual(res["status"], "synthetic_fixture_contract_pass")
        self.assertAlmostEqual(res["central_snapshots"][2]["central_h1_msun"], .1498)
        self.assertAlmostEqual(res["central_intervals"][1]["mean_nuclear_h1_destruction_msun_per_yr"],
                               2e-5)
        self.assertIs(res["authenticity_verified"], False)
        self.assertIs(res["ignition_assessed"], False)

    def test_reported_flag_is_not_authentication(self):
        res = v.validate(fixture("engine_output"))
        self.assertEqual(res["status"], "reported_engine_output_contract_pass")
        self.assertIs(res["authenticity_verified"], False)

    def test_bad_timeline_cadence_mass(self):
        for field, where, key, value in (
            ("declared cadence", None, "maximum_snapshot_gap_yr", 9.9),
            ("end age", "final", "time_yr", 20.01),
            ("end mass", "final", "mass_msun", 1.3),
        ):
            with self.subTest(field=field):
                p = fixture()
                d = p[where] if where else p
                d[key] = value
                self.assertFalse(v.validate(p)["pass"])
        p = fixture()
        p["intervals"][0]["end_time_yr"] = 9
        self.assertIn("exact adjacent", v.validate(p)["errors"][0])
        p = fixture()
        p["intervals"][0]["accreted_mass_msun"] = .09
        self.assertIn("mass_budget", v.validate(p)["errors"][0])
        p = fixture()
        p["snapshots"][1]["mdot_msun_yr"] = 0
        self.assertIn("mdot_msun_yr interval extrema", v.validate(p)["errors"][0])

    def test_composition_profile_and_central_mass(self):
        corruptions = [
            ("m_outer_msun", .20000001), ("radius_outer_rsun", .05),
            ("mass_fractions", {"h1": .8, "he4": .3}),
            ("temperature_K", float("nan")), ("n_nonexistent", 5),
        ]
        for key, val in corruptions:
            with self.subTest(key=key):
                p = fixture()
                shell = p["snapshots"][1]["profile"][1]
                if key == "n_nonexistent":
                    del shell["dx_h1_dt_nuclear_per_yr"]
                else:
                    shell[key] = val
                self.assertFalse(v.validate(p)["pass"])
        p = fixture()
        p["snapshots"][1]["profile"][-1]["radius_outer_rsun"] = 2.05
        self.assertIn("outermost radius", v.validate(p)["errors"][0])

    def test_shock_power_and_integrated_nuclear_power(self):
        p = fixture()
        s = p["snapshots"][2]
        s["L_intrinsic_lsun"] += s["L_shock_lsun"]
        self.assertIn("intrinsic_power", v.validate(p)["errors"][0])
        p = fixture()
        p["snapshots"][2]["profile"][0]["epsilon_nuclear_net_erg_g_s"] = 0
        self.assertIn("profile_nuclear_power", v.validate(p)["errors"][0])

    def test_hydrogen_transport_distinct_from_nuclear_loss(self):
        p = fixture()
        p["intervals"][0]["central_h1_transport_change_msun"] = 0
        self.assertIn("central_h1_budget", v.validate(p)["errors"][0])
        p = fixture()
        d = p["intervals"][0]
        d["central_h1_nuclear_change_msun"], d["central_h1_transport_change_msun"] = 0, -.0001
        self.assertIn("central_h1_nuclear_rate_msun_yr", v.validate(p)["errors"][0])

    def test_tiny_preignition_burning_is_not_invented(self):
        self.assertTrue(v.validate(preignition())["pass"])
        # Declared burning of 5e-13 Msun/yr, offset by transport so the budget
        # closes, with zero exported extrema and unburnt profiles, was
        # previously inside a fixed 1e-12 Msun/yr bracket slack.
        res = v.validate(preignition(nuclear=-5e-12, transport=5e-12))
        self.assertIn("central_h1_nuclear_rate_msun_yr", res["errors"][0])
        # Extrema widened to cover it still leave an unobserved H-1 loss that
        # was previously inside a fixed 1e-10 Msun budget floor.
        res = v.validate(preignition(nuclear=-5e-12, rate_min=-5e-13))
        self.assertIn("central_h1_budget", res["errors"][0])

    def test_cli_fails_closed_on_unreadable_input(self):
        with tempfile.TemporaryDirectory() as temp:
            for name, text in (("dupe.json", '{"a": 1, "a": 2}'), ("bad.json", "{"),
                               ("deep.json", "[" * 200000)):
                with self.subTest(name=name):
                    path = Path(temp)/name
                    path.write_text(text, encoding="utf-8")
                    code, res = run_main(v, path)
                    self.assertEqual(code, 1)
                    self.assertEqual(res["status"], "unqualified")
            code, res = run_main(v, Path(temp)/"missing.json")
            self.assertEqual((code, res["status"]), (1, "unqualified"))

    def test_missing_provenance_and_duplicate_keys(self):
        p = fixture()
        p["provenance"]["native_output_sha256"] = "0"*64
        self.assertFalse(v.validate(p)["pass"])
        with self.assertRaisesRegex(v.Invalid, "duplicated"):
            json.loads('{"h1":0.5,"h1":0.6}', object_pairs_hook=v._no_dupes)


if __name__ == "__main__":
    unittest.main()
