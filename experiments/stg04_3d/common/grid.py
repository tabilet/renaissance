"""Segment-2 output schedule (plan section 2; combinations in section 4).

Transient dumps sit on one fixed grid t_k = t(z = 30) + k * dt_c, dt_c = 1.1 Myr.
k = 0 is the z = 30 transition dump, a retained file; transient dumps are
k >= 1 and strictly before the endpoint. Kept dumps are extra saves at their
exact redshifts, off the grid. Fallbacks use the same grid: the z = 22 start
keeps grid points at or after t(z = 22); the 4.4 Myr cadence keeps k % 4 == 0.
"""
from dataclasses import dataclass

from . import clock

Z_TRANSITION = 30.0
DT_C_MYR = 1.1
KEPT_Z = {"A": (22.0, 20.0, 18.0, 17.0, 16.0, 15.0), "B": (22.0, 20.0, 18.0, 17.0, 16.0)}
ENDPOINT_Z = {"A": 15.0, "B": 16.0}
# Combinations (i) to (iv): (start redshift, cadence multiple of dt_c)
COMBINATIONS = {"i": (30.0, 1), "ii": (22.0, 1), "iii": (30.0, 4), "iv": (22.0, 4)}
# A kept save closer than this to a grid point would not be a distinct extra save.
MIN_SEPARATION_MYR = 1e-3


@dataclass(frozen=True)
class Save:
    t_myr: float
    kind: str          # "transition", "transient" or "kept"
    k: int = -1        # grid index for transition and transient saves
    z: float = float("nan")


def base_grid(option, cosmo=clock.PLAN):
    """Grid indices and ages of every transient point before the option's endpoint."""
    t0 = clock.age_myr(Z_TRANSITION, cosmo)
    t_end = clock.age_myr(ENDPOINT_Z[option], cosmo)
    pts, k = [], 1
    while t0 + k * DT_C_MYR < t_end:
        pts.append((k, t0 + k * DT_C_MYR))
        k += 1
    return t0, t_end, pts


def schedule(option, combination="i", cosmo=clock.PLAN):
    """Every segment-2 save, in time order, for one option and one combination."""
    if option not in ENDPOINT_Z or combination not in COMBINATIONS:
        raise ValueError("unknown option or combination")
    z_start, every = COMBINATIONS[combination]
    t0, t_end, pts = base_grid(option, cosmo)
    t_start = clock.age_myr(z_start, cosmo)
    saves = [Save(t0, "transition", 0, Z_TRANSITION)]
    for k, t in pts:
        if k % every == 0 and t >= t_start:
            saves.append(Save(t, "transient", k))
    for z in KEPT_Z[option]:
        saves.append(Save(clock.age_myr(z, cosmo), "kept", -1, z))
    saves.sort(key=lambda s: s.t_myr)
    check_distinct(saves)
    return saves


def check_distinct(saves):
    """Raise if any two saves coincide, so each kept save is a distinct extra save."""
    for a, b in zip(saves[:-1], saves[1:]):
        if b.t_myr - a.t_myr < MIN_SEPARATION_MYR:
            raise ValueError(f"saves at {a.t_myr} and {b.t_myr} Myr coincide")


def min_kept_separation(option, cosmo=clock.PLAN):
    """Smallest gap in Myr between a kept save and the nearest base-grid point."""
    _, _, pts = base_grid(option, cosmo)
    grid = [t for _, t in pts]
    return min(min(abs(clock.age_myr(z, cosmo) - t) for t in grid) for z in KEPT_Z[option])
