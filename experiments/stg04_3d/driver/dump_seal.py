"""Immutable dump seals (the manifest/SEAL item of Dots' reviews; spec §2.6 for the driver's side).

A dump is sealed once, right after it has verified and before it can become a resume point: the
driver lists its directory, refuses anything that is not a regular file of this dump (another
dump's file, a stray file, a link, a subdirectory), hashes every file, reads the dump's own
checkpoint lines, and writes a canonical manifest. The manifest is created once (a new name is
linked into place, so an existing seal is never overwritten); a second seal of the same dump
must produce the same bytes, otherwise the dump changed and sealing fails. The manifest and every
dump file are made read-only, and the manifest's SHA-256 goes into the runner's journal.

Before a chunk restarts from a dump, `check` recomputes everything live against that journaled
digest: the manifest's bytes, its canonical form and identity, exactly the listed files (none
missing, none extra), each a regular file with no write bit, its size and hash, and the dump's
checkpoint lines. Any difference refuses the launch and keeps every file.

After Dots' 13:02 UTC review: a seal names the dump by its path relative to the run's root
(attempt directory included, so two attempts' DD0001 are two seals), refuses a path outside the
root or through a linked directory, is made only from the bytes the verifier hashed (`expected`),
syncs the dump's files and directories and the manifest before it returns, and `check` returns
the file map from the exact bytes it authenticated, for the adapter to use at launch."""
import hashlib
import json
import os
import stat

FORMAT = 1
SEAL_DIR = "seals"
PARAM_KEYS = ("Stg04CheckpointPhase", "Stg04CheckpointReason", "InitialCycleNumber",
              "InitialTime", "CosmologyCurrentRedshift")


class SealError(RuntimeError):
    pass


