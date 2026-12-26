"""A production-sized synthetic dump for the integrated reload check: 2 x 256^3 particles (dark
matter type 1 and tracers type 3 with overlapping IDs, attribute 0 creation_time carrying flags),
12 grids (8 top, 4 children) on 4 files with uneven occupancy, Fletcher32 on every dataset.
mode "even" or "skew" (one grid holds half, IDs strided by 64)."""
import h5py, numpy as np, os, sys
out, mode = sys.argv[1], sys.argv[2]
N = 256 ** 3
rng = np.random.default_rng(7)
d = os.path.join(out, "DD0001"); os.makedirs(d, exist_ok=True)
stem = os.path.join(d, "DD0001")
tops = [(x, y, z) for z in (0, .5) for y in (0, .5) for x in (0, .5)]
grids = [(k + 1, (x, y, z), (x + .5, y + .5, z + .5), (32, 32, 32), None) for k, (x, y, z) in enumerate(tops)]
for c in range(4):                      # children of grids 1..4
    p = grids[c]
    le = tuple(a + .125 for a in p[1]); re_ = tuple(a + .25 for a in le)
    grids.append((9 + c, le, re_, (16, 16, 16), p[0]))
if mode == "even":
    w = np.array([.13, .12, .11, .1, .09, .09, .08, .08, .05, .05, .05, .05])
else:
    w = np.array([.5] + [.04] * 11)
w = w / w.sum()
counts = np.floor(w * N).astype(np.int64); counts[0] += N - counts.sum()
ids = np.arange(N, dtype=np.int64) * (64 if mode == "skew" else 1)
perm = rng.permutation(N)
hier, start = [], 0
files = {}
for (gid, le, re_, dims, parent), m in zip(grids, counts):
    fn = f"DD0001.cpu{(gid - 1) % 4:04d}"
    if fn not in files:
        files[fn] = h5py.File(os.path.join(d, fn), "w")
    f = files[fn]
    g = f.create_group(f"Grid{gid:08d}")
    for fld in ("Density", "TotalEnergy"):
        g.create_dataset(fld, data=rng.random(dims[::-1]), fletcher32=True)
    sel = perm[start:start + m]; start += m
    n = 2 * m
    t = np.concatenate([np.ones(m, np.int64), np.full(m, 3, np.int64)])
    i = np.concatenate([ids[sel], ids[sel]])
    order = rng.permutation(n)
    t, i = t[order], i[order]
    g.create_dataset("particle_index", data=i, fletcher32=True)
    g.create_dataset("particle_type", data=t.astype(">i8"), fletcher32=True)
    for c in ("particle_position_x", "particle_position_y", "particle_position_z",
              "particle_velocity_x", "particle_velocity_y", "particle_velocity_z", "particle_mass"):
        g.create_dataset(c, data=rng.random(n), fletcher32=True)
    ct = np.where((t == 3) & (rng.random(n) < 0.01), 1.0, -99999.0)
    g.create_dataset("creation_time", data=ct, fletcher32=True)
    hier += [f"Grid = {gid}", "GridStartIndex = 3 3 3",
             "GridEndIndex = " + " ".join(str(3 + k - 1) for k in dims),
             "GridLeftEdge = " + " ".join(repr(a) for a in le),
             "GridRightEdge = " + " ".join(repr(a) for a in re_),
             f"BaryonFileName = ./DD0001/{fn}", f"ParticleFileName = ./DD0001/{fn}",
             f"NumberOfParticles = {n}"]
for f in files.values():
    f.close()
this = {k: k + 1 for k in range(1, 8)}; this[8] = 0
for c in range(9, 13):
    this[c] = 0
hier += [f"Pointer: Grid[{k}]->NextGridThisLevel = {v}" for k, v in sorted(this.items())]
hier += [f"Pointer: Grid[{p}]->NextGridNextLevel = {c}" for c, p in ((9, 1), (10, 2), (11, 3), (12, 4))]
open(stem + ".hierarchy", "w").write("\n".join(hier) + "\n")
open(stem + ".boundary", "w").write("b")
open(stem, "w").write("InitialCycleNumber = 40\nInitialTime = 1.25\nCosmologyCurrentRedshift = 30.0\n"
                      "DataDumpName = DD\nRedshiftDumpName = RedshiftOutput\nNumberOfParticleAttributes = 1\n"
                      "DataLabel[0] = Density\nDataLabel[1] = TotalEnergy\n"
                      "BoundaryConditionName = DD0001/DD0001.boundary\n"
                      "Stg04CheckpointPhase = 1\nStg04CheckpointReason = 1\n")
open(os.path.join(out, "OutputLog"), "w").write("DATASET WRITTEN ./DD0001/DD0001 40 1.25 0 1\n")
print("rows", 2 * N, "counts", (2 * counts).tolist())
