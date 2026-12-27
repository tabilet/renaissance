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
VERSION = 1
# every record a run leaves in its directory: one of them without the manifest and the lock is
# a run this code cannot bind, so it is refused rather than adopted (Dots, 09:39 UTC)
ARTIFACTS = ("ledger.json", "ledger.json.lock", "ledger.json.new", "segment1", "segment2.json",
             "segment2-log.jsonl", "evidence", "inflight.json", "worker.json", "try-debits.json",
             "windows", "transition.json")
ARTIFACT_PREFIXES = ("attempt-", "record-")
PLAN_KEYS = {"role", "budget_s", "wall_cap_s", "binary_sha256", "ranks", "launcher", "shim_sha256",
             "env_keys", "initial_source", "memory_plan_sha256", "config_sha256", "generator_sha256",
             "policies"}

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
    """The run records already in `out` (names), whatever made them."""
    try:
        names = os.listdir(out)
    except FileNotFoundError:
        return []
    return sorted(n for n in names if n in ARTIFACTS or n.startswith(ARTIFACT_PREFIXES))


def plan_problems(plan):
    if not isinstance(plan, dict):
        return ["the plan is not a mapping"]
    p = []
    if set(plan) != PLAN_KEYS:
        p.append(f"the plan's fields: missing {sorted(PLAN_KEYS - set(plan))}, "
                 f"extra {sorted(set(plan) - PLAN_KEYS)}")
    try:
        canonical(plan)
    except (TypeError, ValueError) as e:
        p.append(f"the plan is not plain finite JSON: {e}")
    return p


class RunLock:
    def __init__(self, out):
        self.out = os.path.realpath(out)
        self.path = os.path.join(self.out, LOCK)
        self.fd = None
        found = artifacts(self.out)
        has_manifest = os.path.lexists(os.path.join(self.out, MANIFEST))
        if (found or has_manifest) and not os.path.lexists(self.path):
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
        if created and (found or has_manifest):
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
        # the lock's own token, made once with it and kept: the manifest records it with the
        # inode, so a lock file made again over this run never matches (Dots, 10:24 UTC)
        token = None
        try:
            old = json.loads(os.pread(fd, 4096, 0).decode() or "null")
            token = old.get("token") if isinstance(old, dict) else None
        except ValueError:
            token = None
        if not (isinstance(token, str) and len(token) == 32):
            if has_manifest:
                self.close()
                raise RunIdError("the run's lock has lost its token: it is not the run's lock")
            token = secrets.token_hex(16)
        self.token = token
        os.ftruncate(fd, 0)
        os.pwrite(fd, canonical({"token": token, "pid": self.pid, "start": _start(self.pid)}).encode(), 0)
        os.fsync(fd)
        if created:
            _fsync_dir(self.out)

    def identity(self):
        """What the manifest records of this lock: its token and inode."""
        return {"token": self.token, "ino": self.id[1]}

    @staticmethod
    def _holder(fd):
        try:
            return os.pread(fd, 256, 0).decode(errors="replace") or "unknown"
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
            and isinstance(m.get("lock"), dict) and set(m["lock"]) == {"token", "ino"}
            and m["version"] == VERSION and isinstance(m["nonce"], str) and len(m["nonce"]) == 32
            and all(c in "0123456789abcdef" for c in m["nonce"])):
        raise RunIdError("the run's manifest does not hold")
    bad = plan_problems(m["plan"])
    if bad or digest(m["plan"]) != m["plan_sha256"]:
        raise RunIdError("the run's manifest does not hold: " + "; ".join(bad or ["its plan digest"]))
    return m


def _differences(have, want):
    out = []
    for k in sorted(set(have) | set(want)):
        if canonical(have.get(k)) != canonical(want.get(k)):
            out.append(k)
    return out


def bind(lock, plan, hook=None):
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
    if m is None:
        found = artifacts(out)
        if found:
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
        _fsync_dir(out)
        hook("linked")
        m = _read_manifest(final)
        if m is None:
            raise RunIdError("the run's manifest vanished after its publication")
    if m["lock"] != lock.identity():
        raise RunIdError("the run's lock is not the one its manifest was published under "
                         "(removed and made again): no controller is admitted over it")
    diff = _differences(m["plan"], plan)
    if diff:
        raise RunIdError(f"the run's manifest binds another plan (differs in {diff})")
    lock.check()
    return m
