"""Each side's records validated on their own before any comparison (Dots, 0054989 item 2;
b31a858 item 1).

Completeness is checked against what the native dumps hold, read independently of both paths
(expectations()): the dump schedule with its decision and horizon dumps, and each dump's
inventory, which names every tracer, the species fields and the cell and particle counts, zero
populations included. Every dump must carry its inventory record, a record for every expected
tracer, a unit for every tracer at the decision dates, and the P2 row. Emptying a dump on both
sides, or deleting the same tracer on both, therefore fails.

Each field of plan section 2's list is present or declared unavailable, and a declared reason
must be one that applies to that field and whose physical condition the record shows: "no R_200"
only where R_200 is not finite; a first detection only for backward differences, and only where
no previous retained host holds more than half the particles; an empty aperture only where its
cell count is zero; a failed aperture centre only where the iteration did not converge, recorded
as unknown coverage, not as a pass; no backward centre velocity only where no previous converged
centre exists. Any other reason is a gap charged to the field's claim.

Claims: P1 (H, the fixed-radius gas fluxes, cores, tracers and units: P1a's inputs), P1b (the
gas-DM offset and R5), replay (the completeness of V1's inputs: DM fluxes, incoming state,
potential and work, profiles, moving surfaces, apertures, E2's inputs and tracer states; the
two-mode V1 pass itself is later and separate) and P2."""
from dataclasses import dataclass, field

import numpy as np

RADII = ("r0.05", "r0.1", "r0.2")
SPECIES = ("De", "H2I", "H2II", "HI", "HII", "HM", "HeI", "HeII", "HeIII")


def surface_fields(species=SPECIES):
    return (["gas_in", "gas_out", "gas_net", "dm_in", "dm_out", "dm_net", "dm_n", "support", "eta",
             "residual", "vt_gas", "inc_T"] + ["inc_sp_" + n for n in sorted(species)] +
            ["inc_p_radial", "inc_p_tangential", "inc_e_kinetic", "inc_e_enthalpy", "inc_epot"])


AP_RECORD = ("mass", "n_cells", "bulk_v", "vr_mean", "a", "J", "inertia", "inertia_singular", "a_peculiar",
             "mr2", "K_res", "K_bulk_frame", "K_proper_frame", "radial_span", "E_thermal", "W_gas",
             "nH_mw", "nH_peak", "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak", "finest",
             "floor", "centre_v", "E_external")
CHECKS = ("K_model_bulk", "K_model_spin", "sigma2", "K_model", "resid_K", "sigma2_closing",
          "resid_thermal", "resid_thermal_peak", "resid_W", "edge_speed", "edge_check", "flag_overcost",
          "flag_zero_span", "flag_singular_inertia")
IN_FIELDS = ("mass", "n_cells", "bulk_v", "vr_mean", "a", "J", "K_res", "K_bulk_frame", "K_proper_frame",
             "E_thermal", "W_gas", "nH_mw", "nH_peak", "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw",
             "xe_peak", "finest", "floor")
CORE = ("mass", "n_cells", "centre", "r_mw", "r_half", "contraction", "E_thermal", "E_kinetic",
        "W_gas", "E_external", "e2", "finest", "floor", "labelled", "members", "cells", "peak", "nH_mw", "nH_peak",
        "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak")
R4 = ("rho_dm_local", "rho_gas_local", "shape_ba", "shape_ca", "tide")
NEEDS_R200 = ("W", "K", "E", "proxy", "surface", "offset") + R4
BACKWARD = ("v_s",) + tuple("R200_" + f for f in surface_fields()) + tuple(r + "_work" for r in RADII)
INVENTORY = ("tracer_ids", "species", "n_dm", "n_grid", "n_fine", "n_hosts", "z", "kept")
FLOOR_FIELDS = ("mode", "phi_c", "t1_record_sha256", "t1_attempt_id", "t1_attempt_sha256", "t1_inputs_sha256",
                "t1_binding_sha256", "build_sha256", "schema", "digest")
RUN_FIELDS = ("run_id", "build_sha256", "ic_sha256")
WEIGHT_FIELDS = ("initial_gas_mass", "n_seeded", "weight", "units")


def _ap_fields(tag):
    return ([f"{tag}_{f}" for f in AP_RECORD] + [f"{tag}_check_{k}" for k in CHECKS] +
            [f"{tag}_{f}" for f in surface_fields()] + [f"{tag}_shell", f"{tag}_empty"])


def _host_schema():
    s = {f: "P1" for f in ("n_dm", "dm_ids", "M_dm_fof", "centre", "R200", "M200", "W", "K", "E", "proxy") + R4}
    s.update({"offset": "P1b", "R5": "P1b", "surface": "replay", "profile": "replay"})
    for r in RADII:
        for f in surface_fields():
            s[f"{r}_{f}"] = "P1" if f in ("gas_in", "gas_out", "gas_net") else "replay"
        for f in ("phi", "work", "M_gas_enc", "M_dm_enc", "shell"):
            s[f"{r}_{f}"] = "replay"
        for f in IN_FIELDS:
            s[f"{r}_in_{f}"] = "replay"
    for f in surface_fields():
        s["R200_" + f] = "replay"
    s.update({"R200_shell": "replay", "R200_M_gas_enc": "replay", "R200_M_dm_enc": "replay", "v_s": "replay",
              "ap_converged": "replay", "ap_iterations": "replay", "ap_centre": "replay"})
    for tag in ("ap", "apdm"):
        s.update({f: "replay" for f in _ap_fields(tag)})
    return s


def _core_schema():
    s = {f: ("P1" if f in ("members", "cells", "mass", "floor", "centre") else "replay") for f in CORE}
    s.update({"cap_" + f: "replay" for f in IN_FIELDS})
    return s


