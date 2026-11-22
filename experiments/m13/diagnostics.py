"""Explicit M13 endpoint tags on a supplied shell history.

A modeled persistent core needs simultaneous M12 cold-molecular conditions,
negative **gas-only** energy and contraction for a declared free-fall
exposure after *all* external support and inflow were switched off.
This does not measure tracer escape, molecular-core abundance or a star.
"""

from dataclasses import dataclass
from math import isfinite, sqrt
from numbers import Real

from experiments.m13.clock import age_myr, redshift_at_age_myr


@dataclass(frozen=True)
class RetentionConfig:
    n_cold_cm3: float = 100.
    T_cold_K: float = 500.
    x_H2_min: float = 1e-4
    min_ff_exposure: float = .25
    sensitivity_ff_exposures: tuple = (.25, .5, 1.)
    dispersal_radius_multiple: float = 2.


REQUIRED = ("t_myr", "radius_pc", "radial_velocity_kms", "mass_msun", "n_H_cm3",
            "T_K", "x_H2", "E_self_erg", "t_ff_myr", "external_active",
            "supply_msun_per_myr")
STOP_CATEGORIES = {
    "completed": "requested_duration_completed",
    "evaluation_epoch": "redshift_deadline",
    "residence_elapsed": "residence_deadline",
    "model_domain_exit": "model_domain_exit",
}


def _check_config(c):
    if not all(isfinite(x) for x in (c.n_cold_cm3, c.T_cold_K, c.x_H2_min,
                                     c.min_ff_exposure, c.dispersal_radius_multiple)):
        raise ValueError("retention rules must be finite")
    if not (c.n_cold_cm3 > 0 and c.T_cold_K > 0 and 0 <= c.x_H2_min < .5
            and c.min_ff_exposure > 0 and c.dispersal_radius_multiple > 1
            and all(isfinite(x) and x > 0 for x in c.sensitivity_ff_exposures)):
        raise ValueError("inadmissible retention rules")


def _finite(x):
    return isinstance(x, Real) and isfinite(x)


def _complete(row):
    if any(key not in row for key in REQUIRED):
        return False
    if row["external_active"] not in (True, False):
        return False
    if not all(_finite(row[k]) for k in REQUIRED if k != "external_active"):
        return False
    return (row["t_myr"] >= 0 and row["radius_pc"] > 0 and row["mass_msun"] > 0
            and row["n_H_cm3"] > 0 and row["T_K"] > 0 and 0 <= row["x_H2"] <= .5
            and row["t_ff_myr"] > 0 and row["supply_msun_per_myr"] >= 0)


def _unforced(row):
    return not row["external_active"] and row["supply_msun_per_myr"] == 0.


def _cold(row, c):
    return (row["n_H_cm3"]-c.n_cold_cm3, c.T_cold_K-row["T_K"],
            row["x_H2"]-c.x_H2_min)


def _flags(row, c, how):
    thermal = _cold(row, c)
    binding = -row["E_self_erg"]
    inward = -row["radial_velocity_kms"]
    return {"cold": thermal, "gas_bound": (binding,), "cold_bound": (*thermal, binding),
            "cold_bound_contracting": (*thermal, binding, inward)}[how]


def _point(row, c, how):
    if row is None or not _complete(row):
        return False
    # Strict negative energy and negative radial speed, while the cold
    # density/temperature/fraction cuts are inclusive.
    return (all(x >= 0. for x in _cold(row,c)) if how == "cold" else
            row["E_self_erg"] < 0. if how == "gas_bound" else
            all(x >= 0. for x in _cold(row,c)) and row["E_self_erg"] < 0.
            and (how != "cold_bound_contracting" or row["radial_velocity_kms"] < 0.))


def _bounds(a, b, c, how):
    vals = list(zip(_flags(a,c,how), _flags(b,c,how)))
    # Strict sign criteria fail an entire flat interval on the boundary.
    n_strict = {"cold":0,"gas_bound":1,"cold_bound":1,"cold_bound_contracting":2}[how]
    if n_strict and any(x == 0. and y == 0. for x,y in vals[-n_strict:]):
        return None
    lo, hi = 0., 1.
    for x,y in vals:
        if x < 0. and y < 0.:
            return None
        if x < 0 <= y:
            lo = max(lo, -x/(y-x))
        if y < 0 <= x:
            hi = min(hi, -x/(y-x))
    return (lo,hi) if lo <= hi else None


def _midpoint_x_for_exposure(g0, g1, dt, lo, hi, target):
    """Inverse integral of linearly interpolated positive t_ff^-1."""
    if target <= 0.:
        return lo
    slope = g1-g0
    start = g0+slope*lo
    q = target/dt
    # Factorized stable root from q = start*s + slope*s²/2.
    dl = 2*q/(start + sqrt(max(0., start**2+2*slope*q)))
    return min(hi, lo+dl)


