"""Plan §2: archive integrity (byte hashes) and numerical reproduction.

The archived M10 and M11 files are never rewritten. Reproduction runs the
archived code into a fresh directory and compares under the tolerances that
`tolerances.json` transcribes from the accepted plan.
"""
import argparse
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

ARCHIVE_SHA256 = {
    "experiments/m10/holdout-protocol.json":
        "9ea5b1789063a04c0bf8d09061a4b8d521676cd21857079548f3497231c040f4",
    "experiments/m10/holdout-results.json":
        "fb8c53d163f065b88e982c9e8d879ba0155a39f8a4822388f1da5386a888c22d",
    "experiments/m11/paired-results.json":
        "cb1fc940ee0c46e118740851e262047b9889170114b738848c80ddb2c91b6f0a",
}
THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_hashes(root=ROOT):
    """Return {path: (expected, actual)} for every mismatch."""
    bad = {}
    for rel, want in ARCHIVE_SHA256.items():
        got = sha256(Path(root) / rel)
        if got != want:
            bad[rel] = (want, got)
    return bad


def tolerances():
    return json.loads((HERE / "tolerances.json").read_text())


def compare(archived, fresh, tol=None):
    """List every difference outside tolerance, and the largest float difference.

    Discrete values (str, bool, int, None, keys, lengths) must be equal. A float
    in the archive is continuous: relative tolerance, or absolute tolerance
    where the archived magnitude is below the threshold.
    """
    tol = tol or tolerances()
    rel = tol["continuous_relative"]
    small = tol["continuous_absolute_where_archived_below"]
    absolute = tol["continuous_absolute"]
    diffs = []
    worst = {"relative": 0., "absolute": 0.}

    def walk(a, b, path):
        if isinstance(a, dict):
            if not isinstance(b, dict):
                diffs.append((path, "type", type(a).__name__, type(b).__name__))
                return
            if set(a) != set(b):
                diffs.append((path, "keys", sorted(set(a) - set(b)), sorted(set(b) - set(a))))
            for k in sorted(set(a) & set(b)):
                walk(a[k], b[k], f"{path}/{k}")
        elif isinstance(a, list):
            if not isinstance(b, list) or len(a) != len(b):
                diffs.append((path, "length", len(a), len(b) if isinstance(b, list) else None))
                return
            for i, (u, v) in enumerate(zip(a, b)):
                walk(u, v, f"{path}[{i}]")
        elif isinstance(a, float) and not isinstance(a, bool):
            if isinstance(b, bool) or not isinstance(b, (int, float)):
                diffs.append((path, "type", "float", type(b).__name__))
                return
            if a == b:
                return
            if not (math.isfinite(a) and math.isfinite(b)):
                diffs.append((path, "value", a, b))
                return
            d = abs(a - b)
            if abs(a) < small:
                worst["absolute"] = max(worst["absolute"], d)
                if d > absolute:
                    diffs.append((path, "value", a, b))
            else:
                worst["relative"] = max(worst["relative"], d / abs(a))
                if d > rel * abs(a):
                    diffs.append((path, "value", a, b))
        else:
            if type(a) is not type(b) or a != b:
                diffs.append((path, "value", a, b))

    walk(archived, fresh, "")
    return diffs, worst


def environment():
    import numpy
    import scipy
    return {"python": platform.python_version(), "numpy": numpy.__version__,
            "scipy": scipy.__version__, "platform": platform.platform(),
            "threads": {k: os.environ.get(k) for k in THREADS}}


def reproduce(out_dir):
    """Rerun the archived M10 holdout and M11 comparison into out_dir."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, **{k: "1" for k in THREADS})
    env["PYTHONPATH"] = str(ROOT)
    m10 = out / "m10-repeat.json"
    m11 = out / "m11-repeat.json"
    commands = [
        [sys.executable, "-m", "experiments.m10.evaluate", "evaluate",
         "--holdout", "experiments/m10/holdout-seeds.json",
         "--freeze", "experiments/m10/holdout-protocol.json",
         "--null", "experiments/m09/null-results.json", "--output", str(m10)],
        [sys.executable, "-m", "experiments.m11.compare", "--out", str(m11),
         "--csv", str(out / "m11-cases.csv")],
    ]
    for cmd in commands:
        subprocess.run(cmd, cwd=ROOT, env=env, check=True)
    report = {"environment": environment(), "hash_mismatches": check_hashes(), "files": {}}
    for fresh, archived in ((m10, "experiments/m10/holdout-results.json"),
                            (m11, "experiments/m11/paired-results.json")):
        diffs, worst = compare(json.loads((ROOT / archived).read_text()),
                               json.loads(fresh.read_text()))
        report["files"][archived] = {
            "fresh": fresh.name, "fresh_sha256": sha256(fresh),
            "byte_identical": sha256(fresh) == sha256(ROOT / archived),
            "differences_outside_tolerance": [list(map(str, d)) for d in diffs],
            "largest_float_difference": worst,
        }
    csv_same = sha256(out / "m11-cases.csv") == sha256(ROOT / "experiments/m11/paired-cases.csv")
    report["files"]["experiments/m11/paired-cases.csv"] = {"byte_identical": csv_same}
    report["passed"] = (not report["hash_mismatches"] and csv_same and all(
        not f.get("differences_outside_tolerance") for f in report["files"].values()))
    (out / "reproduction-report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("hashes")
    r = sub.add_parser("reproduce")
    r.add_argument("--out-dir", type=Path, required=True, help="new directory; must not exist")
    a = p.parse_args()
    if a.cmd == "hashes":
        bad = check_hashes()
        print(json.dumps({"mismatches": bad}, indent=2))
        sys.exit(1 if bad else 0)
    report = reproduce(a.out_dir)
    print(json.dumps({k: report[k] for k in ("passed", "environment")}, indent=2))
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