SCHEMA = {
    "host": _host_schema(),
    "core": _core_schema(),
    "labelled": _core_schema(),
    # phi and the floor-affected decision are P1 (plan section 6.6 keeps phi with each tracer;
    # 6.2's censoring); the level is the Paper II resolution audit's, charged to that claim only
    "tracer": {"cell": "P1", "flag": "P1", "mass": "P1", "e1": "replay", "label": "replay", "pos": "replay",
               "nH": "replay", "T": "replay", "xH2": "replay", "xe": "replay", "phi": "P1", "affected": "P1",
               "level": "paper2", "leaf": "replay", "region": "paper2", "region_terms": "paper2"},
    # plan section 6.6's regional coverage, a Paper II membership flag kept apart from the full
    # tracer roster (which stays complete and P1)
    "region": {f: "paper2" for f in ("x_r200", "r_a", "core_r", "unknown_r", "terms", "not_recorded", "union",
                                     "provisional", "n_in", "n_unknown", "n_outside_partial", "n_out")},
    "floor": {f: "P1" for f in FLOOR_FIELDS},
    "run": {f: "P1" for f in RUN_FIELDS},
    "weight": {f: "P1" for f in WEIGHT_FIELDS},
    "unit": {"unit": "P1"},
    "p2": {"inputs": "P2"},
    "inventory": {f: "P1" for f in INVENTORY},
    # whether the dump carried chemistry (the masks rest on it); a production dump must
    "chemistry": {"available": "P1"},
}
# a key present on one side only, or missing, is charged to its kind's claim
KIND_CLAIM = {"host": "P1", "core": "P1", "labelled": "P1", "tracer": "P1", "unit": "P1", "p2": "P2",
              "inventory": "P1", "floor": "P1", "run": "P1", "weight": "P1", "region": "paper2",
              "chemistry": "P1"}
# paper2: an additional Paper II diagnostic (Paper II collection specification, "If a check
# fails"): its gap limits that measurement only and never fails P1, P1b, replay or P2
CLAIMS = ("P1", "P1b", "replay", "P2", "paper2")
REBUILD_CLAIM = {"outcome": "P1", "feature": "P1", "eligibility": "P1", "bracket": "P1",
                 "track_bracket": "P1", "core_track": "P1", "coverage": "P1", "backward": "replay",
                 "ledger": "P1"}
P1B_FEATURES = ("offset", "R5")

# the reasons that may excuse a field; each is checked against the record's condition
FIRST = "first detection or no main progenitor holding more than half"
NO_R200 = "no R_200"
EMPTY = "aperture empty"
NO_CENTRE = "aperture centre failed: unknown coverage"
NO_CV = "no backward centre velocity (S-F3)"
DEFERRED = ("R5 needs S4", "P2's candidates and scores need S4")   # SciPy: gaps, charged


# plan section 5.1's frozen cuts, stated a third time here so the expected mask totals come
# from neither path: E1 n_H >= 1e2, T <= 500 K, x_H2 >= 1e-4; the cooled label T <= 400 K
N_MIN, X_MIN, T_E1, T_LABEL = 1e2, 1e-4, 500.0, 400.0
# plan section 6.6's coverage terms, a third time: 3 R_200; the 20 pc aperture and DM-peak sphere;
# 20 pc of a core's density peak; unknown within 21 aperture radii of an unconverged host's DM
# centre; clumps not recorded by the stand-in
COVERAGE = {"x_r200": 3.0, "r_a": 0.020, "core_r": 0.020, "unknown_r": 21 * 0.020,
            "terms": ["aperture", "core", "dm_sphere", "r200"], "not_recorded": ["clump"],
            "union": "partial", "provisional": ["core", "dm_sphere"]}


# The third, brute-force reading is an oracle for bounded inputs only. Today that means the
# synthetic fixtures. It does not run on whole T2 dumps: T2's root grid alone is 128^3 =
# 2,097,152 cells, over the cell cap. Its work grows with refined cells x all cells (finding
# covered parents), tracers x active cells (finding each tracer's leaf) and masked cells squared
# (the face test), so it checks each of those as well as the sizes, and expectations() records a
# dump it will not read as "refused" with the reason, which the gate reports as uncovered, never
# as passed. A scalable independent whole-dump check is a precondition before launch (open;
# Dots' reviews of 859f9ee item 4 and 705ce13 item 3). No cutout route exists yet; one must keep
# the original periodic grid's locators, never join the cutout's own edges periodically, and
# carry a verified halo or a boundary-incomplete status (TRACEABILITY.md).
ORACLE_MAX_CELLS = 200_000
ORACLE_MAX_MASKED = 5_000
ORACLE_MAX_WORK = 50_000_000      # elementwise comparisons in any one of the three terms


def _bounded(n, limit, what):
    if n > limit:
        raise ValueError(f"the brute-force native reading is for bounded inputs: {n} {what} > {limit}")


def oracle_work(snapshot):
    """The bounded oracle's sizes and work terms for a dump, before it reads anything else."""
    g = snapshot.gas
    w = np.asarray(g["width"], float)
    n = len(w)
    n_ref = int((w < w.max() * (1 - 1e-9)).sum()) if n else 0
    n_tr = len(snapshot.tracers.get("id", []))
    nH, T, x = (np.asarray(g[k], float) for k in ("nH", "T", "xH2"))
    n_mask = int(((nH >= N_MIN) & (x >= X_MIN) & (T <= T_E1)).sum())   # an upper bound on either mask
    return {"cells": n, "masked": n_mask, "covering": n_ref * n, "tracer_lookup": n_tr * n,
            "face_test": n_mask * n_mask}


