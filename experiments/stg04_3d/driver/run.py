"""The yixin run script (run sheets t2.md, t2b.md, t3.md and main.md): it wires the Enzo
chunk adapter, the segment-1 runner, the real-dump verifier, the gates and the elapsed-time
ledger for one run.

    python -m experiments.stg04_3d.driver.run T3 --binary <T1's selected build> \\
        --phases <T2's measured phases, JSON> --sizes <GB per dump, JSON> --execute

What it runs now:
- T3 completely: segment 1 for exactly one StopCPUTime chunk (`one_chunk`), an outer budget of
  2 hours on a ledger kept on disk, `Config.stops` = `gates.StopPlan(1, n)` with n from
  `enzo_output.max_cpu_dumps`, the launch and write gates on measured free space (counting the
  restart check's copy of one dump), every dump verified by `enzo_verify` in the write check T1
  selected, passed explicitly (`--write-check`; read-back only with `--readback-approved`, the
  record of Peter's separate approval), with the plan's one retry, Enzo held to the chunk's
  interval as a wall timeout, an attempt a crash left open reconciled and charged before any new
  start, and a record of what was written, charged, kept and verified. It never starts segment 2.
What it refuses: T2, T2b and the main run. Their segment 1 must be gated by
`chain.Driver.segment1_gate`, which reserves every later save of the run as well, and their
segment 2 runs through `chain.Driver` with `enzo.run_chunk`, the reducer and the reference pass.
On real dumps those need the Enzo snapshot reader that turns a dump into
`readers/hdf5.Snapshot` for `reducer/pipeline.py` and `reference/record.build`, and the
segment-2 chunk adapter around it. Those are still to write, and the run sheets say so.

Every external command is an argument list run without a shell; without --execute the script
prints what it would run and changes nothing."""
import argparse
import json
import math
import os
import shutil
import sys
import time

from experiments.stg04_3d.driver import chain, enzo_chunk, enzo_output as eo, enzo_verify, gates
from experiments.stg04_3d.driver import memory_budget
from experiments.stg04_3d.driver.segment1 import Segment1Runner
from experiments.stg04_3d.params import generator as g

ROOT = "/srv/kinet-data/renaissance/stg04-3d"
BUDGET_H = {"T3": 2.0, "T2": 36.0, "T2b": 8.0, "main": 7 * 24.0}
# The production entry point stays closed until the overlap integration (W2 shared ledger, W3
# settlement, part 3 coordinator, step 3 resources) is accepted (Dots, Dec 27 10:57 UTC).
PRODUCTION_OPEN = False
LEDGER = "ledger.json"


class Ledger:
    """The run's elapsed wall time, kept on disk so a restarted process continues it.

    The file is checked whole on every load, charge and budget read (Dots, Dec 27 05:46 UTC,
    item 3): its version, budget and identity; each key once, with a finite, non-negative
    amount; unkeyed time and the keys of an older ledger (charged before amounts were kept)
    carried as an explicit baseline; and the total exactly the baseline plus the amounts. The
    in-memory state and the file must agree, so a ledger altered under a running process is
    refused before any budget is read. A charge is durable when its file and its directory
    are flushed."""

    FIELDS = {"version", "identity", "budget_s", "unkeyed_s", "legacy_keys", "keys", "amounts", "used_s"}

    def __init__(self, path, budget_h, identity=None):
        self.path, self.budget_s, self.identity = path, budget_h * 3600.0, identity
        self.unkeyed_s, self.legacy_keys, self.keys, self.amounts = 0.0, [], [], {}
        self.used_s = 0.0
        if os.path.exists(path):
            self._adopt(self._read())

    @staticmethod
    def _num(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0

    def _read(self):
        try:
            with open(self.path) as f:
                return json.load(f)
        except (OSError, ValueError) as e:
            raise ValueError(f"the ledger on disk cannot be read: {e}") from e

    def _adopt(self, st):
        """Take a ledger read from disk, checked whole; an older one (no version) is carried over
        with its keyed time kept where it has amounts and the rest in the baseline."""
        num = self._num
        if not isinstance(st, dict):
            raise ValueError("the ledger on disk is not a ledger")
        if st.get("budget_s") != self.budget_s:
            raise ValueError("the ledger on disk has another budget")
        migrated = "version" not in st
        if migrated:                                  # an older ledger: carried over explicitly
            keys = st.get("keys", [])
            amounts = st.get("amounts", {})
            if not (set(st) <= {"budget_s", "used_s", "keys", "amounts"} and num(st.get("used_s"))
                    and isinstance(keys, list) and all(isinstance(k, str) for k in keys)
                    and len(set(keys)) == len(keys) and isinstance(amounts, dict)
                    and set(amounts) <= set(keys) and all(num(v) for v in amounts.values())):
                raise ValueError("the older ledger on disk does not hold")
            base = st["used_s"] - math.fsum(amounts.values())
            if base < -1e-6 * max(1.0, st["used_s"]):
                raise ValueError("the older ledger's keyed amounts exceed its total")
            st = {"version": 2, "identity": self.identity, "budget_s": self.budget_s,
                  "unkeyed_s": max(0.0, base), "legacy_keys": [k for k in keys if k not in amounts],
                  "keys": [k for k in keys if k in amounts], "amounts": dict(amounts), "used_s": st["used_s"]}
        bad = self._problems(st)
        if bad:
            raise ValueError("the ledger on disk does not hold: " + "; ".join(bad))
        self.unkeyed_s, self.legacy_keys = float(st["unkeyed_s"]), list(st["legacy_keys"])
        self.keys, self.amounts = list(st["keys"]), dict(st["amounts"])
        self.used_s = float(st["used_s"])
        if self.identity is None:
            self.identity = st["identity"]
        if migrated:
            self._write()                           # carried over once, durably, in the checked form

    def _problems(self, st):
        num, p = self._num, []
        if set(st) != self.FIELDS or st["version"] != 2:
            return ["fields or version"]
        if self.identity is not None and st["identity"] not in (None, self.identity):
            p.append("another run's identity")
        if not (num(st["unkeyed_s"]) and num(st["used_s"])):
            p.append("the baseline or total is not a finite, non-negative number")
        for name in ("keys", "legacy_keys"):
            ks = st[name]
            if not (isinstance(ks, list) and all(isinstance(k, str) for k in ks) and len(set(ks)) == len(ks)):
                p.append(f"{name} are not unique names")
        if not p:
            if set(st["keys"]) & set(st["legacy_keys"]):
                p.append("a key is both keyed and older")
            a = st["amounts"]
            if not (isinstance(a, dict) and set(a) == set(st["keys"]) and all(num(v) for v in a.values())):
                p.append("the amounts are not one finite, non-negative amount for each key")
            elif abs(st["used_s"] - (st["unkeyed_s"] + math.fsum(a.values()))) > 1e-6 * max(1.0, st["used_s"]):
                p.append("the total is not the baseline plus the amounts")
        return p

    def _state(self):
        return {"version": 2, "identity": self.identity, "budget_s": self.budget_s, "unkeyed_s": self.unkeyed_s,
                "legacy_keys": self.legacy_keys, "keys": self.keys, "amounts": self.amounts,
                "used_s": self.used_s}

    def check(self):
        """The file and this process agree, checked whole. Raises ValueError otherwise."""
        if not os.path.exists(self.path):
            if self.keys or self.legacy_keys or self.used_s:
                raise ValueError("the ledger on disk is gone")
            return
        st = self._read()
        bad = self._problems(st) if isinstance(st, dict) else ["not a ledger"]
        if bad or st != json.loads(json.dumps(self._state())):
            raise ValueError("the ledger on disk is not this run's ledger as charged: " + "; ".join(bad))

    def charge(self, s, key=None):
        """Adds s seconds; with a key (an attempt's id) a key already charged adds nothing and
        returns False, so an attempt is charged once across crashes (Dots ebd2125 item 3)."""
        if not self._num(s):
            raise ValueError("a charge must be a finite, non-negative number of seconds")
        self.check()
        if key is not None and (key in self.amounts or key in self.legacy_keys):
            return False
        if key is None:
            self.unkeyed_s += s
        else:
            self.keys.append(key)
            self.amounts[key] = s
        self.used_s = self.unkeyed_s + math.fsum(self.amounts.values())
        self._write()
        return True

    def _write(self):
        tmp = self.path + ".new"
        with open(tmp, "w") as f:
            json.dump(self._state(), f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)
        d = os.open(os.path.dirname(os.path.abspath(self.path)), os.O_RDONLY)
        try:
            os.fsync(d)                             # the rename itself is durable
        finally:
            os.close(d)

    def remaining_s(self):
        self.check()
        return self.budget_s - self.used_s

    def charged(self, key):
        """What the ledger took under a key: None when it took nothing under it; NaN when it
        took the key but kept no amount (a ledger from before amounts were kept)."""
        self.check()                                # never from unchecked cached state
        if key in self.amounts:
            return self.amounts[key]
        return float("nan") if key in self.legacy_keys else None

    def charged_under(self, prefix):
        """The keys the ledger took for a try: the key itself and its parts."""
        self.check()
        return [k for k in self.keys + self.legacy_keys if k == prefix or k.startswith(prefix + "/")]


# -- the run's lock, manifest and launch environment (overlap step 2b-2 part 2 W1) ----------
HERE = os.path.dirname(os.path.realpath(__file__))
PKG = os.path.dirname(HERE)                         # experiments/stg04_3d
GENERATOR_FILES = ("params/generator.py", "driver/sample_schedule.py")
ENTRYPOINTS = ("driver/contain.py", "driver/analysis_worker.py", "driver/processing.py", "driver/worker.py")


def _files_sha256(rels):
    return {r: enzo_chunk.sha256(os.path.join(PKG, r)) for r in rels}


def _digest(x):
    import hashlib
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=repr).encode()).hexdigest()


_ADMITTED = []                  # the one admitted run of this process


