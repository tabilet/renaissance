"""Class O tests for relabel.py: the plan's rules are read as frozen, and a difference in a
label, a number or an end reason is reported."""
import copy
import json
import unittest

from experiments.m20 import relabel as rl, sweep as sw


def _frozen():
    run = dict(run="p", seed_reason="confirmed_support", seed_qualifies=True, mass_msun=0.06, radius_cm=2.4e11,
               rho_c=5e-3, T_c=1.4e5, support_time_s=7e12, m19_fraction=0., m20_fraction=0.,
               inflow=dict(reason="supply_end", qualifies=True, sink_mass_msun=1.9e4, supply_end_s=2.4e12,
                           supply_end_lower_bound_s=None, sink_mass_at_yr={"10": 40., "100": 1500., "1000": 5000.}))
    return dict(points={"p": dict(label="seed", qualifiers=["resolution checked on the subset only"])},
                runs={"p": run}, convergence={}, sensitivity={})


def _mine(frozen):
    run = copy.deepcopy(frozen["runs"]["p"])
    inf = run.pop("inflow")
    run.update(seed_ledger_max_rows=1e-13, seed_ledger_stored=1e-13,
               inflow=dict(supply_ended=True, supply_end_s=inf["supply_end_s"], supply_end_lower_bound_s=None,
                           sink_mass_msun=inf["sink_mass_msun"], sink_mass_at_yr=dict(inf["sink_mass_at_yr"]),
                           qualifies=True))
    return dict(points=copy.deepcopy(frozen["points"]), runs={"p": run}, convergence={}, sensitivity={})


class TestRelabel(unittest.TestCase):
    def test_plan_rules(self):
        with open(sw.PLAN) as fh:
            r = rl.plan_rules(json.load(fh))
        self.assertEqual(len(r["points"]), 20)
        self.assertEqual(sorted(r["points"]), sorted(sw.POINTS))
        self.assertEqual(r["convergence_points"], ["base", "base_acting", "n1e3", "n1e5"])
        self.assertEqual(r["sensitivity_points"], ["n1e5", "base_acting_c10"])

    def test_agreement(self):
        f = _frozen()
        self.assertEqual(rl.compare(_mine(f), f), [])

    def test_differences_reported(self):
        f = _frozen()
        for change, word in ((lambda m: m["points"]["p"].update(label="model-limited"), "label"),
                             (lambda m: m["runs"]["p"].update(mass_msun=0.0601), "mass_msun"),
                             (lambda m: m["runs"]["p"].update(seed_reason="deadline_wall"), "seed_reason"),
                             (lambda m: m["runs"]["p"]["inflow"]["sink_mass_at_yr"].update({"10": 41.}), "10 yr"),
                             (lambda m: m["runs"]["p"].update(seed_ledger_max_rows=1e-12), "ledger")):
            m = _mine(f)
            change(m)
            d = rl.compare(m, f)
            self.assertEqual(len(d), 1, d)
            self.assertIn(word, d[0])


if __name__ == "__main__":
    unittest.main()
