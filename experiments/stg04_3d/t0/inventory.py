"""T0, host inventory on yixin (plan section 4). Read-only.

Written now; not run. T0 runs only after Peter approves it on its own. Every
command is a fixed argument list from READ_ONLY_COMMANDS, run without a shell,
and the record is written only to the path given on the command line.
"""
import json
import shutil
import subprocess
import sys
import time

# (label, argv). Version queries and listings only; nothing installs or writes.
READ_ONLY_COMMANDS = (
    ("nproc", ["nproc"]),
    ("lscpu", ["lscpu"]),
    ("free", ["free", "-g"]),
    ("df", ["df", "-h"]),
    ("uptime", ["uptime"]),
    ("os_release", ["cat", "/etc/os-release"]),
    ("gcc", ["gcc", "--version"]),
    ("gfortran", ["gfortran", "--version"]),
    ("mpicc", ["mpicc", "--version"]),
    ("mpirun", ["mpirun", "--version"]),
    ("h5cc", ["h5cc", "-showconfig"]),
    ("fftw", ["pkg-config", "--modversion", "fftw3"]),
    ("gsl", ["gsl-config", "--version"]),
    ("libtool", ["libtool", "--version"]),
)

ALLOWED_PROGRAMS = {"nproc", "lscpu", "free", "df", "uptime", "cat", "gcc", "gfortran", "mpicc",
                    "mpirun", "h5cc", "pkg-config", "gsl-config", "libtool"}


def plan():
    """The commands T0 would run, for the run sheet and the tests."""
    return [(label, list(argv)) for label, argv in READ_ONLY_COMMANDS]


def run(out_path, timeout=60):
    record = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "commands": []}
    for label, argv in READ_ONLY_COMMANDS:
        entry = {"label": label, "argv": argv}
        if shutil.which(argv[0]) is None:
            entry["missing"] = True
        else:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, shell=False)
            entry.update(returncode=p.returncode, stdout=p.stdout, stderr=p.stderr)
        record["commands"].append(entry)
    with open(out_path, "w") as f:
        json.dump(record, f, indent=1)
    return record


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m experiments.stg04_3d.t0.inventory <record.json>")
    run(sys.argv[1])