class Run:
    """The one admitted controller of one run directory in this process: its lock, its bound
    manifest and successor records, its bound launch environment and launcher, held until
    close() (after all cleanup). check() before every protected effect; launch_check() before
    every launch and reload also hashes the bound executables and code again."""

    def __init__(self, out, plan, *, create, fixture, adopt=False, binary=None):
        from experiments.stg04_3d.driver import launch_env, run_id
        if _ADMITTED:
            raise ValueError("another run is admitted in this process: one controller, one run")
        self.out = os.path.realpath(out)
        under = self.out == os.path.realpath(ROOT) or self.out.startswith(os.path.realpath(ROOT) + os.sep)
        if fixture and under:
            raise ValueError("a fixture cannot open a production run directory")
        if not fixture and not under:
            raise ValueError(f"a production run lives under {ROOT}")
        if not fixture and not PRODUCTION_OPEN:
            raise ValueError("production runs are closed until the overlap integration is accepted")
        if adopt and not (fixture and plan["policies"].get("fixture_adopted")):
            raise ValueError("only a fixture, marked in its plan, adopts records made before its manifest")
        self.fixture, self.binary, self.successors = bool(fixture), binary, {}
        os.makedirs(self.out, exist_ok=True)
        self.lock = run_id.RunLock(self.out, adopt=adopt)
        try:
            self.manifest = run_id.bind(self.lock, plan, create=create, adopt=adopt)
            p = os.path.join(self.out, run_id.MANIFEST)
            st = os.lstat(p)
            self.manifest_id = (st.st_dev, st.st_ino)
            for d in (plan["environment"]["HOME"], plan["environment"]["TMPDIR"]):
                os.makedirs(d, exist_ok=True)
            launch_env.bind(plan["environment"])
            enzo_chunk.BOUND_LAUNCHER[:] = [plan["launcher"]["path"]]
        except BaseException:
            launch_env.unbind()
            enzo_chunk.BOUND_LAUNCHER[:] = []
            self.lock.close()
            raise
        self.nonce = self.manifest["nonce"]
        _ADMITTED.append(self)

    def check(self):
        """The lock, the manifest read back through the very file bound, each bound successor
        record, and the bound environment and launcher: a StopRun otherwise."""
        from experiments.stg04_3d.driver import launch_env, run_id
        if self not in _ADMITTED:
            raise chain.StopRun("this run is no longer admitted")
        try:
            self.lock.check()
        except run_id.RunIdError as e:
            raise chain.StopRun(f"the run's lock no longer holds: {e}") from e
        p = os.path.join(self.out, run_id.MANIFEST)
        try:
            fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
            try:
                st = os.fstat(fd)
                with os.fdopen(os.dup(fd)) as f:
                    m = json.load(f)
            finally:
                os.close(fd)
        except (OSError, ValueError) as e:
            raise chain.StopRun(f"the run's manifest cannot be read back: {e}") from e
        if (st.st_dev, st.st_ino) != self.manifest_id or m != self.manifest:
            raise chain.StopRun("the run's manifest is not the one this controller bound")
        for name, (ident, rec) in self.successors.items():
            q = os.path.join(self.out, name)
            try:
                fd = os.open(q, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
                try:
                    st = os.fstat(fd)
                    with os.fdopen(os.dup(fd)) as f:
                        have = json.load(f)
                finally:
                    os.close(fd)
            except (OSError, ValueError) as e:
                raise chain.StopRun(f"{name} cannot be read back: {e}") from e
            if (st.st_dev, st.st_ino) != ident or have != rec:
                raise chain.StopRun(f"{name} is not the record this controller bound")
        if launch_env._BOUND != self.manifest["plan"]["environment"]:
            raise chain.StopRun("the bound launch environment is not this run's")
        if enzo_chunk.BOUND_LAUNCHER != [self.manifest["plan"]["launcher"]["path"]]:
            raise chain.StopRun("the bound launcher is not this run's")

    def launch_check(self):
        """check(), then the bound launcher, interpreter, shim, entrypoints and (when it is a real
        file, and always for a production run) the build hashed again: a StopRun otherwise."""
        from experiments.stg04_3d.driver import worker as wk
        self.check()
        plan = self.manifest["plan"]
        want = [(plan["launcher"]["path"], plan["launcher"]["sha256"]),
                (plan["interpreter"]["path"], plan["interpreter"]["sha256"]),
                (wk.SHIM, plan["shim_sha256"])]
        want += [(os.path.join(PKG, r), h) for r, h in plan["entrypoints"].items()]
        if self.binary is not None and (os.path.isfile(self.binary) or not self.fixture):
            want.append((self.binary, plan["binary_sha256"]))
        for path, h in want:
            try:
                got = enzo_chunk.sha256(path)
            except OSError as e:
                raise chain.StopRun(f"{path} cannot be hashed before a launch: {e}") from e
            if got != h:
                raise chain.StopRun(f"{path} is not the one this run bound (its SHA-256)")
        if os.path.realpath(sys.executable) != plan["interpreter"]["path"]:
            raise chain.StopRun("this controller's interpreter is not the run's bound one")

    def guard(self, fn, launch=False):
        """fn, with the run checked (and, for a launch, its executables hashed) before each call; a
        launch's timeout is shortened by the time the hashing took, so it stays inside the cap."""
        def guarded(*a, **k):
            if not launch:
                self.check()
                return fn(*a, **k)
            t0 = time.monotonic()
            self.launch_check()
            if k.get("timeout") is not None:
                k["timeout"] = k["timeout"] - (time.monotonic() - t0)
                if k["timeout"] <= 0:
                    raise chain.Failure("the attempt's deadline passed while its executables were checked")
            return fn(*a, **k)
        guarded.__wrapped__ = fn
        return guarded

    def bind_segment(self, name, record):
        from experiments.stg04_3d.driver import run_id
        self.check()
        have = run_id.bind_successor(self.lock, self.manifest, name, record)
        st = os.lstat(os.path.join(self.out, name))
        self.successors[name] = ((st.st_dev, st.st_ino), have)
        return have

    def close(self):
        from experiments.stg04_3d.driver import launch_env
        led, self.ledger = getattr(self, "ledger", None), None
        if led is not None:                       # the ledger's lock goes with the run's (W2)
            led.close()
        if self in _ADMITTED:
            _ADMITTED.remove(self)
            launch_env.unbind()
            enzo_chunk.BOUND_LAUNCHER[:] = []
        self.lock.close()


def run_ledger(run, role, clock, fixture):
    """The run's version-3 ledger (driver/ledger.py), bound to its manifest's nonce, role and
    budget, its lock closed with the run's. Its coordinate is the run's one clock: a production
    run takes the host's (wall time anchored to CLOCK_BOOTTIME) and refuses any other; a fixture
    may give its own clock, which then drives both the ledger's wall and boot readings."""
    from experiments.stg04_3d.driver import ledger as lg
    if fixture:
        kw = {} if clock is time.time else {"wall": clock, "boottime": clock, "boot_id": lambda: "fixture-boot"}
    elif clock is not time.time:
        raise ValueError("a production run's clock is its ledger's; no other clock is taken")
    else:
        kw = {}
    try:
        led = lg.Ledger(os.path.join(run.out, LEDGER), run.manifest["plan"]["budget_s"],
                        run={"nonce": run.nonce, "role": role}, **kw)
    except lg.LedgerError as e:
        raise chain.StopRun(f"the run's ledger: {e}") from e
    run.ledger = led
    return led


def run_clock(run, ledger):
    """The run's one clock: its identity checked, then the ledger's coordinate accepted durably.
    Any refusal (the identity, the ledger's integrity, the clock, its persistence) is a
    tries.LedgerStop: a pause in which nothing is settled or closed (Dots, Dec 30 20:10 UTC)."""
    from experiments.stg04_3d.driver import ledger as lg
    from experiments.stg04_3d.driver.tries import LedgerStop

    def now():
        try:
            run.check()
            return ledger.now()
        except LedgerStop:
            raise
        except (chain.StopRun, lg.LedgerError, OSError) as e:
            raise LedgerStop(f"the run's clock: {e}") from e
    return now


def launch_gate(run, tries, execute):
    """An executor whose every launch is checked at its final boundary: the run and its
    executables hashed (run.launch_check), and only then admitted under the open try
    (ledger.admit) in the ledger's coordinate, so the hashing's time, a suspension included, is
    already counted; the launch's timeout is the try's remaining bound, and a refusal is a StopRun
    with no launch (Dots, Dec 30 20:10 UTC, item 2)."""
    def run_(argv, cwd, timeout=None, on_start=None, **k):
        run.launch_check()
        left = tries.admit()
        return execute(argv, cwd, timeout=left if timeout is None else min(timeout, left), on_start=on_start, **k)
    run_.__wrapped__ = getattr(execute, "__wrapped__", execute)
    return run_


class Guarded:
    """An object whose methods run only after the run's check (the analysis processor)."""

    def __init__(self, run, obj):
        self._run, self._obj = run, obj

    def __getattr__(self, name):
        v = getattr(self._obj, name)
        return self._run.guard(v) if callable(v) else v


def close_admitted():
    """Ends every admitted run of this process (a test's tear-down)."""
    for r in list(_ADMITTED):
        r.close()


def close_run(ctx):
    """The controller's end: release the run (its lock stays on disk)."""
    r = ctx.get("run") if isinstance(ctx, dict) else None
    if r is not None:
        r.close()


def common_plan(role, out, binary_sha256, ranks, wall_cap_s, initial_source, memory_static, config,
                policies, launcher=None):
    """The run's plan, derived from frozen inputs by the builder itself (never read back from
    the manifest): the role's exact budget, the build, ranks, the verified launcher, interpreter,
    shim and entrypoints, the bound launch environment, the initial source, the static memory
    plan, the configuration and the generator's own code."""
    from experiments.stg04_3d.driver import launch_env
    from experiments.stg04_3d.driver import worker as wk
    out = os.path.realpath(out)
    # the launcher by the approved path given (production names it); a fixture may resolve it
    launcher = os.path.realpath(launcher) if launcher else enzo_chunk._mpirun_path()
    interp = os.path.realpath(sys.executable)
    if not os.path.isabs(launcher) or not os.path.isfile(launcher):
        raise ValueError("mpirun cannot be found by its real path")
    env = launch_env.effective(os.path.join(out, "home"), os.path.join(out, "tmp"), launcher, interp,
                               library_path=config.get("library_path", ()), mca=config.get("mca"))
    return {"role": role, "budget_s": BUDGET_H[role] * 3600.0, "wall_cap_s": float(wall_cap_s),
            "binary_sha256": binary_sha256, "ranks": int(ranks),
            "launcher": {"path": launcher, "sha256": enzo_chunk.sha256(launcher)},
            "interpreter": {"path": interp, "sha256": enzo_chunk.sha256(interp)},
            "shim_sha256": wk.SHIM_SHA256, "entrypoints": _files_sha256(ENTRYPOINTS),
            "environment": env, "initial_source": initial_source,
            "memory_plan_sha256": _digest(memory_static), "config_sha256": _digest(config),
            "generator_sha256": _digest(_files_sha256(GENERATOR_FILES)), "policies": policies}


def ic_digests(ic_dir):
    if not ic_dir or not os.path.isdir(ic_dir):
        return {}
    return {f: enzo_chunk.sha256(os.path.join(ic_dir, f)) for f in sorted(os.listdir(ic_dir))
            if os.path.isfile(os.path.join(ic_dir, f))}


def free_gb(path):
    return shutil.disk_usage(path).free / 1e9


def segment1_gate(sizes, stops, measure=free_gb, path=ROOT):
    """T3's gate, before its chunk and any retry: measured free space covers the chunk's dumps
    (every CPU-time dump the stop can write, all kept, gates.stop_reserve without deletion), the
    restart check's copy of one dump (enzo_verify.SPACE_FACTOR times the larger dump size) and
    the 20 GB floor. T3 has no later save. Files on the volume count as used."""
    check = enzo_verify.SPACE_FACTOR * max(sizes.transient, sizes.retained)
    need = gates.stop_reserve(sizes, stops, deletion_permitted=False) + check + gates.MARGIN_GB

    def gate():
        have = measure(path)
        if have < need:
            raise chain.StopRun(f"segment-1 write gate: {have:.1f} GB free, {need:.1f} GB needed")
    return gate, need


def build_runner(role, out, binary, ranks, phases, sizes, cpu_dumps, execute, enzo_text,
                 measure=free_gb, clock=time.time, ic_dir=None, h5py=None, *, write_check,
                 readback_approval=None, schema_kw=None, free_bytes=None, alive=None,
                 binary_sha256=None, memory_plan=None, fixture=False, launcher=None):
    if role != "T3":
        raise ValueError(f"{role} needs the driver's full write gate and segment 2 (not written)")
    if memory_plan is None:
        raise ValueError("a launch needs the sealed memory plan (driver/memory_budget)")
    plan0 = memory_plan()
    bad = memory_budget.parameter_problems(plan0, enzo_text)
    if plan0.get("ranks") != int(ranks):           # the MPI rank count actually launched
        bad.append(f"the plan is for {plan0.get('ranks')!r} ranks, the launch uses {ranks}")
    if binary_sha256 is not None and plan0.get("binary_sha256") != binary_sha256:
        bad.append("the plan names another build")
    if bad:
        raise ValueError("the memory plan does not describe this launch: " + "; ".join(bad))
    # the run is admitted before anything is made in its directory: its lock, then its manifest
    # bound to the plan this builder derives itself (overlap step 2b-2 part 2 W1)
    if not fixture and not PRODUCTION_OPEN:
        raise ValueError("production runs are closed until the overlap integration is accepted")
    if not fixture and not launcher:
        raise ValueError("a production run names its approved launcher")
    if os.path.exists(binary) or not fixture:
        binary = os.path.realpath(binary)        # the build Enzo is launched as, by its real path
    bsha = binary_sha256 or enzo_chunk.sha256(binary)
    if (os.path.isfile(binary) or not fixture) and enzo_chunk.sha256(binary) != bsha:
        raise ValueError("the executable is not the build named (its SHA-256)")
    ics = ic_digests(ic_dir)
    if not ics and not fixture:
        raise ValueError("T3 needs its initial-condition files")
    static = {k: v for k, v in plan0.items() if k not in ("ram_bytes", "others_bytes")}
    plan = common_plan(
        role, out, bsha, ranks, eo.wall_cap_s(enzo_text),
        {"ics": ics, **({"fixture": True} if fixture else {})}, static,
        {"enzo_text_sha256": _digest(enzo_text), "write_check": write_check, "schema": schema_kw,
         "sizes": {"transient": sizes.transient, "retained": sizes.retained}, "cpu_dumps": cpu_dumps,
         "phases": phases, "readback_approval": readback_approval},
        {"segments": ["segment1"], "one_chunk": True, "deletes": False, "fixture": bool(fixture)},
        launcher=launcher)
    run = Run(out, plan, create=True, fixture=fixture, binary=binary)
    try:
        return _build_t3(run, role, out, binary, ranks, phases, sizes, cpu_dumps, execute, enzo_text,
                         measure, clock, ic_dir, h5py, write_check, readback_approval, schema_kw,
                         free_bytes, alive, binary_sha256, memory_plan)
    except BaseException:
        run.close()
        raise


def _build_t3(run, role, out, binary, ranks, phases, sizes, cpu_dumps, execute, enzo_text, measure,
              clock, ic_dir, h5py, write_check, readback_approval, schema_kw, free_bytes, alive,
              binary_sha256, memory_plan):
    from experiments.stg04_3d.driver.tries import Tries
    ledger = run_ledger(run, role, clock, run.fixture)    # before any directory or journal (W2)
    clock = run_clock(run, ledger)                # the one coordinate: every deadline and interval
    tries = Tries(ledger, f"{role}:{run.nonce}", "s1", guard=run.check)   # every ledger call guarded
    execute = launch_gate(run, tries, execute)    # every launch and reload: hashed, then admitted
    h5 = h5py or _h5py()
    verdicts = []
    seg = os.path.join(out, "segment1")
    os.makedirs(seg, exist_ok=True)
    stops = gates.StopPlan(1, cpu_dumps)
    gate, need = segment1_gate(sizes, stops, measure, out)
    extra = {} if alive is None else {"alive": alive, "group_alive": lambda pid: False,
                                      "marked": lambda m: []}
    holder = []                                   # the runner, once made: its one deadline
    deadline = lambda: holder[0].deadline if holder else None
    adapter = enzo_chunk.Segment1Enzo(seg, binary, ranks, enzo_text, phases, final_z=30.0,
                                      deadline=deadline, require_seal=True,
                                      binary_sha256=binary_sha256,    # None: hashed from the file
                                      execute=execute, clock=clock, ic_dir=ic_dir,
                                      compare=run.guard(lambda a, b: enzo_verify.compare_dumps(h5, a, b, schema_kw=schema_kw or {},
                                                                                  scratch=os.path.join(out, "evidence", "compare"))),
                                      **extra)
    adapter.run_nonce = run.nonce
    adapter.ic_inventory = dict(run.manifest["plan"]["initial_source"]["ics"]) if ic_dir else None
    verify = enzo_verify.make_verifier(h5, lambda p: os.path.dirname(os.path.dirname(p)),
                                       binary, ranks, os.path.join(out, "evidence"),
                                       adapter.reload_execute(execute),
                                       mode=write_check, readback_approval=readback_approval,
                                       schema_kw=schema_kw, free_bytes=free_bytes,
                                       deadline=deadline, clock=clock,
                                       record=lambda v: verdicts.append(
                                           {"ok": v.ok, "problems": v.problems, "hashes": v.hashes,
                                            "restart": v.restart}))
    pauses = []

    def pause(why):
        pauses.append(why)
        raise chain.StopRun(why)

    def delete(name):              # T3 releases nothing (one_chunk); kept for the interface
        raise chain.StopRun(f"T3 does not delete dumps: {name}")

    limit = eo.wall_cap_s(enzo_text)
    space_gate = gate
    # the first chunk may use the plan's allowance; any later launch, a retry included, needs
    # measured peaks from this build and rank count (Dots' 12:40 UTC review). "Later" is read
    # from the disk, not from the process: any attempt directory means a launch was begun
    # (Dots' 13:02 UTC review), so a restarted driver after a failed first launch needs them too.
    memory_gate = memory_budget.gate(memory_plan, lambda: not adapter.launched_before(),
                                     binary_sha256 or adapter.binary_sha256(), pause)

    def launched_text():
        r = holder[0].resume
        if r is None:
            return enzo_text
        with open(r) as f:
            return f.read()

    def gate():
        space_gate()
        bad = memory_budget.parameter_problems(memory_plan(), launched_text())
        if bad:                                    # the file Enzo will actually read
            pause("memory budget: " + "; ".join(bad))
        memory_gate()

    verified_hashes = {}

    def verify_and_keep(name):
        """The verifier, keeping the hashes it took of each dump that passed, for its seal."""
        n0 = len(verdicts)
        ok = verify(name)
        if ok and len(verdicts) > n0 and verdicts[-1].get("hashes"):
            verified_hashes[name] = dict(verdicts[-1]["hashes"])
        return ok

    adapter.run_nonce = run.nonce
    g_ = run.guard
    runner = Segment1Runner(invoke=g_(adapter.invoke), verify=g_(verify_and_keep), delete=g_(delete), gate=gate,
                            pause=pause, clock=clock, tries=tries, scan=adapter.scan,
                            journal=g_(enzo_chunk.journal_writer(seg)), limit_s=limit,
                            one_chunk=True, reconcile=g_(adapter.reconcile),
                            close_attempt=g_(adapter.close_attempt),
                            current_attempt=adapter.current_attempt, prove_gone=g_(adapter.proved_gone),
                            bind_try=lambda k: setattr(adapter, "try_key", k),
                            select_endpoint=adapter.select_endpoint,
                            seal=g_(lambda n: adapter.seal(n, verified_hashes.get(n))),
                            check_seal=adapter.check_seal)
    holder.append(runner)
    tries.save = runner._save                     # the try sequence is journaled with the runner
    enzo_chunk.load_state(seg, runner)
    return runner, {"run": run, "adapter": adapter, "ledger": ledger, "tries": tries, "stops": stops, "gate_need_gb": need,
                    "pauses": pauses, "verdicts": verdicts, "write_check": write_check,
                    "readback_approval": readback_approval}


def _frozen(d):
    import types
    return types.MappingProxyType({k: tuple(v) for k, v in d.items()})


# The stg04-v1 record contract (Dots, Dec 26 12:56 UTC, item 2). MANDATORY fields must be present
# and are never accepted as unavailable: identification, geometry, membership, provenance and the
# decision records. Any other field may be named unavailable, with a nonempty reason, only where
# the snapshot's own contract permits it (below, in record_problems).
_MANDATORY = _frozen({
    "tracer": ("cell", "leaf", "flag", "pos", "nH", "T", "phi", "level", "affected", "region", "region_terms"),
    "unit": ("unit",),
    "host": ("centre", "R200", "M200", "n_dm", "dm_ids", "E", "K", "W", "proxy", "profile"),
    "core": ("centre", "mass", "n_cells", "members", "cells", "E_thermal", "E_kinetic", "W_gas", "E_external",
             "e2", "contraction", "peak", "labelled", "cap_mass", "cap_n_cells"),
    "inventory": ("tracer_ids", "species", "n_dm", "n_hosts", "z"),
    "floor": (), "run": (), "weight": ("initial_gas_mass", "n_seeded", "weight", "units"),
    "region": ("n_in", "n_unknown", "n_outside_partial", "n_out"),
    "chemistry": ("available",), "p2": ("unavailable",)})
_CHEM_TRACER = ("e1", "label", "xH2", "xe")
_FIXED = ("inventory", "floor", "run", "weight", "chemistry", "region", "p2")
_EXACT = ("tracer", "unit", "host", "core", "labelled")


class Stg04Products:
    """The production product census and record contract (policy "stg04-v1"), from the native
    snapshot and the run's frozen analysis settings alone, never from either pass's output (Dots,
    Dec 26 12:12, 12:33 and 12:56 UTC).

    Census: the dump-level records (inventory, floor, run, weight, chemistry, region, p2); one
    record per tracer; at a decision redshift one unit record per tracer; one host per
    friends-of-friends group of the dump's dark matter with at least the run's minimum members,
    named by its smallest DM id; where the dump carries chemistry, one core per connected
    component of the E1 cuts and one labelled region per component of the label cuts over the
    active AMR leaves, each named by its smallest cell index. The census reuses the reducer's
    group finder and leaf components as primitives on the native fields; the reference's own
    finder and regions must still agree through the comparison. Census kinds are exact both ways.

    Contract (contract(path, snap)), journaled with the inventory so it holds after the dump is
    released: whether the dump carries chemistry and tracer masses, its tracer ids, species, DM
    count, redshift and run fields. record_problems checks each record against it.

    The object is immutable: its settings and schema are copied into it when made and cannot be
    set afterwards; Analysis hands out only a detached copy."""

    NAME = "stg04-v1"
    __slots__ = ("_decision_z", "_min_members", "_mandatory", "_exact", "_fixed", "_floor_record", "_weight",
                 "_chem", "_cap_optional", "_regions")

    def __init__(self, decision_z, min_members, floor=None, run=None):
        from experiments.stg04_3d.reducer.pipeline import IN_FIELDS, REGIONS
        put = lambda k, v: object.__setattr__(self, k, v)   # noqa: E731
        text = lambda x: None if x is None else json.dumps(x, sort_keys=True)   # noqa: E731
        put("_decision_z", tuple(float(z) for z in decision_z))
        put("_min_members", int(min_members))
        put("_mandatory", _frozen(dict(_MANDATORY)))
        put("_exact", tuple(_EXACT))
        put("_fixed", tuple(_FIXED))
        # nested provenance kept as canonical text, so no view can alias it (Dots, 13:20 UTC)
        put("_floor_record", text(None if floor is None else floor.record()))
        put("_weight", text(None if run is None else run.weight()))
        put("_chem", tuple(_CHEM_TRACER))
        put("_cap_optional", frozenset("cap_" + f for f in IN_FIELDS) - {"cap_mass", "cap_n_cells"})
        put("_regions", tuple(REGIONS))

    def __setattr__(self, k, v):
        raise AttributeError(f"the product policy is frozen ({k})")

    def __delattr__(self, k):
        raise AttributeError(f"the product policy is frozen ({k})")

    def __reduce__(self):
        raise TypeError("the product policy is not copied by pickling; use copy()")

    decision_z = property(lambda self: self._decision_z)
    min_members = property(lambda self: self._min_members)
    exact_kinds = property(lambda self: self._exact)

    def copy(self):
        """A detached copy with the same settings and schema."""
        new = object.__new__(Stg04Products)
        for k in Stg04Products.__slots__:
            object.__setattr__(new, k, getattr(self, k))
        return new

    def settings(self):
        """Everything the census and the contract depend on, for the run identity."""
        load = lambda x: None if x is None else json.loads(x)   # noqa: E731   fresh objects every call
        return {"name": self.NAME, "decision_z": list(self._decision_z), "min_members": self._min_members,
                "mandatory": {k: list(v) for k, v in self._mandatory.items()}, "exact": list(self._exact),
                "fixed": list(self._fixed), "chem_tracer": list(self._chem),
                "cap_optional": sorted(self._cap_optional), "regions": list(self._regions),
                "floor_record": load(self._floor_record), "weight": load(self._weight)}

    def contract(self, path, snap):
        tr = snap.tracers or {}
        chem = not (snap.unavailable or {}).get("species")
        return {"chemistry": bool(chem), "tracer_mass": "mass" in tr,
                "tracer_ids": sorted(int(t) for t in tr.get("id", [])),
                "species": sorted((snap.gas or {}).get("species", {})) if chem else [],
                "n_dm": int(len((snap.dm or {}).get("mass", []))), "z": float(snap.z),
                "run": {k: (snap.run or {}).get(k) for k in ("run_id", "build_sha256", "ic_sha256")}}

    def __call__(self, path, snap):
        import numpy as np
        from experiments.stg04_3d.reducer import cores, halos, leaves
        out = {(k, 0) for k in self._fixed}
        tr = snap.tracers or {}
        tids = [int(t) for t in tr.get("id", [])]
        out |= {("tracer", t) for t in tids}
        if snap.z in self._decision_z and tids:
            out |= {("unit", t) for t in tids}
        dm = snap.dm or {}
        if len(dm.get("pos", [])):
            lab = halos.fof(dm["pos"], snap.box, min_members=self._min_members)
            ids = np.asarray(dm["id"])
            out |= {("host", int(ids[lab == g].min())) for g in set(int(x) for x in lab) if g >= 0}
        if not (snap.unavailable or {}).get("species"):
            g = snap.gas
            lv = leaves.Leaves(g, snap.box, snap.grid_shape)
            nH, T, x = (np.asarray(g[k], float) for k in ("nH", "T", "xH2"))
            for kind, m in (("core", cores.e1_mask(nH, T, x)), ("labelled", cores.label_mask(nH, T, x))):
                lb, n = lv.components(m & lv.active)
                out |= {(kind, int(np.flatnonzero(lb == c).min())) for c in range(1, n + 1)}
        return out

    def record_problems(self, rec, want, contract):
        """Each record against the frozen contract: mandatory fields present and never named
        unavailable; any unavailable field permitted by the snapshot's contract and given a
        nonempty reason; the fixed records' values tied to the native census."""
        if not isinstance(contract, dict):
            return ["the inventory carries no record contract"]
        p = []
        chem, tmass = contract.get("chemistry") is True, contract.get("tracer_mass") is True
        hosts = sorted(k for k in want if k[0] == "host")
        cap_optional = self._cap_optional
        chem_f = self._chem
        floor_rec = None if self._floor_record is None else json.loads(self._floor_record)
        weight = None if self._weight is None else json.loads(self._weight)
        for key in sorted(want & set(rec), key=repr):
            kind = key[0]
            v = rec[key]
            if not isinstance(v, dict) or not v:
                p.append(f"{key} is empty or not a mapping")
                continue
            schema = "core" if kind == "labelled" else kind
            gone = v.get("unavailable", {}) if kind != "chemistry" else {}
            if not isinstance(gone, dict):
                p.append(f"{key} names its unavailable fields without reasons")
                gone = {}
            for f, why in gone.items():
                if not (isinstance(why, str) and why.strip()):
                    p.append(f"{key} gives no reason for unavailable {f}")
            need = set(self._mandatory.get(schema, ()))
            if kind == "tracer":
                need |= set(chem_f) if chem else set()
                need |= {"mass"} if tmass else set()
                allowed = (set() if chem else set(chem_f)) | (set() if tmass else {"mass"})
            elif kind == "host":
                # a host's diagnostics (apertures, shells, flows) may be unavailable with a reason;
                # its identification, geometry and membership never
                allowed = {f for f in gone if f not in need}
            elif kind in ("core", "labelled"):
                allowed = cap_optional if v.get("cap_n_cells") == 0 else set()
            elif kind == "p2":
                allowed = {"inputs"}
            else:
                allowed = set()
            lost = sorted(f for f in need if f not in v or (f in gone and f != "unavailable"))
            if lost:
                p.append(f"{key} lacks mandatory {lost[:3]}")
            bad = sorted(f for f in gone if f not in allowed)
            if bad:
                p.append(f"{key} names {bad[:3]} unavailable where the snapshot's contract does not permit it")
            if kind == "tracer":
                # where the dump has no such native input, the field is unknown with its reason and
                # never a value (Dots, 13:20 UTC, item 2)
                absent = (() if chem else tuple(chem_f)) + (() if tmass else ("mass",))
                asserted = [f for f in absent if f in v]
                if asserted:
                    p.append(f"{key} gives {asserted[:3]} though the dump has no such native input")
                unsaid = [f for f in absent if f not in gone]
                if unsaid:
                    p.append(f"{key} names no reason {unsaid[:3]} are unknown")
                if v.get("region") not in self._regions:
                    p.append(f"{key} has region {v.get('region')!r}, outside {list(self._regions)}")
            if kind in ("core", "labelled"):
                if not isinstance(v.get("members"), list) or not isinstance(v.get("cells"), str):
                    p.append(f"{key} has no member list or cell digest")
                miss = sorted(f for f in cap_optional if f not in v and f not in gone)
                if miss:
                    p.append(f"{key} has neither {miss[:3]} nor a reason")
            if kind == "unit" and not (isinstance(v.get("unit"), int) and not isinstance(v.get("unit"), bool)):
                p.append(f"{key} has no integer unit")
            if kind == "p2" and not gone:
                p.append(f"{key} names no reason it is deferred")
            if kind == "inventory":
                if v.get("tracer_ids") != contract.get("tracer_ids") or v.get("n_dm") != contract.get("n_dm"):
                    p.append("the inventory's tracers or dark matter are not the dump's")
                if v.get("species") != contract.get("species") or v.get("z") != contract.get("z"):
                    p.append("the inventory's species or redshift are not the dump's")
                if v.get("n_hosts") != len(hosts):
                    p.append("the inventory's host count is not the census's")
            if kind == "floor" and (floor_rec is None or v != floor_rec):
                p.append("the floor record is not the run's frozen floor")
            if kind == "run" and v != contract.get("run"):
                p.append("the run record is not the dump's")
            if kind == "weight" and (weight is None or v != weight):
                p.append("the weight record is not the run's")
            if kind == "region":
                n = [v.get(f) for f in self._mandatory["region"]]
                if not all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in n) \
                        or sum(n) != len(contract.get("tracer_ids", [])):
                    p.append("the region counts do not cover the dump's tracers")
                # each count is its own tracers' regions, not only their total
                per = {r: 0 for r in self._regions}
                for t in contract.get("tracer_ids", []):
                    tr = rec.get(("tracer", t))
                    if isinstance(tr, dict) and tr.get("region") in per:
                        per[tr["region"]] += 1
                if any(v.get("n_" + r) != c for r, c in per.items()):
                    p.append("the region counts are not the tracers' own regions")
            if kind == "chemistry":
                if v.get("available") is not chem:
                    p.append("the chemistry record does not match the dump")
                elif not chem and not (isinstance(v.get("reason"), str) and v["reason"].strip()):
                    p.append("the chemistry record gives no reason")
        return p


