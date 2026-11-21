"""Inspect downloaded prefix of yt Enzo tar.gz; no network, no archive extraction."""
import argparse
import ctypes as C
import ctypes.util
import hashlib
import json
import math
from pathlib import Path
import re
import tarfile
import tempfile

LIMIT = 32 * 1024**2
SNAPS = ("DD0015", "DD0020", "DD0025", "DD0030")
ARCHIVE_URL = "https://yt-project.org/data/enzo_tiny_cosmology.tar.gz"


def summarize_hdf(path):
    """Use local libhdf5 1.14+ to read one actual density and velocity grid per chunk."""
    lib_name = ctypes.util.find_library("hdf5_serial") or ctypes.util.find_library("hdf5")
    if not lib_name:
        raise RuntimeError("A local HDF5 1.14+ shared library is required.")
    lib = C.CDLL(lib_name)
    hid, hsize = C.c_int64, C.c_uint64
    cb_type = C.CFUNCTYPE(C.c_int, hid, C.c_char_p, C.c_void_p, C.c_void_p)

    def bind(name, ret, *args):
        f = getattr(lib, name)
        f.restype, f.argtypes = ret, args
        return f

    f_open = bind("H5Fopen", hid, C.c_char_p, C.c_uint, hid)
    f_close = bind("H5Fclose", C.c_int, hid)
    visit = bind("H5Ovisit3", C.c_int, hid, C.c_int, C.c_int, cb_type, C.c_void_p, C.c_uint)
    d_open = bind("H5Dopen2", hid, hid, C.c_char_p, hid)
    d_space = bind("H5Dget_space", hid, hid)
    rank = bind("H5Sget_simple_extent_ndims", C.c_int, hid)
    dims = bind("H5Sget_simple_extent_dims", C.c_int, hid, C.POINTER(hsize), C.POINTER(hsize))
    d_read = bind("H5Dread", C.c_int, hid, hid, hid, hid, hid, C.c_void_p)
    s_close = bind("H5Sclose", C.c_int, hid)
    d_close = bind("H5Dclose", C.c_int, hid)
    if bind("H5open", C.c_int)() < 0:
        raise RuntimeError("HDF5 initialization failed.")
    native_double = hid.in_dll(lib, "H5T_NATIVE_DOUBLE_g").value
    names = set()

    @cb_type
    def collect(_loc, name, _info, _arg):
        names.add(name.decode())
        return 0

    fid = f_open(str(path).encode(), 0, 0)
    if fid < 0:
        raise ValueError(f"Cannot open HDF5: {path.name}")
    try:
        if visit(fid, 0, 0, collect, None, 1) < 0:
            raise ValueError("HDF5 object walk failed.")
        groups = sorted({name.split("/")[0] for name in names if "/" in name})
        grid = next(g for g in groups if f"{g}/Density" in names)
        summary = {}
        for field in ("Density", "x-velocity", "y-velocity", "z-velocity", "Temperature"):
            key = f"{grid}/{field}"
            if key not in names:
                continue
            ds = d_open(fid,key.encode(),0)
            if ds < 0:
                raise ValueError(f"Cannot open {key}")
            sp = d_space(ds)
            if sp < 0:
                d_close(ds)
                raise ValueError(f"Cannot obtain dataspace for {key}")
            try:
                nd = rank(sp)
                if nd != 3:
                    raise ValueError(f"Expected a 3D grid for {key}, got rank {nd}")
                shape = (hsize*nd)()
                if dims(sp,shape,None) != nd:
                    raise ValueError(f"Cannot obtain dimensions for {key}")
                count = math.prod(shape)
                if not 1 <= count <= 1_000_000:
                    raise ValueError(f"Grid sample exceeds bounded reader: {count}")
                arr = (C.c_double*count)()
                if d_read(ds,native_double,0,0,0,arr) < 0:
                    raise ValueError(f"Failed reading {key}")
                summary[field] = {"shape":list(shape),"all_finite":all(map(math.isfinite,arr)),
                                  "raw_min":min(arr),"raw_max":max(arr)}
            finally:
                s_close(sp)
                d_close(ds)
        return {"object_paths":len(names),"sample_grid":grid,"sample_fields":summary,
                "available_field_names":sorted({name.split("/")[-1] for name in names if "/" in name})}
    finally:
        f_close(fid)


def read(prefix):
    size = prefix.stat().st_size
    if size > LIMIT:
        raise ValueError("Compressed prefix exceeds 32 MiB.")
    with prefix.open("rb") as compressed:
        sha = hashlib.file_digest(compressed,"sha256").hexdigest()
    records = {snap: {"parameters":{},"cpu_files":{}} for snap in SNAPS}
    truncation = None
    with tempfile.TemporaryDirectory() as temp, tarfile.open(prefix,"r|gz") as archive:
        try:
            for item in archive:
                p = Path(item.name)
                if len(p.parts) != 3 or not item.isfile():
                    continue
                directory,snap,name = p.parts
                if directory != "enzo_tiny_cosmology" or snap not in SNAPS:
                    continue
                if item.size > LIMIT:
                    raise ValueError(f"Archive member exceeds allowed size: {name}")
                if name == snap:
                    raw = archive.extractfile(item).read()
                    for key in ("CosmologyCurrentRedshift","CosmologyInitialRedshift",
                                "CosmologyComovingBoxSize","CosmologyHubbleConstantNow",
                                "CosmologyOmegaMatterNow","CosmologyOmegaLambdaNow",
                                "ComovingCoordinates","MultiSpecies","StarParticleCreation",
                                "StarParticleFeedback"):
                        match = re.search(r"^"+key+r"\s*=\s*([-+\d.eE]+)",raw.decode(),re.M)
                        if match:
                            records[snap]["parameters"][key] = float(match[1])
                if name == snap+".hierarchy":
                    raw = archive.extractfile(item).read().decode()
                    files = {Path(m).name for m in re.findall(r"(?:Baryon|Particle)FileName\s*=\s*(\S+)",raw)}
                    records[snap]["hierarchy_referenced_cpu_files"] = sorted(files)
                    records[snap]["hierarchy_grid_count"] = len(re.findall(r"^Grid\s*=\s*\d+",raw,re.M))
                if re.fullmatch(snap+r"\.cpu\d+",name):
                    destination = Path(temp)/name
                    destination.write_bytes(archive.extractfile(item).read())
                    records[snap]["cpu_files"][name] = summarize_hdf(destination)
                    destination.unlink()
        except (tarfile.ReadError, EOFError) as e:
            truncation = str(e)
    for rec in records.values():
        rec["all_hierarchy_referenced_cpu_files_read"] = (
            bool(rec.get("hierarchy_referenced_cpu_files")) and
            set(rec["hierarchy_referenced_cpu_files"]) == set(rec["cpu_files"]))
    return {"archive_url":ARCHIVE_URL,"full_archive_bytes_from_http_content_range":438589126,
            "downloaded_prefix_bytes":size,"prefix_sha256":sha,
            "partial_tar_read_stop":truncation,"snapshots":records,
            "classification":"actual late-time Enzo software fixture; not early scientific validation"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_prefix",type=Path)
    parser.add_argument("--json",type=Path)
    args = parser.parse_args()
    payload = json.dumps(read(args.archive_prefix),indent=2,allow_nan=False)+"\n"
    if args.json:
        args.json.write_text(payload)
    else:
        print(payload,end="")
