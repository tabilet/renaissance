"""The run's lock and its immutable manifest (STG-04 step 2b-2 part 2 A; Dots, Dec 27 06:39 UTC
answer 6, 09:39 and 10:24 UTC reviews).

- **The run lock** (`out/run.lock`) is created once, with the run, and never removed or
  recreated. A controller opens it without following links, checks it is a regular file before
  writing anything to it, takes an exclusive nonblocking `flock` for its whole life (cleanup
  included), and before every protected effect checks that the path still names the very inode
  it locked. An absent lock where run artifacts exist, a symlink, or a replaced lock refuses:
  only a separate ownership and settlement proof could allow a new controller then, and none is
  given here.
- **The manifest** (`out/run-id.json`) is published once, with no clobber, before any side
  effect of the run: write a temporary file of the publisher's own nonce, flush, `link` to the
  final name (which fails when it exists), unlink the temporary file, flush the directory. A
  publisher that loses the race removes only its own temporary file, flushes the directory, and
  validates the winner's manifest before going on. A reused manifest is checked against the
  caller's own, independently derived plan, field by field, and never rewritten.
"""
import errno
import fcntl
import hashlib
import json
import os
import secrets
import stat
import weakref

MANIFEST = "run-id.json"
LOCK = "run.lock"
TOKEN_LEN = 33                  # the lock's token (32 hex) and a newline, written once
VERSION = 1
# every record a run leaves in its directory: one of them without the manifest and the lock is
# a run this code cannot bind, so it is refused rather than adopted (Dots, 09:39 UTC)
ARTIFACTS = ("ledger.json", "ledger.json.lock", "ledger.json.new", "segment1", "segment2.json",
             "segment2-log.jsonl", "evidence", "inflight.json", "worker.json", "try-debits.json",
             "windows", "transition.json")
ARTIFACT_PREFIXES = ("attempt-", "record-")
PLAN_KEYS = {"role", "budget_s", "wall_cap_s", "binary_sha256", "ranks", "launcher", "interpreter",
             "shim_sha256", "entrypoints", "environment", "initial_source", "memory_plan_sha256",
             "config_sha256", "generator_sha256", "policies"}

_LIVE = weakref.WeakSet()


class RunIdError(ValueError):
    """The run cannot be bound: the caller stops."""


def _after_fork_in_child():
    for lk in list(_LIVE):
        lk._drop_inherited()


os.register_at_fork(after_in_child=_after_fork_in_child)


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def artifacts(out):
    """Every entry in `out` but the lock, the manifest and a manifest publisher's temporary file:
    each counts as a run record, whatever made it, interim and receipt files included (Dots, Dec
    27 10:57 UTC: every real artifact takes part in the missing-manifest and lock refusals)."""
    try:
        names = os.listdir(out)
    except FileNotFoundError:
        return []
    return sorted(n for n in names if n not in (LOCK, MANIFEST)
                  and not (n.startswith(MANIFEST + ".") and n.endswith(".new")))


ROLES = {"T3", "T2", "T2b", "main"}
MAX_BUDGET_S = 7 * 24 * 3600.0           # the longest approved budget (the main run's week)
DAY_S = 86400.0
SHA_FIELDS = ("binary_sha256", "shim_sha256", "memory_plan_sha256", "config_sha256", "generator_sha256")


def _hex(x, n=64):
    return isinstance(x, str) and len(x) == n and all(c in "0123456789abcdef" for c in x)


def _pos(x, top):
    import math
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and 0 < x <= top


def plan_problems(plan):
    """The plan's fields, each with a value of its kind (Dots, 10:40 UTC, item 2). The exact
    approved values come from the real builders; this refuses what no builder could mean. Total:
    any malformed value is a problem listed, never an incidental exception (10:54 UTC)."""
    try:
        return _plan_problems(plan)
    except (TypeError, ValueError, OverflowError, RecursionError) as e:
        return [f"the plan is malformed: {type(e).__name__}: {e}"]


