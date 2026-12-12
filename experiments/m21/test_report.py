"""Checks of report.py against the saved audit (no model runs)."""

import json
import os
import unittest

from experiments.m21 import report

HERE = os.path.dirname(os.path.abspath(__file__))


class ReportNumbers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.n = report.numbers()
        with open(os.path.join(HERE, "audit.json")) as f:
            cls.audit = json.load(f)

    def test_denominators(self):
        s = self.n["summary"]
        self.assertEqual(s["grid_entries"], 20)
        self.assertEqual(s["seeded"], 19)
        self.assertEqual(s["censored"], ["turbulent_support"])

    def test_values_come_from_the_audit(self):
        for p, r in self.n["grid"].items():
            if "seed_msun" in r:
                self.assertEqual(r["seed_msun"], self.audit["A2"][p]["mass_msun"])
                self.assertEqual(r["sink_msun"]["1000"], self.audit["A7"][p]["at_yr"]["1000"]["msun"])

    def test_stops_and_waiver(self):
        s = self.n["summary"]
        self.assertEqual(s["stop_counts"]["both"], 1)
        self.assertEqual(self.n["grid"]["warmer_incoming_gas"]["stop"], "both")
        self.assertEqual(len(s["waiver_dependent"]), 9)
        self.assertTrue(s["base_control_equals_base"])

    def test_saved_file_is_current(self):
        with open(os.path.join(HERE, "report-numbers.json")) as f:
            saved = json.load(f)
        self.assertEqual(saved, json.loads(json.dumps(self.n)))


    def test_figure1_is_current(self):
        with open(os.path.join(HERE, "fig1-pipeline.svg")) as f:
            self.assertEqual(f.read(), report.fig1(self.n))


if __name__ == "__main__":
    unittest.main()