PRODUCT_POLICIES = {Stg04Products.NAME: Stg04Products}
_FROM_LAUNCH = object()      # only from_launch hands the constructor verified launch bytes


class Analysis:
    """The analysis step's frozen inputs for one run (the Dec 25 design, option A).

    In production it is made only by from_launch: the floor provenance and the production run come
    from their own bytes under the launch record (readers/floor.load), those bytes are kept, and
    the reducer's Config is built here on that floor and run. Every input is copied when the
    object is made; afterwards no attribute can be set or removed, the views handed out are
    copies, and digests() is computed from exactly the captured inputs (Dots, Dec 26 12:12 and
    12:33 UTC). A named product policy is resolved from its name here. passes / read / products /
    product_check callables are for fixtures only, and production refuses them."""

    def __init__(self, floor, run, mode, write_identity, reducer_cfg, reference_kw=None, tolerances=None,
                 products=None, product_check=None, evidence=None, waiver=None, retained_saves=(),
                 passes=None, read=None, product_policy=None, _launch=None):
        import copy
        import hashlib
        put = lambda k, v: object.__setattr__(self, k, v)   # noqa: E731
        if _launch is not None and (not isinstance(_launch, tuple) or len(_launch) != 4 or _launch[0] is not _FROM_LAUNCH):
            raise ValueError("launch bytes are given by Analysis.from_launch only")
        put("_launch", None if _launch is None else tuple(bytes(b) for b in _launch[1:]))
        put("launch_sha256", None if _launch is None else hashlib.sha256(self._launch[0]).hexdigest())
        put("_floor", copy.deepcopy(floor))
        put("_run", copy.deepcopy(run))
        put("_mode", copy.deepcopy(mode))
        put("_write_identity", copy.deepcopy(dict(write_identity or {})))
        put("_reducer_cfg", copy.deepcopy(reducer_cfg))
        put("_reference_kw", copy.deepcopy(dict(reference_kw or {})))
        put("_tolerances", copy.deepcopy(tolerances))
        put("_evidence", copy.deepcopy(evidence))
        put("_waiver", copy.deepcopy(waiver))
        put("retained_saves", frozenset(int(k) for k in retained_saves))
        if product_policy is not None and product_policy not in PRODUCT_POLICIES:
            raise ValueError(f"unknown product policy {product_policy!r}")
        if product_policy is not None and products is not None:
            raise ValueError("a named product policy and a products callable are exclusive")
        put("product_policy", product_policy)
        if product_policy:
            cfg = self._reducer_cfg
            put("_products", PRODUCT_POLICIES[product_policy](getattr(cfg, "decision_z", (22.0, 18.0)),
                                                              getattr(cfg, "min_members", 32),
                                                              getattr(cfg, "floor", None), getattr(cfg, "run", None)))
        else:
            put("_products", products)
        put("_fixture_parts", any(x is not None for x in (passes, read, product_check))
            or (product_policy is None and products is not None))
        put("product_check", product_check)
        put("passes", None if passes is None else dict(passes))
        put("read", read)
        put("_digests", self._compute_digests())
        put("_sealed", True)

    def __setattr__(self, k, v):
        raise AttributeError(f"the analysis inputs are frozen ({k})")

    def __delattr__(self, k):
        raise AttributeError(f"the analysis inputs are frozen ({k})")

    @classmethod
    def from_launch(cls, launch_bytes, t1_record_bytes, run_manifest_bytes, *, mode, write_identity,
                    reducer_kw=None, reference_kw=None, tolerances=None, product_policy="stg04-v1",
                    evidence=None, waiver=None, retained_saves=()):
        from experiments.stg04_3d.readers import floor as floor_mod
        from experiments.stg04_3d.reducer import pipeline
        fl, run = floor_mod.load(floor_mod.launch_from_bytes(launch_bytes), t1_record_bytes, run_manifest_bytes)
        cfg = pipeline.Config(floor=fl, run=run, **dict(reducer_kw or {}))
        return cls(fl, run, mode, write_identity, cfg, reference_kw=reference_kw, tolerances=tolerances,
                   evidence=evidence, waiver=waiver, retained_saves=retained_saves, product_policy=product_policy,
                   _launch=(_FROM_LAUNCH, launch_bytes, t1_record_bytes, run_manifest_bytes))

    # read-only views: copies, so nothing a caller changes reaches the run
    def _copy(self, x):
        import copy
        return copy.deepcopy(x)
    floor = property(lambda self: self._copy(self._floor))
    run = property(lambda self: self._copy(self._run))
    mode = property(lambda self: self._copy(self._mode))
    write_identity = property(lambda self: self._copy(self._write_identity))
    reducer_cfg = property(lambda self: self._copy(self._reducer_cfg))
    reference_kw = property(lambda self: self._copy(self._reference_kw))
    tolerances = property(lambda self: self._copy(self._tolerances))
    evidence = property(lambda self: self._copy(self._evidence))
    waiver = property(lambda self: self._copy(self._waiver))
    # a named policy is handed out as a detached copy: the run uses its own (Dots, Dec 26 12:56 UTC)
    products = property(lambda self: self._products.copy() if isinstance(self._products, Stg04Products)
                        else self._products)

    def _compute_digests(self):
        import dataclasses
        import hashlib

        def plain(x):
            if dataclasses.is_dataclass(x) and not isinstance(x, type):
                return {"__class__": type(x).__name__, **{f.name: plain(getattr(x, f.name)) for f in dataclasses.fields(x)}}
            if isinstance(x, dict):
                return {str(k): plain(v) for k, v in x.items()}
            if isinstance(x, (list, tuple)):
                return [plain(v) for v in x]
            if x is None or isinstance(x, (bool, int, float, str)):
                return x
            raise ValueError(f"an analysis input is not plain data: {type(x).__name__}")

        def d(x):
            return hashlib.sha256(json.dumps(plain(x), sort_keys=True).encode()).hexdigest()
        policy = self._products.settings() if isinstance(self._products, Stg04Products) else None
        return {"reducer": d({"cfg": self._reducer_cfg, "floor": self._floor, "run": self._run, "products": policy}),
                "reference": d({"kw": self._reference_kw, "floor": self._floor, "run": self._run, "products": policy}),
                "mode": d(self._mode), "write_identity": d(self._write_identity),
                "tolerances": d(self._tolerances), "retained_saves": sorted(self.retained_saves),
                "gate": d({"evidence": self._evidence, "waiver": self._waiver}),
                "product_policy": policy, "launch_sha256": self.launch_sha256,
                "fixture_passes": self._fixture_parts}

    def digests(self):
        import copy
        return copy.deepcopy(self._digests)         # a detached copy every call

    def production_problems(self, binary_sha256, launch_sha256=None):
        """Why these inputs cannot drive a production run of this build from the launch the driver
        was given (Dots, Dec 26 12:12 and 12:33 UTC): the kept launch bytes must hash to the
        driver's expected launch digest and load (readers/floor.load) to exactly this floor and
        run; the reader mode must pass its own check and be the production mode; the floor, the
        run and the write-time identity must name the driver's build; the write-time identity must
        be the run's, with a simulation UUID; the reducer's Config must be on the same floor and
        run and agree with the reference options on the decision redshifts and minimum members;
        and the product policy must be a named one, with no fixture callables."""
        import hashlib
        from experiments.stg04_3d.readers import floor as floor_mod
        p = []
        if self._launch is None:
            p.append("the analysis was not made from the frozen launch record")
        elif not (isinstance(launch_sha256, str) and len(launch_sha256) == 64):
            p.append("the driver was given no expected launch digest")
        elif hashlib.sha256(self._launch[0]).hexdigest() != launch_sha256:
            p.append("the analysis was made from another launch record than the driver's")
        else:
            try:
                fl, run = floor_mod.load(floor_mod.launch_from_bytes(self._launch[0]), self._launch[1], self._launch[2])
                if fl != self._floor or run != self._run:
                    p.append("the floor or the run is not the one the launch record loads")
            except ValueError as e:
                p.append(f"the launch record does not load: {e}")
        if self._fixture_parts:
            p.append("replacement passes, reader or product callables are for fixtures only")
        if not isinstance(self._products, Stg04Products) or self.product_policy not in PRODUCT_POLICIES:
            p.append("no named product policy")
        try:
            floor_mod.require(self._floor)
            if self._run is None:
                raise ValueError("no production run identity")
            self._run.check(self._floor)
        except ValueError as e:
            p.append(str(e))
            return p
        try:
            self._mode.check()
        except (ValueError, AttributeError) as e:
            p.append(f"the reader mode does not check: {e}")
        if getattr(self._mode, "production", False) is not True:
            p.append("the reader mode is not the production mode")
        if self._floor.build_sha256 != binary_sha256 or self._run.build_sha256 != binary_sha256:
            p.append("the floor or the run names another build than the driver's")
        w = self._write_identity
        if {k: w.get(k) for k in floor_mod.RUN_FIELDS} != self._run.identity():
            p.append("the write-time identity is not the run's")
        if not (isinstance(w.get("simulation_uuid"), str) and w["simulation_uuid"].strip()):
            p.append("the write-time identity has no simulation UUID")
        cfg = self._reducer_cfg
        if getattr(cfg, "floor", None) != self._floor or getattr(cfg, "run", None) != self._run:
            p.append("the reducer's configuration is on another floor or run")
        kw = self._reference_kw
        if tuple(kw.get("decision_z", (22.0, 18.0))) != tuple(getattr(cfg, "decision_z", ())):
            p.append("the reference and the reducer use other decision redshifts")
        if kw.get("min_members", 32) != getattr(cfg, "min_members", None):
            p.append("the reference and the reducer use another minimum group size")
        if tuple(kw.get("radii", (0.05, 0.1, 0.2))) != tuple(getattr(cfg, "fixed_radii", ())) \
                or kw.get("dr", 0.02) != getattr(cfg, "shell_dr", None):
            p.append("the reference and the reducer use other aperture radii or shell width")
        pol = self._products
        if isinstance(pol, Stg04Products) and (pol.decision_z != tuple(getattr(cfg, "decision_z", ()))
                                               or pol.min_members != getattr(cfg, "min_members", None)):
            p.append("the product policy's settings are not the reducer's")
        if set(kw) & {"floor", "run", "prev"}:
            p.append("the reference options name a floor, a run or a history of their own")
        return p


