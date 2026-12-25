import math
import unittest

from experiments.stg04_3d.driver import memory_budget as mb

GiB = 2 ** 30
N = 2 * 256 ** 3
C = 262 ** 3


def plan(**kw):
    tiles = [[r, N // 8, 128 ** 3] for r in range(8)]      # eight equal tiles, root rank 0
    p = {"ranks": 8, "root_rank": 0, "tiles": tiles, "parallel_root_grid_io": False,
         "derived_output_fields": 0, "largest_grid_cells": [128 ** 3] * 8, "combined_cells": C, "baryon_fields": 15,
         "attributes": 0, "new_and_old": False, "write_scratch_bytes": 8 * C + 8 * N,
         "running": [0.5 * GiB] * 8, "largest_grid_particles": [N // 8] * 8,
         "running_source": "allowance", "ram_bytes": 22 * GiB, "others_bytes": 0.5 * GiB}
    p.update(kw)
    return p


class Figures(unittest.TestCase):
    def test_word_sizes(self):
        self.assertEqual(mb.particle_bytes(0), 72)
        self.assertEqual(mb.particle_bytes(2), 88)
        self.assertEqual(mb.transfer_bytes(), 120)               # sizeof(particle_data), measured

    def test_dots_eight_tile_construction_example(self):
        # Dots' 12:40 UTC lower bound: at the last append alone, old and new arrays
        # 72 (7N/8 + N) plus one 15-field 262^3 copy, about 6.23 GiB before transfer buffers
        ph = mb.phases(plan())
        arrays = 72 * (7 * N // 8 + N)
        self.assertEqual(ph["construction"], 15 * C * 8 + 120 * (N // 8) + arrays)
        self.assertAlmostEqual((15 * C * 8 + arrays) / GiB, 6.23, places=2)
        self.assertGreater(ph["construction"], 6.23 * GiB)
        self.assertGreater(ph["construction"], ph["sort"])       # construction is the root's max
        self.assertEqual(ph["senders"], 7 * (15 * 128 ** 3 * 8 + 120 * (N // 8)))
        others = 7 * (40 * (N // 8) + 8 * 128 ** 3)                # the other ranks' own writes
        self.assertEqual(ph["write_extra"], ph["senders"] + others + ph["construction"])
        dump = mb.phases(plan(new_and_old=True))                  # data and restart dumps
        self.assertEqual(dump["construction"] - ph["construction"], 15 * C * 8)

    def test_one_rank_or_parallel_root_grid_io_build_no_copy(self):
        ph = mb.phases(plan(ranks=1, tiles=[[0, N, 256 ** 3]], running=[GiB],
                            largest_grid_particles=[N], largest_grid_cells=[262 ** 3]))
        self.assertEqual(ph["write_extra"], 40 * N + 8 * 262 ** 3)
        self.assertEqual(ph["construction"], 0)
        # the production setting: every rank writes its own grids, all at once
        pr = plan(parallel_root_grid_io=True, tiles=None, derived_output_fields=1)
        ph = mb.phases(pr)
        self.assertEqual(ph["write_extra"], 8 * (40 * (N // 8) + 2 * 8 * 128 ** 3))
        self.assertEqual(ph["senders"] + ph["construction"], 0)
        self.assertEqual(ph["write_extra"], 1.5 * GiB)              # 40 N + 16 x 8 x 128^3
        self.assertEqual(mb.launch_problems(dict(pr, running=[1.5 * GiB] * 8), first_launch=True), [])

    def test_the_plan_is_bound_to_the_launched_file(self):
        self.assertEqual(mb.parameter_problems(plan(parallel_root_grid_io=True), "ParallelRootGridIO = 1\n"), [])
        self.assertTrue(mb.parameter_problems(plan(parallel_root_grid_io=True), "ParallelRootGridIO = 0\n"))
        self.assertTrue(mb.parameter_problems(plan(parallel_root_grid_io=True), "\n"))
        self.assertTrue(mb.parameter_problems(plan(), "ParallelRootGridIO = 1\n"))
        self.assertTrue(mb.parameter_problems(plan(parallel_root_grid_io=True),
                                              "ParallelRootGridIO = 1\nNumberOfParticleAttributes = 2\n"))


class Launch(unittest.TestCase):
    def test_boundary(self):
        p = plan()
        ph = mb.phases(p)
        fixed = ph["extra"] + p["others_bytes"]
        p["running"] = [(0.85 * p["ram_bytes"] - fixed) / 8] * 8            # exactly at the limit
        self.assertEqual(mb.launch_problems(p, first_launch=True), [])
        p["running"][3] += 1024
        self.assertTrue(mb.launch_problems(p, first_launch=True))

    def test_bad_inputs_are_refused(self):
        bad = {"negative fields": {"baryon_fields": -15}, "NaN others": {"others_bytes": math.nan},
               "negative others": {"others_bytes": -10 * GiB}, "infinite RAM": {"ram_bytes": math.inf},
               "zero RAM": {"ram_bytes": 0}, "a missing rank": {"running": [GiB] * 7},
               "a NaN peak": {"running": [GiB] * 7 + [math.nan]},
               "a negative peak": {"running": [GiB] * 7 + [-GiB]},
               "tiles on an unknown rank": {"tiles": [[9, N, 256 ** 3]]},
               "no tiles": {"tiles": []}, "a fractional count": {"combined_cells": 1.5},
               "a boolean count": {"attributes": True}, "too many attributes": {"attributes": 5},
               "root not a rank": {"root_rank": 8}, "unknown source": {"running_source": "guess"},
               "tiles bigger than the grid": {"combined_cells": 10},
               "new_and_old not a flag": {"new_and_old": 1},
               "the I/O setting missing": {"parallel_root_grid_io": None},
               "a negative derived count": {"derived_output_fields": -1},
               "a cell count per rank missing": {"largest_grid_cells": [1] * 7}}
        for why, kw in bad.items():
            with self.subTest(why):
                self.assertTrue(mb.launch_problems(plan(**kw), first_launch=True), why)
        self.assertTrue(mb.launch_problems(plan(), build=dict(mb.BUILD, int=4), first_launch=True))

    def test_allowance_only_for_the_first_launch_and_measured_peaks_bound(self):
        self.assertEqual(mb.launch_problems(plan(), first_launch=True), [])
        self.assertTrue(mb.launch_problems(plan(), first_launch=False))
        good = {"binary_sha256": "a" * 64, "ranks": 8, "write_high_water_bytes": 5 * GiB,
                "projected_write_extra": 9 * GiB}
        m = plan(running_source="measured", measured=good)
        self.assertEqual(mb.launch_problems(m, binary_sha256="a" * 64), [])
        for why, change in {"another build": {"binary_sha256": "b" * 64}, "another rank count": {"ranks": 4},
                            "past the model": {"write_high_water_bytes": 10 * GiB},
                            "a NaN high-water": {"write_high_water_bytes": math.nan}}.items():
            with self.subTest(why):
                self.assertTrue(mb.launch_problems(plan(running_source="measured", measured=dict(good, **change)),
                                                   binary_sha256="a" * 64), why)
        self.assertTrue(mb.launch_problems(m, binary_sha256=None))

    def test_host_readings(self):
        mi = "MemTotal:       23068672 kB\nMemFree: 1 kB\nMemAvailable:   18874368 kB\n"
        self.assertEqual(mb.host_ram(mi), 23068672 * 1024)
        self.assertEqual(mb.host_ram(mi, "max\n"), 23068672 * 1024)
        self.assertEqual(mb.host_ram(mi, "17179869184\n"), 16 * GiB)
        self.assertEqual(mb.in_use(mi), (23068672 - 18874368) * 1024)
        for bad in ("", "MemTotal: x kB\n"):
            with self.assertRaises(ValueError):
                mb.host_ram(bad)
        with self.assertRaises(ValueError):
            mb.host_ram(mi, "-1")
        files = {"/m": mi, "/c": "max"}
        live = mb.live_plan(plan(), "/m", "/c", read=lambda p: files[p])
        self.assertEqual((live["ram_bytes"], live["others_bytes"]), (23068672 * 1024, mb.in_use(mi)))


if __name__ == "__main__":
    unittest.main()
