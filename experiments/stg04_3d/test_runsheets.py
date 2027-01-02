"""The run sheets (prep plan §1 item 4, §3.13): one per step, with every field the prep plan
names, the plan's budgets, and no name that does not exist in the repository unless the sheet
lists it as still to write."""
import hashlib
import importlib
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SHEETS = os.path.join(HERE, "runsheets")
ROOT = "/srv/kinet-data/renaissance/stg04-3d/"
STEPS = {"t0": ("minutes", "t0"), "t1": ("at most 6 hours", "t1"),
         "t2": ("at most 36 hours", "t2"), "t2b": ("at most 8 hours", "t2b"),
         "t3": ("at most 2 hours", "t3"), "main": ("7 days", "main")}
FIELDS = ("**Status:**", "**What it does:**", "**Inputs", "**Command", "**Budget:**",
          "**Output", "**Returns on:**", "**Checks", "**Next:**")
LATER = ("**Cores:**", "**Approval it waits for:**", "**Still to write before this sheet goes to Peter:**")
PACKAGES = ("driver", "params", "t1", "forecast", "rebuild", "reducer", "reference", "analysis", "inputs")


def read(step):
    with open(os.path.join(SHEETS, step + ".md")) as f:
        return f.read()


class RunSheets(unittest.TestCase):
    def test_every_step_has_a_sheet_with_every_field(self):
        for step, (budget, run) in STEPS.items():
            s = read(step)
            for f in FIELDS + (LATER if step != "t0" else ()):
                self.assertIn(f, s, (step, f))
            self.assertIn(budget, s.split("**Budget:**")[1].split("\n- **")[0], step)
            self.assertIn(f"local/stg04-3d-{run}", s, step)
            if step != "t0":
                self.assertIn(ROOT + run + "/", s, step)

    def test_names_exist_or_are_listed_as_still_to_write(self):
        for step in STEPS:
            s = read(step)
            later = s.split("**Still to write before this sheet goes to Peter:**")[-1] if step != "t0" else ""
            body = s.split("**Still to write before this sheet goes to Peter:**")[0]
            for path in set(re.findall(r"`(?:experiments/stg04_3d/)?((?:%s)/\w+\.py)`" % "|".join(PACKAGES), body)):
                if not os.path.exists(os.path.join(HERE, path)):
                    self.assertIn(path, later, (step, path))
            for pkg, mod, name in set(re.findall(r"`(%s)/(\w+)\.(\w+)" % "|".join(PACKAGES), body)):
                if name == "py":
                    continue
                m = importlib.import_module(f"experiments.stg04_3d.{pkg}.{mod}")
                self.assertTrue(hasattr(m, name), (step, pkg, mod, name))
            for mod, name in set(re.findall(r"`(gates|enzo_output)\.(\w+)", body)):
                m = importlib.import_module(f"experiments.stg04_3d.driver.{mod}")
                self.assertTrue(hasattr(m, name), (step, mod, name))

    def test_patch_hash_in_t1_is_the_file_in_the_repository(self):
        with open(os.path.join(HERE, "enzo-patch", "stg04-floor-history.diff"), "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        self.assertIn(h, read("t1"))


if __name__ == "__main__":
    unittest.main()
