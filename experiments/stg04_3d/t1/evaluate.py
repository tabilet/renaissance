"""From what `t1/collect.py` reads to each T1 verdict (plan section 4, T1). Every function takes
plain dicts (a dump is {"time", "cycle", "redshift", "grids", "leaf", "tracers", "t1diag"?}) and
returns a record: the verdict (True, False, or None for unverified), the values the judge
compared, and why. `t1/judge.py` decides; this module only gathers its inputs, so a verdict is
never computed twice in two ways.

Choices made here, for Dots' review with the T1 run sheet:
- Floor test 1 counts a cell as raised only where the floor pressure exceeds twice the gas's own
  pressure in the dump, because the dump is written after the step whose floor set phi; a cell
  that just crossed the floor would otherwise be judged before the floor could act. The own
  pressure leaves out the H2 gamma correction (source notes §3 item 1).
- Conservation (tests 4 to 6) uses the diagnostic build's clipping record from the first judged
  dump, so the record starts at 0 there.
- Leakage is reported for a grid of phi_c values; freezing phi_c from it is a decision the
  run sheet names, not a rule coded here."""
import math

import numpy as np

from experiments.stg04_3d.inputs import streaming
from experiments.stg04_3d.t1 import judge

PHI_C_GRID = (1e-4, 3e-4, 1e-3, 3e-3, 1e-2)
RAISED_MARGIN = 2.0
POSITION_DECIMALS = 12


def _rec(verdict, why, **values):
    return {"verdict": None if verdict is None else bool(verdict), "why": why, **values}


def _cell_flags(dump):
    """Per leaf cell: whether it holds any tracer, and whether every tracer it holds is flagged."""
    leaf, tr = dump["leaf"], dump["tracers"]
    key = {(int(g), int(i)): n for n, (g, i) in enumerate(zip(leaf["grid"], leaf["index"]))}
    held = np.zeros(len(leaf["grid"]), bool)
    all_flagged = np.ones(len(leaf["grid"]), bool)
    any_flagged = np.zeros(len(leaf["grid"]), bool)
    for g, c, f in zip(tr["grid"], tr["cell"], tr["flag"]):
        n = key.get((int(g), int(c)))
        if n is None:
            continue
        held[n] = True
        all_flagged[n] &= bool(f)
        any_flagged[n] |= bool(f)
    return held, all_flagged, any_flagged


def floor_pressure(rho, dx, gamma, G, K, a=1.0):
    """Enzo's floor, C (gamma - 1) rho^2 with C from Grid_SetMinimumSupport.C:48-51."""
    C = G / (4 * math.pi) / (math.pi * gamma * (gamma - 1)) / a * K * dx ** 2
    return C * (gamma - 1) * np.asarray(rho) ** 2


def floor_acts(dumps, gamma, G, K, max_level):
    per, any_traced = [], False
    for d in dumps:
        leaf = d["leaf"]
        fine = leaf["level"] == max_level
        if not fine.any():
            continue
        dx = np.cbrt(leaf["volume"][fine])
        p_floor = floor_pressure(leaf["Density"][fine], dx, gamma, G, K)
        p_own = (gamma - 1) * leaf["Density"][fine] * leaf["GasEnergy"][fine]
        held, all_flagged, _ = _cell_flags(d)
        ok, n = judge.floor_acts(p_floor, RAISED_MARGIN * p_own, leaf["phi"][fine],
                                 all_flagged[fine])
        raised = p_floor > RAISED_MARGIN * p_own
        traced = int(np.sum(raised & held[fine]))
        any_traced |= traced > 0
        if n:
            per.append({"cycle": d["cycle"], "time": d["time"], "raised": n,
                        "raised_with_tracers": traced, "passed": bool(ok)})
    if not per:
        return _rec(False, "the floor never raised a finest-level cell", dumps=per)
    ok = all(p["passed"] for p in per) and any_traced
    why = "phi = 1 and tracers flagged in every raised cell" if ok else (
        "no raised cell held a tracer" if not any_traced else "a raised cell lacks phi or a flag")
    return _rec(ok, why, dumps=per, first_time=min(p["time"] for p in per))


