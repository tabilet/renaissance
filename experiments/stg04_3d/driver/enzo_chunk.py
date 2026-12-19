"""The Enzo chunk adapter that `Segment1Runner.invoke` calls (run sheets t2.md, t2b.md, t3.md
and main.md): one StopCPUTime chunk of segment 1 on the real build.

Each invocation runs in a fresh attempt directory, attempt-NNN under the segment's root, so no
attempt writes over another's files. The first chunk starts from the segment-1 parameter file
(params/generator.enzo_file) with its StopCPUTime filled by enzo_output.fill_segment1_stop for
the chunk's interval. Every later chunk restarts from the runner's resume dump: its files are
hard-linked into the attempt directory under the same dump directory name, so the relative
paths the dump records (its hierarchy's grid files, its boundary file) resolve from the new
working directory as they did from the old (same volume, no new space); its parameter file is
replaced there by a copy with StopCPUTime set the same way and InitialCPUTime = 0
(ReadParameterFile.C:103, EvolveHierarchy.C:563, 578), the original never touched. Enzo numbers
its new dumps after the restart's, so none lands in that directory, and the links are removed
when Enzo exits, so only the runner's own bookkeeping holds that dump.

After Enzo exits, every dump in the attempt directory is read from its own parameter file: the
cycle (InitialCycleNumber), its redshift (CosmologyCurrentRedshift) and its kind from its name
(RedshiftDumpName for a redshift dump; a data dump at the segment's final redshift is "final",
any other "cpu"). The endpoint is the dump whose own redshift is the final redshift, whatever
Enzo named it. A nonzero exit raises, so the runner scans and keeps the partial files.

The runner's bookkeeping is journaled to journal.json in the segment root, written to a new
file and renamed into place, and `load_state` restores it into a fresh runner after the
driver's own process restarts.

Written here, run only on yixin after Peter approves the sheet that uses it."""
import json
import os
import re
import subprocess
import time

from experiments.stg04_3d.driver import enzo_output as eo
from experiments.stg04_3d.driver.segment1 import ChunkOutput

JOURNAL = "journal.json"
STATE_FIELDS = ("resume", "lineage", "held", "evidence", "pending", "rescan", "final")
Z_RTOL = 1e-6


def read_params(path):
    """An Enzo parameter file as {key: value string}; the last value of a key wins."""
    out = {}
    with open(path) as f:
        for line in f:
            line = line.split("//", 1)[0].strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = (s.strip() for s in line.split("=", 1))
            out[k] = v
    return out


def set_params(text, values):
    """The parameter file text with each key in `values` set (replaced where present, added at
    the end otherwise), every other line kept."""
    lines = text.splitlines()
    done = set()
    for n, line in enumerate(lines):
        k = line.split("=", 1)[0].strip()
        if "=" in line and not line.lstrip().startswith("#") and k in values:
            lines[n] = f"{k:<44} = {values[k]}"
            done.add(k)
    lines += [f"{k:<44} = {v}" for k, v in values.items() if k not in done]
    return "\n".join(lines) + "\n"


def same_redshift(a, b):
    return abs(a - b) <= Z_RTOL * (1 + abs(b))


def dumps_in(attempt_dir, final_z):
    """[(cycle, kind, path, redshift)] for every finished dump in an attempt directory: a
    directory holding a parameter file of its own name with a cycle and a redshift."""
    out = []
    for root, dirs, files in os.walk(attempt_dir):
        for f in files:
            p = os.path.join(root, f)
            if os.path.basename(root) == "inputs" or "." in f:
                continue
            try:
                prm = read_params(p)
            except (UnicodeDecodeError, OSError):
                continue
            if "InitialCycleNumber" not in prm or "CosmologyCurrentRedshift" not in prm:
                continue
            z = float(prm["CosmologyCurrentRedshift"])
            red = prm.get("RedshiftDumpName", "RedshiftOutput")
            if f.startswith(red):
                kind = "redshift"
            elif same_redshift(z, final_z):
                kind = "final"
            else:
                kind = "cpu"
            out.append((int(prm["InitialCycleNumber"]), kind, p, z))
    return sorted(out)


def dump_files(param_path):
    """The files of one dump: everything in its directory that starts with its name."""
    d, name = os.path.split(param_path)
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f == name or f.startswith(name + ".")]


