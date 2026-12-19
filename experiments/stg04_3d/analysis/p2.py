"""P2 wiring (plan section 5.1, "Secondary contrast P2"; prep plan section 3.10): patch-level
R5 against R4 at equal cost with identical density, shape, tide and halo information, the
union charged for its distinct candidates, and a spherical Jeans control as the M16 coverage
baseline, in P2's own universe.

The R4 and R5 detectors are S4's (`experiments/s4/pipeline.py`), imported unchanged. S4 needs
SciPy, which is not installed here; it is named for the yixin venv in the install request
(prep plan §5 item 2), so the import is done lazily and the tests of the wiring itself run
only where SciPy is present. The Jeans control and the union cost are written here and tested
without SciPy.
"""
import math

import numpy as np

G_KPC = 4.300917270e-6
K_B, M_P = 1.380649e-16, 1.67262192e-24


def s4_detectors():
    """S4's pipeline module, unchanged; raises ImportError where SciPy is missing."""
    from experiments.s4 import pipeline
    return pipeline


def jeans_mass(T, rho, mu=1.22):
    """Spherical Jeans mass, Msun, for T in K and rho in Msun per proper kpc^3:
    M_J = (5 c_s'^2 / G)^(3/2) (3 / (4 pi rho))^(1/2) with c_s'^2 = k T / (mu m_p) in (km/s)^2."""
    cs2 = K_B * T / (mu * M_P) * 1e-10
    return (5 * cs2 / G_KPC) ** 1.5 * (3 / (4 * math.pi * rho)) ** 0.5


def jeans_control(patches):
    """Candidates of the spherical Jeans control: patches whose gas mass within their radius
    exceeds the Jeans mass, scored by M / M_J (largest first). patches: list of dicts with
    id, gas_mass, radius, T (mass-weighted)."""
    out = []
    for p in patches:
        rho = p["gas_mass"] / (4 / 3 * math.pi * p["radius"] ** 3)
        score = p["gas_mass"] / jeans_mass(p["T"], rho)
        out.append((p["id"], score))
    out.sort(key=lambda t: (-t[1], str(t[0])))
    return [(i, s) for i, s in out if s > 1.0], dict(out)


def identity(candidate):
    """A candidate's identity: its ID, whatever score a list gives it. A (id, score) pair or a
    dict with "id" is reduced to the ID (Dots, 0054989 item 10)."""
    if isinstance(candidate, dict):
        return candidate["id"]
    if isinstance(candidate, tuple) and len(candidate) == 2:
        return candidate[0]
    return candidate


def union(*candidate_lists):
    """The distinct candidates of the lists, by identity, in first-seen order."""
    seen, out = set(), []
    for lst in candidate_lists:
        for c in lst:
            i = identity(c)
            if i not in seen:
                seen.add(i)
                out.append(i)
    return out


def union_cost(*candidate_lists):
    """The union is charged for its distinct candidates: a candidate named by more than one
    list is counted once, even when the lists give it different scores."""
    return len(union(*candidate_lists))


def ranked(scored):
    """Candidates and scores, as a detector returns them, ranked by score (largest first),
    ties broken by identity; one entry per identity (its best score)."""
    best = {}
    for c in scored:
        i, s = identity(c), (c[1] if isinstance(c, tuple) else c["score"])
        if not (isinstance(s, (int, float)) and s == s):
            raise ValueError(f"candidate {i!r} has no finite score")
        best[i] = max(best.get(i, s), s)
    return sorted(best.items(), key=lambda kv: (-kv[1], str(kv[0])))


def equal_cost_lists(r4_scored, r5_scored, budget):
    """R4 and R5 at equal cost: each takes its top `budget` candidates by its own scores; the
    union's cost is its distinct count by identity."""
    a, b = ranked(r4_scored)[:budget], ranked(r5_scored)[:budget]
    return a, b, union_cost(a, b)