def oracle_refusal(snapshot):
    """None when the bounded oracle may read this dump, otherwise the reason it will not."""
    wk = oracle_work(snapshot)
    if wk["cells"] > ORACLE_MAX_CELLS:
        return f"{wk['cells']} cells > {ORACLE_MAX_CELLS}"
    if wk["masked"] > ORACLE_MAX_MASKED:
        return f"{wk['masked']} masked cells > {ORACLE_MAX_MASKED}"
    for term in ("covering", "tracer_lookup", "face_test"):
        if wk[term] > ORACLE_MAX_WORK:
            return f"{term} work {wk[term]} > {ORACLE_MAX_WORK}"
    return None


def native_leaves(snapshot):
    """The active leaves, read a third way from the native cells alone (by brute force): a cell
    is covered when the centre of any smaller cell lies inside its cube."""
    g = snapshot.gas
    _bounded(len(g["mass"]), ORACLE_MAX_CELLS, "cells")
    pos, w = np.asarray(g["pos"], float), np.asarray(g["width"], float)
    active = np.ones(len(w), bool)
    for j in np.flatnonzero(w < w.max() * (1 - 1e-9)):
        inside = (w > w[j] * (1 + 1e-9)) & np.all(np.abs(pos - pos[j]) < w[:, None] / 2, axis=1)
        active[inside] = False
    return active


def _period(snapshot):
    return np.asarray(snapshot.grid_shape, float) * (snapshot.box / snapshot.grid_shape[0])


def native_leaf_of(points, snapshot, active):
    """The active leaf whose half-open cube holds each point (periodic), by brute force."""
    g = snapshot.gas
    pos, w = np.asarray(g["pos"], float)[active], np.asarray(g["width"], float)[active]
    idx = np.flatnonzero(active)
    per = _period(snapshot)
    out = []
    for p in np.atleast_2d(np.asarray(points, float)):
        p = np.mod(p, per)
        lo = pos - w[:, None] / 2
        hit = np.flatnonzero(np.all((p >= lo) & (p < lo + w[:, None]), axis=1))
        if len(hit) != 1:
            raise ValueError(f"a point lies in {len(hit)} active leaves")
        out.append(int(idx[hit[0]]))
    return out


def native_components(snapshot, active, mask):
    """The face-connected components of masked active leaves, read a third way: union of every
    pair whose periodic centre separation equals half their summed widths along exactly one
    axis and is strictly less along the other two. Returns a label per cell (0 outside)."""
    g = snapshot.gas
    cells = np.flatnonzero(np.asarray(mask, bool) & active)
    _bounded(len(cells), ORACLE_MAX_MASKED, "masked cells")
    pos, w = np.asarray(g["pos"], float)[cells], np.asarray(g["width"], float)[cells]
    per = _period(snapshot)
    tol = 1e-9 * snapshot.box / snapshot.grid_shape[0]
    root = list(range(len(cells)))

    def find(a):
        while root[a] != a:
            root[a] = root[root[a]]
            a = root[a]
        return a
    for a in range(len(cells)):
        d = pos - pos[a]
        d = np.abs(d - per * np.floor(d / per + 0.5))
        half = (w + w[a])[:, None] / 2
        touch = (np.abs(d - half) <= tol).sum(1)
        over = (d < half - tol).sum(1)
        for b in np.flatnonzero((touch == 1) & (over == 2)):
            ra, rb = find(a), find(int(b))
            if ra != rb:
                root[max(ra, rb)] = min(ra, rb)
    lab = np.zeros(len(g["mass"]), int)
    for k, c in enumerate(cells):
        lab[c] = find(k) + 1
    return lab


def mask_cells(snapshot, active=None):
    """The native cell totals of the two masks on the active leaves, zero included."""
    if snapshot.grid_shape is None:
        return {"core": 0, "labelled": 0}
    if active is None:
        active = native_leaves(snapshot)
    g = snapshot.gas
    nH, T, x = (np.asarray(g[k], float) for k in ("nH", "T", "xH2"))
    base = (nH >= N_MIN) & (x >= X_MIN) & active
    return {"core": int((base & (T <= T_E1)).sum()), "labelled": int((base & (T <= T_LABEL)).sum())}


def native_tracers(snapshot, active):
    """Each tracer's expected row from the native dump alone: its active leaf found from its
    position, that leaf's raw state, phi, level and mask flags, its sticky flag, and the
    partition of tracers into face-connected components of each mask (Paper II collection
    specification, test 1; Dots' review of 5a58605, item 3)."""
    tr, g = snapshot.tracers, snapshot.gas
    ids = [int(t) for t in tr.get("id", [])]
    if not ids:
        return {}, {"core": [], "labelled": []}
    cells = native_leaf_of(np.asarray(tr["pos"], float), snapshot, active)
    nH, T, x = (np.asarray(g[k], float) for k in ("nH", "T", "xH2"))
    base = (nH >= N_MIN) & (x >= X_MIN) & active
    masks = {"core": base & (T <= T_E1), "labelled": base & (T <= T_LABEL)}
    rows = {}
    w0 = snapshot.box / snapshot.grid_shape[0]
    for t, c, f in zip(ids, cells, np.asarray(tr["flag"]).tolist()):
        w = float(g["width"][c])
        leaf = [int(round(np.log2(w0 / w)))] + [int(round(x / w - 0.5)) for x in np.asarray(g["pos"][c], float)]
        rows[t] = {"cell": c, "leaf": leaf, "nH": float(g["nH"][c]), "T": float(g["T"][c]),
                   "xH2": float(g["xH2"][c]), "xe": float(g["xe"][c]), "phi": float(g["phi"][c]),
                   "level": int(g["level"][c]), "e1": bool(masks["core"][c]), "label": bool(masks["labelled"][c]),
                   "flag": int(bool(f))}
    parts = {}
    for kind, m in masks.items():
        lab = native_components(snapshot, active, m)
        groups = {}
        for t, c in zip(ids, cells):
            if lab[c]:
                groups.setdefault(int(lab[c]), set()).add(t)
        parts[kind] = sorted(sorted(v) for v in groups.values())
    return rows, parts