def _sha(path, block=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(block):
            h.update(chunk)
    return h.hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def _params(path):
    """The seal-relevant lines exactly as written, from column 0 (Enzo's own reader's view)."""
    seen = {}
    with open(path, "rb") as f:
        for raw in f:
            line = raw.decode("ascii", "strict").rstrip("\n")
            for k in PARAM_KEYS:
                if line.startswith(k + " ") or line.startswith(k + "="):
                    seen.setdefault(k, []).append(line.split("=", 1)[1].strip() if "=" in line else "")
    return {k: v[-1] for k, v in seen.items()}, {k for k, v in seen.items() if len(v) > 1}


def listing(param_path):
    """(files {basename: {size, sha256}}, problems) for the dump's whole directory."""
    d, name = os.path.split(param_path)
    files, problems = {}, []
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        st = os.lstat(p)
        if not stat.S_ISREG(st.st_mode):
            problems.append(f"{f} is not a regular file")
            continue
        if not (f == name or f.startswith(name + ".")):
            problems.append(f"{f} is not a file of {name}")
            continue
        files[f] = {"size": st.st_size, "sha256": _sha(p)}
    if name not in files:
        problems.append(f"{name} itself is missing")
    return files, problems


def relative(root, param_path):
    """The dump's path relative to the run's root; refuses one outside it or through a link."""
    r, p = os.path.realpath(root), os.path.abspath(param_path)
    rel = os.path.relpath(p, os.path.abspath(root))
    if rel.startswith("..") or os.path.isabs(rel) or os.path.realpath(p) != os.path.join(r, rel):
        raise SealError(f"{param_path} is not inside {root} without links")
    cur = os.path.abspath(root)
    for part in rel.split(os.sep)[:-1]:
        cur = os.path.join(cur, part)
        if os.path.islink(cur) or not os.path.isdir(cur):
            raise SealError(f"{param_path} is reached through {cur}, which is not a plain directory")
    return rel


def manifest(param_path, binary_sha256, rel):
    files, problems = listing(param_path)
    if problems:
        raise SealError(f"{param_path} cannot be sealed: {'; '.join(problems)}")
    params, twice = _params(param_path)
    if twice or set(params) != set(PARAM_KEYS):
        raise SealError(f"{param_path} cannot be sealed: checkpoint lines missing "
                        f"{sorted(set(PARAM_KEYS) - set(params))} or repeated {sorted(twice)}")
    d, name = os.path.split(param_path)
    return {"format": FORMAT, "path": rel, "name": name,
            "binary_sha256": binary_sha256, "params": params, "files": files}


def seal_path(root, param_path):
    return os.path.join(root, SEAL_DIR, relative(root, param_path) + ".json")


def plain_ancestors(root, path):
    """Refuse unless root is a directory at its own real path and every existing directory from
    root down to path's directory is a plain directory, not a link (Dots' 16:51 UTC review): the
    containment check before any directory or seal is made below root, and before a seal is read."""
    r = os.path.abspath(root)
    if os.path.islink(r) or not os.path.isdir(r) or os.path.realpath(r) != r:
        raise SealError(f"{root} is not a plain directory at its own path")
    rel = os.path.relpath(os.path.abspath(os.path.dirname(path)), r)
    if rel.startswith("..") or os.path.isabs(rel):
        raise SealError(f"{path} is not below {root}")
    cur = r
    for part in ([] if rel == "." else rel.split(os.sep)):
        cur = os.path.join(cur, part)
        if not os.path.lexists(cur):
            break
        if os.path.islink(cur) or not os.path.isdir(cur):
            raise SealError(f"{cur} is not a plain directory")


def plain_new_path(path):
    """Refuse unless the deepest existing ancestor of path is at its own real path (no link
    anywhere above it) and whatever of path already exists is a plain directory: checked before
    makedirs(path), so nothing is created through a linked parent."""
    a = os.path.abspath(path)
    cur = a
    while not os.path.lexists(cur):
        cur = os.path.dirname(cur)
    if os.path.islink(cur) or not os.path.isdir(cur) or os.path.realpath(cur) != cur:
        raise SealError(f"{path} would be made through {cur}, which is not a plain directory at its own path")


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def seal(root, param_path, binary_sha256, expected):
    """Seal the dump once; returns the manifest's SHA-256. Idempotent only for identical bytes.
    `expected` is {file name: SHA-256} as the verifier hashed the dump: the seal is refused unless
    the dump's whole directory is exactly those files with those hashes."""
    rel = relative(root, param_path)
    m = manifest(param_path, binary_sha256, rel)
    if not expected or {f: v["sha256"] for f, v in m["files"].items()} != expected:
        raise SealError(f"{param_path} is not the dump that passed verification")
    body = canonical(m)
    digest = hashlib.sha256(body).hexdigest()
    target = seal_path(root, param_path)
    plain_ancestors(root, target)                 # no linked seal directory, before any write
    # every directory made for the seal is synced, and so is its parent (Dots' 13:20 UTC review)
    made, d = [], os.path.dirname(target)
    while not os.path.isdir(d):
        made.append(d)
        d = os.path.dirname(d)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    for x in made:
        _fsync_dir(x)
        _fsync_dir(os.path.dirname(x))
    if os.path.lexists(target):
        if _read(target) != body:
            raise SealError(f"{param_path} already has a different seal; the dump changed")
    else:
        tmp = f"{target}.{os.getpid()}.new"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
        try:
            os.write(fd, body)
            os.fsync(fd)
        finally:
            os.close(fd)
        try:
            os.link(tmp, target)                 # fails if a seal appeared meanwhile
        finally:
            os.remove(tmp)
        _fsync_dir(os.path.dirname(target))
        if _read(target) != body:
            raise SealError(f"the seal of {param_path} did not read back")
    d = os.path.dirname(param_path)
    for f in json.loads(body)["files"]:
        p = os.path.join(d, f)
        os.chmod(p, 0o444)
        fd = os.open(p, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    for x in (d, os.path.dirname(d), os.path.dirname(target)):
        _fsync_dir(x)
    return digest


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def check(root, param_path, digest, binary_sha256=None):
    """Problems with restarting from the dump now, against its journaled seal digest."""
    return authenticate(root, param_path, digest, binary_sha256)[0]


def authenticate(root, param_path, digest, binary_sha256=None):
    """(problems, the sealed file map {name: {size, sha256}} from the very bytes checked)."""
    p, m = _authenticate(root, param_path, digest, binary_sha256)
    return p, (None if p else m["files"])


def _authenticate(root, param_path, digest, binary_sha256):
    try:
        target = seal_path(root, param_path)
        rel = relative(root, param_path)
        plain_ancestors(root, target)
    except SealError as e:
        return [str(e)], None
    if not digest:
        return [f"{param_path} has no seal in the journal"], None
    try:
        st = os.lstat(target)
    except FileNotFoundError:
        return [f"the seal of {param_path} is missing"], None
    if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o222:
        return [f"the seal of {param_path} is not a read-only regular file"], None
    body = _read(target)
    if hashlib.sha256(body).hexdigest() != digest:
        return [f"the seal of {param_path} does not match the journal"], None
    try:
        m = json.loads(body)
    except ValueError:
        return [f"the seal of {param_path} is not JSON"], None
    if canonical(m) != body:
        return [f"the seal of {param_path} is not canonical"], None
    d, name = os.path.split(param_path)
    problems = []
    if m.get("format") != FORMAT or m.get("path") != rel or m.get("name") != name:
        problems.append(f"the seal names another dump than {param_path}")
    if binary_sha256 is not None and m.get("binary_sha256") != binary_sha256:
        problems.append(f"{param_path} was sealed from another build")
    files, listed = listing(param_path)
    problems += listed
    want = m.get("files") or {}
    for f in sorted(set(want) - set(files)):
        problems.append(f"{f} is missing")
    for f in sorted(set(files) - set(want)):
        problems.append(f"{f} was not in the seal")
    for f in sorted(set(want) & set(files)):
        if files[f] != want[f]:
            problems.append(f"{f} changed since it was sealed")
        if os.lstat(os.path.join(d, f)).st_mode & 0o222:
            problems.append(f"{f} is writable")
    if not problems:
        params, twice = _params(param_path)
        if twice or params != m.get("params"):
            problems.append(f"{param_path}'s checkpoint lines differ from its seal")
    return problems, m



def manifest_files(root, param_path, digest):
    """(problems, the sealed file names) from the seal manifest alone, whether or not the dump's
    files are still there: the release intent's authentication after a crash."""
    p, m = sealed_manifest(root, param_path, digest)
    return p, (None if p else sorted(m["files"]))


def sealed_manifest(root, param_path, digest, binary_sha256=None):
    """(problems, the seal manifest) authenticated against the journal's digest from the seal
    alone, whether or not the dump's files are still there: a released sample's lineage (its
    checkpoint lines, build and file inventory) stays provable."""
    if os.path.isdir(os.path.dirname(param_path)):
        try:
            rel = relative(root, param_path)
        except SealError as e:
            return [str(e)], None
    else:                                  # the dump's directory itself was removed
        rel = os.path.relpath(os.path.abspath(param_path), os.path.abspath(root))
        if rel.startswith("..") or os.path.isabs(rel):
            return ["the dump is not inside the run root"], None
        try:
            relative(root, os.path.join(os.path.dirname(os.path.dirname(param_path)), "x"))
        except SealError as e:             # what is left of its path is plain directories
            return [str(e)], None
    target = os.path.join(root, SEAL_DIR, rel + ".json")
    try:
        plain_ancestors(root, target)
    except SealError as e:
        return [str(e)], None
    try:
        st = os.lstat(target)
    except FileNotFoundError:
        return ["the seal is missing"], None
    if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o222:
        return ["the seal is not a read-only regular file"], None
    body = _read(target)
    if not digest or hashlib.sha256(body).hexdigest() != digest:
        return ["the seal does not match the journaled digest"], None
    m = json.loads(body)
    if canonical(m) != body or m.get("path") != rel or m.get("name") != os.path.basename(param_path):
        return ["the seal names another dump"], None
    names = sorted(m.get("files") or {})
    if not names or any("/" in f or f in ("", ".", "..") for f in names):
        return ["the seal's file names are not plain names"], None
    if binary_sha256 is not None and m.get("binary_sha256") != binary_sha256:
        return ["the seal names another build"], None
    if not isinstance(m.get("params"), dict) or set(m["params"]) != set(PARAM_KEYS):
        return ["the seal's checkpoint lines are not the sealed set"], None
    return [], m