def write_provenance_problems(root, transition, binary_sha256, analysis):
    """The write-time identity against the run's own sealed transition dump (Dots, Dec 26 12:33
    UTC, item 1): the seal authenticates, and the dump's MetaDataSimulationUUID is the identity's."""
    from experiments.stg04_3d.driver import dump_seal as ds
    from experiments.stg04_3d.readers import enzo as enzo_reader
    path = transition.get("path")
    if not isinstance(path, str):
        return ["the transition names no dump"]
    path = path if os.path.isabs(path) else os.path.join(root, path)
    try:
        bad, _ = ds.authenticate(root, path, transition.get("digest"), binary_sha256)
    except (OSError, ValueError) as e:
        return [f"the transition dump does not authenticate: {e}"]
    if bad:
        return ["the transition dump does not authenticate: " + "; ".join(bad)]
    try:
        sim = enzo_reader.read_params(path).get("MetaDataSimulationUUID")
    except (OSError, ValueError) as e:
        return [f"the transition dump's parameters do not read: {e}"]
    if not sim or sim != analysis.write_identity.get("simulation_uuid"):
        return ["the write-time identity's simulation UUID is not the transition dump's"]
    return []


def _processor(analysis, root, h5, run_digest):
    from experiments.stg04_3d.driver import processing
    if analysis.passes is not None or analysis.read is not None:
        passes, read = analysis.passes, analysis.read
    else:
        from experiments.stg04_3d.readers import enzo as enzo_reader
        from experiments.stg04_3d.reducer import pipeline
        from experiments.stg04_3d.reference import record
        cfg, kw, fl, run = analysis.reducer_cfg, analysis.reference_kw, analysis.floor, analysis.run
        ident, mode = analysis.write_identity, analysis.mode      # frozen copies, made once here
        passes = {"reducer": lambda snap, prev: pipeline.reduce(snap, cfg, prev),
                  "reference": lambda snap, prev: record.build(snap, floor=fl, run=run, prev=prev, **kw)}
        read = lambda p: enzo_reader.read_snapshot(p, h5, ident, mode)  # noqa: E731
    dg = analysis.digests()
    return processing.PairProcessor(os.path.join(root, "records"), passes, read, run_digest,
                                    {"reducer": dg["reducer"], "reference": dg["reference"]},
                                    products=analysis._products, product_check=analysis.product_check,
                                    tolerances=analysis.tolerances)