def native_component_ids(snapshot, active):
    """Every component of each mask, tracerless ones included, by its identity: its smallest
    cell index (the records' key), its active-cell count, its gas mass and its cell membership
    (readers/floor.cells_digest over each member's locator, derived here from the cell's own
    width and centre on the original periodic grid)."""
    from experiments.stg04_3d.readers import floor as floor_mod
    g = snapshot.gas
    w0 = snapshot.box / snapshot.grid_shape[0]
    pos, wid = np.asarray(g["pos"], float), np.asarray(g["width"], float)
    nH, T, x = (np.asarray(g[k], float) for k in ("nH", "T", "xH2"))
    base = (nH >= N_MIN) & (x >= X_MIN) & active
    out = {}
    for kind, m in (("core", base & (T <= T_E1)), ("labelled", base & (T <= T_LABEL))):
        lab = native_components(snapshot, active, m)
        ids = []
        for k in sorted(set(lab[lab > 0].tolist())):
            cells = np.flatnonzero(lab == k)
            locs = ([int(round(np.log2(w0 / wid[c])))] + [int(round(x / wid[c] - 0.5)) for x in pos[c]] for c in cells)
            ids.append((int(cells.min()), int(len(cells)), float(np.asarray(g["mass"], float)[cells].sum()),
                        floor_mod.cells_digest(locs)))
        out[kind] = sorted(ids)
    return out


def expectations(snapshots, launch, t1_record_bytes, run_manifest_bytes,
                 decisions=(22.0, 18.0), horizons=(16.0, 15.0)):
    """What the native dumps hold, read with the shared reader alone and independently of both
    paths: per dump its time, cycle, redshift, kept flag, inventory (zero populations
    explicit), the two masks' cell totals, each tracer's native particle mass (None where the
    dump carries none) and the identity of the run that wrote it; and, read from their own
    bytes rather than from any object a path was given and only under the frozen launch
    record's digests (readers/floor.Launch, the trust anchor), the floor provenance (T1's
    accepted stage B record), the production run's identity linked to that record, and section
    6.3's tracer weight. A substituted record or manifest, alone or together, a manifest that
    names another T1 record or attempt, or a binary T1 did not accept, is refused here. The
    dump's own run identity (Snapshot.run) is the stand-in's; the real adapter must read it
    from the dump or a write-time record bound to it, never from the manifest (open, native)."""
    from experiments.stg04_3d.readers import floor as floor_mod
    fl, run = floor_mod.load(launch, t1_record_bytes, run_manifest_bytes)
    prov, ident = fl.record(), run.identity()
    weight = {"initial_gas_mass": float(run.initial_gas_mass), "n_seeded": int(run.n_seeded),
              "weight": float(run.initial_gas_mass) / int(run.n_seeded), "units": "Msun"}
    out = []
    for s in snapshots:
        tr = s.tracers
        masses = ({int(t): m for t, m in zip(tr["id"], np.asarray(tr["mass"]).tolist())} if "mass" in tr else None)
        refused = oracle_refusal(s) if s.grid_shape is not None else "no root grid"
        if refused is not None:
            # uncovered: no mask totals, tracer rows, partition or component identities, so the
            # gate cannot pass the claims they carry
            geometry = {"status": "refused", "reason": refused}
            cells, rows, parts, comps = None, None, None, None
        else:
            geometry = {"status": "checked"}
            active = native_leaves(s) if s.grid_shape is not None else None
            rows, parts = native_tracers(s, active) if active is not None else ({}, {"core": [], "labelled": []})
            comps = native_component_ids(s, active) if active is not None else {"core": [], "labelled": []}
            cells = mask_cells(s, active)
        # each tracer's periodic position and sticky flag read straight from the native dump,
        # apart from the bounded oracle and from either path (Dots' review of 727a583, items 1
        # and 3); None where the dump carries none, which is unknown, never a cleared flag
        tid = [int(t) for t in tr.get("id", [])]
        npos = ({t: np.mod(np.asarray(p, float), _period(s)).tolist() for t, p in zip(tid, np.asarray(tr["pos"], float))}
                if "pos" in tr and s.grid_shape is not None else None)
        nflag = {t: int(bool(f)) for t, f in zip(tid, np.asarray(tr["flag"]).tolist())} if "flag" in tr else None
        out.append({"t": s.t_myr, "cycle": s.cycle, "z": float(s.z), "kept": bool(s.kept), "geometry": geometry,
                    "box": float(s.box), "native_pos": npos, "native_flags": nflag,
                    "inventory": s.inventory(), "mask_cells": cells, "floor": prov,
                    "tracer_rows": rows, "partition": parts, "components": comps,
                    "run": ident, "native_run": dict(s.run) if s.run is not None else None,
                    "weight": weight, "tracer_mass": masses,
                    "decision": float(s.z) in decisions, "horizon": float(s.z) in horizons})
    zs = {e["z"] for e in out}
    missing = [z for z in tuple(decisions) + tuple(horizons) if z not in zs]
    if missing:
        raise ValueError(f"the schedule has no dump at z = {missing}")
    return out


@dataclass
class Gate:
    schedule_ok: bool = True
    problems: dict = field(default_factory=lambda: {c: [] for c in CLAIMS})
    unknown_coverage: list = field(default_factory=list)
    # claims the native geometry check could not cover (the bounded oracle refused the dump):
    # neither passed nor failed, and never reported as passed
    uncovered: dict = field(default_factory=lambda: {c: [] for c in CLAIMS})
    v1_pass: str = "not run: the two-mode V1 pass is later and separate"

    def fail(self, claim, what):
        self.problems[claim].append(what)

    @property
    def passed(self):
        return {c: not v and not self.uncovered[c] for c, v in self.problems.items()}

    @property
    def status(self):
        return {c: "fail" if self.problems[c] else "uncovered" if self.uncovered[c] else "pass" for c in CLAIMS}