class Segment1Enzo:
    """invoke(resume, interval) for Segment1Runner, and scan() over every attempt."""

    def __init__(self, root, binary, ranks, enzo_text, phases, final_z, execute=None,
                 redshift_per_cycle_max=1, clock=time.time, ic_dir=None):
        self.root, self.binary, self.ranks = root, binary, int(ranks)
        self.enzo_text, self.phases, self.final_z = enzo_text, phases, float(final_z)
        self.r = redshift_per_cycle_max
        self.execute = execute or _execute
        self.clock = clock
        self.budgets = []
        self.ic_dir = ic_dir          # MUSIC's IC files, linked into the first chunk's directory
        os.makedirs(root, exist_ok=True)

    def _fresh_attempt(self):
        n = 1 + max([int(m.group(1)) for d in os.listdir(self.root)
                     if (m := re.fullmatch(r"attempt-(\d{3})", d))] or [0])
        d = os.path.join(self.root, f"attempt-{n:03d}")
        os.makedirs(d)                                  # refuses an existing directory
        return d

    def _stop_values(self, interval):
        text, b = eo.fill_segment1_stop(self.enzo_text, self.phases, self.r, limit_s=interval)
        self.budgets.append({"interval_s": interval, "stop_s": b.stop_s, "basis": b.basis})
        return text, b

    def invoke(self, resume, interval):
        d = self._fresh_attempt()
        text, b = self._stop_values(interval)
        links = []
        if resume is None:
            if self.ic_dir:
                for f in sorted(os.listdir(self.ic_dir)):
                    src = os.path.join(self.ic_dir, f)
                    if os.path.isfile(src):
                        dst = os.path.join(d, f)
                        os.link(src, dst)
                        links.append(dst)
            param = os.path.join(d, "segment1.enzo")
            with open(param, "w") as f:
                f.write(text)
            argv = ["mpirun", "-np", str(self.ranks), self.binary, param]
        else:
            src_dir, name = os.path.split(resume)
            here = os.path.join(d, os.path.basename(src_dir))
            os.makedirs(here)
            for f in dump_files(resume):
                if os.path.basename(f) == name:
                    continue
                dst = os.path.join(here, os.path.basename(f))
                os.link(f, dst)
                links.append(dst)
            with open(resume) as f:
                original = f.read()
            param = os.path.join(here, name)
            with open(param, "w") as f:
                f.write(set_params(original, {"StopCPUTime": str(b.stop_s), "InitialCPUTime": "0"}))
            links.append(param)
            argv = ["mpirun", "-np", str(self.ranks), self.binary, "-r", param]
        try:
            rc = self.execute(argv, d)
        finally:
            for p in links:
                if os.path.exists(p):
                    os.remove(p)
            if resume is not None:
                try:
                    os.rmdir(here)                       # empty once the links are gone
                except OSError:
                    pass
        if rc != 0:
            raise RuntimeError(f"Enzo exited with {rc} in {d}")
        found = dumps_in(d, self.final_z)
        end = [p for _, _, p, z in found if same_redshift(z, self.final_z)]
        if len(end) > 1:
            raise RuntimeError(f"more than one dump at the final redshift in {d}: {end}")
        return ChunkOutput(dumps=[(c, k, p) for c, k, p, _ in found], reached_end=bool(end),
                           endpoint=end[0] if end else None)

    def scan(self):
        """Every dump parameter file under the segment root, finished or not: the runner keeps
        whatever it did not already know as evidence after a crash."""
        out = set()
        for d in sorted(os.listdir(self.root)):
            if not re.fullmatch(r"attempt-\d{3}", d):
                continue
            for root, _, files in os.walk(os.path.join(self.root, d)):
                for f in files:
                    if "." not in f:
                        out.add(os.path.join(root, f))
        return out


def _execute(argv, cwd):
    with open(os.path.join(cwd, "enzo.log"), "w") as log:
        return subprocess.run(argv, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, shell=False).returncode


def journal_writer(root):
    """A journal callback for Segment1Runner: the state written to a new file, flushed, synced
    and renamed over journal.json, so a crash leaves the old state or the new, never half."""
    path = os.path.join(root, JOURNAL)

    def write(state):
        missing = set(STATE_FIELDS) - set(state)
        if missing:
            raise ValueError(f"journal state lacks {sorted(missing)}")
        tmp = path + ".new"
        with open(tmp, "w") as f:
            json.dump(state, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    return write


def load_state(root, runner):
    """Restores a journaled state into a fresh runner (the driver's process restarted). A
    journal with a field missing is refused; with none, the runner starts empty."""
    path = os.path.join(root, JOURNAL)
    if not os.path.exists(path):
        return runner
    with open(path) as f:
        st = json.load(f)
    missing = set(STATE_FIELDS) - set(st)
    if missing:
        raise ValueError(f"journal lacks {sorted(missing)}")
    for k in STATE_FIELDS:
        setattr(runner, k, list(st[k]) if isinstance(st[k], list) else st[k])
    return runner
