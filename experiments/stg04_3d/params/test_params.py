"""Parameter files: golden files for each variant, variants differing from the main run only
where the plan says, chunk files from the schedule, and placeholders refused until filled."""
import os
import unittest

from experiments.stg04_3d.params import generator as g

GOLDEN = os.path.join(os.path.dirname(__file__), "golden")


class Golden(unittest.TestCase):
    def test_segment1_golden_files(self):
        for name, cfg in g.VARIANTS.items():
            with open(os.path.join(GOLDEN, f"{name}.segment1.enzo")) as f:
                self.assertEqual(g.render(g.segment1(cfg)), f.read(), name)

    def test_chunk_golden_files(self):
        cs = g.chunks(g.MAIN)
        for fn, p in (("main.iA.chunk001.enzo", cs[0]), ("main.iA.last.enzo", cs[-1])):
            with open(os.path.join(GOLDEN, fn)) as f:
                self.assertEqual(g.render(p), f.read(), fn)

    def test_variants_differ_only_where_the_plan_says(self):
        main = g.segment1(g.MAIN)
        for name, cfg in g.VARIANTS.items():
            other = g.segment1(cfg)
            diff = {k for k in main if main[k] != other.get(k)} | (set(other) - set(main))
            self.assertLessEqual(diff, g.VARIANT_KEYS, name)
        self.assertEqual(g.VARIANTS["T2"].seed, g.S_MAIN + 1)
        self.assertEqual(g.VARIANTS["T3"].seed, g.S_MAIN + 2)
        self.assertEqual(g.segment1(g.VARIANTS["T2"])["TopGridDimensions"], "128 128 128")

    def test_main_run_settings(self):
        p = g.segment1(g.MAIN)
        for k, v in {"primordial_chemistry": "2", "MaximumRefinementLevel": "8",
                     "RefineByJeansLengthSafetyFactor": "4", "UseMinimumPressureSupport": "1",
                     "MinimumPressureSupportParameter": "16", "DualEnergyFormalism": "1",
                     "WritePotential": "1", "cmb_temperature_floor": "1"}.items():
            self.assertEqual(p[k], v, k)

    def test_one_chunk_per_save(self):
        self.assertEqual(len(g.chunks(g.MAIN)), 153 + 6)
        self.assertEqual(len(g.chunks(g.VARIANTS["main"].__class__("m", option="B", combination="iv"))), 21 + 5)

    def test_placeholders_refused_until_filled(self):
        p = g.segment1(g.MAIN)
        with self.assertRaises(ValueError):
            g.render(p, require_complete=True)
        filled = g.fill(p, {n: "x" for n in g.PLACEHOLDERS})
        g.render(filled, require_complete=True)