def _share(a_ids, b_ids):
    s = set(a_ids)
    return len(s & set(b_ids)) / max(len(s), 1)


def _justified(kind, f, reason, v, prev_hosts):
    """Whether a declared reason applies to this field and the record shows its condition.
    Returns (ok, unknown_coverage)."""
    if reason.startswith(DEFERRED):
        return False, False
    if kind == "host":
        ids = v.get("dm_ids", [])
        if reason == NO_R200:
            return f in NEEDS_R200 and not np.isfinite(v.get("R200", np.nan)), False
        if reason == FIRST:
            return f in BACKWARD and not any(_share(ids, p.get("dm_ids", [])) > 0.5
                                             for p in prev_hosts.values()), False
        if reason == EMPTY:
            for tag in ("ap", "apdm"):
                if f in _ap_fields(tag):
                    return v.get(f"{tag}_n_cells") == 0 and v.get(f"{tag}_empty") is True, False
            for r in RADII:
                if f.startswith(f"{r}_in_"):
                    return v.get(f"{r}_in_n_cells") == 0, False
            return False, False
        if reason == NO_CENTRE:
            return f in _ap_fields("ap") and v.get("ap_converged") is False, True
        if reason == NO_CV:
            for tag in ("ap", "apdm"):
                if f == f"{tag}_centre_v" or f in [f"{tag}_{x}" for x in surface_fields()]:
                    # the DM-centred sensitivity moves with the DM centre, so it needs only a main
                    # progenitor; the gas aperture needs a previous converged centre too
                    return not any(_share(ids, p.get("dm_ids", [])) > 0.5 and
                                   (tag == "apdm" or p.get("ap_converged"))
                                   for p in prev_hosts.values()), False
            return False, False
        return False, False
    if kind in ("core", "labelled") and reason == EMPTY:
        return f.startswith("cap_") and v.get("cap_n_cells") == 0, False
    return False, False


def validate(run, expected, gate, side):
    """expected: expectations() from the native dumps. A bare schedule of (time, cycle) pairs
    fails every claim: completeness needs the native inventories."""
    if not expected:
        raise ValueError("expectations from the native dumps are required")
    if not isinstance(expected[0], dict):
        for c in CLAIMS:
            gate.fail(c, f"{side}: no native inventories to check completeness against")
        expected = [{"t": t, "cycle": c, "inventory": None, "decision": False} for t, c in expected]
    got = [(d.get("t"), d.get("cycle")) for d in run]
    if got != [(e["t"], e["cycle"]) for e in expected]:
        gate.schedule_ok = False
        for c in CLAIMS:
            gate.fail(c, f"{side}: schedule {got[:3]}... differs from the expected grid")
        return
    if len(set(got)) != len(got):
        gate.schedule_ok = False
        for c in CLAIMS:
            gate.fail(c, f"{side}: a dump key repeats")
        return
    prev_hosts = {}
    sticky = {}                 # each tracer ID's sticky flag at its last save, followed by ID
    native_sticky = {}
    for i, (d, e) in enumerate(zip(run, expected)):
        # the native sticky history, audited whether or not this dump's reduction exists
        for t, f in (e.get("native_flags") or {}).items():
            if native_sticky.get(t) and not f:
                gate.fail("P1", f"{side} dump {i}: the native dump clears tracer {t}'s sticky flag (corrupt copy)")
            native_sticky[t] = native_sticky.get(t, False) or bool(f)
        rec = d.get("records")
        if rec is None:
            for c in CLAIMS:
                gate.fail(c, f"{side} dump {i}: no records ({d.get('reason', 'no reason given')})")
            prev_hosts = {}
            continue
        inv = e.get("inventory")
        if inv is not None:
            got_inv = rec.get(("inventory", 0))
            if got_inv is None:
                for c in CLAIMS:
                    gate.fail(c, f"{side} dump {i}: no inventory record")
            else:
                for fld in ("tracer_ids", "species", "n_dm", "n_grid", "n_fine"):
                    if got_inv.get(fld) != inv[fld]:
                        gate.fail("P1", f"{side} dump {i}: inventory {fld} differs from the native dump")
                if got_inv.get("n_hosts") != sum(1 for k in rec if isinstance(k, tuple) and k[0] == "host"):
                    gate.fail("P1", f"{side} dump {i}: n_hosts does not match the host records")
            want = set(inv["tracer_ids"])
            have = {k[1] for k in rec if isinstance(k, tuple) and k[0] == "tracer"}
            if have != want:
                gate.fail("P1", f"{side} dump {i}: tracer records {len(have)} of {len(want)} expected")
            if e.get("decision"):
                units = {k[1] for k in rec if isinstance(k, tuple) and k[0] == "unit"}
                if units != want:
                    gate.fail("P1", f"{side} dump {i}: unit records do not cover every expected tracer")
        if ("p2", 0) not in rec:
            gate.fail("P2", f"{side} dump {i}: no P2 row")
        if rec.get(("chemistry", 0), {}).get("available") is not True:
            # a production dump carries chemistry; without it no mask, core or label can stand
            gate.fail("P1", f"{side} dump {i}: no chemistry")
        geo = e.get("geometry") or {}
        if geo.get("status") != "checked":
            # refused, absent or unknown: no geometry evidence (Dots' review of 86a381b)
            why = geo.get("reason", "no geometry status") if geo.get("status") == "refused" else \
                f"geometry status {geo.get('status')!r}"
            for c in GEOMETRY_CLAIMS:
                gate.uncovered[c].append(f"{side} dump {i}: native geometry check not done ({why})")
        for claim, problem in check_dump(rec, e, d):
            gate.fail(claim, f"{side} dump {i}: {problem}")
        hosts_now = {}
        for k, v in rec.items():
            if not (isinstance(k, tuple) and len(k) == 2 and k[0] in SCHEMA and isinstance(k[1], int)
                    and not isinstance(k[1], bool)):
                for c in CLAIMS:
                    gate.fail(c, f"{side} dump {i}: malformed key {k!r}")
                continue
            if k[0] == "host":
                hosts_now[k] = v
            un = v.get("unavailable", {})
            for f, claim in SCHEMA[k[0]].items():
                present, declared = f in v, f in un
                if present and declared:
                    gate.fail(claim, f"{side} dump {i} {k}: {f} both present and declared unavailable")
                elif not present and not declared:
                    gate.fail(claim, f"{side} dump {i} {k}: {f} missing with no reason")
                elif declared:
                    reason = un[f]
                    if not (isinstance(reason, str) and reason.strip()):
                        gate.fail(claim, f"{side} dump {i} {k}: {f} unavailable without a reason")
                        continue
                    ok, unknown = _justified(k[0], f, reason, v, prev_hosts)
                    if not ok:
                        gate.fail(claim, f"{side} dump {i} {k}: {f} unavailable ({reason})")
                    elif unknown:
                        gate.unknown_coverage.append((side, i, k, f))
        prev_hosts = hosts_now
        # the patch's sticky flag never clears on one ID (Paper II collection specification,
        # test 4: swapped sticky flags); followed by tracer ID, never by cell or row order
        for k, v in rec.items():
            if isinstance(k, tuple) and k[0] == "tracer" and "flag" in v:
                now = bool(v["flag"])
                if sticky.get(k[1]) and not now:
                    gate.fail("P1", f"{side} dump {i}: tracer {k[1]}'s sticky flag cleared")
                sticky[k[1]] = sticky.get(k[1], False) or now


