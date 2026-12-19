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
    # the first prod(grid_shape) gas entries are the uniform grid (masks, tracer cells); any
    # entries after them are finer AMR cells, used by every other quantity but not the masks
    kept: bool = False                 # a kept dump (z = 22, 20, 18, 17, 16, 15) or a grid dump

    @property
    def n_grid(self):
        return int(np.prod(self.grid_shape)) if self.grid_shape is not None else len(self.gas["mass"])

    def inventory(self):
        """What the native dump holds, read independently of either path: tracer IDs, the
        species fields, and how many grid and fine cells and DM particles."""
        return {"tracer_ids": sorted(int(t) for t in self.tracers.get("id", [])),
                "species": sorted(self.gas.get("species", {})),
                "n_dm": int(len(self.dm["mass"])), "n_grid": self.n_grid,
                "n_fine": int(len(self.gas["mass"]) - self.n_grid)}


def cell_index(pos, box, shape):
    """Flat C-order index of the uniform-grid cell containing each position."""
    n = np.asarray(shape)
    ijk = np.clip(np.floor(np.asarray(pos, float) / box * n).astype(int), 0, n - 1)
    return (ijk[:, 0] * n[1] + ijk[:, 1]) * n[2] + ijk[:, 2]