def _retention(role, analysis):
    """The run's deletion gate for one save (gates.deletion_allowed: retained kinds never, T2 and
    T2b ordinary transients, the main run only on T2's evidence or a waiver), with the run's own
    retained saves held; dense T2b saves are its transients."""
    held, ev, wv = frozenset(analysis.retained_saves), analysis.evidence, analysis.waiver   # frozen copies

    def gate(k, kind):
        if k in held:
            return False, f"save {k} is retained by the run's policy"
        return gates.deletion_allowed("transient" if kind in ("transient", "dense") else kind, True, True,
                                      role, ev, wv)
    return gate


def build_segment2(role, out, binary, ranks, sched, transition, execute, **kw):
    """Segment 2 for T2 or the main run (_segment2). T2b is refused here: it is built by build_t2b
    from T2's run directory alone, so no caller-made source record or staging step reaches it."""
    if role == "T2b" or "t2b_from" in kw or "t2b_source" in kw:
        raise ValueError("T2b is built by build_t2b, which authenticates T2's records and stages "
                         "T2's save only once T2b's run is admitted")
    return _segment2(role, out, binary, ranks, sched, transition, execute, **kw)


def _segment2(role, out, binary, ranks, sched, transition, execute, *, write_check,
                   memory_plan, sizes, binary_sha256, phases=None, cfg=None, fixture=False,
                   measure=free_gb, clock=time.time, h5py=None, readback_approval=None,
                   schema_kw=None, free_bytes=None, stop_s_for=None, alive=None,
                   wall_cap_s=eo.DAY_S, limits=None, source=None, analysis=None,
                   launch_sha256=None, ic_digests=None, t2b_from=None, launcher=None):
    """Segment 2 for T2, T2b or the main run, from segment 1's sealed transition dump.

    - One run root shared with segment 1 (out/segment1): every seal and attempt in one place.
    - The binary's SHA-256 is computed from the file and must equal binary_sha256.
    - The run's keyed ledger on disk; the runner's one absolute deadline per attempt bounds the
      adapter's launch and the verifier's reloads.
    - Each chunk's StopCPUTime from stop_budget with the measured phases (verify_s covering
      verification and sealing) against the wall cap, shortened by the time left; the same cap
      bounds the runner's attempt deadline and promotion check. A pinned stop_s_for is refused
      outside a fixture. The cap, the phases and whether the stop is pinned are in the identity.
    - The executable's SHA-256 is checked again immediately before every launch and reload.
    - The real verifier (its hashes seal each chosen dump) and the real comparator, with the
      same frozen schema and scratch, for same-cycle peers.
    - The memory plan: its static part (all but the fresh RAM and in-use readings) is fixed at
      build and its digest is in the run identity, with the ranks, the build, the sizes, the
      schema, the write check and the transition; every gate checks the live plan against it, the
      rank count actually launched, the file the chunk will read, and never the first-launch
      allowance.
    - Space: free space on the run's volume and the scratch volume for two samples (one may be a
      coincident peer), one checkpoint and one partial write, above the 20 GB margin.
    - A durable log (out/segment2-log.jsonl, its directory synced on creation) of every verdict
      and stop budget, each with the chunk, attempt, dump path and the run identity's digest.
    - The comparator gets the attempt's absolute deadline, the clock, the free-space source and
      the limits the verifier gets, so a long comparison is bounded, not only checked after.
    - The schedule must be the generator's (cfg) unless fixture=True, a fixture schedule. A T2b
      schedule is checked against T2's (source = (T2's schedule, T2's config, T2's seal digest
      of the start save)), which the identity names.
    The reducer and reference pass are not wired here (they need the Enzo snapshot reader)."""
    import hashlib
    from experiments.stg04_3d.driver import segment2 as s2
    if role not in ("T2", "T2b", "main"):
        raise ValueError(f"{role} has no segment 2")
    t2src = None
    if role == "T2b":
        # T2's records read and authenticated here, from T2's directory alone (no effects)
        if t2b_from is None or sched is not None or transition is not None or source is not None:
            raise ValueError("T2b is built by build_t2b from T2's run directory alone, never from a "
                             "schedule, source record or staging step given to it")
        t2src = _t2_source(*t2b_from, out=out, binary_sha256=binary_sha256, fixture=fixture,
                           write_check=write_check, schema_kw=schema_kw)
        sched, source = t2src["sched"], t2src["source"]
    elif t2b_from is not None:
        raise ValueError("only T2b runs from T2's directory")
    if (role == "T2b") != ("source" in sched) or (role == "T2b") != (source is not None):
        raise ValueError("T2b, and only T2b, runs a schedule from T2's, with T2's schedule as its source")
    if cfg is None and not fixture:
        raise ValueError("a production segment 2 needs the generator's run config for its schedule")
    if memory_plan is None:
        raise ValueError("a launch needs the sealed memory plan (driver/memory_budget)")
    if stop_s_for is None and phases is None:
        raise ValueError("segment 2 needs the measured chunk phases for its stop budget")
    if stop_s_for is not None and not fixture:
        raise ValueError("a pinned StopCPUTime is for fixtures only")
    if not fixture:
        if analysis is None:
            raise ValueError("a production segment 2 needs its analysis step (Analysis)")
        bad = analysis.production_problems(binary_sha256, launch_sha256)
        if not bad:
            # T2b: against T2's authenticated start save in T2's root, before admission or any
            # staging (item 3); the others: their own sealed transition
            bad = write_provenance_problems(t2src["t2_root"], {k: t2src["entry"][k] for k in ("path", "digest")},
                                            binary_sha256, analysis) if t2src else \
                write_provenance_problems(os.path.join(out, "segment1"), transition, binary_sha256, analysis)
        if bad:
            raise ValueError("the analysis inputs cannot drive this production run: " + "; ".join(bad))
    import math
    if not (isinstance(wall_cap_s, (int, float)) and not isinstance(wall_cap_s, bool)
            and math.isfinite(wall_cap_s) and 0 < wall_cap_s <= eo.DAY_S):
        raise ValueError(f"the wall cap must be finite, positive and at most {eo.DAY_S:g} s")
    cap = float(wall_cap_s)
    binary = os.path.realpath(binary)            # one canonical build path, for argv and every hash
    if not os.path.isfile(binary) or enzo_chunk.sha256(binary) != binary_sha256:
        raise ValueError("the executable is not the build named (its SHA-256)")
    live = lambda p: {k: v for k, v in p.items() if k not in ("ram_bytes", "others_bytes")}
    plan0 = memory_plan()
    static = json.loads(json.dumps(live(plan0), sort_keys=True))
    bad = []
    if plan0.get("ranks") != int(ranks):
        bad.append(f"the plan is for {plan0.get('ranks')!r} ranks, the launch uses {ranks}")
    if plan0.get("binary_sha256") != binary_sha256:
        bad.append("the plan names another build")
    if bad:
        raise ValueError("the memory plan does not describe this launch: " + "; ".join(bad))
    digest = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True, default=repr).encode()).hexdigest()
    # the run is admitted before anything of segment 2 is made: its lock, then its manifest bound
    # to the plan this builder derives itself (overlap step 2b-2 part 2 W1; Dots, Dec 27 10:57 UTC)
    from experiments.stg04_3d.driver import run_id
    if not fixture and not PRODUCTION_OPEN:
        raise ValueError("production runs are closed until the overlap integration is accepted")
    if not fixture and not launcher:
        raise ValueError("a production run names its approved launcher")
    if not fixture and cap != eo.DAY_S:
        raise ValueError("a production segment 2 uses the approved one-day wall cap")
    if role == "T2b":
        init = {"t2": {**t2src["record"], **({"fixture": True} if fixture else {})}}
    else:
        if not fixture and not ic_digests:
            raise ValueError(f"{role} needs the IC digests its segment-1 run was bound to")
        init = {"ics": dict(ic_digests or {}), **({"fixture": True} if fixture else {})}
    adopted = []
    if fixture and role != "T2b":   # a fixture's stand-in for its segment-1 run, recorded once
        old = run_id._read_manifest(os.path.join(os.path.realpath(out), run_id.MANIFEST)) \
            if os.path.isdir(out) else None
        adopted = old["plan"]["policies"].get("fixture_adopted", []) if old else run_id.artifacts(out)
    config = json.loads(json.dumps(
        {"cfg": None if cfg is None else repr(cfg), "schema": schema_kw, "write_check": write_check,
         "sizes": {"transient": sizes.transient, "retained": sizes.retained},
         "analysis": None if analysis is None else analysis.digests(), "readback_approval": readback_approval,
         "limits": limits}, sort_keys=True, default=repr))      # canonical: its digest is the plan's
    plan = common_plan(
        role, out, binary_sha256, ranks, cap if fixture else eo.DAY_S, init, static, config,
        {"segments": ["segment2"] if role == "T2b" else ["segment1", "segment2"], "retention": role,
         "fixture": bool(fixture), **({"fixture_adopted": adopted} if adopted else {})},
        launcher=launcher)
    # T2 and main: their segment-1 run publishes the manifest; production never creates it here
    run = Run(out, plan, create=bool(fixture) or role == "T2b", fixture=fixture, adopt=bool(adopted),
              binary=binary)
    own = True
    try:
        if t2src is not None:                     # T2b: T2's save staged only now, under the admitted run
            transition = run.guard(_stage_t2b)(t2src, out, binary_sha256)
        # segment 2's own binding, chained to the manifest, before any of its effects: the
        # generated schedule and the exact transition seal, the stop basis and the cap
        identity = {"schedule_digest": sched["digest"], "binary_sha256": binary_sha256, "run": role,
                    "run_nonce": run.nonce,
                    "ranks": int(ranks), "memory_plan_sha256": digest(static),
                    "sizes": {"transient": sizes.transient, "retained": sizes.retained},
                    "schema_sha256": digest(schema_kw or {}), "write_check": write_check,
                    "transition": {k: transition.get(k) for k in ("path", "digest")},
                    "fixture_schedule": bool(fixture), "wall_cap_s": cap, "stop_pinned": stop_s_for is not None,
                    "source": None if source is None else {**sched["source"], "t2_seal_digest": source[2],
                                                           "t2_sparse_journal": bool(source[3:] and source[3])},
                    "phases": None if phases is None else {k: getattr(phases, k) for k in
                                                           ("startup_s", "compute_s", "post_sample_s",
                                                            "write_s", "verify_s", "basis")},
                    "analysis": None if analysis is None else analysis.digests()}
        run.bind_segment("segment2-binding.json", {
            "config": config, "identity_sha256": digest(identity),   # bound at publication (item 2)
            "schedule_digest": sched["digest"], "transition": {k: transition.get(k) for k in ("path", "digest")},
            "wall_cap_s": cap, "stop_pinned": stop_s_for is not None,
            "phases": None if phases is None else {k: getattr(phases, k) for k in
                                                   ("startup_s", "compute_s", "post_sample_s", "write_s",
                                                    "verify_s", "basis")},
            "source": None if source is None else {"t2_schedule_digest": source[0]["digest"],
                                                   "t2_seal_digest": source[2]}})
        execute = run.guard(execute)              # every launch and reload, the run checked first
        h5 = h5py or _h5py()
        root = os.path.join(out, "segment1")
        scratch = os.path.join(out, "evidence")
        os.makedirs(root, exist_ok=True)
        os.makedirs(scratch, exist_ok=True)
        ledger = Ledger(os.path.join(out, LEDGER), BUDGET_H[role], identity=role)
        log_path = os.path.join(out, "segment2-log.jsonl")
        holder = []
        deadline = lambda: holder[0].deadline_now if holder else None
        ident = {}

        def log(kind, rec):
            run.check()                           # a log line is a protected write too
            fresh = not os.path.exists(log_path)
            with open(log_path, "a") as f:
                f.write(json.dumps({"kind": kind, "identity_sha256": ident.get("digest"), **rec},
                                   sort_keys=True) + "\n")
                f.flush()
                os.fsync(f.fileno())
            if fresh:
                fd = os.open(out, os.O_RDONLY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)

        def rehash(timeout):
            """The executable's bytes, then what is left of the attempt's deadline after hashing them:
            the timeout given was computed before the hash (Dots' 15:47 UTC review, item 3)."""
            run.launch_check()                    # the run, its executables and code, inside the cap
            if enzo_chunk.sha256(binary) != binary_sha256:
                raise chain.Failure("the executable changed: it is not the build named (its SHA-256)")
            d = deadline()
            if d is None:
                return timeout
            left = d - clock()
            if left <= 0:
                raise chain.Failure("the attempt's deadline passed while the executable was checked")
            return left if timeout is None else min(timeout, left)
        import inspect
        if "marker" in inspect.signature(execute).parameters:
            def checked(argv, cwd, timeout=None, on_start=None, marker=None):
                return execute(argv, cwd, timeout=rehash(timeout), on_start=on_start, marker=marker)
        else:
            def checked(argv, cwd, timeout=None, on_start=None):
                return execute(argv, cwd, timeout=rehash(timeout), on_start=on_start)
        extra = {} if alive is None else {"alive": alive, "group_alive": lambda pid: False, "marked": lambda m: []}

        def adapter_for(i):
            a = s2.chunk_adapter(root, binary, ranks, None, sched, i, binary_sha256, execute=checked,
                                 stop_s_for=stop_s_for, clock=clock, deadline=deadline, phases=phases,
                                 wall_cap_s=cap)
            a.run_nonce = run.nonce
            for k, v in extra.items():
                setattr(a, k, v)
            inv = a.invoke
            for name in ("close_attempt", "reconcile", "defer_charge", "seal"):
                if hasattr(a, name):              # every state write of the attempt, the run checked first
                    setattr(a, name, run.guard(getattr(a, name)))

            def invoke(resume, interval):
                run.check()                       # before the attempt directory or any staging
                err = None
                try:
                    return inv(resume, interval)
                except BaseException as e:
                    err = e
                    raise
                finally:
                    if a.budgets:
                        try:
                            att = a.current_attempt() if hasattr(a, "current_attempt") else None
                            log("stop_budget", {"chunk": i, "attempt": att and os.path.basename(str(att)),
                                                **a.budgets[-1]})
                        except Exception as w:    # the launch's own outcome (a containment pause) stands
                            if err is None:
                                raise chain.StopRun(f"the stop budget could not be logged: {w}") from w
            a.invoke = invoke
            return a
        reload_exec = adapter_for(1).reload_execute(checked)
        verify0 = enzo_verify.make_verifier(h5, lambda p: os.path.dirname(os.path.dirname(p)), binary, ranks,
                                            scratch, reload_exec, mode=write_check,
                                            readback_approval=readback_approval, schema_kw=schema_kw,
                                            free_bytes=free_bytes, clock=clock, deadline=deadline,
                                            limits=limits)

        @run.guard
        def verify(p):
            v = verify0(p)
            rel = os.path.relpath(p, root)
            log("verdict", {"path": rel, "attempt": rel.split(os.sep)[0], "ok": v.ok, "problems": v.problems,
                            "hashes": v.hashes, "restart": getattr(v, "restart", None)})
            return dict(v.hashes) if v.ok and v.hashes else None

        @run.guard
        def compare(a, b):
            d = enzo_verify.compare_dumps(h5, a, b, schema_kw=schema_kw or {},
                                          scratch=os.path.join(scratch, "compare"), deadline=deadline(),
                                          clock=clock, free_bytes=free_bytes, limits=limits)
            log("compare", {"a": os.path.relpath(a, root), "b": os.path.relpath(b, root), "differences": d})
            return d

        def pause(why):
            raise chain.StopRun(why)
        need = 2 * sizes.retained + 2 * sizes.transient + gates.MARGIN_GB

        def gate():
            for where in (out, scratch):
                have = measure(where)
                if have < need:
                    raise chain.StopRun(f"segment-2 write gate on {where}: {have:.1f} GB free, {need:.1f} GB needed")
            r = holder[0].resume
            with open(os.path.join(root, r["path"])) as f:
                text = f.read()
            plan = memory_plan()
            bad = []
            if json.loads(json.dumps(live(plan), sort_keys=True)) != static:
                bad.append("the live plan is not the sealed one")
            if plan.get("ranks") != int(ranks):
                bad.append(f"the live plan is for {plan.get('ranks')!r} ranks, the launch uses {ranks}")
            bad += memory_budget.parameter_problems(plan, text) + memory_budget.launch_problems(
                plan, first_launch=False, binary_sha256=binary_sha256)
            if bad:
                raise chain.StopRun("memory budget: " + "; ".join(bad))
        write, read = s2.journal_file(os.path.join(out, "segment2.json"))
        write = run.guard(write)                  # every journal write: a promotion, a release, a debit intent
        ident["digest"] = digest(identity)
        runner = s2.Segment2Runner(sched, root, adapter_for, verify, run.guard(lambda p, files: s2.delete_sealed(p, files)),
                                   pause, clock, write, identity, cfg=cfg, gate=gate, charge=run.guard(ledger.charge),
                                   remaining_s=ledger.remaining_s, charged=ledger.charged,
                                   charged_under=ledger.charged_under, compare=compare, interval_s=cap,
                                   source=None if source is None else tuple(source[:2]))
        if analysis is not None:
            runner.processor = Guarded(run, _processor(analysis, out, h5, ident["digest"]))
            runner.retention = _retention(role, analysis)
            runner.free_bytes = lambda: shutil.disk_usage(root).free
        holder.append(runner)
        if os.path.exists(os.path.join(out, "segment2.json")):
            runner.load(read())
        else:
            runner.start(transition)
        return runner, {"run": run, "ledger": ledger, "need_gb": need, "journal": read, "log": log_path}
    except BaseException:
        if own:
            run.close()
        raise