def check_dump(rec, e, dump=None):
    """The per-dump consistency checks against the native expectation (Dots, acf95f1 item 1),
    also the product check a real adapter must pass before a dump counts as processed:
    redshift and kept flag; each mask's native cell total against the sum over its components,
    zero and tracerless components included; each tracer's mask flags against unique
    memberships; each unit's host present. Returns (claim, problem) pairs."""
    out = []
    ids = (e.get("inventory") or {}).get("tracer_ids") or []
    if len(set(ids)) != len(ids):
        out.append(("P1", "the native inventory repeats a tracer ID"))
    if dump is not None and dump.get("z") != e.get("z"):
        out.append(("P1", f"redshift {dump.get('z')} differs from the native {e.get('z')}"))
    inv = rec.get(("inventory", 0))
    if inv is not None:
        if inv.get("z") != e.get("z"):
            out.append(("P1", "inventory redshift differs from the native dump"))
        if "kept" in e and inv.get("kept") != e["kept"]:
            out.append(("P1", "inventory kept flag differs from the native dump"))
    cells = e.get("mask_cells")
    if cells is not None:
        for kind in ("core", "labelled"):
            got = sum(int(v.get("n_cells", 0)) for k, v in rec.items() if isinstance(k, tuple) and k[0] == kind)
            if got != cells[kind]:
                out.append(("P1", f"{kind} components hold {got} cells, the native mask {cells[kind]}"))
    member = {"core": {}, "labelled": {}}
    native = set(e["inventory"]["tracer_ids"]) if e.get("inventory") else None
    rows = {k[1] for k in rec if isinstance(k, tuple) and k[0] == "tracer"}
    for k, v in rec.items():
        if isinstance(k, tuple) and k[0] in member:
            for t in v.get("members", []):
                member[k[0]][t] = member[k[0]].get(t, 0) + 1
                # every member must be a native tracer with its own record (Dots, 22ffe5d item 2)
                if native is not None and t not in native:
                    out.append(("P1", f"{k[0]} {k[1]} lists tracer {t}, which the native dump does not hold"))
                elif t not in rows:
                    out.append(("P1", f"{k[0]} {k[1]} lists tracer {t}, which has no tracer record"))
    for k, v in rec.items():
        if not (isinstance(k, tuple) and k[0] == "tracer"):
            continue
        for kind, flag in (("core", "e1"), ("labelled", "label")):
            n = member[kind].get(k[1], 0)
            if flag in v and n != (1 if v[flag] else 0):
                out.append(("P1", f"tracer {k[1]}: {flag} {v[flag]} but in {n} {kind} components"))
    out.extend(_floor_and_mass(rec, e))
    out.extend(_native_rows(rec, e))
    out.extend(_native_positions(rec, e))
    out.extend(_coverage(rec, e))
    hosts = {k[1] for k in rec if isinstance(k, tuple) and k[0] == "host"}
    for k, v in rec.items():
        if isinstance(k, tuple) and k[0] == "unit" and v.get("unit") != -1 and v.get("unit") not in hosts:
            out.append(("P1", f"tracer {k[1]} is assigned to host {v.get('unit')}, which has no record"))
    return out


def _native_positions(rec, e):
    """Each tracer row's periodic position against the native dump's (replay, as the schema
    charges pos): a shared wrong position that stays in one leaf but moves the tracer across a
    coverage edge fails here even though coverage is recomputed from the saved position."""
    out = []
    npos, box = e.get("native_pos"), e.get("box")
    if npos is None:
        return out
    for k, v in rec.items():
        if isinstance(k, tuple) and k[0] == "tracer" and "pos" in v and k[1] in npos:
            d = np.asarray(v["pos"], float) - np.asarray(npos[k[1]], float)
            d -= box * np.round(d / box)
            if not np.all(np.abs(d) <= 1e-12 * box):
                out.append(("replay", f"tracer {k[1]}: position {v['pos']} is not the native {npos[k[1]]}"))
    return out


