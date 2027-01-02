"""The exec shim every child of the controller starts through (overlap step 2b-2, part 1; Dots'
design answers of Dec 27 06:39 UTC, item 1). It replaces Popen's preexec_fn, so no Python runs
in the controller's forked image: the controller execs this file (by its absolute path, with an
absolute interpreter in isolated mode, `python -I`), and the shim, in its own process:

1. asks the kernel to kill it when its parent dies (PR_SET_PDEATHSIG, SIGKILL), which execve
   keeps;
2. checks that its parent is still the controller: the parent pid and the parent's start time
   (clock ticks since boot, /proc) passed in its environment; a parent that died before step 1
   leaves another parent, and the shim exits 125 having done nothing;
3. checks that it leads its own session and group (pid == pgid == sid: Popen's
   start_new_session);
4. checks its marker against the one it was started for;
5. for the analysis worker only: waits, within the startup window and the absolute deadline,
   until the worker's durable record binds this very process (state running, its pid and its
   start time, the marker's nonce); anything else exits 125. Enzo's launch has its own gate
   after the shim: the pipe handshake, released only once the attempt's pid is recorded;
6. execs the real program, with the same pid, so the bind holds for it.

The parent-death signal is not inherited by the program's own children; it is not the proof of
descendant containment (the shared reaper and the owners' records are). Standard library only:
in isolated mode nothing of the checkout is importable. Test hold points (environment
STG04_SHIM_HOLD = "point:path") make the shim wait at a point while `path` exists, so a test can
kill the controller there; never set outside tests."""
import ctypes
import json
import math
import os
import signal
import sys
import time

GATE_RC = 125
PARENT_PID = "STG04_PARENT_PID"
PARENT_START = "STG04_PARENT_START"
WORKER_ENV = "STG04_WORKER"
RECORD_ENV = "STG04_WORKER_RECORD"
ATTEMPT_ENV = "STG04_ATTEMPT"
HOLD_ENV = "STG04_SHIM_HOLD"
STARTUP_S = 60.0               # as driver/worker.py: the worker must be bound within this


def _start_time(pid):
    with open(f"/proc/{pid}/stat") as f:
        text = f.read()
    rest = text[text.rindex(")") + 2:].split()
    return rest[0], int(rest[19])            # state, starttime


def _hold(point):
    spec = os.environ.get(HOLD_ENV, "")
    if not spec.startswith(point + ":"):
        return
    path = spec[len(point) + 1:]
    with open(path + ".at", "w") as f:
        f.write(str(os.getpid()))
    end = time.monotonic() + 30.0
    while os.path.exists(path) and time.monotonic() < end:
        time.sleep(0.02)


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _read(path):
    try:
        with open(path) as f:
            rec = json.load(f)
    except (OSError, ValueError):
        return None
    return rec if isinstance(rec, dict) else None


def _project(anchor):
    """The run ledger's coordinate from the record's anchor (ledger.project, standard library
    only): another boot, a malformed anchor or a boot clock behind it is None (W2b-2)."""
    try:
        if not (isinstance(anchor, dict) and set(anchor) == {"boot", "wall0", "boot0"}
                and isinstance(anchor["boot"], str) and anchor["boot"] and _num(anchor["wall0"])
                and _num(anchor["boot0"])):
            return None
        with open("/proc/sys/kernel/random/boot_id") as f:
            if f.read().strip() != anchor["boot"]:
                return None
        b = time.clock_gettime(time.CLOCK_BOOTTIME)
        if not _num(b) or b < anchor["boot0"]:
            return None
        return anchor["wall0"] + (b - anchor["boot0"])
    except Exception:
        return None


def _binds_me(rec, env, me, mine):
    """The record binds this very process, now: running, its pid and start time, the marker's
    nonce, finite times, and before both the startup window and the absolute deadline."""
    marker = env[WORKER_ENV]
    return (rec.get("state") == "running" and isinstance(rec.get("nonce"), str)
            and marker == f"{os.path.realpath(env[RECORD_ENV])}#{rec['nonce']}"
            and rec.get("pid") == me and rec.get("start_identity") == mine
            and _num(rec.get("spawning_at")) and _num(rec.get("deadline"))
            and _num(_project(rec.get("anchor")))
            and _project(rec.get("anchor")) < min(rec["spawning_at"] + STARTUP_S, rec["deadline"]))


def _bound(env):
    """The worker's record binds this process in time (see the module notes, step 5); the
    record bound, or None."""
    path, marker = env[RECORD_ENV], env[WORKER_ENV]
    me = os.getpid()
    mine = _start_time(me)[1]
    window, anchor = None, None
    while True:
        rec = _read(path)
        if rec is not None and isinstance(rec.get("nonce"), str):
            if marker != f"{os.path.realpath(path)}#{rec['nonce']}":
                return None                  # another record's child
            if anchor is None:
                anchor = rec.get("anchor")
            elif rec.get("anchor") != anchor:
                return None                  # its anchor changed under it
            if window is None:
                if not _num(rec.get("spawning_at")):
                    return None
                window = rec["spawning_at"] + STARTUP_S
            if rec.get("state") == "running":
                return rec if _binds_me(rec, env, me, mine) else None
            if rec.get("state") != "spawning":
                return None
        elif window is None:
            return None
        now = _project(anchor)
        if now is None or now >= window:
            return None
        time.sleep(0.05)


def main(argv):
    _hold("start")
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0:       # PR_SET_PDEATHSIG
            return GATE_RC
        _hold("after-prctl")
        env = os.environ
        parent, parent_start = int(env[PARENT_PID]), int(env[PARENT_START])
        if os.getppid() != parent:
            return GATE_RC
        state, start = _start_time(parent)
        if start != parent_start or state in ("Z", "X"):
            return GATE_RC                   # a reused pid is not the controller
        me = os.getpid()
        if not (os.getpgid(0) == me and os.getsid(0) == me):
            return GATE_RC
        role, want, sep, prog = argv[1], argv[2], argv[3], argv[4:]
        if sep != "--" or not prog or not os.path.isabs(prog[0]):
            return GATE_RC
        if role == "worker":
            if env.get(WORKER_ENV) != want:
                return GATE_RC
            _hold("before-bind")
            bound = _bound(env)
            if bound is None:
                return GATE_RC
            _hold("after-bind")
        elif role == "enzo":
            if env.get(ATTEMPT_ENV) != want:
                return GATE_RC
        else:
            return GATE_RC
        if os.getppid() != parent:           # the controller died since: nothing runs
            return GATE_RC
        if role == "worker":                 # the same bind, still in time, just before exec
            again = _read(env[RECORD_ENV])
            me = os.getpid()
            if again != bound or not _binds_me(again, env, me, _start_time(me)[1]):
                return GATE_RC
        os.execv(prog[0], prog)
    except Exception:
        return GATE_RC
    return GATE_RC


if __name__ == "__main__":
    sys.exit(main(sys.argv))