def no_floor_control(dumps):
    worst, any_flag = 0.0, False
    for d in dumps:
        ok, m = judge.no_floor_control(d["leaf"]["phi"], d["tracers"]["flag"])
        worst = max(worst, m)
        any_flag |= bool(np.any(d["tracers"]["flag"]))
        if not ok:
            return _rec(False, "phi or a flag set with the floor off", cycle=d["cycle"],
                        max_phi=m, any_flag=any_flag)
    return _rec(True, "phi stayed 0 and no tracer was flagged", max_phi=worst, dumps=len(dumps))


def _same_hierarchy(a, b):
    ka = [(g["id"], g["level"], tuple(g["left"]), tuple(g["right"])) for g in a["grids"]]
    kb = [(g["id"], g["level"], tuple(g["left"]), tuple(g["right"])) for g in b["grids"]]
    return ka == kb


def _pair(da, db):
    by = {d["cycle"]: d for d in db}
    return [(a, by[a["cycle"]]) for a in da if a["cycle"] in by]


def compare_fields(dumps_a, dumps_b, names, rtol=1e-12, tracers=False):
    """Same hierarchy and the named fields identical to rtol at every common cycle; with
    tracers, the same flagged IDs and positions too."""
    pairs = _pair(dumps_a, dumps_b)
    if not pairs:
        return _rec(False, "no common cycle")
    worst = 0.0
    for a, b in pairs:
        if not _same_hierarchy(a, b):
            return _rec(False, "the hierarchies differ", cycle=a["cycle"])
        fa = {n: np.concatenate([g["fields"][n].ravel() for g in a["grids"]]) for n in names}
        fb = {n: np.concatenate([g["fields"][n].ravel() for g in b["grids"]]) for n in names}
        ok, w = judge.unchanged_hydro(fa, fb, rtol)
        worst = max(worst, w)
        if not ok:
            return _rec(False, "a field differs beyond round-off", cycle=a["cycle"], worst=w)
        if tracers:
            ta, tb = a["tracers"], b["tracers"]
            if not (np.array_equal(ta["id"], tb["id"]) and np.array_equal(ta["flag"], tb["flag"])
                    and np.array_equal(ta["pos"], tb["pos"])):
                return _rec(False, "tracers differ", cycle=a["cycle"])
    return _rec(True, "identical to round-off at every common cycle", worst=worst,
                cycles=[a["cycle"] for a, _ in pairs])


def _phi_mass(d):
    return float(np.sum(d["leaf"]["Floor_Colour"] * d["leaf"]["volume"]))


def conservation(dumps):
    """Shared-face conservation over the run, with the diagnostic clipping record."""
    series = [_phi_mass(d) for d in dumps]
    if any("t1diag" not in d for d in dumps):
        clip = None
    else:
        c = np.array([d["t1diag"]["T1ClipEuler"] + d["t1diag"]["T1ClipFluxCorrection"]
                      for d in dumps])
        clip = c - c[0]
    ok, detail = judge.shared_face_conservation(series, clip, [d["leaf"]["phi"] for d in dumps])
    raw_ok, raw = judge.phi_mass_conserved(series)
    return _rec(ok, "leaf rho phi dV kept once clipping is taken out" if ok else
                ("unverified: no clipping record" if ok is None else "phi mass drifted or clipped"),
                detail=detail, raw_conserved=bool(raw_ok), raw_drift=raw,
                face_state_clip=[d.get("t1diag", {}).get("T1ClipFaceStates") for d in dumps])


def sticky(dumps):
    """Flags kept: every tracer flagged at one dump is flagged at every later dump."""
    prev = set()
    for d in dumps:
        now = set(d["tracers"]["id"][d["tracers"]["flag"]].tolist())
        if not prev <= now:
            return _rec(False, "a flag was lost", cycle=d["cycle"], lost=sorted(prev - now)[:20])
        prev = now
    return _rec(bool(prev), "flags kept" if prev else "no tracer was ever flagged", final=len(prev))


def leakage(dumps, crossing_time=1.0):
    d = dumps[-1]
    leaf = d["leaf"]
    unflagged_origin = leaf["mass"] * np.clip(1 - leaf["phi"], 0, 1)
    crossings = d["time"] / crossing_time
    if crossings <= 0:
        raise ValueError("leakage needs time past the start")
    vals = {f"{c:g}": judge.leakage(leaf["phi"], unflagged_origin, np.ones_like(leaf["phi"], bool),
                                    c, crossings) for c in PHI_C_GRID}
    total = float(np.sum(leaf["mass"] * leaf["phi"]))
    return _rec(None, "reported for the phi_c decision", per_crossing=vals,
                flagged_mass=total, crossings=crossings)


