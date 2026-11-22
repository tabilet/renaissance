import unittest
from experiments.m13 import cases, run


class Controls(unittest.TestCase):
    def test_matched_release_pairs(self):
        registry = {case.name: case for case in cases.registry()}
        for tag, keys in dict(
            sheet_cut={"supply_stop_myr"}, filament_cut={"supply_stop_myr"},
            pressure_released={"release_myr"}, host_released={"release_myr"},
            compact_fixed_cmb={"fixed_cmb"}, compact_earlier={"z_start"},
        ).items():
            case = registry[tag]
            ref = registry[case.reference]
            all_keys = case.options.keys() | ref.options.keys()
            self.assertEqual({k for k in all_keys if case.options.get(k) != ref.options.get(k)}, keys)

    def test_geometry_supply_comparison_schedules_equal_input_mass(self):
        registry = {case.name: case.options for case in cases.registry()}
        a, b = registry["sheet_supply"], registry["filament_supply"]
        self.assertEqual(a["accretion_msun_per_myr"]*a["supply_stop_myr"],
                         b["accretion_msun_per_myr"]*b["supply_stop_myr"])
        for opts in (a, b):
            self.assertFalse(opts.get("external_pressure_over_kB_K_cm3", 0))
            self.assertFalse(opts.get("host_omega_myr_inv", 0))


    def test_scientific_matched_pairs(self):
        names = {"pressure_kept", "pressure_released", "host_kept", "host_released",
                 "sheet_supply", "sheet_later_deadline", "sheet_cut", "sheet_low_seed_H2",
                 "filament_supply", "filament_cut", "compact_redshift_deadline"}
        summaries, trajectories = run.execute(selected=names)
        by_name = {record["name"]: record for record in summaries}
        def label(name):
            return by_name[name]["outcome"]["label"]
        for field in ("pressure", "host"):
            kept = trajectories[field+"_kept"][-1]
            self.assertGreater(kept["E_self_erg"], 0)
            self.assertLess(kept["radius_pc"], 6)
            self.assertEqual(label(field+"_released"), "dispersing")
        self.assertEqual(label("sheet_supply"), "unresolved_by_deadline")
        self.assertEqual(label("sheet_later_deadline"), "persistent_contracting_core")
        self.assertEqual(label("sheet_cut"), "dispersing")
        self.assertFalse(by_name["sheet_low_seed_H2"]["outcome"]["at_end_cold"])
        self.assertEqual(label("filament_supply"), "unresolved_model_limit")
        evidence = by_name["filament_supply"]["outcome"]
        self.assertTrue(evidence["modeled_persistent_criterion_met_through_last_valid_time"])
        self.assertFalse(by_name["filament_cut"]["outcome"]["at_end_cold"])
        for case in summaries:
            self.assertLess(case["dynamics"]["max_energy_relative_residual"], 1e-7)
        exact = trajectories["compact_redshift_deadline"][-1]
        self.assertAlmostEqual(exact["z"], 24.9, places=8)
        self.assertLess(exact["t_myr"], .8)


if __name__ == "__main__":
    unittest.main()
