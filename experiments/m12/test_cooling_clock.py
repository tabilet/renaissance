import unittest

from experiments.m12.cooling_clock import clock


class CoolingClockTest(unittest.TestCase):
    def test_chemistry_disabled(self):
        no_h2 = clock(300,0,1000,500)
        self.assertIsNone(no_h2["trajectory_to_target_myr"])

    def test_energy_path_is_slower_than_initial_rate(self):
        r=clock(300,.0005,1000,200)
        self.assertGreater(r["trajectory_to_target_myr"],r["frozen_initial_rate_to_target_myr"])
        self.assertGreater(r["final_local_cooling_myr"],r["initial_local_cooling_myr"])

    def test_stop_before_background_dominated_regime(self):
        with self.assertRaises(ValueError):
            clock(300,.0005,1000,90,z=20)
