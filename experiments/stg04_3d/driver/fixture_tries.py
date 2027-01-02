"""Test support: a runner's try sequence over a real version-3 ledger (driver/ledger.py) whose
coordinate is the test's own clock, in a temporary directory (no permissive fake)."""
import os
import tempfile

from experiments.stg04_3d.driver import ledger as lg
from experiments.stg04_3d.driver.tries import Tries


def make(clock, budget_s=100.0, role="T2", prefix="s1", charges=None, path=None):
    """Tries over a fresh ledger at `path` (a new temporary directory by default) that reads
    `clock` for both its wall and boot clocks. With `charges`, each settled try's length is
    appended to it, so a test can count settlements."""
    if path is None:
        path = os.path.join(tempfile.mkdtemp(prefix="ledger-"), "ledger.json")
    led = lg.Ledger(path, budget_s, run={"nonce": "f" * 32, "role": role}, wall=clock, boottime=clock,
                    boot_id=lambda: "test-boot")
    t = Tries(led, f"{role}:test", prefix)
    if charges is not None:
        real = t.settle

        def settle(end=None):
            iv = real(end)
            charges.append(iv["end"] - iv["start"])
            return iv
        t.settle = settle
    return t
