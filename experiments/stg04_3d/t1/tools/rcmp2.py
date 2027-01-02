import h5py, glob, sys
def load(path):
    out={}
    for fn in sorted(glob.glob(path+".cpu*")):
        with h5py.File(fn) as h:
            for g in h:
                if g.startswith("Grid"): out[g]={k: h[g][k][()] for k in h[g]}
    return out
A,B=load(sys.argv[1]),load(sys.argv[2])
bad={}
for g in A:
    for f in A[g]:
        if g not in B or f not in B[g] or A[g][f].shape!=B[g][f].shape: bad[(g,f)]="missing/shape"; continue
        n=int((A[g][f]!=B[g][f]).sum())
        if n: bad[(g,f)]=n
print(len(A), len(B), "differences:", bad if bad else "none")
