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
    # the identity of the run that wrote the dump (run id, build, ICs). The stand-in's fixtures
    # set it; the real adapter must read it from the dump or a write-time record bound to it,
    # never copy it from the run manifest (an open native check)
    run: dict = None
    # fields the native dump does not hold, each with its reason (the Enzo reader's; never zeros)
    unavailable: dict = field(default_factory=dict)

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


# Phase B, the pinned Enzo's particle layout (New_Grid_WriteGrid.C:100-107, 827-830 at 7409c9a;
# Dots b3ca2cb item 4): the patch's sticky flag is particle attribute 0, which Enzo writes as
# "creation_time". Tracers are particle_type 3. Unflagged tracers keep Enzo's FLOAT_UNDEFINED
# (-99999); the patch sets 1. The h5py layer that reads these datasets is tested in T1.
ENZO_TRACER_TYPE = 3
ENZO_FLAG_DATASET = "creation_time"
FLAG_AT_LEAST = 0.5
ENZO_UNFLAGGED = -99999.0       # FLOAT_UNDEFINED
ENZO_FLAGGED = 1.0


def enzo_tracer_flags(particle_type, particle_index, creation_time):
    """Tracer IDs and their flags from one grid's particle datasets."""
    t = np.asarray(particle_type)
    ids = np.asarray(particle_index)
    a = np.asarray(creation_time, float)
    if not (t.shape == ids.shape == a.shape):
        raise ValueError("particle datasets of different lengths")
    sel = t == ENZO_TRACER_TYPE
    return ids[sel].astype(np.int64), a[sel] >= FLAG_AT_LEAST


def flagged_ids(grids):
    """The set of flagged tracer IDs over a dump's grids, each given as (particle_type,
    particle_index, creation_time). A tracer ID seen twice is an error."""
    seen, flagged = set(), set()
    for g in grids:
        ids, flags = enzo_tracer_flags(*g)
        for i, f in zip(ids.tolist(), flags.tolist()):
            if i in seen:
                raise ValueError(f"tracer {i} appears twice")
            seen.add(i)
            if f:
                flagged.add(i)
    return flagged
