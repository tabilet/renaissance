"""Independent parcel outcome checks, not M10 predictor validation."""
import unittest

from scipy.constants import G, parsec
from experiments.m11.outcome import ASSESS_MYR, MSUN, energies, evaluate, parcel


class OutcomeTest(unittest.TestCase):
    def test_uniform_gas_sphere_energy_and_isotropic_support(self):
        low = energies(1000., 1., 170., 0.)
        high = energies(1000., 1., 170., .6)
        self.assertAlmostEqual(low["W_gas_J"]/(-.6*G*(1000*MSUN)**2/parsec), 1.)
        self.assertAlmostEqual(high["K_J"]/(1.5*1000*MSUN*600**2), 1.)
        self.assertGreater(high["gas_binding_ratio"], low["gas_binding_ratio"])

    def test_late_energy_not_a_cold_gas_proxy(self):
        core = evaluate(parcel())
        support = evaluate(parcel(late_sigma_kms=2.1))
        self.assertEqual(core["status"], "qualified_core")
        self.assertEqual(support["status"], "no_core")
        self.assertEqual([s["t_myr"] for s in core["snapshots"]], list(ASSESS_MYR))
        for base, stress in zip(core["snapshots"], support["snapshots"]):
            self.assertEqual(base["T_K"], stress["T_K"])
            self.assertEqual(base["x_H2"], stress["x_H2"])
            self.assertTrue(base["cold_molecular"] and stress["cold_molecular"])
            self.assertGreater(stress["gas_binding_ratio"], 1.)

    def test_cooling_and_persistence_are_separate_controls(self):
        warm = evaluate(parcel(cooling=False))
        short = evaluate(parcel(hold_myr=2.))
        loss = evaluate(parcel(mass_msun=2e4, retained_fraction=.35))
        self.assertTrue(all(not s["cold_molecular"] for s in warm["snapshots"]))
        self.assertTrue(short["snapshots"][0]["cold_molecular"])
        self.assertTrue(short["snapshots"][0]["gas_self_bound"])
        self.assertFalse(short["snapshots"][1]["present"])
        self.assertEqual(short["status"], "no_core")
        self.assertTrue(all(s["gas_self_bound"] for s in loss["snapshots"]))
        self.assertEqual(loss["reason"], "retention_cut")

    def test_missing_or_unresolved_data_are_indeterminate(self):
        for kw in (dict(identity_known=False), dict(available=False), dict(resolved=False)):
            self.assertEqual(evaluate(parcel(**kw))["status"], "indeterminate")

    def test_table_does_not_consume_injected_early_fields(self):
        history = parcel()
        got = evaluate(history)
        history.update(early_nested=dict(pass_=False), early_spherical=dict(jeans_mass_ratio=10.))
        self.assertEqual(evaluate(history), got)


if __name__ == "__main__":
    unittest.main()