def _coverage(rec, e):
    """Plan section 6.6's coverage of each tracer row recomputed from the record's own saved
    host centres, R_200, aperture centres and convergence flags, core peaks and the row's
    position, with this module's constants (paper2). A missing region flag is a gap, never
    "out"; the region record's counts must equal the rows'."""
    out = []
    box = e.get("box")
    rows = {k[1]: v for k, v in rec.items() if isinstance(k, tuple) and k[0] == "tracer"}
    if box is None or not rows:
        return out
    hosts = [v for k, v in rec.items() if isinstance(k, tuple) and k[0] == "host"]
    peaks = [v.get("peak") for k, v in rec.items() if isinstance(k, tuple) and k[0] in ("core", "labelled")]

    def dist(p, c):
        d = np.asarray(p, float) - np.asarray(c, float)
        d -= box * np.floor(d / box + 0.5)
        return float(np.sqrt((d ** 2).sum()))
    counts = {"in": 0, "unknown": 0, "outside_partial": 0, "out": 0}
    for t, v in sorted(rows.items()):
        if "region" not in v or "pos" not in v:
            out.append(("paper2", f"tracer {t}: no region flag (a missing flag is not \"out\")"))
            continue
        met, unk = set(), False
        for h in hosts:
            d = dist(v["pos"], h["centre"])
            if np.isfinite(h.get("R200", np.nan)) and d <= COVERAGE["x_r200"] * h["R200"]:
                met.add("r200")
            if d <= COVERAGE["r_a"]:
                met.add("dm_sphere")
            if h.get("ap_converged") is True:
                if dist(v["pos"], h["ap_centre"]) <= COVERAGE["r_a"]:
                    met.add("aperture")
            elif d <= COVERAGE["unknown_r"]:
                unk = True
        for pk in peaks:
            if pk is None:
                out.append(("paper2", "a core record has no peak, so coverage cannot be recomputed"))
                return out
            if dist(v["pos"], pk) <= COVERAGE["core_r"]:
                met.add("core")
        # with a term not recorded, missing the others establishes no full-union "out"
        want = "in" if met else "unknown" if unk else "outside_partial" if COVERAGE["not_recorded"] else "out"
        if v["region"] not in counts:
            out.append(("paper2", f"tracer {t}: region {v['region']!r} is not one of {sorted(counts)}"))
            continue
        counts[v["region"]] += 1
        if v["region"] != want or v.get("region_terms") != sorted(met):
            out.append(("paper2", f"tracer {t}: region {v['region']} {v.get('region_terms')} is not the recomputed "
                                  f"{want} {sorted(met)}"))
    reg = rec.get(("region", 0))
    if reg is None:
        out.append(("paper2", "no region record"))
    else:
        for f, x in COVERAGE.items():
            if reg.get(f) != x:
                out.append(("paper2", f"region record {f} {reg.get(f)!r} is not {x!r}"))
        for r in counts:
            if reg.get("n_" + r) != counts[r]:
                out.append(("paper2", f"region record n_{r} {reg.get('n_' + r)} is not the rows' {counts[r]}"))
    return out


GEOMETRY_CLAIMS = ("P1", "replay", "paper2")   # the claims the native geometry check carries

TRACER_NATIVE = {"cell": "P1", "e1": "P1", "label": "P1", "flag": "P1", "phi": "P1",
                 "nH": "replay", "T": "replay", "xH2": "replay", "xe": "replay", "level": "paper2",
                 "leaf": "replay"}


def _native_rows(rec, e):
    """Each tracer row against the native expectation read from position alone (its active leaf
    and locator, that leaf's state, phi, level and mask flags, the sticky flag); every component,
    tracerless ones included, by key, active-cell count, mass and cell membership (the digest of
    its members' locators); and the records' memberships against the native partition of
    tracers. Two paths that copy the same wrong leaf, flag, split or reassignment of cells fail
    even when every mask total is unchanged.

    This is the full cell-level check and needs the native dump and the bounded oracle: on the
    synthetic fixtures, and on bounded inputs only (see ORACLE_MAX_CELLS); it does not yet run on
    whole T2 dumps (open: a scalable independent whole-dump check). From the compact records
    alone, after a dump is deleted, only these remain: the two paths' records agree field by
    field (the membership digests included), the tracer memberships agree with the tracer rows'
    flags, and the digests and locators can be checked against a retained check dump later. They
    do not show that the leaves, masks or topology are right."""
    out = []
    rows = e.get("tracer_rows")
    if rows is None:
        return out
    for k, v in rec.items():
        if not (isinstance(k, tuple) and k[0] == "tracer") or k[1] not in rows:
            continue
        want = rows[k[1]]
        for f, claim in TRACER_NATIVE.items():
            if f in v and v[f] != want[f] and not (f == "flag" and bool(v[f]) == bool(want[f])):
                out.append((claim, f"tracer {k[1]}: {f} {v[f]!r} is not the native leaf's {want[f]!r}"))
    comps = e.get("components")
    if comps is not None:
        for kind in ("core", "labelled"):
            got = sorted((k[1], v.get("n_cells")) for k, v in rec.items() if isinstance(k, tuple) and k[0] == kind)
            want = [(c, n) for c, n, _, _ in comps[kind]]
            if got != want:
                out.append(("P1", f"the {kind} components (key and active cells) are not the native ones"))
            else:
                mass = {c: m for c, _, m, _ in comps[kind]}
                cells = {c: d for c, _, _, d in comps[kind]}
                for k, v in rec.items():
                    if isinstance(k, tuple) and k[0] == kind and v.get("cells") != cells[k[1]]:
                        out.append(("P1", f"{kind} {k[1]}: its cell membership is not the native one"))
                for k, v in rec.items():
                    if isinstance(k, tuple) and k[0] == kind and not np.isclose(v.get("mass", np.nan), mass[k[1]],
                                                                                 rtol=1e-9, atol=0):
                        out.append(("P1", f"{kind} {k[1]}: mass {v.get('mass')} is not the native {mass[k[1]]}"))
    parts = e.get("partition")
    if parts is not None:
        for kind in ("core", "labelled"):
            got = sorted(sorted(v.get("members", [])) for k, v in rec.items()
                         if isinstance(k, tuple) and k[0] == kind and v.get("members"))
            if got != parts[kind]:
                out.append(("P1", f"the {kind} memberships are not the native partition of tracers"))
    return out


