"""P1's prefix interface and the sealed ranking record (plan section 5.1: "Each arm ranks
every unit in P1's universe from decision-date information only. Its top K is locked before
any outcome is read"; Dots, 0054989, what can wait: test it on synthetic records now).

universe() builds P1's universe from the rebuild's prefix-only features and eligibility,
with every outcome UNKNOWN: nothing after the decision date is read. seal() ranks each arm
and locks its top K in a record hashed with SHA-256 over a canonical form. open_outcomes()
reads the outcome window only for a record whose hash verifies and whose units match."""
import hashlib
import json

import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.rebuild import rebuild as rb, tracks as T

H_FIELDS = ("M200", "growth", "growth_span", "proxy", "rho_dm_local", "rho_gas_local", "shape_ba",
            "shape_ca", "tide") + tuple(f"{r}_{k}" for r in rb.RADII for k in ("n_samples", "longest_gap"))
F_FIELDS = tuple(f"{r}_{k}" for r in rb.RADII for k in ("net", "gross_in"))
B_FIELDS = ("offset", "R5")


def _num(x):
    return float("nan") if x is None else float(x)


def universe(run, decision_z, family_of=None):
    """P1's universe at the decision date from dumps at or before it only. Returns the
    Universe of eligible units and the excluded units with their reasons."""
    di = rb._index(run, decision_z)
    prefix = run[:di + 1]                        # nothing later is passed on
    tr = T.Tracks(prefix)
    ids, H, F, B, excluded = [], [], [], [], {}
    for k, h in sorted(T.hosts(prefix[di]).items()):
        if h["n_dm"] < T.MIN_MEMBERS or not np.isfinite(h.get("R200", np.nan)):
            continue
        back = tr.backward(di, k)
        b = rb.brackets(prefix, back, None)
        f = rb.features(prefix, tr, di, k, back)
        e = rb.eligibility(prefix, tr, di, k, back, f, b)
        if not p1.eligible(e):
            excluded[k[1]] = p1.exclusion_reasons(e)
            continue
        ids.append(k[1])
        H.append([_num(f[x]) for x in H_FIELDS])
        F.append([_num(f[x]) for x in F_FIELDS])
        B.append([_num(f[x]) for x in B_FIELDS])
    n = len(ids)
    fam = np.array([family_of(u) if family_of else 0 for u in ids], dtype=object)
    mass = np.array([np.log10(x[0]) for x in H]) if n else np.zeros(0)
    u = p1.Universe(np.array(ids, dtype=object), fam, mass, np.array(H).reshape(n, len(H_FIELDS)),
                    np.array(F).reshape(n, len(F_FIELDS)), np.array(B).reshape(n, len(B_FIELDS)),
                    np.full(n, p1.UNKNOWN))
    return u, excluded


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=True)


R5_MISSING = "disabled: R5 unavailable for some unit, so HFB cannot be ranked"


def _features_sha(u):
    return hashlib.sha256(np.ascontiguousarray(np.hstack([u.H, u.F, u.B])).tobytes()).hexdigest()


def seal(universe_, models, K, decision_z, arms=("H", "HF", "HFB")):
    """Lock each arm's top K before any outcome is read. Refuses a universe with outcomes.
    HFB is disabled, not ranked, when any unit lacks R5 or the offset: NaNs would otherwise be
    ranked by row order (Dots, b31a858 item 3)."""
    if np.any(universe_.outcome != p1.UNKNOWN):
        raise ValueError("a universe with outcomes cannot be sealed")
    tops, disabled = {}, {}
    for arm in arms:
        if arm == "HFB" and not np.all(np.isfinite(universe_.B)):
            disabled[arm] = R5_MISSING
            continue
        if not np.all(np.isfinite(universe_.features(arm))):
            disabled[arm] = "disabled: a nonfinite feature"
            continue
        idx = p1.top_k(universe_, models[arm], arm, K)
        tops[arm] = [universe_.ids[i].item() if hasattr(universe_.ids[i], "item") else universe_.ids[i] for i in idx]
    body = {"decision_z": decision_z, "K": K, "units": [int(x) for x in universe_.ids],
            "features_sha256": _features_sha(universe_),
            "top_k": {a: [int(x) for x in v] for a, v in tops.items()}, "disabled": disabled}
    return {"body": body, "sha256": hashlib.sha256(_canon(body).encode()).hexdigest()}


def verify(record):
    return hashlib.sha256(_canon(record["body"]).encode()).hexdigest() == record["sha256"]


def open_outcomes(record, run, horizon_z, mass_floor, family_of=None):
    """The outcomes of the sealed units, read only after the seal verifies and the prefix
    features and roster, recomputed from the run, match the sealed ones."""
    if mass_floor is None:
        raise ValueError("the scoring path needs the mass floor")
    if not verify(record):
        raise ValueError("the sealed record does not verify")
    u, _ = universe(run, record["body"]["decision_z"], family_of)
    if [int(x) for x in u.ids] != record["body"]["units"]:
        raise ValueError("the recomputed roster differs from the sealed one")
    if _features_sha(u) != record["body"]["features_sha256"]:
        raise ValueError("the recomputed prefix features differ from the sealed ones")
    out, lost, _ = rb.outcomes(run, T.Tracks(run), record["body"]["decision_z"], horizon_z, mass_floor)
    units = record["body"]["units"]
    missing = [u for u in units if u not in out]
    if missing:
        raise ValueError(f"sealed units with no outcome: {missing}")
    return {u: out[u] for u in units}
