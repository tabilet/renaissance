"""The whole verifier (make_verifier: OutputLog, schema, every dataset read with Fletcher32, then
restart_check with its comparison) on a production-sized synthetic dump. The no-step reload is
stood in for by a writer that hard-links the dump's files under the probe's name and lists the
grids in reverse order with their pointers, as an unrebuilt reload writes them in another order.
argv: dump_root frozen=<frozen schema JSON> [limit overrides as k=v] [free=<bytes>]
[deadline_s=<s>] [flip=<group/dataset> to change one value in the reload]"""
import h5py, json, os, re, sys, time, shutil
import numpy as np
sys.path.insert(0, "/home/claude/renaissance")
from experiments.stg04_3d.driver import enzo_verify as ev, reload_compare as rc
root = sys.argv[1]
opts = dict(a.split("=", 1) for a in sys.argv[2:])
dump = os.path.join(root, "DD0001", "DD0001")
fz = json.load(open(opts.pop("frozen")))
kw = dict(ev.load_schema(fz, fz["build"], fz["role"]), min_attributes=1)
lim = rc.Limits(**{k: int(v) for k, v in opts.items() if k in rc.Limits.__dataclass_fields__})
free = (lambda p: int(opts["free"])) if "free" in opts else None
t0 = time.time()
deadline = (lambda: t0 + float(opts["deadline_s"])) if "deadline_s" in opts else None

def reload(argv, cwd, timeout=None, on_start=None):
    p = argv[-1]
    src = os.path.dirname(dump)
    out = os.path.join(cwd, "RC0001"); os.makedirs(out)
    text = open(p).read()
    text = re.sub(r"Stg04CheckpointPhase\s*=.*", "Stg04CheckpointPhase = 0", text)
    open(os.path.join(out, "rcheck0001"), "w").write(text)
    blocks, ptr, cur = [], [], None
    for line in open(dump + ".hierarchy"):
        if line.startswith("Pointer:"):
            ptr.append(line); continue
        if line.startswith("Grid ="):
            cur = []; blocks.append(cur)
        cur.append(line.replace("./DD0001/DD0001", "./RC0001/rcheck0001"))
    open(os.path.join(out, "rcheck0001.hierarchy"), "w").write(
        "".join(l for b in reversed(blocks) for l in b) + "".join(reversed(ptr)))
    for f in os.listdir(src):
        m = re.fullmatch(r"DD0001\.(cpu\d{4})", f)
        if m:
            dst = os.path.join(out, f"rcheck0001.{m.group(1)}")
            if "flip" in opts and m.group(1) == "cpu0000":
                shutil.copy(os.path.join(src, f), dst)
                os.chmod(dst, 0o644)
                with h5py.File(dst, "r+") as h:
                    ds = h[opts["flip"]]
                    k = (5, 5, slice(5, 6)) if len(ds.shape) == 3 else slice(1234567, 1234568)
                    x = ds[k]; x[...] = np.nextafter(x, 2.0); ds[k] = x
            else:
                os.link(os.path.join(src, f), dst)
    shutil.copy(dump + ".boundary", os.path.join(out, "rcheck0001.boundary"))
    open(os.path.join(cwd, "OutputLog"), "w").write("DATASET WRITTEN ./RC0001/rcheck0001 40 1.25 0 1\n")
    return 0
v = ev.make_verifier(h5py, lambda q: root, "/enzo", 2, os.path.join(root, "..", "scratch-" + os.path.basename(root)),
                     reload, mode="fletcher32", schema_kw=kw, free_bytes=free, deadline=deadline,
                     limits=lim)(dump)
print(json.dumps({"ok": v.ok, "problems": v.problems[:6], "seconds": round(time.time() - t0, 1),
                  "restart": {k: v.restart.get(k) for k in ("dump_bytes", "compare_bytes", "needed_bytes", "reload_s", "compare")}},
                 default=str))
