"""The nonfinite witness (t1/nonfinite_witness.py) and the diagnostic diff's nonfinite test
(Dots' 19:00 UTC review of 182edc8, item 1)."""
import json
import os
import shutil
import tempfile
import unittest

from experiments.stg04_3d.t1 import nonfinite_witness as W
from experiments.stg04_3d.t1 import run as runmod

HERE = os.path.dirname(os.path.abspath(__file__))
DIFF = os.path.join(HERE, "..", "enzo-patch", "stg04-t1-diagnostics.diff")


def fake_build(d, flags, form="command"):
    src = os.path.join(d, "src", "enzo", "Grid_FloorHistory.C")
    os.makedirs(os.path.dirname(src))
    open(src, "w").close()
    argv = ["g++", *flags, "-MD", "-MT", "x.o", "-MF", "x.o.d", "-o", "x.o", "-c", src]
    entry = {"directory": d, "file": src}
    entry.update({"command": " ".join(argv)} if form == "command" else {"arguments": argv})
    with open(os.path.join(d, "compile_commands.json"), "w") as f:
        json.dump([entry, {"directory": d, "file": os.path.join(d, "other.C"), "command": "g++ -c other.C"}], f)


class Witness(unittest.TestCase):
    def test_the_diff_uses_the_bit_test_the_witness_compiles(self):
        with open(DIFF) as f:
            diff = f.read()
        for line in W.IDIOM:
            self.assertIn(line, diff)
            self.assertIn(line, W.WITNESS)
        self.assertNotIn("r - r == 0", diff.replace("!(r - r == 0)`", ""))
        self.assertEqual(runmod.sha256(DIFF), runmod.DIAG_SHA256)

    def test_the_compile_command_is_rewritten(self):
        for form in ("command", "arguments"):
            with self.subTest(form), tempfile.TemporaryDirectory() as d:
                fake_build(d, ["-O3", "-ffast-math", "-DX=1"], form)
                argv, cwd = W.compile_argv(d, "w.cpp", "w")
                self.assertEqual(argv, ["g++", "-O3", "-ffast-math", "-DX=1", "w.cpp", "-o", "w"])
                self.assertEqual(cwd, d)
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "compile_commands.json"), "w") as f:
                json.dump([], f)
            with self.assertRaises(ValueError):
                W.compile_argv(d, "w.cpp", "w")

    @unittest.skipUnless(shutil.which("g++"), "no C++ compiler here")
    def test_the_witness_survives_finite_math(self):
        for flags in (["-O2"], ["-O3", "-ffast-math"], ["-Ofast"], ["-O2", "-ffinite-math-only"]):
            with self.subTest(flags), tempfile.TemporaryDirectory() as d:
                fake_build(d, flags)
                r = W.run(d, os.path.join(d, "w"))
                self.assertTrue(r["verdict"], r)
                self.assertEqual(r["output"], W.EXPECTED)

    def test_a_failed_witness_fails(self):
        class R:
            def __init__(self, rc, out=""):
                self.returncode, self.stdout, self.stderr = rc, out, ""
        with tempfile.TemporaryDirectory() as d:
            fake_build(d, ["-O2"])
            runs = iter([R(0), R(1, "2 0.5\n")])
            self.assertFalse(W.run(d, os.path.join(d, "w"), runner=lambda *a, **k: next(runs))["verdict"])
            self.assertFalse(W.run(d, os.path.join(d, "w2"), runner=lambda *a, **k: R(1))["verdict"])

    def test_the_build_runs_it_after_the_diagnostic_build(self):
        labels = [c[0] for c in runmod.build_commands()]
        i = labels.index("enzo diag nonfinite witness")
        self.assertEqual(labels[i - 1], "enzo diag build")
        conf = dict((c[0], c[1]) for c in runmod.build_commands())
        self.assertIn("-DCMAKE_EXPORT_COMPILE_COMMANDS=ON", conf["enzo diag configure"])
        self.assertNotIn("-DCMAKE_EXPORT_COMPILE_COMMANDS=ON", conf["enzo patched configure"])
        cmd = runmod.build_commands()[i]
        self.assertEqual(cmd[2], runmod.REPO_ROOT)
        self.assertTrue(os.path.isfile(os.path.join(cmd[2], "experiments", "stg04_3d", "t1",
                                                    "nonfinite_witness.py")))


if __name__ == "__main__":
    unittest.main()
