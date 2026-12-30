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

Several dumps can sit at the final redshift, a CPU-time dump and the redshift dump written on
the same cycle (source notes §15). The adapter reports them all (`endpoints`); the runner
verifies each, and `select_endpoint` compares their states (cycle, time, grids, particle IDs by
type, flagged tracers, and every dataset's bytes) and takes the redshift dump when they agree, a
data dump only when no redshift dump is there (the lowest path when there are several), and
fails the run with both kept as evidence when they disagree (Dots 739e160 item 2).

The resume dump's files are made read-only and hashed before they are linked in, and hashed
again when Enzo exits; a change raises, so a restart cannot alter its input through the links.

Crash recovery (Dots 739e160 item 3, ebd2125 item 3): before Enzo starts, the attempt, its
argument list, its start time and its deadline are written to inflight.json in the segment
root, flushed and renamed into place; Enzo's process id is added once it runs, and the record
is closed only after the runner has recorded and charged the attempt. Enzo runs in its own
process group, and every process it starts (mpirun, its ranks) carries the attempt's marker in
its environment (STG04_ATTEMPT, the attempt directory's real path). The timeout is the smaller
of the chunk's interval and what is left of the attempt's one absolute deadline: past it the
group is terminated and the attempt fails. `reconcile`, called before any new start, finds an
attempt that was never closed. If its pid or its process group is alive, or any process carries
its marker, nothing new starts. If the attempt was still starting (no pid recorded) and the
processes cannot all be listed, ownership is uncertain and nothing new starts either. Otherwise
the attempt is marked interrupted in place, its run time (start to newest file) and downtime
(newest file to now) fixed the first time it is reconciled, and returned under its attempt id;
the record stays until the runner has saved and charged it (the charge is keyed by the attempt
id, so a crash at any point charges it once) and closes it. A rescan of every file is requested
before the next chunk. `scan` lists every dump
stem under the attempts, from any of its files (a parameter file, a hierarchy, an HDF5 file
alone), so HDF5-only partials are found.

The runner's bookkeeping is journaled to journal.json in the segment root, written to a new
file and renamed into place, and `load_state` restores it into a fresh runner after the
driver's own process restarts.

Written here, run only on yixin after Peter approves the sheet that uses it."""
import hashlib
import inspect
import json
import os
import re
import signal
import subprocess
import time

from experiments.stg04_3d.driver import dump_seal
from experiments.stg04_3d.driver import enzo_output as eo
from experiments.stg04_3d.driver.segment1 import ChunkOutput

JOURNAL = "journal.json"
INFLIGHT = "inflight.json"
ATTEMPT_ENV = "STG04_ATTEMPT"
STATE_FIELDS = ("resume", "lineage", "held", "evidence", "pending", "rescan", "final", "interrupted",
                "seals", "tries")
Z_RTOL = 1e-6
TIMEOUT_RC = 124
STRAY_RC = 86                  # Enzo's leader exited but left processes of its group running


def read_params(path):
    """An Enzo parameter file as {key: value string}; the last value of a key wins."""
    with open(path) as f:
        return read_params_text(f.read())


def read_params_text(text):
    """read_params for parameter file text."""
    out = {}
    for line in text.splitlines():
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


# The one native output layout the adapter accepts (Dots' 03:53 UTC review): Enzo builds each
# dump's path as GlobalDir + "/" + <kind>DumpDir + %04d number + "/" + <kind>DumpName + number
# (Group_WriteAllData.C:307-315) and tells the kinds apart by substring checks on the names, so
# anything but these literal, non-overlapping values (a "./DD" alias, a path, a shared prefix)
# is refused rather than modelled.
OUTPUT_LAYOUT = {"DataDumpDir": "DD", "DataDumpName": "DD",
                 "RedshiftDumpDir": "RD", "RedshiftDumpName": "RedshiftOutput",
                 "RestartDumpDir": "RS", "RestartDumpName": "restart"}
# Output modes that would write under other names: each must be stated and switched off, at the
# native type's own disabled values (Dots' 06:45 UTC review): an int mode exactly 0; a float
# interval 0 or Enzo's FLOAT_UNDEFINED sentinel -99999, nothing else (not -inf, not -1).
OUTPUT_MODES_INT = ("CycleSkipRestartDump", "CycleSkipHistoryDump", "CycleSkipGlobalDataDump",
                    "SubcycleSkipDataDump", "OutputOnDensity", "OutputFirstTimeAtLevel")
OUTPUT_MODES_FLOAT = ("dtRestartDump", "dtHistoryDump", "dtTracerParticleDump", "dtInterpolatedDataDump")
OUTPUT_MODES_OFF = OUTPUT_MODES_FLOAT + OUTPUT_MODES_INT
MAX_OUTPUT_REDSHIFTS = 500   # MAX_NUMBER_OF_OUTPUT_REDSHIFTS, macros_and_parameters.h
_NUMBER = r"[-+]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][-+]?[0-9]+)?"   # ASCII digits only, as sscanf


def mode_is_off(k, v):
    """True when output mode `k` has one of its native disabled values."""
    if k in OUTPUT_MODES_INT:
        return v == "0"
    return re.fullmatch(_NUMBER, v or "") is not None and float(v) in (0.0, -99999.0)
UNSUPPORTED_OUTPUT_KEYS = ("LocalDir", "ExtraDumpName", "ExtraDumpDir")
COUNTER_MAX = 9000          # names are %04d: leave room for the dumps one chunk can write


# What the proposed particle-order patch relies on (Dots' 03:12 and 03:53 UTC reviews): the
# writers and RebuildHierarchy sort only the plain particle arrays, so particles grouped by
# type on output, star particles created between rebuilds, active particles, and a rebuild
# that returns early (cycle skip, conduction-driven rebuilds) are outside what was shown.
ORDER_OFF = ("OutputParticleTypeGrouping", "StarParticleCreation", "ConductionDynamicRebuildHierarchy")


def order_problems(prm, stated):
    """Problems with the particle-order preconditions in parameters `prm`; `stated` requires each
    ORDER_OFF key to be written (a dump writes them all; a generated first-chunk file may rely on
    Enzo's default of 0)."""
    problems = []
    for k in ORDER_OFF:
        if k not in prm:
            if stated:
                problems.append(f"{k} is not stated; the particle-order patch needs it 0")
        elif prm[k].strip() != "0":
            problems.append(f"{k} is {prm[k]!r}; the particle-order patch needs it 0")
    for k in prm:
        if k.startswith("AppendActiveParticleType"):
            problems.append(f"{k} is set; the particle-order patch covers no active particles")
        if k.startswith("RebuildHierarchyCycleSkip"):
            problems.append(f"{k} is set; every rebuild must run for the particle order to hold")
    return problems


def staging_guard(resume_dir, name, prm):
    """(raised counters, problems) for restarting from dump `name` staged in a directory named
    `resume_dir` (the dump's own directory name, as the adapter links it). Only the native layout
    in OUTPUT_LAYOUT is accepted, with GlobalDir exactly "." (Enzo writes it itself), the other
    output modes off, and the staged dump named exactly DD####/DD#### or RD####/RedshiftOutput####.
    Enzo's end-of-run dump keeps DataDumpNumber at its own number, so a restart from it would
    write its first dump into the staged directory (found on the real build, spec §7a): the data
    counter is raised past the staged number in the restart's own parameter copy (file names
    only). A pending CosmologyOutputRedshift[i] whose slot index i is the staged RD number, a
    custom CosmologyOutputRedshiftName[i], or any missing, malformed or out-of-range value is
    refused before anything is linked."""
    raised, problems = {}, order_problems(prm, stated=True)
    for k, v in OUTPUT_LAYOUT.items():
        if prm.get(k) != v:
            problems.append(f"{k} is {prm.get(k)!r}, not the native {v!r} this guard accepts")
    if prm.get("GlobalDir") != ".":
        problems.append(f"GlobalDir is {prm.get('GlobalDir')!r}, not '.'")
    for k in UNSUPPORTED_OUTPUT_KEYS:
        if k in prm:
            problems.append(f"the resume dump sets {k}, an output layout this guard does not model")
    for k in OUTPUT_MODES_OFF:
        if not mode_is_off(k, prm.get(k)):
            problems.append(f"{k} is {prm.get(k)!r}: that output mode must be stated and off")
    counters = {}
    for k in ("DataDumpNumber", "RestartDumpNumber"):
        v = prm.get(k, "")
        if not re.fullmatch(r"[0-9]{1,6}", v) or int(v) > COUNTER_MAX:
            problems.append(f"{k} is {v!r}, not a whole number from 0 to {COUNTER_MAX}")
        else:
            counters[k] = int(v)
    m = re.fullmatch(r"(DD|RD)([0-9]{4})", resume_dir)
    kind, num = (m.group(1), int(m.group(2))) if m else (None, None)
    want = {"DD": f"DD{resume_dir[2:]}", "RD": f"RedshiftOutput{resume_dir[2:]}"}.get(kind)
    if want is None or name != want:
        problems.append(f"the staged dump {resume_dir}/{name} is not named DD####/DD#### or "
                        f"RD####/RedshiftOutput####")
    if kind == "DD" and "DataDumpNumber" in counters and counters["DataDumpNumber"] <= num:
        raised["DataDumpNumber"] = str(num + 1)
    for i, z in redshift_slots(prm, problems):
        if z != -1 and kind == "RD" and i == num:
            problems.append(f"pending redshift output slot {i} would be written into the "
                            f"staged directory {resume_dir}")
    return raised, problems


def redshift_slots(prm, problems):
    """[(slot, z)] for every CosmologyOutputRedshift[i] in `prm`, appending to `problems` any
    custom output name or any slot that is not a canonical integer 0..499 (Enzo indexes its
    500-slot array with it unchecked) with -1 or a finite z >= 0."""
    out = []
    for k, v in prm.items():
        if k.startswith("CosmologyOutputRedshiftName"):
            problems.append(f"{k} is a custom output name, which this guard does not resolve")
        elif k.startswith("CosmologyOutputRedshift"):
            mm = re.fullmatch(r"CosmologyOutputRedshift\[(0|[1-9][0-9]{0,2})\]", k)
            ok = mm is not None and int(mm.group(1)) < MAX_OUTPUT_REDSHIFTS \
                and re.fullmatch(_NUMBER, v) is not None
            z = float(v) if ok else None
            if not ok or not (z == -1 or 0 <= z < 1e6):
                problems.append(f"{k} = {v!r} is not a redshift slot 0..{MAX_OUTPUT_REDSHIFTS - 1} "
                                f"with -1 or a redshift of 0 or more")
            else:
                out.append((int(mm.group(1)), z))
    return out


# Settings the guards read: each must be written once, at the start of its line, as
# "Key = value" with one plain token, because Enzo reads each line with sscanf from its first
# character and the last matching line wins, while read_params strips and so would see an
# indented or trailing copy that Enzo ignores (Dots' 06:45 UTC review). Enzo also stops reading
# after a second triple-quote line and splits lines over 511 characters, so both are refused.
GRAMMAR_KEYS = (tuple(OUTPUT_LAYOUT) + OUTPUT_MODES_OFF + ORDER_OFF + UNSUPPORTED_OUTPUT_KEYS
                + ("ParallelRootGridIO", "ParallelParticleIO", "NumberOfParticleAttributes")
                + ("CycleSkipDataDump", "dtDataDump")
                + ("GlobalDir", "DataDumpNumber", "RestartDumpNumber", "StopCycle", "StopTime",
                   "StopCPUTime", "InitialCPUTime", "CosmologyFinalRedshift", "InitialCycleNumber")
                + eo.SEAL_KEYS + (eo.PROBE_KEY,))
GRAMMAR_FAMILIES = ("CosmologyOutputRedshift", "CosmologyOutputRedshiftName", "AppendActiveParticleType",
                    "RebuildHierarchyCycleSkip")


GRAMMAR_INDEXED = ("CosmologyOutputRedshift", "CosmologyOutputRedshiftName", "RebuildHierarchyCycleSkip")
_ALLOWED = set(map(chr, range(0x20, 0x7f))) | {"\t", "\n"}


def grammar_problems(text):
    """Problems with how the parameter text states the settings the guards read. The whole text
    must be printable ASCII with tabs and newlines (no carriage return or other control byte, no
    non-ASCII digit that Python would read and sscanf would not, Dots' 10:01 UTC review); each
    protected setting once, at column 0, as Key = token, where the token has no comment mark
    (read_params cuts at //, sscanf %s does not) and only the indexed families take an index."""
    problems, seen = [], {}
    bad = sorted({c for c in text if c not in _ALLOWED})
    if bad:
        first = min(n for n, l in enumerate(text.split("\n"), 1) if any(c in l for c in bad))
        problems.append(f"the parameter text holds characters outside printable ASCII "
                        f"({', '.join(repr(c) for c in bad[:5])}; first on line {first})")
    for n, line in enumerate(text.split("\n"), 1):
        if '"""' in line:
            problems.append(f"line {n} has a triple quote, after which Enzo reads no further")
        if len(line.encode("utf-8")) >= 511:
            problems.append(f"line {n} is {len(line.encode('utf-8'))} bytes; Enzo splits lines past 511")
        m = re.match(r"[ \t]*([A-Za-z_][A-Za-z0-9_]*)", line)
        if not m:
            continue
        base = m.group(1)
        if base not in GRAMMAR_KEYS and base not in GRAMMAR_FAMILIES:
            continue
        mm = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)(\[(0|[1-9][0-9]*)\])?[ \t]*=[ \t]*([!-~]+)[ \t]*", line)
        if not mm or mm.group(1) != base or "//" in mm.group(4) or "#" in mm.group(4) \
                or (mm.group(2) is not None) != (base in GRAMMAR_INDEXED):
            problems.append(f"line {n} states {base} in a form Enzo and this guard could read "
                            f"differently: {line[:80]!r}")
            continue
        key = base + (mm.group(2) or "")
        if key in seen:
            problems.append(f"{key} is stated twice (lines {seen[key]} and {n})")
        seen.setdefault(key, n)
    return problems


def first_chunk_problems(text):
    """The checks a first chunk's generated parameters must pass before anything is linked:
    the grammar, the native layout and off modes where stated (Enzo's defaults are those),
    redshift slot bounds, and the particle-order preconditions."""
    prm = read_params_text(text)
    problems = grammar_problems(text) + order_problems(prm, stated=False)
    for k, v in OUTPUT_LAYOUT.items():
        if k in prm and prm[k] != v:
            problems.append(f"{k} is {prm[k]!r}, not the native {v!r} this guard accepts")
    if "GlobalDir" in prm and prm["GlobalDir"] != ".":
        problems.append(f"GlobalDir is {prm['GlobalDir']!r}, not '.'")
    for k in UNSUPPORTED_OUTPUT_KEYS:
        if k in prm:
            problems.append(f"the parameters set {k}, an output layout this guard does not model")
    for k in OUTPUT_MODES_OFF:
        if k in prm and not mode_is_off(k, prm[k]):
            problems.append(f"{k} is {prm[k]!r}: that output mode must be off")
    for k in ("DataDumpNumber", "RestartDumpNumber"):
        if k in prm and (not re.fullmatch(r"[0-9]{1,6}", prm[k]) or int(prm[k]) > COUNTER_MAX):
            problems.append(f"{k} is {prm[k]!r}, not a whole number from 0 to {COUNTER_MAX}")
    redshift_slots(prm, problems)
    return problems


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
            out.append((int(prm["InitialCycleNumber"]), kind, p, z, eo.is_checkpoint(prm)))
    return sorted(out)


def dump_files(param_path):
    """The files of one dump: everything in its directory that starts with its name."""
    d, name = os.path.split(param_path)
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f == name or f.startswith(name + ".")]


def sha256(path, block=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(block):
            h.update(chunk)
    return h.hexdigest()


def hashes(param_path):
    return {os.path.basename(p): sha256(p) for p in dump_files(param_path)}


def _atomic_json(path, obj):
    tmp = path + ".new"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _alive(pid, binary):
    """The process exists and runs this build (a reused pid running something else is not)."""
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            cmd = f.read().replace(b"\0", b" ").decode(errors="replace")
    except OSError:
        return True
    return binary in cmd


def _group_alive(pid):
    """Enzo is started as the leader of its own process group: the group outlives its leader
    while any rank is still running."""
    if not pid:
        return False
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _marked(marker, proc="/proc"):
    """Pids of live processes whose environment carries this attempt's marker; None when the
    processes cannot all be listed (no /proc, or one of this user's processes unreadable)."""
    if not os.path.isdir(proc):
        return None
    want = f"{ATTEMPT_ENV}={marker}".encode()
    me, found = os.getuid(), []
    for name in os.listdir(proc):
        if not name.isdigit() or name == "1":          # init is never Enzo (and may be closed)
            continue
        try:
            st = os.stat(os.path.join(proc, name))
        except (FileNotFoundError, ProcessLookupError):
            continue                                   # exited while listing
        except OSError:
            return None
        try:
            with open(os.path.join(proc, name, "environ"), "rb") as f:
                env = f.read().split(b"\0")
        except (FileNotFoundError, ProcessLookupError):
            continue                                   # exited while listing
        except PermissionError:
            if st.st_uid == me:
                return None                            # one of ours we cannot read: uncertain
            continue                                   # another user's process: not Enzo's
        except OSError:
            return None                                # any other error: uncertain
        if want in env:
            found.append(int(name))
    return found


def _newest_mtime(d, default):
    newest = default
    for root, _, files in os.walk(d):
        for f in files:
            try:
                newest = max(newest, os.path.getmtime(os.path.join(root, f)))
            except OSError:
                pass
    return newest



class RecordMismatch(RuntimeError):
    """The open in-flight record is not, or is not known to be, this adapter's attempt of the try:
    nothing is written onto it."""

class Segment1Enzo:
    """invoke(resume, interval) for Segment1Runner, and scan() over every attempt."""

    def __init__(self, root, binary, ranks, enzo_text, phases, final_z, execute=None,
                 redshift_per_cycle_max=1, clock=time.time, ic_dir=None, compare=None,
                 alive=_alive, file_time=None, group_alive=_group_alive, marked=_marked,
                 deadline=None, stop_s_for=None, require_seal=False, binary_sha256=None,
                 restart_edits=None, launch_check=None, session_members=None):
        self.root, self.binary, self.ranks = root, binary, int(ranks)
        self.enzo_text, self.phases, self.final_z = enzo_text, phases, float(final_z)
        self.r = redshift_per_cycle_max
        self.execute = execute or execute_enzo
        self.clock = clock
        self.budgets = []
        self.ic_dir = ic_dir          # MUSIC's IC files, linked into the first chunk's directory
        self.compare = compare        # (a, b) -> [differences]; enzo_verify.compare_dumps
        self.alive = alive
        self.file_time = file_time or (lambda d, default: _newest_mtime(d, default))
        self.wall = time.time                  # reconcile's diagnostics only: file times are wall
                                               # times, never compared with the ledger's coordinate
        self.group_alive, self.marked = group_alive, marked
        if session_members is None:           # the real probe with the real probes; a fixture's
            from experiments.stg04_3d.driver import reaper as rp          # fake probes get none
            session_members = rp.session_members if marked is _marked else (lambda sid: [])
        self.session_members = session_members
        self.run_nonce = None                  # the run's manifest nonce, set by its builder
        self.ic_inventory = None               # {name: SHA-256}: the run's bound initial conditions
        self.try_key = None                    # the runner's ledger try this attempt runs under (W2)
        self.deadline = deadline      # () -> the attempt's absolute deadline, or None
        # (invocation index) -> a pinned StopCPUTime in seconds, or None for the budget's own;
        # T1's HS-23 split legs only (source notes §34)
        self.stop_s_for = stop_s_for
        # with require_seal a restart is launched only from a dump whose seal check_seal has just
        # passed, and the hashes taken at launch must equal the sealed files (driver/dump_seal)
        self.require_seal, self._binary_sha256, self._sealed_ok = require_seal, binary_sha256, {}
        # (resume) -> {key: value} set in the restart's parameter copy as well, before the guard
        # rechecks it: a segment-2 chunk's stop and output slot (driver/sample_schedule)
        self.restart_edits = restart_edits
        # (launched text, resume) -> problems, on the copy Enzo will read, before it starts:
        # segment 2's chunk_problems and staging_problems (Dots' 13:54 UTC review, item 4)
        self.launch_check = launch_check
        os.makedirs(root, exist_ok=True)

    # -- seals ----------------------------------------------------------------------------
    def binary_sha256(self):
        if self._binary_sha256 is None:
            self._binary_sha256 = sha256(self.binary)
        return self._binary_sha256

    def seal(self, name, expected=None):
        """Seal the dump from the hashes the verifier took (driver/dump_seal.seal)."""
        return dump_seal.seal(self.root, name, self.binary_sha256(), expected)

    def check_seal(self, name, digest):
        """Authenticate the seal and keep the file map from those very bytes for the launch."""
        bad, files = dump_seal.authenticate(self.root, name, digest, self.binary_sha256())
        self._sealed_ok.pop(name, None)
        if not bad:
            self._sealed_ok[name] = files
        return bad

    def authenticate_files(self, name, digest):
        """(problems, the sealed file names) for a dump about to be released."""
        bad, files = dump_seal.authenticate(self.root, name, digest, self.binary_sha256())
        return bad, (sorted(files) if files else None)

    def launched_before(self):
        """True once any attempt directory exists: a launch was at least begun (durable)."""
        return any(re.fullmatch(r"attempt-\d{3,}", d) for d in os.listdir(self.root))

    # -- the in-flight record -------------------------------------------------------------
    def _inflight_path(self):
        return os.path.join(self.root, INFLIGHT)

    def _inflight(self, **kw):
        """The in-flight record; with keywords, updated and written. Without them it is only
        read, so a read never writes (Dots, Dec 27 08:57 UTC)."""
        p = self._inflight_path()
        rec = {}
        if os.path.exists(p):
            with open(p) as f:
                rec = json.load(f)
        if kw:
            rec.update(kw)
            _atomic_json(p, rec)
        return rec

    @property
    def held_unsettled(self):
        """A containment pause this controller holds for the root, in memory, shared by every
        adapter over the same root (segment 2 makes one per chunk and one for its reloads)."""
        return _HELD.get(os.path.realpath(self.root))

    @held_unsettled.setter
    def held_unsettled(self, why):
        if why is None:
            _HELD.pop(os.path.realpath(self.root), None)
        else:
            _HELD[os.path.realpath(self.root)] = why

    def _unsettle(self, why, cause=None):
        """The containment pause. The running controller holds it first, in memory, so it stands
        whether or not the record write that follows succeeds; a failed write is named in the
        pause, and the original error stays its cause (Dots, Dec 27 08:57 UTC)."""
        self.held_unsettled = why
        try:
            if not os.path.exists(self._inflight_path()):   # never a new record without its attempt
                raise RuntimeError("there is no record")
            self._inflight(state="unsettled", unsettled=why)
        except Exception as w:
            why = f"{why} (its record could not be written: {w})"
        raise CleanupIncomplete(why) from cause

    def defer_charge(self, t0):
        """A runner's containment pause: its attempt is not charged or closed now; its own start
        (preflight included) is kept on the open record, so reconcile charges the whole interval
        once, under the attempt's key (Dots, Dec 27 08:12 UTC, item 2)."""
        p = self._inflight_path()
        if os.path.exists(p):
            rec = self._inflight()
            self._inflight(charge_from=min(float(t0), float(rec.get("charge_from", t0))))

    def reload_execute(self, execute):
        """The verifier's executor for this adapter: every reload runs under the open attempt's
        identity (its marker in the environment, its pids in the in-flight record), so a reload
        that outlives a crash is found by `reconcile` like the chunk itself."""
        takes_marker = "marker" in inspect.signature(execute).parameters

        def run(argv, cwd, timeout=None, on_start=None):
            # the hold first, then one protected read for the attempt's identity: a missing or
            # unreadable record during an active attempt is the pause (Dots, Dec 27 09:17 UTC)
            if self.held_unsettled:              # held in memory, whatever the record says
                raise CleanupIncomplete(f"no reload while {self.held_unsettled}")
            try:
                if not os.path.exists(self._inflight_path()):
                    raise RuntimeError("no open attempt record")
                rec = self._inflight()
                attempt = rec["attempt"]
                if not attempt:
                    raise RuntimeError("the record names no attempt")
            except Exception as e:
                self._unsettle("the attempt's record cannot be read before the reload", e)

            def started(pid):
                rec = self._inflight()
                self._inflight(reload_pids=list(rec.get("reload_pids", [])) + [pid],
                               state="reloading")
                if on_start is not None:
                    on_start(pid)
            if rec.get("unsettled"):             # an earlier launch or reload is not proved gone
                raise CleanupIncomplete(f"no reload while {rec['unsettled']}")
            self._prove_clear("before the reload")   # nothing of the attempt runs before it
            kw = {"marker": os.path.realpath(attempt)} if takes_marker else {}
            err = None
            try:
                rc = execute(argv, cwd, timeout=timeout, on_start=started, **kw)
            except CleanupIncomplete as e:
                self._unsettle(f"a reload's cleanup is unproved: {e}", e)
            except Exception as e:               # an ordinary error: owners proved gone first
                err = e                          # (Dots, Dec 27 08:36 UTC, item 1)
            if err is None:
                try:
                    self._inflight(state="reloaded")
                except Exception as e:           # no record of the end: not proved, a pause
                    self._unsettle("the reload's end could not be recorded", e)
            self._prove_clear("after the reload", err)
            if err is not None:
                raise err
            return rc
        return run

    def _prove_clear(self, when, cause=None):
        """No process of the attempt may run: a record that cannot be read, or unknown or
        nonempty owners, is the containment pause, chained from `cause` where there is one."""
        try:
            left = self.owners(self._inflight())
        except Exception:
            left = None
        if left is None or left:             # the same pause as any unproved cleanup
            why = (f"the attempt's processes may still run {when} ({left})" if left
                   else f"the attempt's processes cannot all be listed {when}")
            self._unsettle(why, cause)

    def current_attempt(self):
        """The open attempt's id (its directory), the key its charge is made under; None when
        no attempt is open (the chunk was refused before Enzo was set up)."""
        p = self._inflight_path()
        held = self.held_unsettled
        try:
            if not os.path.exists(p):
                if held:                         # a hold with no record: never "no attempt open"
                    raise RuntimeError("the attempt's record is missing")
                return None
            with open(p) as f:
                attempt = json.load(f).get("attempt")
            if held and not attempt:
                raise RuntimeError("the attempt's record names no attempt")
            return attempt
        except Exception as e:
            if held:
                raise CleanupIncomplete(f"{held} (its record cannot be read: {e})") from e
            raise

    def owners(self, rec):
        """What may still run for this attempt: live recorded pids or groups, and processes
        carrying its marker. None when the processes cannot all be listed."""
        pids = [q for q in [rec.get("pid")] + list(rec.get("reload_pids", [])) if q]
        marked = self.marked(os.path.realpath(rec["attempt"]))
        if marked is None:
            return None
        live = [q for q in pids if self.alive(q, self.binary) or self.group_alive(q)]
        # the whole session of each launch (its ranks lead groups of their own): while any
        # process holds the number it is that launch's; a reused number fails this closed
        sessions = [self.session_members(q) for q in pids]
        if any(x is None for x in sessions):
            return None
        live += [m for x in sessions for m, state, _ in x]    # zombies too: the session is not closed
        return sorted(set(live) | set(marked))

    def proved_gone(self, try_key):
        """True only when the open attempt of try `try_key` is proved gone: no hold, a readable
        record that is this run's (its nonce) and names that try, not unsettled, and no owner left
        (its pids, their sessions, its marked workers). A missing record is no proof. Read only:
        the runner settles its try on this proof, then closes the record."""
        if self.held_unsettled:
            return False
        try:
            with open(self._inflight_path()) as f:
                rec = json.load(f)
            rec["attempt"]
        except Exception:
            return False
        if self.run_nonce and rec.get("run") != self.run_nonce:
            return False
        if rec.get("try") != try_key or rec.get("state") == "unsettled":
            return False
        left = self.owners(rec)
        return left is not None and left == []

    def close_attempt(self):
        """Called by the runner once the attempt is recorded and charged; an interrupted
        attempt keeps that state in its attempt.json. The record is removed only when no
        process of the attempt is left (its pids, their groups, its marked workers); otherwise,
        or when that cannot be told, it stays open, so the next start reconciles it first and
        waits (Dots ebd2125 fourth review, item 1). Returns whether it was closed."""
        if self.held_unsettled:                  # the hold first: no close without its proof,
            try:                                 # whatever the record says or whether it is there
                if os.path.exists(self._inflight_path()):
                    self._inflight(close_refused=self.clock(), close_owners="unsettled")
            except Exception:
                pass
            return False
        p = self._inflight_path()
        if not os.path.exists(p):
            return True
        try:
            with open(p) as f:
                rec = json.load(f)
        except Exception:                        # a record that cannot be read is no proof
            return False
        if rec.get("state") == "unsettled":   # an unproved cleanup: only
            try:                                                     # reconcile, with its proof,
                self._inflight(close_refused=self.clock(), close_owners="unsettled")   # moves it on
            except Exception:
                pass
            return False
        left = self.owners(rec)
        if left is None or left:
            self._inflight(close_refused=self.clock(), close_owners=left)
            return False
        if rec.get("state") != "interrupted":
            rec["state"] = "closed"
        _atomic_json(os.path.join(rec["attempt"], "attempt.json"), rec)
        os.remove(p)
        return True

    def reconcile(self):
        """Before any new start: None when no attempt was left open; raises chain.StopRun when
        the open attempt may still own processes; otherwise marks it interrupted in place (the
        record stays until close_attempt) and returns what to charge, under its attempt id. A
        second call before the close returns the same figures."""
        from experiments.stg04_3d.driver import chain
        p = self._inflight_path()
        held = self.held_unsettled
        if not os.path.exists(p):
            if held:                             # a hold with no record: a stop, never "nothing open"
                raise chain.StopRun(f"{held}; the attempt's record is missing, so it cannot be "
                                    "proved gone")
            return None
        try:
            with open(p) as f:
                rec = json.load(f)
            rec["attempt"]
        except Exception as e:
            raise chain.StopRun(f"the open attempt's record cannot be read ({e}), so whether its "
                                "processes still run is unknown") from e
        if self.run_nonce and rec.get("run") != self.run_nonce:
            raise chain.StopRun("the open attempt's record is not this run's (its run nonce)")
        owners = self.owners(rec)
        if owners is None:
            raise chain.StopRun(f"the processes cannot all be listed, so whether Enzo from "
                                f"{rec['attempt']} still runs is unknown")
        if owners:
            raise chain.StopRun(f"Enzo from {rec['attempt']} (processes {owners}) is still running")
        self.held_unsettled = None                 # proved gone: the held pause is settled here
        if rec.get("state") != "interrupted":
            now = self.clock()
            started = float(rec["started"])
            # charge_s: the attempt's span in the run's clock, a diagnostic (the ledger's try
            # interval is what is charged); ran_s and down_s compare file times with the wall
            # clock, from the wall start, as wall-clock diagnostics only (Dots, 20:10 UTC)
            begun = min(started, float(rec.get("charge_from", started)))
            wall_now, wall0 = self.wall(), float(rec.get("started_wall", started))
            last = max(wall0, self.file_time(rec["attempt"], wall0))
            rec.update(state_found=rec.get("state"), state="interrupted", reconciled=now,
                       ran_s=max(0.0, last - wall0), down_s=max(0.0, wall_now - last),
                       charge_s=max(0.0, now - begun))
            _atomic_json(p, rec)
        # a refusal at the launch boundary counts only with the record's own evidence that no
        # process was started (no pid, no reload)
        pre = rec.get("prelaunch") if rec.get("pid") is None and not rec.get("reload_pids") else None
        return {**{k: rec[k] for k in ("attempt", "state_found", "ran_s", "down_s", "charge_s")},
                "try": rec.get("try"), **({"prelaunch": pre} if pre else {}),
                **({"paused": self._pause_of(rec)} if self._pause_of(rec) else {})}

    @staticmethod
    def _pause_of(rec):
        from experiments.stg04_3d.driver import chain
        """The typed pause this record itself carries, or None: the controller's mark only when it
        names this record's own run, try and attempt; or the adapter's own containment mark (an
        unproved cleanup), whose outcome is unknown, never a scientific miss."""
        m = rec.get("controller_pause")
        if m is not None:                          # present: this record's own, or unknown, never ignored
            if isinstance(m, dict) and isinstance(m.get("why"), str) and m["why"] and set(m) == {"why", "run", "try", "attempt"} \
                    and (m["run"], m["try"], m["attempt"]) == (rec.get("run"), rec.get("try"), rec.get("attempt")):
                return m["why"]
            raise chain.StopRun(f"the attempt {rec.get('attempt')}'s pause mark is not its own (run, try "
                                "and attempt): whether its launch ended as a scientific miss is unknown")
        if rec.get("state_found", rec.get("state")) == "unsettled" and isinstance(rec.get("unsettled"), str):
            return "containment: " + rec["unsettled"]
        return None

    def note_pause(self, why, try_key):
        """The controller's typed pause after this adapter's own launch (a ledger, clock or identity
        refusal, an unproved end, a containment pause or a refused close), written on that
        attempt's record for reconcile, only once the record is proved to be it: readable, this
        run's, naming `try_key` and the attempt this adapter opened. Anything else is refused and
        the record left as it is (Dots, Dec 30 22:40 UTC, item 1)."""
        mine = getattr(self, "opened_attempt", None)
        try:
            with open(self._inflight_path()) as f:
                rec = json.load(f)
        except Exception as e:
            raise RecordMismatch(f"the open record cannot be read ({e}), so it is not known to be this "
                                 "adapter's attempt") from e
        if mine is None or not try_key or rec.get("attempt") != mine or rec.get("try") != try_key \
                or (self.run_nonce and rec.get("run") != self.run_nonce):
            raise RecordMismatch("the open record is not this adapter's attempt of that try")
        self._inflight(controller_pause={"why": why, "run": rec.get("run"), "try": try_key, "attempt": mine})

    def _fresh_attempt(self):
        n = 1 + max([int(m.group(1)) for d in os.listdir(self.root)
                     if (m := re.fullmatch(r"attempt-(\d{3,})", d))] or [0])
        d = os.path.join(self.root, f"attempt-{n:03d}")
        os.makedirs(d)                                  # refuses an existing directory
        return d

    def _stop_values(self, interval):
        pinned = self.stop_s_for(len(self.budgets)) if self.stop_s_for is not None else None
        if pinned is not None:
            import types
            if self.enzo_text.count(eo.STOP_PLACEHOLDER) != 1:
                raise ValueError("expected exactly one segment-1 stop placeholder")
            b = types.SimpleNamespace(stop_s=float(pinned), basis="pinned")
            self.budgets.append({"interval_s": interval, "stop_s": b.stop_s, "basis": b.basis})
            return self.enzo_text.replace(eo.STOP_PLACEHOLDER, repr(float(pinned))), b
        text, b = eo.fill_segment1_stop(self.enzo_text, self.phases, self.r, limit_s=interval)
        self.budgets.append({"interval_s": interval, "stop_s": b.stop_s, "basis": b.basis})
        return text, b

    def _stage_ics(self, d, links):
        """The bound initial conditions, exactly, hard-linked into d (links refused) and the staged
        files hashed against the bound inventory; StopRun on a mismatch, OSError on I/O."""
        have = sorted(f for f in os.listdir(self.ic_dir) if os.path.isfile(os.path.join(self.ic_dir, f)))
        if self.ic_inventory is not None and have != sorted(self.ic_inventory):
            # the bound inventory exactly, before anything is staged (Dots, Dec 27 11:52 UTC)
            raise StopRun(f"the initial conditions are not the run's bound set (missing "
                          f"{sorted(set(self.ic_inventory) - set(have))}, extra "
                          f"{sorted(set(have) - set(self.ic_inventory))})")
        for f in have:
            src = os.path.join(self.ic_dir, f)
            if os.path.islink(src):
                raise StopRun(f"the initial condition {f} is a link")
            dst = os.path.join(d, f)
            os.link(src, dst)
            links.append(dst)
        if self.ic_inventory is not None:
            # the staged files themselves, authenticated before Enzo is given them
            wrong = [os.path.basename(q) for q in links
                     if not os.path.isfile(q) or sha256(q) != self.ic_inventory[os.path.basename(q)]]
            if wrong:                                  # the caller removes the links
                raise StopRun(f"the staged initial conditions {wrong} are not the run's bound files")

    def invoke(self, resume, interval):
        if os.path.exists(self._inflight_path()):
            # never over an open attempt: its record is the only proof of what may still run
            # (Dots, Dec 26 14:46 and 15:07 UTC); refused before anything is allocated
            from experiments.stg04_3d.driver.segment1 import OpenAttempt
            raise OpenAttempt("an earlier attempt is still open; it must be reconciled and closed first")
        if self.held_unsettled:              # held in memory: whatever the record says
            from experiments.stg04_3d.driver.segment1 import OpenAttempt
            raise OpenAttempt(f"an earlier launch is not proved gone ({self.held_unsettled})")
        d = self._fresh_attempt()
        self.opened_attempt = d                        # in memory: the attempt this adapter opened
        text, b = self._stop_values(interval)
        started = self.clock()
        end = started + interval
        if self.deadline is not None and self.deadline() is not None:
            end = min(end, self.deadline())
        self._inflight(attempt=d, state="starting", started=started, started_wall=self.wall(),
                       deadline=end, pid=None, resume=resume, interval_s=interval,
                       **({"run": self.run_nonce} if self.run_nonce else {}),
                       **({"try": self.try_key} if self.try_key else {}))
        links = []
        before = None
        if resume is None:
            bad = first_chunk_problems(text)
            if bad:          # before any initial-condition file is linked
                raise RuntimeError(f"the first chunk's parameters cannot be launched: {'; '.join(bad)}")
            if self.ic_dir:
                try:
                    self._stage_ics(d, links)
                except (OSError, StopRun) as e:
                    # a removed, unreadable or mixed starting-file set is a run stop before any
                    # launch, never a chunk failure (Dots, Dec 30 18:23 UTC, item 4); what was
                    # linked here is removed, and any link that cannot be is named (18:51 UTC)
                    left = []
                    for q in links:
                        try:
                            os.remove(q)
                        except FileNotFoundError:
                            pass
                        except OSError:
                            left.append(q)
                    del links[:]
                    why = str(e) if isinstance(e, StopRun) else f"the initial conditions cannot be staged: {e}"
                    if left:
                        why += f" (staged links not removed: {left})"
                    raise StopRun(why) from e
            param = os.path.join(d, "segment1.enzo")
            with open(param, "w") as f:
                f.write(text)
            with open(param, "rb") as f:
                written = f.read()
            if written != text.encode("utf-8") or first_chunk_problems(written.decode("utf-8", "replace")):
                for p in links:
                    os.remove(p)
                os.remove(param)
                raise RuntimeError(f"the first chunk's parameter file {param} as written does not pass")
            argv = [_mpirun_path(), "-np", str(self.ranks), self.binary, param]
        else:
            src_dir, name = os.path.split(resume)
            with open(resume) as f:
                original = f.read()
            bad = eo.launch_check(original) + grammar_problems(original)
            raised, clash = staging_guard(os.path.basename(src_dir), name, read_params_text(original))
            bad += clash
            if bad:          # before anything is linked or Enzo starts (Dots' 21:49 review)
                raise RuntimeError(f"the resume dump {resume} cannot be restarted: {'; '.join(bad)}")
            here = os.path.join(d, os.path.basename(src_dir))
            os.makedirs(here)
            if not self.require_seal:
                for f in dump_files(resume):
                    os.chmod(f, 0o444)                  # shared inode: links are read-only too
            if self.require_seal:
                # nothing is changed in the source before it is checked (Dots' 13:20 UTC): the
                # seal made it read-only, and a writable file or a link is a refusal
                # the snapshot authenticated just before, used once: the whole directory again,
                # regular read-only files only, exactly the sealed sizes and hashes
                snap = self._sealed_ok.pop(resume, None)
                files, listed = dump_seal.listing(resume)
                writable = [f for f in files if os.lstat(os.path.join(src_dir, f)).st_mode & 0o222]
                if snap is None or listed or writable or files != snap:
                    os.rmdir(here)
                    raise RuntimeError(f"the resume dump {resume} was not checked against its seal "
                                       "just before launch, or changed since")
                before = {f: v["sha256"] for f, v in files.items()}
            else:
                before = hashes(resume)
            self._inflight(resume_sha256=before)
            for f in (sorted(os.path.join(src_dir, x) for x in before) if self.require_seal
                      else dump_files(resume)):        # only the authenticated inventory
                if os.path.basename(f) == name:
                    continue
                dst = os.path.join(here, os.path.basename(f))
                os.link(f, dst)
                links.append(dst)
                if self.require_seal and (os.stat(dst).st_ino != os.lstat(f).st_ino
                                          or os.path.islink(f)):
                    for p in links:
                        os.remove(p)
                    os.rmdir(here)
                    raise RuntimeError(f"the staged link {dst} is not the authenticated file")
            with open(resume) as f:
                if f.read() != original:                # the seal read is the file restarted
                    raise RuntimeError(f"the resume dump {resume} changed while it was linked")
            param = os.path.join(here, name)
            with open(param, "w") as f:
                f.write(set_params(original, dict({"StopCPUTime": str(b.stop_s), "InitialCPUTime": "0"},
                                                  **raised, **(self.restart_edits(resume)
                                                               if self.restart_edits else {}))))
            links.append(param)
            with open(param) as f:
                launched = f.read()
            again, left_bad = staging_guard(os.path.basename(src_dir), name, read_params_text(launched))
            left_bad = grammar_problems(launched) + left_bad
            if self.launch_check is not None:
                left_bad += self.launch_check(launched, resume)
            if again or left_bad:          # the copy Enzo reads must itself pass, with nothing left to raise
                for p in links:
                    if os.path.exists(p):
                        os.remove(p)
                os.rmdir(here)
                raise RuntimeError(f"the restart's parameter copy {param} does not pass the staging "
                                   f"guard: {'; '.join(left_bad) or again}")
            argv = [_mpirun_path(), "-np", str(self.ranks), self.binary, "-r", param]
        self._inflight(argv=argv)
        left = end - self.clock()                      # setup (links, hashes) came out of it
        if left <= 0:
            raise RuntimeError(f"the attempt's deadline passed during setup in {d}")
        err = None
        try:
            rc = self.execute(argv, d, timeout=min(interval, left),
                              on_start=lambda pid: self._inflight(pid=pid, state="running"))
            self._inflight(state="exited", rc=rc, ended=self.clock())
        except CleanupIncomplete as e:
            # the launch is not proved gone: its record says so, and its staged inputs stay in
            # place for it; nothing is unlinked, adopted or launched until reconcile proves it
            self._unsettle(f"the launch's cleanup is unproved: {e}", e)
        except BaseException as e:                     # an ordinary failure: proved below or not
            err = e
            if getattr(e, "not_launched", False):          # refused before execute: recorded as such
                try:
                    self._inflight(prelaunch=str(e) or type(e).__name__)
                except Exception as w:
                    self._unsettle("the launch's refusal before any process could not be recorded", w)
        # the owners are proved gone before anything staged is touched (Dots, Dec 27 08:12 UTC)
        try:
            owners = self.owners(self._inflight())
        except Exception:
            owners = None
        if owners is None or owners:
            why = (f"Enzo's processes from {d} may still run ({owners})" if owners
                   else f"Enzo's processes from {d} cannot all be listed")
            self._unsettle(f"{why}; its output is not adopted", err)
        for p in links:
            if os.path.exists(p):
                os.remove(p)
        if resume is not None:
            try:
                os.rmdir(here)                       # empty once the links are gone
            except OSError:
                pass
        if err is not None:
            raise err
        if rc == STRAY_RC:
            raise RuntimeError(f"Enzo exited in {d} leaving processes of its group running")
        if before is not None and hashes(resume) != before:
            raise RuntimeError(f"the restart input {resume} changed while Enzo ran in {d}")
        if rc == TIMEOUT_RC:
            raise RuntimeError(f"Enzo passed the chunk's {interval:.0f} s wall limit in {d}")
        if rc != 0:
            raise RuntimeError(f"Enzo exited with {rc} in {d}")
        found = dumps_in(d, self.final_z)
        end = sorted(p for _, _, p, z, _ in found if same_redshift(z, self.final_z))
        return ChunkOutput(dumps=[(c, k, p) for c, k, p, _, _ in found], reached_end=bool(end),
                           endpoint=end[0] if len(end) == 1 else None, endpoints=end,
                           checkpoints=[p for _, _, p, _, ck in found if ck])

    def select_endpoint(self, names):
        """The canonical endpoint among verified dumps at the final redshift: they must hold the
        same state; then the redshift dump, else the first data dump by path."""
        from experiments.stg04_3d.driver import chain
        names = sorted(names)
        if not names:
            raise chain.Failure("no verified dump at the final redshift")
        if len(names) > 1:
            if self.compare is None:
                raise chain.Failure(f"several dumps at the final redshift and no comparison: {names}")
            for other in names[1:]:
                diffs = self.compare(names[0], other)
                if diffs:
                    raise chain.Failure(f"dumps at the final redshift disagree ({names[0]}, "
                                        f"{other}): {diffs}")
        red = [n for n in names if os.path.basename(n).startswith(
            read_params(n).get("RedshiftDumpName", "RedshiftOutput"))]
        return (red or names)[0]

    def scan(self):
        """Every dump stem under the segment's attempts, from any of its files, finished or not
        (a parameter file, its hierarchy, an HDF5 file alone): the runner keeps whatever it did
        not already know as evidence after a crash. The attempt's own bookkeeping is not listed."""
        out = set()
        for d in sorted(os.listdir(self.root)):
            if not re.fullmatch(r"attempt-\d{3,}", d):
                continue
            top = os.path.join(self.root, d)
            for root, _, files in os.walk(top):
                for f in files:
                    if root == top:            # logs, records, IC links: not dumps
                        continue
                    out.add(os.path.join(root, f.split(".", 1)[0]))
        return out


LAUNCH = 'read go <&"$0" && [ "$go" = go ] || exit 125; shift; exec "$@"' 
SH = "/bin/sh"


TERM_GRACE_S = 60.0


def group_gone(pgid):
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    return False


def _mpirun_path():
    """mpirun by its real, absolute path: the launch contract runs only an absolute program,
    resolved once here (overlap step 2b-2, part 1). Unresolved, it stays "mpirun", and the real
    launch then refuses it."""
    if BOUND_LAUNCHER:                    # the admitted run's bound launcher, never PATH again
        return BOUND_LAUNCHER[0]
    import shutil
    found = shutil.which("mpirun")
    return os.path.realpath(found) if found else "mpirun"


BOUND_LAUNCHER = []        # [path]: set by the admitted run (run.Run), cleared at its close


from experiments.stg04_3d.driver.chain import CleanupIncomplete, StopRun   # noqa: E402 (shared by the runners)


def _exited_nowait(pid):
    """The leader's exit, observed and not consumed (waitid WNOWAIT); None while it runs. ECHILD
    (its status already taken, by anyone) is not a live child: it raises CleanupIncomplete."""
    try:
        return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError as e:
        raise CleanupIncomplete(f"launch {pid} is no longer this controller's child to prove") from e


def _held(p):
    """A positive proof that the leader still holds its pid, and so its group and session
    numbers: our child (waitid sees it, running or exited and unconsumed), its status not taken
    by its Popen, its parent us and its start time the one recorded at launch."""
    from experiments.stg04_3d.driver import reaper as rp
    if p.returncode is not None or getattr(p, "stg04_start", None) is None:
        return False
    try:
        os.waitid(os.P_PID, p.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return False
    st = rp._status(p.pid)
    return st is not None and st[1] == os.getpid() and st[4] == p.stg04_start


def _others_gone(p):
    """Nothing of the launch but its held leader: no other process of its session (which holds
    its group too: a group never spans sessions) in two consecutive listings, zombies included.
    mpirun puts each local rank in a group of its own inside the launch's session (Open MPI
    4.1.6, measured; overlap step 2b-2, part 1), so the group alone does not hold Enzo's ranks."""
    from experiments.stg04_3d.driver import reaper as rp
    return _held(p) and rp.session_gone(p.pid, skip=(p.pid,)) and _held(p)


def launch_gone(p):
    """The held leader has exited (observed, not consumed) and nothing else of its launch is left."""
    return _held(p) and _exited_nowait(p.pid) is not None and _others_gone(p)


def _kill_group(p, grace=None):
    """TERM to the whole launch (its group, and every process of its session, each through a
    pin with its start time checked again), then KILL to whatever is left after the grace
    period, even when the leader has already exited (its ranks may not have). No signal is sent
    unless the leader is first proved held (`_held`), so no number signalled can be another
    process's; the status is taken only once nothing else of the launch is left. True when the
    launch is gone (and the leader consumed); False leaves the leader unconsumed and the attempt
    open for reconcile."""
    from experiments.stg04_3d.driver import reaper as rp
    import time as _t
    grace = TERM_GRACE_S if grace is None else grace

    def send(sig):
        if not _held(p):
            return False
        try:
            os.killpg(p.pid, sig)
        except ProcessLookupError:
            pass
        rp.stop_session(p.pid, sig)
        return True

    def gone():
        try:
            return launch_gone(p)
        except CleanupIncomplete:
            return False
    if not send(signal.SIGTERM):
        return False
    end = _t.monotonic() + grace
    while _t.monotonic() < end and not gone():
        _t.sleep(0.1)
    if not gone():
        if not send(signal.SIGKILL):
            return False
        end = _t.monotonic() + 10.0
        while _t.monotonic() < end and not gone():
            if not send(signal.SIGKILL):       # members found since are proved, then signalled
                return False
            _t.sleep(0.05)
    if not gone():
        return False
    p.wait()
    return True


_HELD = {}          # root -> a containment pause the running controller holds
_UNSETTLED = []   # launches whose cleanup could not be proved: held for the controller's life, so
                  # neither this code nor subprocess's own clean-up of dropped Popens takes the
                  # leader's status (which would free its numbers); the next start reconciles


def _settle(p, grace=None):
    """_kill_group, with any error of its own (a scan or a signal) taken as unproved: the
    handle is kept either way. True only when the launch is proved gone."""
    try:
        ok = _kill_group(p, grace)
    except Exception:
        ok = False
    if not ok:
        _UNSETTLED.append(p)
    return ok


def _stop_or_raise(p, why, grace=None):
    if not _settle(p, grace):
        raise CleanupIncomplete(f"{why}; the launch could not be proved gone, so its attempt stays open")


def execute_enzo(argv, cwd, timeout=None, on_start=None, marker=None):
    """Runs Enzo in its own process group, appending to enzo.log; past `timeout` seconds the
    group is terminated (killed 60 s later if needed) and TIMEOUT_RC is returned. Every process
    it starts carries the attempt's marker (`marker`, else the real path of `cwd`) in its
    environment. Launch handshake (Dots ebd2125 third review, item 4): the child waits on a pipe
    and execs Enzo only after `on_start` has recorded its pid; if recording fails, or this
    process dies first, the pipe closes and the child exits without running Enzo."""
    from experiments.stg04_3d.driver import worker as wk
    if not (argv and os.path.isabs(argv[0]) and os.access(argv[0], os.X_OK)):
        raise ValueError(f"the launch runs only an absolute, executable program, not {argv[:1]}")
    mark = marker or os.path.realpath(cwd)
    from experiments.stg04_3d.driver import launch_env as le
    # the bound launch environment and the attempt's marker, never the controller's own
    # (overlap step 2b-2 part 2 W1; Dots, Dec 27 10:57 UTC, item 2)
    marks = {ATTEMPT_ENV: mark}
    if not le._BOUND and "STG04_SHIM_HOLD" in os.environ:      # a unit test's hold point only
        marks["STG04_SHIM_HOLD"] = os.environ["STG04_SHIM_HOLD"]
    env = le.for_launch(marks)
    # through the exec shim (overlap step 2b-2, part 1): the parent-death signal, the
    # controller's pid and start time, its own session and the marker, then the handshake
    cmd = wk.shim_argv("enzo", mark, [SH, "-c", LAUNCH, "stg04-launch-gate"], env)
    r, w = os.pipe()
    with open(os.path.join(cwd, "enzo.log"), "a") as log:
        try:
            p = subprocess.Popen(cmd[:-1] + [str(r), "stg04-launch"] + list(argv),
                                 cwd=cwd, stdout=log, stderr=subprocess.STDOUT, shell=False,
                                 start_new_session=True, env=env, pass_fds=(r,))
        finally:
            os.close(r)
        p.stg04_start = wk.start_identity(p.pid)   # its identity, for every later proof
        try:
            if on_start is not None:
                on_start(p.pid)
            os.write(w, b"go\n")
        except BaseException as e:
            os.close(w)
            if not _settle(p, grace=5.0):      # an unproved cleanup is the pause, whatever the cause
                raise CleanupIncomplete(f"the launch failed to start ({e}) and could not be proved "
                                        "gone") from e
            raise
        os.close(w)
        import time as _t
        t0 = _t.monotonic()
        try:
            # a polled wait that observes the leader's exit without consuming it (WNOWAIT), so
            # its group and session numbers stay its own through the cleanup
            while _exited_nowait(p.pid) is None:
                if timeout is not None and _t.monotonic() - t0 >= timeout:
                    _stop_or_raise(p, "Enzo ran past its timeout")
                    return TIMEOUT_RC
                left = None if timeout is None else timeout - (_t.monotonic() - t0)
                _t.sleep(0.1 if left is None else max(0.0, min(0.1, left)))
        except CleanupIncomplete:
            _UNSETTLED.append(p)
            raise
        except BaseException as e:
            # the driver interrupted while Enzo runs: stop the group before passing it on;
            # what survives is found by close_attempt and reconcile, which keep the attempt open
            if not _settle(p):
                raise CleanupIncomplete(f"the launch was interrupted ({e}) and could not be proved "
                                        "gone") from e
            raise
        try:
            held = _held(p)
            gone = held and _others_gone(p)
        except Exception as e:                         # the final check itself failed: unproved
            _stop_or_raise(p, f"the launch's final check failed ({e})")
            raise CleanupIncomplete("the launch's final check failed") from e
        if not held:
            _UNSETTLED.append(p)
            raise CleanupIncomplete(f"launch {p.pid}'s leader cannot be proved held after it exited")
        if not gone:                                    # the leader left ranks behind
            _stop_or_raise(p, "the launch's leader left processes behind")
            return STRAY_RC                             # never a success, whatever the cleanup
        return p.wait()                                 # the status, taken last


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
        dump_seal._fsync_dir(root)        # the rename itself is durable before anything is released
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
        v = st[k]
        if k == "tries":                  # the runner's try sequence, checked whole (W2)
            from experiments.stg04_3d.driver.tries import Tries
            if runner.tries is None:      # a read-only view of the journal: no ledger to act on
                runner.journaled_tries = Tries._checked(v)
            else:                         # under the runner's own prefix (Dots, 20:35 UTC)
                runner.tries.state = Tries._checked(v, runner.tries.prefix)
            continue
        setattr(runner, k, list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v)
    return runner
