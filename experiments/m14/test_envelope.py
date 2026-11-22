from pathlib import Path
import tempfile
from unittest.mock import patch
import unittest

from experiments.m14.envelope import HERE, create, read_archive


class HandoffTests(unittest.TestCase):
    def test_consistent_but_wrong_summary_cannot_claim_m13_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            summary=(HERE/"binding-results.json").read_bytes()
            (d/"binding-results.json").write_bytes(summary+b" ")
            (d/"binding-histories.json.gz").write_bytes((HERE/"binding-histories.json.gz").read_bytes())
            with self.assertRaisesRegex(ValueError,"summary hash mismatch"):
                read_archive(d)

    def test_history_checksum_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            (d/"binding-results.json").write_bytes((HERE/"binding-results.json").read_bytes())
            (d/"binding-histories.json.gz").write_bytes(b"unrelated history")
            with self.assertRaisesRegex(ValueError,"archive hash mismatch"):
                read_archive(d)

    def test_matched_variants_use_archived_configuration(self):
        _, report, _ = read_archive()
        recorded=next(x["config"] for x in report["cases"] if x["name"]=="filament_supply")
        from experiments.m13.dynamics import evolve
        from dataclasses import asdict
        with patch("experiments.m14.envelope.evolve", wraps=evolve) as rerun:
            output=create()
        self.assertEqual(output["source_case_config"],recorded)
        variants=output["matched_envelope_alternatives"]
        for variant,call in zip(variants, rerun.call_args_list, strict=True):
            self.assertEqual(asdict(call.args[0]), recorded | variant["changed_inputs"])

    def test_distinguish_envelope_gate_and_matched_cases(self):
        a=create()
        edge,safe=a["boundary_reported"],a["last_strict_in_range"]
        self.assertEqual(a["nominal_endpoint"],"unresolved_model_limit")
        self.assertTrue(a["persistence_met_in_range"])
        self.assertAlmostEqual(edge["n_H_cm3"],1e4)
        self.assertLess(safe["n_H_cm3"],edge["n_H_cm3"])
        self.assertLess(safe["t_myr"],edge["t_myr"])
        self.assertAlmostEqual(edge["mass_msun"],19000.)
        self.assertGreater(edge["envelope_edge_mach_isothermal"],3.)
        variants={r["name"]:r for r in a["matched_envelope_alternatives"]}
        self.assertGreater(variants["low_initial_H2"]["envelope_state"]["n_H_cm3"],1000.)
        self.assertLess(variants["low_initial_H2"]["envelope_state"]["n_H_cm3"],2000.)
        self.assertEqual(variants["turbulent_support"]["endpoint"],"unresolved_by_deadline")


if __name__=="__main__":
    unittest.main()