def _windows(rows, c, how, *, require_unforced=False, return_connected=False):
    marks = sorted(set((c.min_ff_exposure, *c.sensitivity_ff_exposures)))
    windows = []
    last_qual_interval = None
    for i,(a,b) in enumerate(zip(rows, rows[1:])):
        if not (_complete(a) and _complete(b)):
            last_qual_interval = None
            continue
        if require_unforced and not (_unforced(a) and _unforced(b)):
            last_qual_interval = None
            continue
        t0,t1 = a["t_myr"],b["t_myr"]
        if t1 <= t0:
            if _point(a,c,how) and _point(b,c,how) and last_qual_interval == i-1:
                last_qual_interval = i
            else:
                last_qual_interval = None
            continue
        frac = _bounds(a,b,c,how)
        if frac is None:
            last_qual_interval = None
            continue
        lo,hi = frac
        l,h = t0+lo*(t1-t0), t0+hi*(t1-t0)
        if h <= l:
            last_qual_interval = None
            continue
        g0,g1 = 1/a["t_ff_myr"],1/b["t_ff_myr"]
        exposure = (h-l)*(g0+(g1-g0)*.5*(lo+hi))
        continuous = (last_qual_interval == i-1 and bool(windows)
                      and abs(windows[-1]["end_myr"]-l) <= 1e-10
                      and _point(a,c,how))
        if continuous:
            interval = windows[-1]
        else:
            interval = {"start_myr": l, "end_myr": l, "accumulated_local_t_ff": 0.,
                        "threshold_crossing_myr": {str(m): None for m in marks}}
            windows.append(interval)
        previous = interval["accumulated_local_t_ff"]
        for f in marks:
            if previous < f <= previous+exposure:
                point = _midpoint_x_for_exposure(g0,g1,t1-t0,lo,hi,f-previous)
                interval["threshold_crossing_myr"][str(f)] = t0+point*(t1-t0)
        interval["accumulated_local_t_ff"] = previous+exposure
        interval["end_myr"] = h
        last_qual_interval = i
    if return_connected:
        final_pair = len(rows)-2
        return windows, final_pair >= 0 and last_qual_interval == final_pair
    return windows


def _first(rows, c, how):
    """Earliest valid sample or interpolated onset, irrespective of forcing."""
    times = [r["t_myr"] for r in rows if _point(r,c,how)]
    windows = _windows(rows,c,how)
    times.extend(x["start_myr"] for x in windows)
    return min(times) if times else None


def _dispersal(rows, c):
    """Strong operational dispersal, measured after the final release only."""
    if not rows or not _complete(rows[-1]) or not _unforced(rows[-1]):
        return None, None
    index = len(rows)-1
    while index > 0 and _complete(rows[index-1]) and _unforced(rows[index-1]):
        index -= 1
    release = rows[index]
    # Only label a present, unforced outward state. A historical radial
    # excursion does not override a subsequent modeled central return.
    required_r = c.dispersal_radius_multiple*release["radius_pc"]
    end = rows[-1]
    if (end["t_myr"] > release["t_myr"] and end["radius_pc"] >= required_r
            and end["E_self_erg"] >= 0. and end["radial_velocity_kms"] > 0.):
        hits = [r for r in rows[index:] if r["t_myr"] > release["t_myr"]
                and r["radius_pc"] >= required_r and r["E_self_erg"] >= 0.
                and r["radial_velocity_kms"] > 0.]
        return release, {"first_measured_myr": hits[0]["t_myr"], "radius_threshold_pc": required_r,
                         "endpoint_radius_over_release_radius": end["radius_pc"]/release["radius_pc"]}
    return release, None


def _event_clock(rows, ordered_times):
    origin = None
    for row in rows:
        age, t, z = (row.get(key) for key in ("cosmic_age_myr", "t_myr", "z"))
        if _finite(t):
            if _finite(age):
                origin = age-t
                break
            if _finite(z):
                origin = age_myr(z)-t
                break
    out = {}
    for label, time in ordered_times.items():
        cosmic_age = origin+time if origin is not None and time is not None else None
        out[label] = {"elapsed_myr": time, "cosmic_age_myr": cosmic_age,
                      "redshift": redshift_at_age_myr(cosmic_age) if cosmic_age is not None else None}
    return out