def _plan_problems(plan):
    if not isinstance(plan, dict):
        return ["the plan is not a mapping"]
    p = []
    if set(plan) != PLAN_KEYS:
        return [f"the plan's fields: missing {sorted(PLAN_KEYS - set(plan))}, "
                f"extra {sorted(set(plan) - PLAN_KEYS)}"]
    try:
        canonical(plan)
    except (TypeError, ValueError) as e:
        return [f"the plan is not plain finite JSON: {e}"]
    if not (isinstance(plan["role"], str) and plan["role"] in ROLES):
        p.append(f"role {plan['role']!r}")
    if not _pos(plan["budget_s"], MAX_BUDGET_S):
        p.append("budget_s is not a positive number of seconds within the approved week")
    if not _pos(plan["wall_cap_s"], DAY_S):
        p.append("wall_cap_s is not a positive number of seconds within a day")
    r = plan["ranks"]
    if not (isinstance(r, int) and not isinstance(r, bool) and r >= 1):
        p.append("ranks is not a positive integer")
    for k in SHA_FIELDS:
        if not _hex(plan[k]):
            p.append(f"{k} is not a SHA-256 digest")
    for k in ("launcher", "interpreter"):
        ln = plan[k]
        if not (isinstance(ln, dict) and set(ln) == {"path", "sha256"} and isinstance(ln["path"], str)
                and os.path.isabs(ln["path"]) and _hex(ln["sha256"])):
            p.append(f"{k} is not an absolute path with its SHA-256")
    ep = plan["entrypoints"]
    if not (isinstance(ep, dict) and ep and all(isinstance(k, str) and k and _hex(v) for k, v in ep.items())):
        p.append("entrypoints is not a nonempty mapping of names to SHA-256 digests")
    env = plan["environment"]
    if not (isinstance(env, dict) and env and all(isinstance(k, str) and k and "=" not in k and isinstance(v, str)
                                                    for k, v in env.items())):
        p.append("environment is not a nonempty mapping of names to values")
    for k in ("initial_source", "policies"):
        if not (isinstance(plan[k], dict) and plan[k]):
            p.append(f"{k} is not a nonempty mapping")
    return p


