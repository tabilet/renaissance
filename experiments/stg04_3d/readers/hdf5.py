"""The HDF5 reader, the only project code the reducer and the reference pass share (plan
section 2). It returns plain arrays in the units Enzo writes, converted once to proper kpc,
Msun, km/s and K. The real reader is written against the pinned Enzo's HDF5 layout in phase B
and tested on real dumps in T1; this version reads the stand-in dump format and builds
in-memory snapshots for the synthetic fixtures."""
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Snapshot:
    z: float
    t_myr: float
    box: float                         # proper kpc
    dm: dict                           # pos (n,3), vel (n,3), mass, id, width
    gas: dict                          # pos, vel, mass, width, T, nH, xH2, xe, level, phi, potential
    tracers: dict = field(default_factory=dict)   # id, pos, flag, cell (flat cell index)
    grid_shape: tuple = None           # gas on a uniform grid in C order, for masks
    cycle: int = 0


def cell_index(pos, box, shape):
    """Flat C-order index of the uniform-grid cell containing each position."""
    n = np.asarray(shape)
    ijk = np.clip(np.floor(np.asarray(pos, float) / box * n).astype(int), 0, n - 1)
    return (ijk[:, 0] * n[1] + ijk[:, 1]) * n[2] + ijk[:, 2]