def t2_source_problems(st, t2_sched, j, binary_sha256, t2_root):
    """Problems with taking T2's journaled save j as T2b's start (Dots' 16:13 and 16:33 UTC
    reviews): the journal is a whole segment-2 state with T2's identity on the generator's
    schedule, the same build, and fixture_schedule and stop_pinned exactly false; its saves are a
    unique prefix 0, 1, 2, ... anchored at the identity's transition, at T2's scheduled sample
    paths, with finite times and cycles strictly increasing and 64-hex seal digests, and a resume
    coherent with them; every save's seal manifest authenticates (from the seal alone, so a
    sample released later stays provable) with this build, its checkpoint lines a phase-1
    redshift stop at that save's redshift and at the entry's cycle and time; it reaches save j,
    whose dump itself authenticates and whose native metadata is T2's save j after save j - 1 (or
    the z = 30 transition)."""
    import math
    import re as _re
    from experiments.stg04_3d.driver import dump_seal as ds
    from experiments.stg04_3d.driver import sample_schedule as ss
    from experiments.stg04_3d.driver import segment2 as s2
    hex64 = _re.compile(r"^[0-9a-f]{64}$")
    p = [f"T2's journal lacks {k}" for k in s2.STATE if k not in st]
    if p:
        return p
    idt, done = st["identity"], st["done"]
    if not isinstance(idt, dict) or not isinstance(done, list):
        return ["T2's journal identity or saves are malformed"]
    if idt.get("run") != "T2" or idt.get("schedule_digest") != t2_sched["digest"]:
        p.append("the journal is not T2's on the generator's T2 schedule")
    if idt.get("binary_sha256") != binary_sha256:
        p.append("T2 ran another build")
    if idt.get("fixture_schedule") is not False or idt.get("stop_pinned") is not False:
        p.append("T2's identity does not state a production schedule and an unpinned stop")
    n = len(t2_sched["saves"])
    if (not done or len(done) > n or any(not isinstance(x, dict) for x in done)
            or [x.get("i") for x in done] != list(range(len(done)))):
        return p + ["T2's saves are not a prefix 0, 1, 2, ... of its schedule"]
    tr = idt.get("transition")
    if not isinstance(tr, dict) or {k: done[0].get(k) for k in ("path", "digest")} != tr:
        p.append("T2's first save is not its identity's transition")
    for x in done:
        if not isinstance(x.get("path"), str) or not isinstance(x.get("digest"), str) or not hex64.match(x["digest"]):
            p.append(f"T2's save {x['i']} has no path or no seal digest")
        elif x["i"] and x["path"].split("/")[-2:] != list(ss.sample_name(x["i"], t2_sched)):
            p.append(f"T2's save {x['i']} is not at its scheduled sample path")
    if p:
        return p
    paths = [x["path"] for x in done]
    if len(set(paths)) != len(paths):
        p.append("a T2 path appears twice")
    cyc = [x.get("cycle") for x in done]
    if any(not isinstance(c, int) or isinstance(c, bool) for c in cyc) or any(b <= a for a, b in zip(cyc, cyc[1:])):
        p.append("T2's cycles do not increase")
    ts = []
    for x in done:
        try:
            t = float(x.get("time"))
        except (TypeError, ValueError):
            t = float("nan")
        if not isinstance(x.get("time"), str) or not math.isfinite(t):
            p.append(f"T2's save {x['i']} has no finite time")
        ts.append(t)
    if not p and any(not b > a for a, b in zip(ts, ts[1:])):
        p.append("T2's times do not increase")
    r = st.get("resume")
    if not isinstance(r, dict) or r.get("kind") not in ("save", "checkpoint"):
        p.append("T2's journal has no coherent resume point")
    elif r["kind"] == "save" and {k: r.get(k) for k in ("i", "path", "digest", "cycle", "time")} != done[-1]:
        p.append("T2's resume is a save but not its last one")
    elif r["kind"] == "checkpoint" and not (isinstance(r.get("cycle"), int) and r["cycle"] > done[-1]["cycle"]):
        p.append("T2's resume checkpoint is not after its last save")
    if p:
        return p
    for x in done:                                       # every save's lineage, from its seal
        q, m = ds.sealed_manifest(t2_root, os.path.join(t2_root, x["path"]), x["digest"], binary_sha256)
        if q:
            p.append(f"T2's save {x['i']}: " + "; ".join(q))
            continue
        prm = m["params"]
        z = ss._float(prm.get("CosmologyCurrentRedshift"))
        if prm.get("Stg04CheckpointPhase", "").strip() != "1" or prm.get("Stg04CheckpointReason", "").strip() != "1":
            p.append(f"T2's save {x['i']} was not sealed as a phase-1 redshift stop")
        if z is None or not abs(z - float(t2_sched["saves"][x["i"]]["z"])) <= 1e-9:
            p.append(f"T2's save {x['i']} was not sealed at its redshift")
        if prm.get("InitialCycleNumber") != str(x["cycle"]) or prm.get("InitialTime") != x["time"]:
            p.append(f"T2's save {x['i']} was not sealed at its journaled cycle and time")
    if j >= len(done):
        return p + [f"T2 has not verified its save {j}, T2b's start"]
    if p:
        return p
    e = done[j]
    src = os.path.join(t2_root, e["path"])
    q, _ = ds.authenticate(t2_root, src, e["digest"], binary_sha256)     # before reading it
    if q:
        return ["T2's start dump does not authenticate: " + "; ".join(q)]
    prm = enzo_chunk.read_params(src)
    if j == 0:
        z = ss._float(prm.get("CosmologyCurrentRedshift"))
        if z is None or not abs(z - 30.0) <= 1e-9 or prm.get("InitialTime") != prm.get("StopTime"):
            p.append("T2's transition is not at z = 30 at its own stop")
    else:
        p += ss.dump_problems(t2_sched, j, prm, e["path"], done[j - 1]["cycle"], done[j - 1]["time"])
    if prm.get("InitialCycleNumber") != str(e["cycle"]) or prm.get("InitialTime") != e["time"]:
        p.append("T2's start dump is not its journal entry (cycle or time)")
    return p