class Variants(unittest.TestCase):
    """Dots, 0054989 item 10."""

    def test_refinement_exponent_and_periodicity(self):
        p = g.segment1(g.MAIN)
        self.assertEqual(p["MinimumMassForRefinementLevelExponent"], "-0.2")
        self.assertEqual((p["LeftFaceBoundaryCondition"], p["RightFaceBoundaryCondition"],
                          p["TopGridGravityBoundary"]), ("3 3 3", "3 3 3", "0"))
        self.assertEqual(g.BUILD["precision"], "64")
        for name in ("MinimumMassForRefinementLevelExponent", "TopGridGravityBoundary"):
            self.assertIn(name, g.SOURCE_CHECKS)

    def test_t3_has_its_2_hour_cap(self):
        self.assertEqual(g.segment1(g.VARIANTS["T3"])["StopCPUTime"], "7200")
        self.assertNotIn("StopCPUTime", g.segment1(g.MAIN))

    def test_decreasing_restart_budgets(self):
        n = len(g.chunks(g.MAIN))
        cs = g.chunks(g.MAIN, [1800.0] * n, segment1_s=86400.0)
        budgets = [int(c["StopCPUTime"]) for c in cs]
        self.assertEqual(budgets[0], 6 * 86400)
        self.assertEqual(budgets[1], 6 * 86400 - 1800)
        self.assertTrue(all(a > b for a, b in zip(budgets, budgets[1:])))
        with self.assertRaises(ValueError):
            g.chunks(g.MAIN, [86400.0] * n)              # the forecast runs out of budget
        with self.assertRaises(ValueError):
            g.remaining_budgets([float("nan")], 10.0)
        for kw in ({"budget_s": -1.0}, {"segment1_s": -5.0}, {"segment1_s": 7 * 86400.0}):
            with self.assertRaises(ValueError, msg=kw):
                g.chunks(g.MAIN, [1800.0] * n, **kw)          # nonnegative budgets (b31a858 item 6)
        self.assertEqual(g.chunks(g.MAIN)[0]["StopCPUTime"], "@REMAINING_CPU_S@")   # the driver fills it

    def test_t2b_conditional_restart_nested_window_and_skip(self):
        from experiments.stg04_3d.common import grid
        sv = grid.schedule("B", "i")
        self.assertIsNone(g.t2b_plan(sv, 200.0, False))      # no E1 by z = 16: not run
        kept = [s for s in sv if s.kind == "kept"]
        e1 = kept[1].t_myr + 3.0                              # first E1 between the 2nd and 3rd kept
        plan = g.t2b_plan(sv, e1, True)
        self.assertEqual(plan["restart_from"], kept[1])
        t0 = sv[0].t_myr
        ks = [(t - t0) / g.T2B_DT_MYR for t in plan["times"]]
        self.assertTrue(all(abs(k - round(k)) < 1e-9 for k in ks))        # on the 0.275 Myr grid
        t2 = [s.t_myr for s in sv if s.kind == "transient" and plan["times"][0] <= s.t_myr <= plan["times"][-1]]
        self.assertTrue(all(any(abs(t - x) < 1e-9 for x in plan["times"]) for t in t2))   # nested
        self.assertGreaterEqual(plan["times"][-1], e1 + 10.0 - g.T2B_DT_MYR)
        self.assertEqual(plan["WallCapS"], 8 * 3600)
        self.assertNotIn("StopCPUTime", plan)            # set below the cap by stop_budget

    def test_t1_variants_and_ic_settings(self):
        for prob in g.T1_PROBLEMS:
            p = g.t1_variant(prob)
            self.assertEqual(p["ProblemType"], "@T1_PROBLEM@")
            with self.assertRaises(ValueError):
                g.render(p, require_complete=True)
        self.assertEqual(g.t1_variant("no_floor_control", floor=False)["FloorOn"], "0")
        self.assertEqual(g.t1_variant("mpi_1_and_8", ranks=8)["MPIRanks"], "8")
        self.assertEqual(g.t1_variant("streaming_decay")["CosmologyFinalRedshift"], "100")
        with self.assertRaises(ValueError):
            g.t1_variant("unknown")
        ic = g.ic_settings(g.MAIN)
        self.assertEqual((ic["levelmin"], ic["seed"], ic["vbc_kms_at_z_init"]), ("8", str(g.S_MAIN), "5.9"))
        self.assertEqual(ic["generator"], "@IC_GENERATOR@")


if __name__ == "__main__":
    unittest.main()