def derefined(dumps):
    """Evidence that refined gas was derefined: some root-grid cell covered by a finer leaf at
    one dump holds only level-0 leaves at the next."""
    def refined(d):
        lv = d["leaf"]
        root = [g for g in d["grids"] if g["level"] == 0]
        dx0 = root[0]["dx"]
        ijk = np.floor(np.stack([lv["x"], lv["y"], lv["z"]], 1) / dx0).astype(int)
        return set(map(tuple, ijk[lv["level"] > 0].tolist()))
    for a, b in zip(dumps, dumps[1:]):
        gone = refined(a) - refined(b)
        if gone:
            return _rec(True, "refined cells derefined", cycle=b["cycle"], root_cells=len(gone))
    return _rec(False, "no derefinement seen")


def _keyed_phi(d):
    lv = d["leaf"]
    keys = list(zip(lv["level"].tolist(), *(np.round(lv[a], POSITION_DECIMALS).tolist()
                                            for a in "xyz")))
    order = sorted(range(len(keys)), key=keys.__getitem__)
    return [keys[i] for i in order], lv["phi"][order]


def same_phi_and_flags(a, b):
    ka, pa = _keyed_phi(a)
    kb, pb = _keyed_phi(b)
    if ka != kb:
        return _rec(False, "different leaf cells")
    fa = set(a["tracers"]["id"][a["tracers"]["flag"]].tolist())
    fb = set(b["tracers"]["id"][b["tracers"]["flag"]].tolist())
    ok, _ = judge.identical({"phi": pa, "flags": np.array(sorted(fa))},
                            {"phi": pb, "flags": np.array(sorted(fb))})
    return _rec(ok, "phi and flags identical" if ok else "phi or flags differ",
                flagged=len(fa), max_phi_diff=float(np.max(np.abs(pa - pb))) if len(pa) else 0.0)


def mpi_ranks(dumps_1, dumps_8):
    pairs = _pair(dumps_1, dumps_8)
    if not pairs:
        return _rec(False, "no common cycle between the 1- and 8-rank runs")
    for a, b in pairs:
        r = same_phi_and_flags(a, b)
        if not r["verdict"]:
            r["cycle"] = a["cycle"]
            return r
    return _rec(True, "phi and flags identical on 1 and 8 ranks", cycles=[a["cycle"] for a, _ in pairs])


def restarted(unbroken_final, restarted_final, positions=False):
    if abs(unbroken_final["time"] - restarted_final["time"]) > 1e-12 * max(1.0, unbroken_final["time"]):
        return _rec(False, "the two runs end at different times")
    if positions:
        ta, tb = unbroken_final["tracers"], restarted_final["tracers"]
        ok = np.array_equal(ta["id"], tb["id"]) and np.allclose(ta["pos"], tb["pos"], rtol=0,
                                                                atol=1e-12)
        return _rec(ok, "tracer IDs and positions identical" if ok else "tracers differ",
                    n=len(ta["id"]))
    return same_phi_and_flags(unbroken_final, restarted_final)


def next_output(dumps, t_end):
    later = [d for d in dumps if d["time"] >= t_end]
    if not later:
        raise ValueError("no output after the pulse")
    return min(later, key=lambda d: d["time"])


def pulse_traced(dumps, t_end, colour_min=0.5):
    d = next_output(dumps, t_end)
    leaf, tr = d["leaf"], d["tracers"]
    key = {(int(g), int(i)): n for n, (g, i) in enumerate(zip(leaf["grid"], leaf["index"]))}
    in_pulsed = np.array([leaf["colour"][key[(int(g), int(c))]] >= colour_min
                          if (int(g), int(c)) in key else False
                          for g, c in zip(tr["grid"], tr["cell"])], bool)
    if not in_pulsed.any():
        return _rec(False, "no tracer sits in pulsed gas at the next output", cycle=d["cycle"])
    ok, missing = judge.pulse_traced(tr["flag"][in_pulsed])
    return _rec(ok, "tracers in pulsed gas still flagged" if ok else "a tracer in pulsed gas lost its flag",
                cycle=d["cycle"], tracers=int(in_pulsed.sum()), unflagged=missing)