def ss_sample_name(i, sched):
    from experiments.stg04_3d.driver import sample_schedule as ss
    return ss.sample_name(i, sched)


def build_t2b(out_t2, out, binary, ranks, t2_cfg, first_e1_myr, execute, *, fixture_t2=False, **kw):
    """T2b (plan section 4) from T2's own run: T2's sealed schedule (the generator's for T2), T2's
    whole segment-2 journal (t2_source_problems), the generator's T2b plan for the first sampled
    E1 time (finite, after T2's transition and by z = 16), and T2's journaled save at the plan's
    start, staged by hard links into T2b's own run root (distinct from T2's, neither inside the
    other) and resealed there. T2b keeps its own journal, ledger (8 hours) and log in out.
    fixture_t2=True accepts a sparse T2 journal (the selected entry only), for fixtures only.
    The E1 time is still an input here: binding it to T2's reduced record waits for the reducer."""
    from experiments.stg04_3d.params import generator as g
    # the one controlled path (Dots, Dec 30 18:23 UTC, item 1): only T2's directory and the
    # generator's inputs go in; T2's records are authenticated, and its save staged and checked,
    # inside the segment-2 builder, never from a record or a staging callable a caller supplies
    return _segment2("T2b", out, binary, ranks, None, None, execute, cfg=g.VARIANTS["T2b"],
                     t2b_from=(out_t2, t2_cfg, first_e1_myr, bool(fixture_t2)), **kw)


T2_CONFIG_KEYS = ("cfg", "schema", "write_check", "sizes", "analysis", "readback_approval", "limits")


def _t2_source(out_t2, t2_cfg, first_e1_myr, fixture_t2, *, out, binary_sha256, fixture, write_check,
               schema_kw):
    """T2's run records for T2b, read only and authenticated together: T2's sealed schedule, its
    whole journal (t2_source_problems), its manifest and segment-2 binding as one run, the
    configuration and run identity T2 bound at publication (each compared with what is derived
    here independently), and the verified retained start save. Returns T2b's schedule, the start
    entry, T2's run root, the source record and the source tuple; ValueError otherwise."""
    from experiments.stg04_3d.driver import sample_schedule as ss
    from experiments.stg04_3d.driver import segment2 as s2
    from experiments.stg04_3d.driver import dump_seal as ds
    from experiments.stg04_3d.driver import run_id
    if getattr(t2_cfg, "name", None) != "T2":
        raise ValueError("T2b runs from T2's configuration")
    a, b = os.path.realpath(out_t2), os.path.realpath(os.path.abspath(out))
    if os.path.islink(os.path.abspath(out)):
        raise ValueError("T2b's output is a link")
    if a == b or b.startswith(a + os.sep) or a.startswith(b + os.sep):
        raise ValueError("T2b's output must be distinct from T2's and neither inside the other")
    if fixture_t2 and not fixture:
        raise ValueError("a fixture T2 journal is for a fixture T2b only")
    t2_sched = ss.sealed(t2_cfg)
    _, read = s2.journal_file(os.path.join(out_t2, "segment2.json"))
    if not os.path.exists(os.path.join(out_t2, "segment2.json")):
        raise ValueError("T2 has no segment-2 journal")
    st = read()
    sched = ss.t2b_from_t2(t2_sched, t2_cfg, first_e1_myr)
    j = sched["source"]["save"]
    t2_root = os.path.join(out_t2, "segment1")
    idt = st.get("identity", {})
    if fixture_t2:
        if idt.get("run") != "T2" or idt.get("schedule_digest") != t2_sched["digest"]:
            raise ValueError("the journal is not T2's on the generator's T2 schedule")
        if idt.get("binary_sha256") != binary_sha256:
            raise ValueError("T2 ran another build")
        entry = next((x for x in st.get("done", []) if x.get("i") == j), None)
        if entry is None:
            raise ValueError(f"T2 has not verified its save {j}, T2b's start")
    else:
        bad = t2_source_problems(st, t2_sched, j, binary_sha256, t2_root)
        if bad:
            raise ValueError("T2's journal does not give T2b's start: " + "; ".join(bad))
        entry = st["done"][j]
    # the start save itself, authenticated in T2's root now (its seal and this build)
    try:
        bad, _ = ds.authenticate(t2_root, os.path.join(t2_root, entry["path"]), entry.get("digest"), binary_sha256)
    except (OSError, ValueError, ds.SealError) as e:
        bad = [str(e)]
    if bad:
        raise ValueError("T2's start save does not authenticate: " + "; ".join(bad))
    root = os.path.join(out, "segment1")
    try:
        ds.plain_new_path(root)                    # no linked ancestor of out, before makedirs
    except ds.SealError as e:
        raise ValueError(str(e)) from e
    for x in (out, root):                          # plain directories (only read here)
        if os.path.lexists(x) and (os.path.islink(x) or not os.path.isdir(x)):
            raise ValueError(f"{x} is not a plain directory")
    try:
        t2m = run_id._read_manifest(os.path.join(out_t2, run_id.MANIFEST))
        t2b_ = None if t2m is None else run_id.read_successor(out_t2, "segment2-binding.json", t2m)
    except run_id.RunIdError as e:
        raise ValueError(f"T2's run records: {e}") from e
    if t2m is None and not fixture_t2:
        raise ValueError("T2 has no run manifest")
    source = (t2_sched, t2_cfg, entry["digest"], bool(fixture_t2))
    if t2m is None:                                # a sparse fixture T2 only
        return {"sched": sched, "entry": entry, "t2_root": t2_root, "source": source,
                "record": _T2bSource(None, None, None, t2_sched["digest"], None, entry["digest"]).record()}
    plan_t2, bad = t2m["plan"], []
    if plan_t2["role"] != "T2":
        bad.append("the manifest is another role's")
    if plan_t2["binary_sha256"] != binary_sha256:
        bad.append("the manifest names another build")
    if idt.get("run") != "T2":
        bad.append("the journal is not T2's")
    if idt.get("run_nonce") != t2m["nonce"]:
        bad.append("the journal is not the manifest's run (its nonce)")
    if t2b_.get("schedule_digest") != t2_sched["digest"] or idt.get("schedule_digest") != t2_sched["digest"]:
        bad.append("the binding or the journal is on another schedule")
    if t2b_.get("transition") != idt.get("transition") or not idt.get("transition"):
        bad.append("the binding's transition is not the journal's")
    for k, want in (("ranks", plan_t2["ranks"]), ("memory_plan_sha256", plan_t2["memory_plan_sha256"])):
        if (k in idt or not fixture) and idt.get(k) != want:
            bad.append(f"the journal's {k} is not the manifest's")
    # the configuration and identity T2 bound at publication (item 2): the binding's canonical
    # config is the manifest's (its digest), its generator config is T2's as derived here, the
    # generator's code is this checkout's, and the journal's identity is the one bound
    cfg_b = t2b_.get("config")
    if not (isinstance(cfg_b, dict) and set(cfg_b) == set(T2_CONFIG_KEYS)):
        bad.append("the binding carries no canonical T2 configuration")
        cfg_b = {}
    elif _digest(cfg_b) != plan_t2["config_sha256"]:
        bad.append("the binding's configuration is not the manifest's (its digest)")
    if cfg_b and cfg_b.get("cfg") != repr(t2_cfg):
        bad.append("T2 ran another generator configuration")
    if plan_t2["generator_sha256"] != _digest(_files_sha256(GENERATOR_FILES)):
        bad.append("T2's generator code is not this checkout's")
    if t2b_.get("identity_sha256") != _digest(idt):
        bad.append("the journal's identity is not the one T2 bound")
    if cfg_b:
        for k, want in (("schema_sha256", _digest(cfg_b["schema"] or {})), ("write_check", cfg_b["write_check"]),
                        ("sizes", cfg_b["sizes"]), ("analysis", cfg_b["analysis"]),
                        ("wall_cap_s", t2b_.get("wall_cap_s")), ("phases", t2b_.get("phases")),
                        ("stop_pinned", t2b_.get("stop_pinned"))):
            if idt.get(k) != want:
                bad.append(f"the journal's {k} is not the one T2 bound")
        if t2b_.get("wall_cap_s") != plan_t2["wall_cap_s"]:
            bad.append("the binding's wall cap is not the manifest's")
        if write_check != cfg_b["write_check"] or _digest(schema_kw or {}) != _digest(cfg_b["schema"] or {}):
            bad.append("T2b's write check or schema is not T2's")
    if not fixture:                                # a production T2b from a production T2 only
        # what the production builders themselves require of T2, exactly (Dots, Dec 30 18:51 UTC,
        # item 1): its bound initial conditions, its analysis step, its policies and booleans
        if plan_t2["policies"] != {"segments": ["segment1", "segment2"], "retention": "T2", "fixture": False}:
            bad.append("the T2 manifest's policies are not a production T2's")
        ics = plan_t2["initial_source"].get("ics")
        if set(plan_t2["initial_source"]) != {"ics"} or not (isinstance(ics, dict) and ics):
            bad.append("the T2 manifest does not bind its initial conditions")
        if not (cfg_b.get("analysis") and idt.get("analysis")):
            bad.append("T2 ran without its analysis step")
        if not cfg_b.get("cfg"):
            bad.append("T2 ran without the generator's configuration")
        if idt.get("fixture_schedule") is not False or idt.get("stop_pinned") is not False \
                or t2b_.get("stop_pinned") is not False or idt.get("source") is not None:
            bad.append("the T2 journal does not state a production schedule and stop")
    if bad:
        raise ValueError("T2's run records are not one run: " + "; ".join(bad))
    rec = _T2bSource(t2m["nonce"], run_id.digest(t2m), run_id.digest(t2b_), t2_sched["digest"],
                     json.loads(json.dumps(idt["transition"])), entry["digest"]).record()
    return {"sched": sched, "entry": entry, "t2_root": t2_root, "source": source, "record": rec}


