import unittest

from experiments.stg04_3d.driver import sample_schedule as ss
from experiments.stg04_3d.params import generator as g
from experiments.stg04_3d.common import grid

GAS = {"T": 400.0, "x_e": 2e-4, "x_h2": 5e-7}


def chunk_text(cfg, i):
    sv = grid.schedule(cfg.option, cfg.combination)
    return g.enzo_file(g.chunk(cfg, sv[i - 1], sv[i]), cfg, gas_state=GAS, slot=i)


class Schedule(unittest.TestCase):
    def setUp(self):
        self.cfg = g.VARIANTS["main"]
        self.s = ss.sealed(self.cfg)

    def test_sealed_from_the_generator(self):
        self.assertEqual(ss.check_sealed(self.s, self.cfg), [])
        self.assertEqual(self.s["saves"][0], {"i": 0, "kind": "transition", "k": 0,
                                              "t_myr": self.s["saves"][0]["t_myr"], "z": "30"})
        kept = [x["z"] for x in self.s["saves"] if x["kind"] == "kept"]
        self.assertEqual(kept, ["22.000000", "20.000000", "18.000000", "17.000000", "16.000000", "15.000000"])
        self.assertEqual(len(self.s["saves"]), 160)
        edited = dict(self.s, saves=self.s["saves"][:-1])
        self.assertTrue(ss.check_sealed(edited, self.cfg))
        self.assertTrue(ss.check_sealed(dict(edited, digest=ss._digest({k: v for k, v in edited.items()
                                                                          if k != "digest"})), self.cfg))
        self.assertTrue(ss.check_sealed(self.s, g.VARIANTS["T2"]))

    def test_every_generated_chunk_matches_its_save(self):
        for i in range(1, len(self.s["saves"])):
            self.assertEqual(ss.chunk_problems(self.s, i, chunk_text(self.cfg, i)), [], i)
        self.assertTrue(ss.chunk_problems(self.s, 2, chunk_text(self.cfg, 1)))     # the wrong save
        with self.assertRaises(ValueError):
            g.enzo_file(g.chunk(self.cfg, self.s and grid.schedule("A")[0], grid.schedule("A")[1]),
                        self.cfg, gas_state=GAS)                                  # no slot
        for bad in (0, len(self.s["saves"]), True, "1", 1.0):
            self.assertTrue(ss.chunk_problems(self.s, bad, chunk_text(self.cfg, 1)))

    def test_launched_text_negatives(self):
        t = chunk_text(self.cfg, 3)
        z = self.s["saves"][3]["z"]
        line = next(l for l in t.splitlines() if l.startswith("CosmologyFinalRedshift"))
        cases = {
            "a stop rounded differently": t.replace(line, f"CosmologyFinalRedshift = {float(z):.5f}"),
            "a second slot": t + "CosmologyOutputRedshift[1] = 20.0\n",
            "a custom name": t + "CosmologyOutputRedshiftName[0] = sample\n",
            "slot 3 elsewhere": t.replace(f"CosmologyOutputRedshift[3]                   = {z}",
                                          "CosmologyOutputRedshift[3] = 22.0"),
            "the sample in slot 0": t.replace("CosmologyOutputRedshift[3]", "CosmologyOutputRedshift[0]"),
            "an active interval behind an indented off copy": t + "dtDataDump = 0.5\n dtDataDump = 0\n",
            "periodic cycles behind an indented off copy": t.replace(
                "CycleSkipDataDump                            = 1000000000", "CycleSkipDataDump = 10")
                + " CycleSkipDataDump = 1000000000\n",
            "a repeated cycle skip": t + "CycleSkipDataDump = 1000000000\n",
            "periodic dumps": t.replace("CycleSkipDataDump                            = 1000000000",
                                        "CycleSkipDataDump = 10"),
            "a time-interval dump": t + "dtDataDump = 0.5\n",
            "a restart mode on": t + "dtRestartDump = 1.0\n",
            "an indented duplicate stop": t + " CosmologyFinalRedshift = 15\n",
        }
        for why, text in cases.items():
            with self.subTest(why):
                self.assertNotEqual(text, t, why)
                self.assertTrue(ss.chunk_problems(self.s, 3, text), why)

    def test_consecutive_samples_pass_the_native_staging_guard(self):
        # save i-1's sample RD{i-1} staged, chunk i asking for slot i: the guard accepts; the old
        # slot-0 convention, or a slot equal to the staged number, is refused (Dots' 13:20 UTC)
        from experiments.stg04_3d.driver import enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import write_dump
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for i in (1, 2, 3, 158, 159):
                src = write_dump(d, i - 1, 100 + i, 30.0, kind="redshift") if i > 1 else \
                    write_dump(d, 0, 95, 30.0, kind="redshift")
                with open(src) as f:
                    dump = f.read()
                z = self.s["saves"][i]["z"]
                launched = ec.set_params(dump, {"CosmologyFinalRedshift": z,
                                                f"CosmologyOutputRedshift[{i}]": z})
                rd, name = ss.sample_name(i - 1)
                self.assertEqual(ss.staging_problems(self.s, i, rd, name, launched), [], i)
                self.assertTrue(ss.staging_problems(self.s, i, rd, name, ec.set_params(
                    dump, {f"CosmologyOutputRedshift[{i - 1}]": z})), i)
            # a CPU-time stop inside chunk 5 (a DD dump with slot 5 still pending) restarts too
            cpu = write_dump(d, 7, 300, 26.0)
            with open(cpu) as f:
                launched = ec.set_params(f.read(), {"CosmologyOutputRedshift[5]": self.s["saves"][5]["z"]})
            raised, bad = ec.staging_guard("DD0007", "DD0007", ec.read_params_text(launched))
            self.assertEqual(bad, [])

    def test_segment1_and_order_and_dumps(self):
        s1 = g.enzo_file(g.segment1(self.cfg), self.cfg, gas_state=GAS)
        self.assertEqual(ss.segment1_problems(s1), [])
        self.assertTrue(ss.segment1_problems(s1 + "CosmologyOutputRedshift[0] = 31\n"))
        self.assertEqual(ss.next_index(self.s, [0]), 1)
        self.assertEqual(ss.next_index(self.s, [0, 1, 2]), 3)
        for bad in ([], [1], [0, 2], [0, 1, 1], list(range(160))):
            with self.assertRaises(ValueError):
                ss.next_index(self.s, bad)
        z = self.s["saves"][5]["z"]
        good = {"CosmologyCurrentRedshift": f"{float(z):.17g}", "CosmologyFinalRedshift": f"{float(z):.17g}",
                "InitialTime": "21.5", "StopTime": "21.5", "InitialCycleNumber": "310",
                "Stg04CheckpointPhase": "1", "Stg04CheckpointReason": "1"}
        path = "attempt-004/RD0005/RedshiftOutput0005"
        self.assertEqual(ss.dump_problems(self.s, 5, good, path, 300), [])
        for why, change in {"another save": {"CosmologyCurrentRedshift": self.s["saves"][6]["z"]},
                            "off by 1e-8": {"CosmologyCurrentRedshift": repr(float(z) + 1e-8)},
                            "no redshift": {"CosmologyCurrentRedshift": None},
                            "NaN redshift": {"CosmologyCurrentRedshift": "nan"},
                            "another stop": {"CosmologyFinalRedshift": "15"},
                            "time short of the stop": {"InitialTime": "21.4999"},
                            "no stop time": {"StopTime": None},
                            "a CPU-time stop": {"Stg04CheckpointReason": "2"},
                            "phase 0": {"Stg04CheckpointPhase": "0"},
                            "the source's cycle": {"InitialCycleNumber": "300"}}.items():
            with self.subTest(why):
                self.assertTrue(ss.dump_problems(self.s, 5, dict(good, **change), path, 300), why)
        for bad_path in ("attempt-004/RD0000/RedshiftOutput0000", "attempt-004/DD0005/DD0005", None):
            self.assertTrue(ss.dump_problems(self.s, 5, good, bad_path, 300))
        for bad_i in (0, True, 160, "5"):
            self.assertTrue(ss.dump_problems(self.s, bad_i, good, path, 300))


