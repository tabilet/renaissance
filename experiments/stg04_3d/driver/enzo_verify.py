"""Verification of a real Enzo dump (plan section 2, "Verification of a dump"), for the
segment-1 runner and the driver on yixin.

A dump passes when (1) Enzo recorded it as written: its name appears in the run's OutputLog,
which Enzo appends after the whole dump is on disk (Group_WriteAllData.C); (2) every file the
hierarchy names exists and every dataset of every grid group reads in full through h5py, which
checks each chunk's Fletcher32 checksum when the run writes with WriteFletcher32 = 1 (patch part
(c)) and raises on a mismatch; and (3) Enzo itself loads the dump: `restart_check` runs the build
with -r on a copy of the dump's parameter file whose StopCycle is the dump's own cycle, in a
scratch directory under the run's evidence area, and its exit status is the verdict. Step (3)
writes one dump of the same size there, removed after the check, which the space reservation
must cover (a point for Dots).

With the digest mechanism instead of Fletcher32, (2) also compares each dataset's FNV-1a digest
with the dump's .digests sidecar. h5py and the process runner are passed in, so the tests here
use stand-ins; the h5py path is exercised on real dumps in T1."""
import os
import re
import shutil

from experiments.stg04_3d.driver import enzo_chunk as ec

FNV_OFFSET, FNV_PRIME = 0xcbf29ce484222325, 0x100000001b3


def fnv1a64(data):
    h = FNV_OFFSET
    for b in data:
        h ^= b
        h = (h * FNV_PRIME) & 0xFFFFFFFFFFFFFFFF
    return h


def in_output_log(run_dir, param_path):
    log = os.path.join(run_dir, "OutputLog")
    if not os.path.exists(log):
        return False
    name = os.path.basename(param_path)
    with open(log) as f:
        return any(re.search(rf"(^|[\s/]){re.escape(name)}(\s|$)", line) for line in f)


def grid_files(param_path):
    """The data files the hierarchy names (BaryonFileName / ParticleFileName lines)."""
    d = os.path.dirname(param_path)
    files = set()
    with open(param_path + ".hierarchy") as f:
        for line in f:
            m = re.match(r"\s*(BaryonFileName|ParticleFileName)\s*=\s*(\S+)", line)
            if m:
                files.add(os.path.join(d, os.path.basename(m.group(2))))
    return sorted(files)


def read_all(h5py, path, digests=None):
    """Reads every dataset of every group in full. Returns (datasets read, problems)."""
    problems, n = [], 0
    try:
        with h5py.File(path, "r") as f:
            def visit(name, obj):
                nonlocal n
                if hasattr(obj, "shape") and hasattr(obj, "dtype"):
                    try:
                        data = obj[()]
                    except Exception as e:                  # a Fletcher32 mismatch raises here
                        problems.append(f"{os.path.basename(path)}:{name}: {e}")
                        return
                    n += 1
                    if digests is not None:
                        key = f"{os.path.basename(path)}:{name}"
                        want = digests.get(key)
                        got = fnv1a64(memoryview(data).cast("B")) if hasattr(data, "tobytes") else None
                        if want is None or got != want:
                            problems.append(f"{key}: digest {got} against {want}")
            f.visititems(visit)
    except Exception as e:
        problems.append(f"{os.path.basename(path)}: {e}")
    return n, problems


def read_digests(param_path):
    """The dump's digest sidecars, as patch part (c) writes them (New_Grid_WriteGrid.C):
    "<file> <dataset> <type size> <count> <64-bit hex digest>" per write. Keyed by file name and
    dataset path; a dataset digested twice is refused (each must appear exactly once)."""
    out = {}
    d = os.path.dirname(param_path)
    for p in sorted(os.listdir(d)):
        if p.endswith(".digests") and p.startswith(os.path.basename(param_path) + "."):
            with open(os.path.join(d, p)) as f:
                for line in f:
                    parts = line.split()
                    if len(parts) != 5:
                        raise ValueError(f"{p}: malformed digest line")
                    key = f"{os.path.basename(parts[0])}:{parts[1].lstrip('/')}"
                    if key in out:
                        raise ValueError(f"dataset {key} digested twice")
                    out[key] = int(parts[4], 16)
    return out


def flip_one_bit(h5py, path, dataset, bit=3):
    """In a copy made for the write-time check test: flips one bit inside the stored payload of
    one dataset (its first chunk with Fletcher32, else its contiguous data), at the byte the
    HDF5 file reports, so the file still opens and the dataset still has its shape."""
    with h5py.File(path, "r") as f:
        ds = f[dataset]
        try:
            info = ds.id.get_chunk_info(0)
            offset, size = info.byte_offset, info.size
        except Exception:
            offset, size = ds.id.get_offset(), ds.id.get_storage_size()
    if offset is None or size < 1:
        raise ValueError(f"{dataset} has no stored payload to flip")
    with open(path, "r+b") as f:
        f.seek(offset + size // 2)
        b = f.read(1)
        f.seek(offset + size // 2)
        f.write(bytes([b[0] ^ (1 << bit)]))
    return offset + size // 2


def restart_check(binary, ranks, param_path, scratch_root, execute):
    """Enzo loads the dump and stops before its first step: StopCycle = the dump's cycle. Runs in
    a fresh scratch directory with the dump's files linked in; everything there is removed."""
    prm = ec.read_params(param_path)
    cycle = int(prm["InitialCycleNumber"])
    os.makedirs(scratch_root, exist_ok=True)
    n = len([d for d in os.listdir(scratch_root) if d.startswith("restart-check-")])
    d = os.path.join(scratch_root, f"restart-check-{n + 1:04d}")
    os.makedirs(d)
    try:
        here = os.path.join(d, os.path.basename(os.path.dirname(param_path)))
        os.makedirs(here)
        name = os.path.basename(param_path)
        for f in ec.dump_files(param_path):
            if os.path.basename(f) != name:
                os.link(f, os.path.join(here, os.path.basename(f)))
        with open(param_path) as f:
            text = f.read()
        p = os.path.join(here, name)
        with open(p, "w") as f:
            f.write(ec.set_params(text, {"StopCycle": str(cycle), "StopCPUTime": "1e9"}))
        return execute(["mpirun", "-np", str(ranks), binary, "-r", p], d) == 0
    finally:
        shutil.rmtree(d, ignore_errors=True)


def make_verifier(h5py, run_dir_of, binary, ranks, scratch_root, execute, mode="fletcher32"):
    """verify(param path) -> bool for Segment1Runner and the driver."""
    if mode not in ("fletcher32", "digest"):
        raise ValueError(mode)

    def verify(param_path):
        if not in_output_log(run_dir_of(param_path), param_path):
            return False
        files = grid_files(param_path)
        if not files or not all(os.path.exists(f) for f in files):
            return False
        digests = read_digests(param_path) if mode == "digest" else None
        for f in files:
            n, problems = read_all(h5py, f, digests)
            if problems or n == 0:
                return False
        return restart_check(binary, ranks, param_path, scratch_root, execute)
    return verify