def pulse_untraced(dumps, t_end, phi_c):
    d = next_output(dumps, t_end)
    leaf = d["leaf"]
    floored = d["t1diag"]["T1ColourMarkedMass"]
    if floored <= 0:
        return _rec(False, "the pulse floored nothing", cycle=d["cycle"])
    affected = judge.affected_mass_from_colour(leaf["colour"], leaf["mass"])
    _, _, any_flagged = _cell_flags(d)
    ok, frac = judge.missed_affected_mass(floored, affected, leaf["phi"], any_flagged, phi_c)
    rec_ok, ratio = judge.colour_recovered(affected, floored)
    return _rec(ok, "missed affected mass within 1%" if ok else "missed mass above 1% or colour not recovered",
                cycle=d["cycle"], missed_fraction=frac, colour_recovery=ratio,
                colour_recovered=bool(rec_ok), floored_mass=floored)


def pancake_positions(dumps, n_zones, z_collapse, offset=0.0, direction=0):
    """Tracer positions against the analytic Zel'dovich displacement in Enzo's own convention
    (Grid_ZeldovichPancakeInitializeGrid.C:132-160): a cell at zone coordinate x has Lagrangian
    q with x = q - A sin(k q) / k, A = (1 + z_c) / (1 + z), k = 2 pi / N, x measured in zones
    from the box centre less the offset. Each tracer's q is found from its first position."""
    k = 2 * math.pi / n_zones
    first = dumps[0]
    ids0 = first["tracers"]["id"]

    def zone(pos):
        return n_zones * np.asarray(pos)[:, direction] - 0.5 * n_zones - offset

    a0 = (1 + z_collapse) / (1 + first["redshift"])
    x0 = zone(first["tracers"]["pos"])
    q = x0.copy()
    for _ in range(100):
        f = q - a0 * np.sin(k * q) / k - x0
        q -= f / (1 - a0 * np.cos(k * q))
    worst, per = 0.0, []
    for d in dumps[1:]:
        if d["redshift"] <= z_collapse:
            continue
        if not np.array_equal(d["tracers"]["id"], ids0):
            return _rec(False, "tracer IDs changed", cycle=d["cycle"])
        a = (1 + z_collapse) / (1 + d["redshift"])
        analytic = judge.zeldovich_positions(q, a, 1.0, k)
        x = zone(d["tracers"]["pos"])
        dx = (x - analytic + 0.5 * n_zones) % n_zones - 0.5 * n_zones
        ok, w = judge.pancake(dx, np.zeros_like(dx), 1.0)
        worst = max(worst, w)
        per.append({"redshift": d["redshift"], "worst_cells": w, "passed": bool(ok)})
    if not per:
        return _rec(False, "no output before the caustic")
    return _rec(all(p["passed"] for p in per), "within 0.1 finest cells before the caustic",
                outputs=per, worst_cells=worst)


def periodic_flow(dumps, min_shift=1.0):
    a, b = dumps[0]["tracers"], dumps[-1]["tracers"]
    ok, dup = judge.periodic_crossing(a["id"], b["id"])
    moved = float(np.max(np.abs(b["pos"][:, 0] - a["pos"][:, 0]))) if len(a["id"]) else 0.0
    crossed = dumps[-1]["time"] * 1.0 >= min_shift
    return _rec(ok and crossed, "no tracer lost or duplicated across the seam" if ok else
                "tracers lost or duplicated", duplicates=dup, max_x_change=moved,
                time=dumps[-1]["time"])


def streaming_decay(dumps):
    offs = [float(np.sum(d["leaf"]["x-velocity"] * d["leaf"]["mass"]) / np.sum(d["leaf"]["mass"]))
            for d in dumps]
    a = [1 / (1 + d["redshift"]) for d in dumps]
    ok, w = judge.streaming_decay(offs, a)
    return _rec(ok, "offset falls as 1/a within 1%" if ok else "offset does not fall as 1/a",
                worst=w, offsets=offs, a=a)


def ic_energy(dump):
    lf = dump["leaf"]
    e_int = lf["GasEnergy"]
    ok = streaming.energy_consistent(lf["x-velocity"], lf["y-velocity"], lf["z-velocity"], e_int,
                                     lf["TotalEnergy"])
    mean_vx = float(np.mean(lf["x-velocity"]))
    return _rec(ok, "total = internal + kinetic in every cell" if ok else "energy inconsistent",
                mean_vx_code=mean_vx)