class SourceNames(unittest.TestCase):
    """Phase B: the Enzo file from the pinned source's names (source notes section 3)."""

    SOURCE_READ = ("ProblemType", "ComovingCoordinates", "TopGridRank", "TopGridDimensions",
                   "CosmologyComovingBoxSize", "CosmologyHubbleConstantNow", "CosmologyOmegaMatterNow",
                   "CosmologyOmegaLambdaNow", "CosmologySimulationOmegaBaryonNow",
                   "CosmologySimulationOmegaCDMNow", "CosmologyInitialRedshift", "CosmologyFinalRedshift",
                   "HydroMethod", "DualEnergyFormalism", "use_grackle", "MultiSpecies",
                   "with_radiative_cooling", "CMBTemperatureFloor", "Compton_xray_heating",
                   "StaticHierarchy", "MaximumRefinementLevel", "CellFlaggingMethod",
                   "MinimumMassForRefinementLevelExponent",
                   "LeftFaceBoundaryCondition", "RightFaceBoundaryCondition", "TopGridGravityBoundary",
                   "RefineByJeansLengthSafetyFactor", "JeansRefinementColdTemperature",
                   "UseMinimumPressureSupport", "MinimumPressureSupportParameter", "WritePotential",
                   "TracerParticleOn", "TracerParticleCreationSpacing",
                   "TracerParticleCreationLeftEdge", "TracerParticleCreationRightEdge", "TimingCycleSkip",
                   "FileDirectedOutput", "CosmologySimulationDensityName",
                   "CosmologySimulationVelocity1Name", "CosmologySimulationVelocity2Name",
                   "CosmologySimulationVelocity3Name", "CosmologySimulationCalculatePositions",
                   "CosmologySimulationParticleVelocity1Name", "CosmologySimulationParticleVelocity2Name",
                   "CosmologySimulationParticleVelocity3Name", "CosmologySimulationParticleDisplacement1Name",
                   "CosmologySimulationParticleDisplacement2Name", "CosmologySimulationParticleDisplacement3Name",
                   "CosmologySimulationNumberOfInitialGrids", "ParallelRootGridIO", "ParallelParticleIO",
                   "CycleSkipDataDump", "RadiativeCooling", "HydrogenFractionByMass", "SelfGravity",
                   "GravitationalConstant", "NumberOfParticleAttributes", "StopCPUTime",
                   "CosmologyOutputRedshift[1]", "InitialCPUTime",
                   "CosmologySimulationInitialTemperature", "CosmologySimulationInitialFractionHII",
                   "CosmologySimulationInitialFractionH2I")
    PATCH = ("FloorHistory", "FloorHistoryThreshold", "FloorHistoryTracerAttribute",
             "WriteFletcher32", "WriteDatasetDigests")
    PLACEHOLDER_KEYS = ("InitialGasState",)
    GAS = {"T": 350.0, "x_e": 2.5e-4, "x_h2": 3e-7}       # illustrative only, not sourced

    @staticmethod
    def keys(text):
        return [ln.split("=")[0].strip() for ln in text.splitlines() if ln and not ln.startswith("#")]

    def test_golden_enzo_files(self):
        for name in ("main", "T2"):
            cfg = g.VARIANTS[name]
            with open(os.path.join(GOLDEN, f"{name}.segment1.enzo-file")) as f:
                self.assertEqual(g.enzo_file(g.segment1(cfg), cfg), f.read(), name)

    def test_every_key_is_one_read_from_the_source_or_the_patch(self):
        for text, patch_ok in ((g.enzo_file(g.segment1(g.MAIN), g.MAIN), True),
                               (g.enzo_file(g.chunks(g.MAIN)[0], g.MAIN, slot=1), True),
                               (g.enzo_file(g.segment1(g.MAIN), g.MAIN, build="unpatched"), False),
                               (g.enzo_file(g.segment1(g.MAIN), g.MAIN, gas_state=self.GAS), True)):
            ks = self.keys(text)
            self.assertEqual(len(ks), len(set(ks)))
            for k in ks:
                allowed = self.SOURCE_READ + self.PLACEHOLDER_KEYS + (self.PATCH if patch_ok else ())
                self.assertIn(k, allowed, k)

    def test_driver_keys_are_comments_and_placeholders_left_are_only_the_open_ones(self):
        text = g.enzo_file(g.chunks(g.MAIN)[0], g.MAIN, slot=1)
        for k in g.DRIVER_KEYS:
            self.assertNotIn(k, self.keys(text))
        self.assertIn("# Segment = 2", text)
        self.assertEqual(sorted(set(g._PH.findall(text))), ["INITIAL_GAS_STATE", "REMAINING_CPU_S"])
        # the initial gas state keeps the file incomplete until sourced values are converted,
        # and the driver fills segment 1's stop from the measured cycle time
        self.assertEqual(sorted(g._PH.findall(g.enzo_file(g.segment1(g.MAIN), g.MAIN))),
                         ["INITIAL_GAS_STATE", "SEGMENT1_STOP_S"])
        with self.assertRaises(ValueError):
            g.render({"f": g.enzo_file(g.segment1(g.MAIN), g.MAIN)}, require_complete=True)
        self.assertEqual(g._PH.findall(g.enzo_file(g.segment1(g.MAIN), g.MAIN, gas_state=self.GAS)),
                         ["SEGMENT1_STOP_S"])

    def test_plan_values(self):
        main = dict(ln.split(" = ", 1) for ln in g.enzo_file(g.segment1(g.MAIN), g.MAIN).splitlines()
                    if ln and not ln.startswith("#"))
        main = {k.strip(): v for k, v in main.items()}
        self.assertEqual(main["HydrogenFractionByMass"], "0.755")          # Y_He = 0.245
        self.assertEqual(main["MultiSpecies"], "2")
        self.assertNotIn("dtRestartDump", main)                         # refused by the patch
        self.assertEqual((main["StopCPUTime"], main["InitialCPUTime"]), ("@SEGMENT1_STOP_S@", "0"))
        self.assertEqual(main["CycleSkipDataDump"], "1000000000")
        t3 = g.enzo_file(g.segment1(g.VARIANTS["T3"]), g.VARIANTS["T3"])
        self.assertEqual(t3.count("StopCPUTime"), 1)
        self.assertIn("StopCPUTime                                  = @SEGMENT1_STOP_S@", t3)
        self.assertIn("# WallCapS = 7200\n", t3)              # the stop budget's limit
        self.assertIn("# WallCapS = 86400\n", g.enzo_file(g.segment1(g.MAIN), g.MAIN))
        self.assertEqual(float(main["TracerParticleCreationSpacing"]), 1 / 256)
        t2 = g.enzo_file(g.segment1(g.VARIANTS["T2"]), g.VARIANTS["T2"])
        self.assertIn("TracerParticleCreationSpacing                = 0.0078125", t2)
        unpatched = g.enzo_file(g.segment1(g.MAIN), g.MAIN, build="unpatched")
        self.assertNotIn("FloorHistory", unpatched)              # vanilla Enzo reads none
        self.assertNotIn("Write", unpatched.replace("WritePotential", ""))
        self.assertIn("NumberOfParticleAttributes                   = 1", unpatched)
        chunk = g.enzo_file(g.chunks(g.MAIN)[0], g.MAIN, slot=1)
        self.assertEqual(chunk.count("CosmologyFinalRedshift"), 1)
        z = g.chunks(g.MAIN)[0]["ChunkStopRedshift"]
        self.assertIn(f"CosmologyOutputRedshift[1]                   = {z}", chunk)
        self.assertEqual(g.BUILD_CMAKE["ENZO_IO_PRECISION"], "64")
        # Dots' install-list review: radiative transfer off, Grackle's package path, serial MUSIC
        self.assertEqual(g.BUILD_CMAKE["ENZO_TRANSFER"], "OFF")
        self.assertNotIn("Grackle_DIR", g.BUILD_CMAKE)       # T1 attempt 2: unused, and broken on CMake 4
        # Enzo's own FindGrackle.cmake reads GRACKLE_ROOT only (T1 attempt 1)
        self.assertEqual(g.BUILD_CMAKE["GRACKLE_ROOT"], g.GRACKLE_CMAKE["CMAKE_INSTALL_PREFIX"])
        self.assertIn(f"-DGRACKLE_ROOT={g.GRACKLE_CMAKE['CMAKE_INSTALL_PREFIX']}",
                      g.cmake_args(g.BUILD_CMAKE))
        self.assertEqual(g.MUSIC_CMAKE["ENABLE_MPI"], "OFF")
        self.assertIn("-DENZO_TRANSFER=OFF", g.cmake_args(g.BUILD_CMAKE))

    def test_review_corrections(self):
        """Dots b3ca2cb items 4 and 7."""
        main = g.enzo_file(g.segment1(g.MAIN), g.MAIN)
        # one exponent per flagging method: DM super-Lagrangian too, none for Jeans
        self.assertIn("MinimumMassForRefinementLevelExponent        = -0.2 -0.2 0", main)
        self.assertEqual(g.mass_exponents("2 4 6"), "-0.2 -0.2 0")
        # TracerParticleCreation = N would set the cycle number; the lattice comes from spacing
        self.assertNotIn("TracerParticleCreation ", main)
        self.assertIn("TracerParticleCreationSpacing", main)
        # production needs a write check, Fletcher32 by default
        self.assertIn("WriteFletcher32                              = 1", main)
        self.assertIn("WriteDatasetDigests                          = 1",
                      g.enzo_file(g.segment1(g.MAIN), g.MAIN, write_check="digest"))
        with self.assertRaises(ValueError):
            g.enzo_file(g.segment1(g.MAIN), g.MAIN, write_check=None)

    def test_gas_state_cannot_bypass_the_check(self):
        """Dots 5521021 item 2: empty, partial, extra, already-converted and nonfinite inputs
        are refused, as is a state that needs more hydrogen than there is."""
        f = lambda gs: g.enzo_file(g.segment1(g.MAIN), g.MAIN, gas_state=gs)
        for bad in ({}, {"T": 350.0}, {"T": 350.0, "x_e": 1e-4},
                    dict(self.GAS, FloorHistory="0"), dict(self.GAS, InitialCPUTime="5"),
                    {"CosmologySimulationInitialTemperature": "180"},
                    dict(self.GAS, T=float("nan")), dict(self.GAS, x_e=float("inf")),
                    dict(self.GAS, T="350"), dict(self.GAS, x_h2=True),
                    {"T": 350.0, "x_e": 0.9, "x_h2": 0.1}, [("T", 1), ("x_e", 0), ("x_h2", 0)]):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(bad)
        # Enzo's own (serialized) cosmology values make the algebraic round trip exact
        from experiments.stg04_3d.inputs import gas_state
        conv = g.gas_settings(self.GAS)
        r = gas_state.recovered(conv, 0.31347, 0.04931, 0.674)
        self.assertAlmostEqual(r["x_e"] / self.GAS["x_e"], 1.0, places=9)
        self.assertAlmostEqual(r["T"] / self.GAS["T"], 1.0, places=9)
        self.assertAlmostEqual(r["x_h2"] / self.GAS["x_h2"], 1.0, places=9)
        good = f(self.GAS)
        self.assertEqual(g._PH.findall(good), ["SEGMENT1_STOP_S"])
        self.assertIn("CosmologySimulationInitialTemperature", good)
        self.assertIn("FloorHistory                                 = 1", good)

    def test_file_directed_output_is_off(self):
        self.assertIn("FileDirectedOutput                           = 0",
                      g.enzo_file(g.segment1(g.MAIN), g.MAIN))

    def test_two_chunks_share_no_time_origin(self):
        """Enzo keeps the dump's CPU time and adds to it (InitialCPUTime); each chunk resets it,
        so a chunk stops at its own remaining budget and earlier chunks are not charged twice."""
        n = len(g.chunks(g.MAIN))
        cs = g.chunks(g.MAIN, [1800.0] * n, segment1_s=86400.0)
        f1, f2 = (g.enzo_file(c, g.MAIN, slot=i + 1) for i, c in enumerate(cs[:2]))
        for f, budget in ((f1, 6 * 86400), (f2, 6 * 86400 - 1800)):
            kv = dict((ln.split(" = ")[0].strip(), ln.split(" = ")[1]) for ln in f.splitlines()
                      if ln and not ln.startswith("#"))
            self.assertEqual(kv["InitialCPUTime"], "0")
            self.assertEqual(int(kv["StopCPUTime"]), budget)
        self.assertEqual(g.enzo_file(g.segment1(g.MAIN), g.MAIN).count("InitialCPUTime"), 1)