def _real(v, positive=True):
    """A finite real number, never a boolean (True == 1.0 in Python)."""
    return (not isinstance(v, bool) and isinstance(v, (int, float)) and bool(np.isfinite(v))
            and (v > 0 if positive else True))


def _typed_weight(w):
    """The saved weight record's own types: finite positive reals, an integer count, a unit."""
    n = w.get("n_seeded")
    return (_real(w.get("weight")) and _real(w.get("initial_gas_mass")) and isinstance(n, int)
            and not isinstance(n, bool) and n > 0 and w.get("units") == "Msun")


def _floor_and_mass(rec, e):
    """The floor provenance against the run's (exact, digest included: a missing, altered or
    other provenance fails P1); the dump's own run identity and the records' against the run's;
    the tracer weight record against the run's normalization, and the dump's tracer count
    against the seeded count; each tracer's floor-affected decision recomputed from its saved
    phi and flag at that threshold (inclusive); each tracer's native mass against the native
    dump's, exactly (Paper II collection specification, tests 2 and 3; Dots' review of 5a58605,
    items 1 and 2)."""
    out = []
    want = e.get("floor")
    if want is None:
        return [("P1", "no native floor provenance to check against")]
    got = rec.get(("floor", 0))
    if got is None:
        out.append(("P1", "no floor provenance record"))
    elif {k: got.get(k) for k in FLOOR_FIELDS} != {k: want.get(k) for k in FLOOR_FIELDS}:
        out.append(("P1", "the floor provenance differs from the run's (threshold, T1 record, attempt, build "
                          "or schema)"))
    run = e.get("run")
    native_run = e.get("native_run")
    if run is None:
        out.append(("P1", "no native run identity to check against"))
    else:
        if native_run is None or {k: native_run.get(k) for k in RUN_FIELDS} != run:
            out.append(("P1", "the dump was not written by this run (run id, build or ICs differ)"))
        got_run = rec.get(("run", 0))
        if got_run is None or {k: got_run.get(k) for k in RUN_FIELDS} != run:
            out.append(("P1", "the run identity record is missing or not this run's"))
    weight = e.get("weight")
    got_w = rec.get(("weight", 0))
    if weight is None or got_w is None or not _typed_weight(got_w) \
            or {k: got_w.get(k) for k in WEIGHT_FIELDS} != weight:
        out.append(("P1", "the tracer weight record is missing, mistyped or not the run's normalization"))
    inv = e.get("inventory")
    if weight is not None and inv is not None and len(inv["tracer_ids"]) != weight["n_seeded"]:
        out.append(("P1", f"the dump holds {len(inv['tracer_ids'])} tracers, the run seeded {weight['n_seeded']}"))
    phi_c = want.get("phi_c")
    native = e.get("tracer_mass")
    for k, v in rec.items():
        if not (isinstance(k, tuple) and k[0] == "tracer"):
            continue
        if "phi" in v and "flag" in v and "affected" in v:
            phi = v["phi"]
            if not (isinstance(phi, (int, float)) and np.isfinite(phi)):
                out.append(("P1", f"tracer {k[1]}: phi {phi!r} is not finite"))
            elif bool(v["affected"]) != (bool(v["flag"]) or phi >= phi_c):
                out.append(("P1", f"tracer {k[1]}: affected {v['affected']} disagrees with phi {phi} and flag "
                                  f"{v['flag']} at phi_c {phi_c}"))
        if "level" in v and not (isinstance(v["level"], int) and not isinstance(v["level"], bool)
                                 and v["level"] >= 0):
            out.append(("paper2", f"tracer {k[1]}: level {v['level']!r} is not a refinement level"))
        if native is None:
            out.append(("P1", f"tracer {k[1]}: the native dump carries no tracer masses"))
            continue
        if "mass" not in v:
            continue                            # missing: charged by the schema check
        # the native particle mass, a transport check only (the represented weight is the
        # run's normalization): a null, a boolean, a non-finite value, a value for a tracer the
        # native dump does not hold, or any value but the native one fails
        m = v["mass"]
        if isinstance(m, bool) or not isinstance(m, (int, float)) or not np.isfinite(m):
            out.append(("P1", f"tracer {k[1]}: native mass {m!r} is not a finite number"))
        elif k[1] not in native:
            out.append(("P1", f"tracer {k[1]}: no native mass for this ID"))
        elif m != native[k[1]]:
            out.append(("P1", f"tracer {k[1]}: mass {m} is not the native dump's {native[k[1]]}"))
    return out


def charge(gate, comparison, where):
    """Charge each one-sided key or field and each disagreement to its claim."""
    def claim_of(k, f=None):
        kind = k[0]
        if kind in SCHEMA:
            return SCHEMA[kind].get(f, KIND_CLAIM[kind]) if f is not None else KIND_CLAIM[kind]
        if kind == "feature" and f in P1B_FEATURES:
            return "P1b"
        return REBUILD_CLAIM.get(kind, "P1")
    for k in comparison.only_left + comparison.only_right:
        if isinstance(k, tuple) and len(k) == 2 and isinstance(k[0], tuple):
            gate.fail(claim_of(k[0], k[1]), f"{where}: {k} on one side only")
        else:
            gate.fail(claim_of(k), f"{where}: {k} on one side only")
    for k, f, a, b in comparison.differ:
        if f == "unavailable":
            for g in set(a) ^ set(b):
                gate.fail(claim_of(k, g), f"{where}: {k} {g} unavailable on one side only")
            continue
        gate.fail(claim_of(k, f), f"{where}: {k} {f} differs")
