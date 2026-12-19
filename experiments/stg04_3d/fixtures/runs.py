"""A synthetic run for the rebuild tests: the same halo at every dump, an E1 component that
appears at dump 3 and its cold regions at dump 5, a decision dump at z = 22."""
import numpy as np

from experiments.stg04_3d.fixtures import analytic as A


def sequence(n=8, seed=0):
    zs = np.linspace(24.0, 20.0, n)
    zs[np.argmin(np.abs(zs - 22.0))] = 22.0
    snaps = []
    for i, z in enumerate(zs):
        s = A.snapshot(seed, z=float(z))
        s.t_myr = 130.0 + 1.1 * i
        g = s.gas
        if i < 3:                          # no E1 gas yet
            g["nH"][:] = 1.0
            g["xH2"][:] = 1e-6
            g["T"][:] = 1000.0
        elif i < 5:                        # E1 (T <= 500 K), not yet at the label's 400 K
            g["T"][g["T"] <= 400] = 450.0
        snaps.append(s)
    return snaps


def reduce_run(snaps, fn):
    return [{"t": s.t_myr, "z": s.z, "records": fn(s)} for s in snaps]