def _stage_t2b(src, out, binary_sha256):
    """T2's start save staged into T2b's root (segment2.stage_start), then the staged copy checked
    against the retained source: both authenticate, with the same file names and hashes, the same
    dump name, cycle and time (Dots, Dec 30 18:23 UTC, item 1). Under T2b's admitted run only."""
    from experiments.stg04_3d.driver import segment2 as s2
    from experiments.stg04_3d.driver import dump_seal as ds
    root = os.path.join(out, "segment1")
    os.makedirs(root, exist_ok=True)
    entry, t2_root = src["entry"], src["t2_root"]
    staged = s2.stage_start(t2_root, entry, binary_sha256, root)
    p1, f1 = ds.authenticate(t2_root, os.path.join(t2_root, entry["path"]), entry["digest"], binary_sha256)
    p2, f2 = ds.authenticate(root, os.path.join(root, staged["path"]), staged["digest"], binary_sha256)
    bad = p1 + p2
    if not bad and {n: v["sha256"] for n, v in f1.items()} != {n: v["sha256"] for n, v in f2.items()}:
        bad.append("the staged files are not T2's (names or hashes)")
    if os.path.basename(staged["path"]) != os.path.basename(entry["path"]) or \
            (staged["cycle"], staged["time"]) != (entry["cycle"], entry["time"]):
        bad.append("the staged start is not T2's save (name, cycle or time)")
    if bad:
        raise chain.StopRun("T2b's staged start is not T2's retained save: " + "; ".join(bad))
    return staged


class _T2bSource:
    """T2's authenticated run records for T2b, made only inside _t2_source after it has checked them
    and kept only as their record (never accepted from a caller):
    T2's nonce, its manifest's and segment-2 binding's digests, its schedule, its transition and
    the start save's seal digest."""
    __slots__ = ("nonce", "manifest_sha256", "binding_sha256", "schedule_digest", "transition", "seal_digest")

    def __init__(self, *values):
        for k, v in zip(self.__slots__, values):
            object.__setattr__(self, k, v)

    def __setattr__(self, k, v):
        raise AttributeError("T2's source records are fixed")

    def record(self):
        return {k: getattr(self, k) for k in self.__slots__}


def run_segment2(runner):
    """Every save in order under the run's failure rule (one retry from the last verified save;
    a second failure, or a terminal one, raises segment2.Terminal), then the drain under the same
    rule, then complete(): returns the done list, or raises."""
    while len(runner.done) < len(runner.sched["saves"]):
        runner.advance()                   # a first failure is journaled and retried
    runner.finish()
    if not runner.complete():
        raise chain.StopRun("segment 2 is not complete: an attempt or a release is still open")
    return runner.done


def _h5py():
    import h5py  # the approved venv on yixin
    return h5py


def enzo_text_for(role, write_check, gas_state=None, build="patched"):
    """The segment-1 file; a patched build carries the selected write check, the unpatched
    fallback none (it is verified by read-back only, with Peter's separate approval)."""
    cfg = g.VARIANTS[role]
    return g.enzo_file(g.segment1(cfg), cfg, build=build, gas_state=gas_state,
                       write_check=write_check if build == "patched" else None)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="driver.run")
    ap.add_argument("role", choices=tuple(BUDGET_H))
    ap.add_argument("--binary", required=True)
    ap.add_argument("--binary-sha256", required=True, help="T1's recorded hash of that build")
    ap.add_argument("--build", choices=("patched", "unpatched"), required=True)
    ap.add_argument("--ranks", type=int, required=True)
    ap.add_argument("--phases", required=True, help="JSON for enzo_output.Phases")
    ap.add_argument("--sizes", required=True, help="JSON for gates.Sizes, GB")
    ap.add_argument("--cycle-min-s", type=float, required=True)
    ap.add_argument("--cycle-max-s", type=float, required=True)
    ap.add_argument("--gas-state", required=True, help="JSON {T, x_e, x_h2}, with its sources")
    ap.add_argument("--ics", required=True, help="MUSIC's boosted IC directory, hashed in the record")
    ap.add_argument("--segment", choices=("1", "2"), default="1")
    ap.add_argument("--write-check", choices=enzo_verify.MODES, required=True,
                    help="the mechanism T1 selected; readback only for the unpatched fallback")
    ap.add_argument("--readback-approved", help="Peter's separate approval of read-back, as recorded")
    ap.add_argument("--schema", required=True,
                    help="T1's frozen schema for this build and role (t1 schema-<role>.json)")
    ap.add_argument("--memory-plan", required=True,
                    help="the sealed memory plan, JSON for driver/memory_budget (RAM and other "
                         "resident memory are read fresh before every launch)")
    ap.add_argument("--memory-plan-sha256", required=True, help="the sealed plan's SHA-256")
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args(argv)
    if (a.build == "unpatched") != (a.write_check == "readback"):
        sys.exit("the patched build is verified by fletcher32 or digest; the unpatched one by readback")
    if a.write_check == "readback" and not a.readback_approved:
        sys.exit("read-back verification needs Peter's separate approval (--readback-approved)")
    if a.role != "T3":
        sys.exit(f"{a.role} needs the driver's full write gate, the Enzo snapshot reader and the "
                 "segment-2 chunk adapter, which are not written yet")
    if a.segment == "2":
        sys.exit("segment 2 needs the Enzo snapshot reader and the segment-2 chunk adapter, "
                 "which are not written yet")
    from experiments.stg04_3d.t1 import run as t1run
    got = t1run.sha256(a.binary) if os.path.exists(a.binary) else None
    if got != a.binary_sha256:
        sys.exit(f"binary hash {got} is not T1's recorded {a.binary_sha256}")
    try:
        with open(a.schema) as f:
            schema_kw = enzo_verify.load_schema(json.load(f), got, a.role)
    except (OSError, ValueError, KeyError) as e:
        sys.exit(f"frozen schema {a.schema}: {e}")
    phases = eo.Phases(**json.loads(a.phases))
    sizes = gates.Sizes(**json.loads(a.sizes))
    n = eo.max_cpu_dumps(a.cycle_min_s, a.cycle_max_s)
    text = enzo_text_for(a.role, a.write_check, gas_state=json.loads(a.gas_state), build=a.build)
    out = f"{ROOT}/{a.role.lower()}"
    if not a.execute:
        print(json.dumps({"role": a.role, "out": out, "cpu_dumps_per_stop": n,
                          "budget_h": BUDGET_H[a.role], "wall_cap_s": eo.wall_cap_s(text)}, indent=1))
        return 0
    if not PRODUCTION_OPEN:
        sys.exit("the driver's production entry point is closed until the overlap integration is "
                 "accepted (the shared ledger, settlement, the coordinator and resource checks)")
    if t1run.sha256(a.memory_plan) != a.memory_plan_sha256:
        sys.exit("the memory plan is not the sealed one (its SHA-256)")
    with open(a.memory_plan) as f:
        static = json.load(f)
    runner, ctx = build_runner(a.role, out, a.binary, a.ranks, phases, sizes, n,
                               enzo_chunk.execute_enzo, text, ic_dir=a.ics,
                               write_check=a.write_check, readback_approval=a.readback_approved,
                               schema_kw=schema_kw, binary_sha256=got,
                               memory_plan=lambda: memory_budget.live_plan(static))
    rec = {"role": a.role, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "binary_sha256": got, "build": a.build,
           "ics": {f: t1run.sha256(os.path.join(a.ics, f)) for f in sorted(os.listdir(a.ics))
                   if os.path.isfile(os.path.join(a.ics, f))}}
    try:
        rec["final"] = runner.write()
        rec["status"] = "T3 checkpoint verified"
    except chain.StopRun as e:
        rec["status"] = f"paused: {e}"
    except chain.Failure as e:
        rec["status"] = f"failure: {e}"
    rec.update(lineage=runner.lineage, held=runner.held, evidence=runner.evidence,
               invocations=runner.invocations, charged_s=runner.charged_s,
               interrupted=runner.interrupted, ledger_used_s=ctx["ledger"].used_s,
               budgets=ctx["adapter"].budgets, gate_need_gb=ctx["gate_need_gb"],
               write_check=a.write_check, readback_approved=a.readback_approved,
               schema=a.schema, schema_sha256=t1run.sha256(a.schema), verdicts=ctx["verdicts"])
    path = os.path.join(out, f"record-{a.role}.json")
    try:
        ctx["run"].check()                         # the final record too, only under the bound run
    except chain.StopRun as e:
        print(f"the run's record is not written: {e}", file=sys.stderr)
        close_run(ctx)
        return 1
    with open(path, "w") as f:
        json.dump(rec, f, indent=1)
    print(path, t1run.sha256(path))
    close_run(ctx)                                 # the controller's end, after everything it wrote
    return 0 if rec["status"].startswith("T3") else 1


if __name__ == "__main__":
    sys.exit(main())