if __name__ == "__main__":
    unittest.main()


class T2bSchedule(unittest.TestCase):
    """T2b's sealed schedule from T2's (Dots' open item: T2b's schedule and runner)."""

    def setUp(self):
        self.cfg = g.VARIANTS["T2"]
        self.t2 = ss.sealed(self.cfg)
        self.e1 = 156.0                                   # after T2's kept save 52 (155.18 Myr)
        self.s = ss.t2b_from_t2(self.t2, self.cfg, self.e1)

    def test_from_t2s_kept_save_on_the_dense_grid(self):
        s, t2 = self.s, self.t2
        self.assertEqual(s["source"], {"run": "T2", "schedule_digest": t2["digest"], "save": 52})
        self.assertEqual(s["slot_offset"], 52)
        self.assertEqual({k: s["saves"][0][k] for k in ("t_myr", "z")}, {k: t2["saves"][52][k] for k in ("t_myr", "z")})
        self.assertEqual(s["saves"][0]["kind"], "start")
        t0 = float(t2["saves"][0]["t_myr"])
        ts = [float(x["t_myr"]) for x in s["saves"][1:]]
        self.assertTrue(all(abs((t - t0) / g.T2B_DT_MYR - round((t - t0) / g.T2B_DT_MYR)) < 1e-6 for t in ts))
        self.assertGreater(ts[0], float(t2["saves"][52]["t_myr"]))
        self.assertGreaterEqual(ts[-1], self.e1 + g.T2B_SPAN_MYR - g.T2B_DT_MYR)
        # every T2 1.1 Myr point in range is one of T2b's (k divisible by 4)
        shared = [x for x in t2["saves"] if ts[0] - 1e-6 <= float(x["t_myr"]) <= ts[-1] + 1e-6]
        self.assertTrue(shared)
        for x in shared:
            self.assertTrue(any(abs(float(x["t_myr"]) - t) < 1e-6 for t in ts), x)
        self.assertEqual(ss.check_sealed_t2b(s, t2, self.cfg), [])
        self.assertEqual(ss.slot(s, 1), 53)
        self.assertEqual(ss.sample_name(1, s), ("RD0053", "RedshiftOutput0053"))
        self.assertEqual(ss.sample_name(1), ("RD0001", "RedshiftOutput0001"))

    def test_from_the_transition(self):
        s = ss.t2b_from_t2(self.t2, self.cfg, 100.0)
        self.assertEqual((s["source"]["save"], s["slot_offset"], s["saves"][0]["z"]), (0, 0, "30"))

    def test_a_changed_schedule_is_refused(self):
        bad = dict(self.s, saves=[dict(x) for x in self.s["saves"]])
        bad["saves"][3]["z"] = "26.000000"
        self.assertTrue(ss.check_sealed_t2b(bad, self.t2, self.cfg))      # the digest
        body = {k: v for k, v in bad.items() if k != "digest"}
        bad["digest"] = ss._digest(body)
        self.assertTrue(ss.check_sealed_t2b(bad, self.t2, self.cfg))      # not the plan's
        other = dict(self.s, first_e1_myr="160.000000")
        other["digest"] = ss._digest({k: v for k, v in other.items() if k != "digest"})
        self.assertTrue(ss.check_sealed_t2b(other, self.t2, self.cfg))
        t2x = dict(self.t2, digest="0" * 64)
        self.assertTrue(ss.check_sealed_t2b(self.s, t2x, self.cfg))
        with self.assertRaises(ValueError):
            ss.sealed_t2b(dict(self.t2, run="main"), 52, self.e1, [156.0], 98.878665)
        with self.assertRaises(ValueError):
            ss.sealed_t2b(self.t2, 5, self.e1, [106.0], 98.878665)        # a transient start
        with self.assertRaises(ValueError):
            ss.sealed_t2b(self.t2, 52, self.e1, [155.3], 98.878665)       # off the grid

    def test_chunks_and_staging_use_the_offset_slot(self):
        from experiments.stg04_3d.driver import enzo_chunk as ec
        from experiments.stg04_3d.driver.test_enzo_chunk import write_dump
        import tempfile
        s = self.s
        with tempfile.TemporaryDirectory() as d:
            for i in (1, 2, len(s["saves"]) - 1):
                src = write_dump(d, 52 + i - 1, 500 + i, float(s["saves"][i - 1]["z"]), kind="redshift")
                with open(src) as f:
                    dump = f.read()
                z = s["saves"][i]["z"]
                k = ss.slot(s, i)
                launched = ec.set_params(dump, {"CosmologyFinalRedshift": z, f"CosmologyOutputRedshift[{k}]": z})
                rd, name = ss.sample_name(i - 1, s)
                self.assertEqual(rd, f"RD{52 + i - 1:04d}")
                self.assertEqual(ss.staging_problems(s, i, rd, name, launched), [], i)
                self.assertEqual(ss.chunk_problems(s, i, launched), [], i)
                wrong = ec.set_params(dump, {"CosmologyFinalRedshift": z, f"CosmologyOutputRedshift[{i}]": z})
                self.assertTrue(ss.chunk_problems(s, i, wrong), i)             # T2's own numbering
                self.assertTrue(ss.staging_problems(s, i, rd, name, ec.set_params(
                    dump, {f"CosmologyOutputRedshift[{k - 1}]": z})), i)