class RunLock:
    def __init__(self, out, adopt=False):
        self.out = os.path.realpath(out)
        self.path = os.path.join(self.out, LOCK)
        self.fd = None
        found = artifacts(self.out)
        has_manifest = os.path.lexists(os.path.join(self.out, MANIFEST))
        if (found and not adopt or has_manifest) and not os.path.lexists(self.path):
            # never made over an existing run's records: an absent lock is not replaced here
            raise RunIdError(f"the run's lock is absent where its records exist ({found or [MANIFEST]})")
        try:
            fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
            created = True
        except FileExistsError:
            created = False
            try:
                fd = os.open(self.path, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
            except OSError as e:
                if e.errno == errno.ELOOP:
                    raise RunIdError("the run's lock is a symbolic link") from e
                raise RunIdError(f"the run's lock cannot be opened: {e}") from e
        if created and (found and not adopt or has_manifest):
            # a lock made now over an existing run: never adopted (it may be a replacement)
            os.close(fd)
            raise RunIdError(f"the run's lock was absent where its records exist ({found or [MANIFEST]})")
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise RunIdError("the run's lock is not a regular file")
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as e:
                raise RunIdError(f"another controller holds the run ({self._holder(fd)})") from e
        except BaseException:
            os.close(fd)
            raise
        self.fd, self.pid, self.id = fd, os.getpid(), (st.st_dev, st.st_ino)
        _LIVE.add(self)
        self.check()                                   # the path is still this regular inode
        # the lock's own token, made once with it in its first line and never written again: the
        # manifest records it with the device and inode, so a lock made again never matches, and
        # the holder's line after it is the only part rewritten (a cut there cannot lose the
        # token; Dots, 10:24 and 10:40 UTC)
        head = os.pread(fd, TOKEN_LEN, 0).decode(errors="replace")
        token = head[:32] if (len(head) == TOKEN_LEN and head[32] == "\n" and _hex(head[:32], 32)) else None
        if token is None:
            if has_manifest:
                self.close()
                raise RunIdError("the run's lock has lost its token: it is not the run's lock")
            token = secrets.token_hex(16)
            os.ftruncate(fd, 0)
            os.pwrite(fd, (token + "\n").encode(), 0)
            os.fsync(fd)
        self.token = token
        os.ftruncate(fd, TOKEN_LEN)                    # the holder's line only
        os.pwrite(fd, canonical({"pid": self.pid, "start": _start(self.pid)}).encode(), TOKEN_LEN)
        os.fsync(fd)
        if created:
            _fsync_dir(self.out)

    def identity(self):
        """What the manifest records of this lock: its token, device and inode."""
        return {"token": self.token, "dev": self.id[0], "ino": self.id[1]}

    @staticmethod
    def _holder(fd):
        try:
            return os.pread(fd, 256, TOKEN_LEN).decode(errors="replace") or "unknown"
        except OSError:
            return "unknown"

    def check(self):
        """Before every protected effect: this process holds the lock, and the path still names
        the very regular file it locked."""
        if self.fd is None or os.getpid() != self.pid:
            raise RunIdError("this process does not hold the run's lock (closed, or a forked child)")
        try:
            held, here = os.fstat(self.fd), os.lstat(self.path)
        except OSError as e:
            raise RunIdError(f"the run's lock cannot be checked: {e}") from e
        if not (stat.S_ISREG(here.st_mode) and (here.st_dev, here.st_ino) == self.id
                and (held.st_dev, held.st_ino) == self.id):
            raise RunIdError("the run's lock was removed or replaced")

    def _drop_inherited(self):
        fd, self.fd = self.fd, None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    def close(self):
        """The controller's end, after its cleanup; the lock file stays."""
        if self.fd is None:
            return
        if os.getpid() != self.pid:
            self._drop_inherited()
            return
        fcntl.flock(self.fd, fcntl.LOCK_UN)
        os.close(self.fd)
        self.fd = None

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass


def _start(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[19]
    except OSError:
        return None


def _read_manifest(path):
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(st.st_mode):
        raise RunIdError("the run's manifest is not a regular file")
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd) as f:
            m = json.load(f)
    except (OSError, ValueError) as e:
        raise RunIdError(f"the run's manifest cannot be read: {e}") from e
    if not (isinstance(m, dict) and set(m) == {"version", "nonce", "plan", "plan_sha256", "lock"}
            and isinstance(m.get("lock"), dict) and set(m["lock"]) == {"token", "dev", "ino"}
            and _hex(m["lock"]["token"], 32)
            and all(isinstance(m["lock"][k], int) and not isinstance(m["lock"][k], bool) for k in ("dev", "ino"))
            and type(m["version"]) is int and m["version"] == VERSION and isinstance(m["nonce"], str) and len(m["nonce"]) == 32
            and all(c in "0123456789abcdef" for c in m["nonce"])):
        raise RunIdError("the run's manifest does not hold")
    bad = plan_problems(m["plan"])
    if bad or not _hex(m["plan_sha256"]) or digest(m["plan"]) != m["plan_sha256"]:
        raise RunIdError("the run's manifest does not hold: " + "; ".join(bad or ["its plan digest"]))
    return m


def _differences(have, want):
    out = []
    for k in sorted(set(have) | set(want)):
        if canonical(have.get(k)) != canonical(want.get(k)):
            out.append(k)
    return out


def bind(lock, plan, hook=None, create=True, adopt=False):
    """The run's manifest for this plan: published once, or the existing one when it binds the
    same plan, field by field. `lock` is the held RunLock of the same directory. Returns the
    manifest. `hook(point)` is for tests (cuts and races)."""
    hook = hook or (lambda point: None)
    lock.check()
    bad = plan_problems(plan)
    if bad:
        raise RunIdError("the caller's plan does not hold: " + "; ".join(bad))
    out = lock.out
    final = os.path.join(out, MANIFEST)
    m = _read_manifest(final)
    if m is None and not create:
        raise RunIdError("this run has no manifest, and this caller only binds an existing one "
                         "(its first segment publishes it)")
    if m is None:
        found = artifacts(out)
        if found and not adopt:
            raise RunIdError(f"run records exist without a manifest ({found}): not adopted")
        nonce = secrets.token_hex(16)
        mine = {"version": VERSION, "nonce": nonce, "plan": plan, "plan_sha256": digest(plan),
                "lock": lock.identity()}
        tmp = os.path.join(out, f"{MANIFEST}.{nonce}.new")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(canonical(mine))
            f.flush()
            os.fsync(f.fileno())
        hook("written")
        lock.check()
        try:
            os.link(tmp, final)
        except FileExistsError:
            pass                                   # another publisher won: validated below
        finally:
            os.unlink(tmp)                         # only this publisher's own temporary file
        hook("linked")                             # visible, not yet flushed: a cut here is covered below
        m = _read_manifest(final)
        if m is None:
            raise RunIdError("the run's manifest vanished after its publication")
    if m["lock"] != lock.identity():
        raise RunIdError("the run's lock is not the one its manifest was published under "
                         "(removed and made again): no controller is admitted over it")
    diff = _differences(m["plan"], plan)
    if diff:
        raise RunIdError(f"the run's manifest binds another plan (differs in {diff})")
    # durable before anything is admitted, on every bind, reuse included: a manifest a cut left
    # visible but unflushed is flushed here, or the bind refuses (Dots, 10:40 UTC, item 1)
    try:
        fd = os.open(final, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise RunIdError("the run's manifest is not a regular file")
            os.fsync(fd)
        finally:
            os.close(fd)
        _fsync_dir(out)
    except RunIdError:
        raise
    except OSError as e:
        raise RunIdError(f"the run's manifest cannot be made durable: {e}") from e
    if _read_manifest(final) != m:
        raise RunIdError("the run's manifest changed while it was bound")
    lock.check()
    return m


def bind_successor(lock, manifest, name, record, hook=None):
    """A record chained to the manifest (a segment's binding, such as Segment 2's schedule and
    transition seal), published once with no clobber and made durable; on reuse it must equal
    `record` exactly, and is made durable again before it is accepted. Returns it."""
    hook = hook or (lambda point: None)
    lock.check()
    if not (isinstance(name, str) and name and os.sep not in name and name not in (LOCK, MANIFEST)):
        raise RunIdError(f"{name!r} is not a successor record's name")
    want = {"version": VERSION, "nonce": manifest["nonce"], "plan_sha256": manifest["plan_sha256"],
            "record": record}
    try:
        canonical(want)
    except (TypeError, ValueError) as e:
        raise RunIdError(f"the successor record is not plain finite JSON: {e}") from e
    final = os.path.join(lock.out, name)
    if not os.path.lexists(final):
        tmp = os.path.join(lock.out, f"{name}.{secrets.token_hex(16)}.new")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(canonical(want))
            f.flush()
            os.fsync(f.fileno())
        lock.check()
        try:
            os.link(tmp, final)
        except FileExistsError:
            pass
        finally:
            os.unlink(tmp)
        hook("linked")
    try:
        st = os.lstat(final)
        if not stat.S_ISREG(st.st_mode):
            raise RunIdError(f"{name} is not a regular file")
        fd = os.open(final, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            os.fsync(fd)
            with os.fdopen(os.dup(fd)) as f:
                have = json.load(f)
        finally:
            os.close(fd)
        _fsync_dir(lock.out)
    except RunIdError:
        raise
    except (OSError, ValueError) as e:
        raise RunIdError(f"{name} cannot be read or made durable: {e}") from e
    if have != json.loads(canonical(want)):
        raise RunIdError(f"{name} binds another record or another run (it is never rewritten)")
    lock.check()
    return have


def read_successor(out, name, manifest):
    """Another run's successor record, only read: a regular file chained to that run's manifest
    (its nonce and plan digest). Returns its record; RunIdError otherwise."""
    p = os.path.join(os.path.realpath(out), name)
    try:
        st = os.lstat(p)
        if not stat.S_ISREG(st.st_mode):
            raise RunIdError(f"{name} is not a regular file")
        fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd) as f:
            have = json.load(f)
    except FileNotFoundError as e:
        raise RunIdError(f"{name} is missing") from e
    except RunIdError:
        raise
    except (OSError, ValueError) as e:
        raise RunIdError(f"{name} cannot be read: {e}") from e
    if not (isinstance(have, dict) and set(have) == {"version", "nonce", "plan_sha256", "record"}
            and have["version"] == VERSION and have["nonce"] == manifest["nonce"]
            and have["plan_sha256"] == manifest["plan_sha256"] and isinstance(have["record"], dict)):
        raise RunIdError(f"{name} is not chained to that run's manifest")
    return have["record"]
