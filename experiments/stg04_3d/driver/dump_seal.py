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
checkpoint lines. Any difference refuses the launch and keeps every file."""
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


def manifest(param_path, binary_sha256):
    files, problems = listing(param_path)
    if problems:
        raise SealError(f"{param_path} cannot be sealed: {'; '.join(problems)}")
    params, twice = _params(param_path)
    if twice or set(params) != set(PARAM_KEYS):
        raise SealError(f"{param_path} cannot be sealed: checkpoint lines missing "
                        f"{sorted(set(PARAM_KEYS) - set(params))} or repeated {sorted(twice)}")
    d, name = os.path.split(param_path)
    return {"format": FORMAT, "dir": os.path.basename(d), "name": name,
            "binary_sha256": binary_sha256, "params": params, "files": files}


def seal_path(root, param_path):
    d, name = os.path.split(param_path)
    return os.path.join(root, SEAL_DIR, f"{os.path.basename(d)}.{name}.json")


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def seal(root, param_path, binary_sha256):
    """Seal the dump once; returns the manifest's SHA-256. Idempotent only for identical bytes."""
    body = canonical(manifest(param_path, binary_sha256))
    digest = hashlib.sha256(body).hexdigest()
    target = seal_path(root, param_path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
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
    for f in json.loads(body)["files"]:
        os.chmod(os.path.join(os.path.dirname(param_path), f), 0o444)
    return digest


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def check(root, param_path, digest, binary_sha256=None):
    """Problems with restarting from the dump now, against its journaled seal digest."""
    target = seal_path(root, param_path)
    if not digest:
        return [f"{param_path} has no seal in the journal"]
    try:
        st = os.lstat(target)
    except FileNotFoundError:
        return [f"the seal of {param_path} is missing"]
    if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o222:
        return [f"the seal of {param_path} is not a read-only regular file"]
    body = _read(target)
    if hashlib.sha256(body).hexdigest() != digest:
        return [f"the seal of {param_path} does not match the journal"]
    try:
        m = json.loads(body)
    except ValueError:
        return [f"the seal of {param_path} is not JSON"]
    if canonical(m) != body:
        return [f"the seal of {param_path} is not canonical"]
    d, name = os.path.split(param_path)
    problems = []
    if m.get("format") != FORMAT or m.get("dir") != os.path.basename(d) or m.get("name") != name:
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
    return problems


def files_of(root, param_path):
    """The sealed file map {basename: sha256}, for comparing with the hashes taken at launch."""
    m = json.loads(_read(seal_path(root, param_path)))
    return {f: v["sha256"] for f, v in m["files"].items()}
