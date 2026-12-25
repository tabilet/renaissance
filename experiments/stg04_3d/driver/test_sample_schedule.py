import unittest

from experiments.stg04_3d.driver import sample_schedule as ss
from experiments.stg04_3d.params import generator as g
from experiments.stg04_3d.common import grid

GAS = {"T": 400.0, "x_e": 2e-4, "x_h2": 5e-7}


def chunk_text(cfg, i):
    sv = grid.schedule(cfg.option, cfg.combination)
    return g.enzo_file(g.chunk(cfg, sv[i - 1], sv[i]), cfg, gas_state=GAS)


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
        for bad in (0, len(self.s["saves"]), True, "1"):
            self.assertTrue(ss.chunk_problems(self.s, bad, chunk_text(self.cfg, 1)))

    def test_launched_text_negatives(self):
        t = chunk_text(self.cfg, 3)
        z = self.s["saves"][3]["z"]
        line = next(l for l in t.splitlines() if l.startswith("CosmologyFinalRedshift"))
        cases = {
            "a stop rounded differently": t.replace(line, f"CosmologyFinalRedshift = {float(z):.5f}"),
            "a second slot": t + "CosmologyOutputRedshift[1] = 20.0\n",
            "a custom name": t + "CosmologyOutputRedshiftName[0] = sample\n",
            "slot 0 elsewhere": t.replace(f"CosmologyOutputRedshift[0]                   = {z}",
                                          "CosmologyOutputRedshift[0] = 22.0"),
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
        good = {"CosmologyCurrentRedshift": f"{float(z):.17g}", "Stg04CheckpointPhase": "1",
                "Stg04CheckpointReason": "1"}
        self.assertEqual(ss.dump_problems(self.s, 5, good), [])
        for why, change in {"another save": {"CosmologyCurrentRedshift": self.s["saves"][6]["z"]},
                            "no redshift": {"CosmologyCurrentRedshift": None},
                            "a CPU-time stop": {"Stg04CheckpointReason": "2"},
                            "phase 0": {"Stg04CheckpointPhase": "0"}}.items():
            with self.subTest(why):
                self.assertTrue(ss.dump_problems(self.s, 5, dict(good, **change)), why)


if __name__ == "__main__":
    unittest.main()
