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
