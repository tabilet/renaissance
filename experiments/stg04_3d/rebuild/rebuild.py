"""Rebuilding from records (plan section 2 and section 4's full-cadence check): one rebuild
code, run on the reducer's compact records and, separately, on the reference records, and
the two rebuilds compared both ways. A transition, feature or key that one side has and the
other lacks is a failure.

A run is a list of dumps, each {"t": Myr, "z": redshift, "records": {key: fields}}, at full
cadence or subsampled to a combination's grid (section 4).
"""
import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.common.compare import compare
from experiments.stg04_3d.rebuild import history

ENDPOINTS = ("E1", "cooled")


def subsample(run, keep):
    """The dumps at the given indices (a combination's grid plus the kept dumps)."""
    return [run[i] for i in sorted(keep)]


def _hosts(run):
    keys = set()
    for d in run:
        keys |= {k for k in d["records"] if k[0] == "host"}
    return sorted(keys)


def _inside(host, centre):
    return np.isfinite(host.get("R200", np.nan)) and \
        np.linalg.norm(np.asarray(centre) - np.asarray(host["centre"])) <= host["R200"]


def host_states(run):
    """Per host, per dump: (E1, cooled) presence from the cores inside its R_200, or None when
    the host is not in that dump's records (missed, not yet detected or lost)."""
    out = {h: [] for h in _hosts(run)}
    for d in run:
        rec = d["records"]
        for h in out:
            if h not in rec:
                out[h].append(None)
                continue
            e1 = any(_inside(rec[h], v["centre"]) for k, v in rec.items() if k[0] == "core")
            lab = any(_inside(rec[h], v["centre"]) for k, v in rec.items() if k[0] == "labelled")
            out[h].append((e1, lab))
    return out


def brackets(run):
    out = {}
    for h, seq in host_states(run).items():
        for j, ep in enumerate(ENDPOINTS):
            b = history.bracket([None if s is None else s[j] for s in seq])
            times = [d["t"] for d in run]
            out[("bracket", h[1], ep)] = {
                "lower_t": None if b["lower"] is None else times[b["lower"]],
                "upper_t": None if b["upper"] is None else times[b["upper"]],
                "left_censored": b["left_censored"], "widened": b["widened"],
                "right_censored": b["right_censored"]}
    return out


FEATURES = ("M200", "proxy", "W", "K", "r0.05_gas_in", "r0.05_gas_out", "r0.1_gas_in",
            "r0.1_gas_out", "r0.2_gas_in", "r0.2_gas_out")


def features(run, decision_z):
    """P1's H and F inputs per host at the decision dump, from records at that date only."""
    d = next((d for d in run if d["z"] == decision_z), None)
    if d is None:
        return {}
    return {("feature", k[1]): {f: v.get(f) for f in FEATURES}
            for k, v in d["records"].items() if k[0] == "host"}


def outcomes(run, decision_z):
    """Unit outcomes by section 5.1's rule, from labelled cores after the decision date and
    the tracers' units at it."""
    di = next((i for i, d in enumerate(run) if d["z"] == decision_z), None)
    if di is None:
        return {}
    rec = run[di]["records"]
    unit_of = {k[1]: v["unit"] for k, v in rec.items() if k[0] == "unit"}
    units = sorted({u for u in unit_of.values() if u >= 0})
    cores = []
    for d in run[di + 1:]:
        for k, v in d["records"].items():
            if k[0] == "labelled":
                tu = tuple(unit_of.get(t, -1) if unit_of.get(t, -1) >= 0 else None for t in v["members"])
                cores.append(p1.LabelledCore(tu, 1.0, bool(v.get("floor"))))
    res = p1.unit_outcomes(units, cores)
    return {("outcome", u): {"outcome": int(o)} for u, o in res.items()}


def rebuild(run, decision_z=22.0):
    out = {}
    out.update(brackets(run))
    out.update(features(run, decision_z))
    out.update(outcomes(run, decision_z))
    return out


def full_cadence_check(run_reducer, run_reference, tolerances=None, decision_z=22.0):
    """Section 4: at every dump the records are matched both ways and compared; then the
    rebuilds from each side are compared. Returns (per-dump comparisons, rebuild comparison,
    passed)."""
    per_dump = [compare(a["records"], b["records"], rtol=1e-6, atol=1e-9, tolerances=tolerances)
                for a, b in zip(run_reducer, run_reference)]
    if len(run_reducer) != len(run_reference):
        per_dump.append(compare({"dumps": {"n": len(run_reducer)}}, {"dumps": {"n": len(run_reference)}}))
    rb = compare(rebuild(run_reducer, decision_z), rebuild(run_reference, decision_z),
                 rtol=1e-6, atol=1e-9)
    return per_dump, rb, all(c.agree for c in per_dump) and rb.agree