def assess(solution, config=RetentionConfig()):
    """Assess one valid trajectory and disclose incomplete or limited evidence."""
    _check_config(config)
    rows = list(solution.get("history") or [])
    summary = solution.get("summary", {})
    status = str(summary.get("status", "missing_status"))
    if any(_finite(a.get("t_myr")) and _finite(b.get("t_myr")) and a["t_myr"]>b["t_myr"]
           for a,b in zip(rows,rows[1:])):
        raise ValueError("trajectory timestamps must be nondecreasing")
    incomplete = len(rows)-sum(_complete(r) for r in rows)
    end = rows[-1] if rows and _complete(rows[-1]) else None
    stop_category = STOP_CATEGORIES.get(status, "unknown_stop_status")
    model_limit = stop_category == "model_domain_exit"
    marks = sorted(set((config.min_ff_exposure, *config.sensitivity_ff_exposures)))
    runs = {}
    for method in ("cold_bound","cold_bound_contracting"):
        windows, connected = _windows(rows,config,method,require_unforced=True, return_connected=True)
        # Timestamp equality alone can reconnect an older window across a
        # forced or incomplete duplicate at the final time.
        at_end = (windows[-1] if connected and windows and end and _unforced(end) and _point(end,config,method)
                  and abs(windows[-1]["end_myr"]-end["t_myr"]) < 1e-10 else None)
        runs[method] = {"unforced_windows": windows,
                        "at_end_contiguous_exposure_ff": (
                            at_end["accumulated_local_t_ff"] if at_end else 0.),
                        "sensitivity_at_endpoint": {
                            str(f): bool(at_end and at_end["accumulated_local_t_ff"] >= f) for f in marks},
                        "reached_before_endpoint": {
                            str(f): any(w["accumulated_local_t_ff"] >= f for w in windows) for f in marks}}
    release, dispersal = _dispersal(rows,config)
    main = runs["cold_bound_contracting"]
    passed = main["sensitivity_at_endpoint"][str(config.min_ff_exposure)]
    if end is None or stop_category == "unknown_stop_status":
        label = "indeterminate_history"
    elif model_limit:
        label = "unresolved_model_limit"
    elif dispersal:
        label = "dispersing"
    elif passed:
        label = "persistent_contracting_core"
    elif not release or end["t_myr"] <= release["t_myr"]:
        label = "unresolved_no_unforced_window"
    else:
        label = "unresolved_by_deadline"
    first = {kind: _first(rows,config,kind) for kind in
             ("cold","gas_bound","cold_bound","cold_bound_contracting")}
    w = main["unforced_windows"]
    primary_key = str(config.min_ff_exposure)
    positive_at_end = w[-1]["threshold_crossing_myr"][primary_key] if passed else None
    first_persistent = min((u["threshold_crossing_myr"][primary_key] for u in w
                            if u["threshold_crossing_myr"][primary_key] is not None), default=None)
    timing = {**first, "all_forcing_off": release["t_myr"] if release else None,
              "first_unforced_persistent_threshold": first_persistent,
              "persisted_through_endpoint": positive_at_end,
              "operational_dispersal": dispersal["first_measured_myr"] if dispersal else None}
    return {
        "label": label, "solver_status": status, "solver_reason": summary.get("reason"),
        "stop_category": stop_category, "event_cosmic_clock": _event_clock(rows, timing),
        "later_fate_after_model_exit_unknown": model_limit,
        "incomplete_history_rows": incomplete,
        "first_cold_myr": first["cold"],
        "first_gas_bound_myr": first["gas_bound"],
        "first_cold_bound_myr": first["cold_bound"],
        "first_cold_bound_contracting_myr": first["cold_bound_contracting"],
        "at_end_cold": _point(end,config,"cold") if end else None,
        "at_end_gas_bound": _point(end,config,"gas_bound") if end else None,
        "at_end_contracting": bool(end["radial_velocity_kms"] < 0.) if end else None,
        "at_end_all_forcing_off": bool(_unforced(end)) if end else None,
        "unforced_window_from_myr": release["t_myr"] if release else None,
        "cold_bound_exposure": runs["cold_bound"],
        "cold_bound_contracting_exposure": main,
        "modeled_persistent_criterion_met_through_last_valid_time": passed,
        "dispersal_control": dispersal,
        "retention_scope": ("One-zone coherent shell. Accounting mass growth or fixed mass is "
                            "not tracer overlap or a measured escape/retention fraction."),
        "modeled_mass_at_unforced_window_start_msun": release["mass_msun"] if release else None,
        "modeled_mass_at_last_sample_msun": end["mass_msun"] if end else None,
        "last_usable_elapsed_myr": end["t_myr"] if end else None,
        "last_usable_redshift": end.get("z") if end else None,
        "rule": {"T_cold_max_K": config.T_cold_K, "n_cold_min_cm3": config.n_cold_cm3,
                 "x_H2_min": config.x_H2_min, "gas_only_E_lt_zero": True,
                 "radial_velocity_lt_zero_for_main_positive": True,
                 "min_accumulated_local_t_ff": config.min_ff_exposure,
                 "dispersal_radius_multiple": config.dispersal_radius_multiple,
                 "dispersal_additional_rules": "outward, unbound, and with all forcing off"},
    }
