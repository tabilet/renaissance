"""Each side's records validated on their own before any comparison (Dots, 0054989 item 2):
the dump schedule against the expected grid, keys, every required field of plan section 2's
list present or declared unavailable with a reason, and unit records for every tracer at the
decision dates. Gaps and disagreements are charged to the claims that use them, so a P2-only
gap defers P2 and leaves P1 standing (plan section 4).

Claims: P1 (H, the fixed-radius gas fluxes, cores, tracers and units: P1a's inputs), P1b
(the gas-DM offset and R5), replay (V1's inputs: DM fluxes, incoming state, potential and
work, the moving surfaces, apertures, E2's inputs and tracer mask states) and P2."""
from dataclasses import dataclass, field

RADII = ("r0.05", "r0.1", "r0.2")
FLUX = ("gas_in", "gas_out", "gas_net", "dm_in", "dm_out", "dm_net", "dm_n", "support", "eta",
        "residual", "vt_gas")
INC = ("inc_T", "inc_xH2", "inc_xe", "inc_p_radial", "inc_p_tangential", "inc_e_kinetic",
       "inc_e_enthalpy", "inc_epot")
AP = ("bulk_v", "vr_mean", "a", "J", "inertia", "inertia_singular", "a_peculiar", "mr2", "K_res",
      "K_bulk_frame", "K_proper_frame", "radial_span", "E_thermal", "W_gas", "nH_mw", "nH_peak",
      "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak", "finest", "floor", "centre_v",
      "check_K_model_bulk", "check_K_model_spin", "check_sigma2_closing", "check_resid_K_bulk_spin",
      "check_resid_thermal", "check_resid_W", "check_flag_overcost", "check_flag_zero_span",
      "check_flag_singular_inertia", "gas_in", "gas_out", "gas_net")
CORE = ("mass", "n_cells", "centre", "r_mw", "r_half", "contraction", "E_thermal", "E_kinetic",
        "W_gas", "E_external", "e2", "finest", "floor", "labelled", "members", "nH_mw", "nH_peak",
        "T_mw", "T_peak", "xH2_mw", "xH2_peak", "xe_mw", "xe_peak")
R4 = ("rho_dm_local", "rho_gas_local", "shape_ba", "shape_ca", "tide")


def _host_schema():
    s = {f: "P1" for f in ("n_dm", "dm_ids", "centre", "R200", "M200", "W", "K", "E", "proxy") + R4}
    s.update({"offset": "P1b", "R5": "P1b", "surface": "replay"})
    for r in RADII:
        for f in ("gas_in", "gas_out", "gas_net"):
            s[f"{r}_{f}"] = "P1"
        for f in FLUX[3:] + ("phi", "work") + INC:
            s[f"{r}_{f}"] = "replay"
    for f in FLUX:
        s["R200_" + f] = "replay"
    s.update({"R200_shell_gas": "replay", "R200_shell_dm": "replay", "v_s": "replay",
              "ap_converged": "replay", "ap_iterations": "replay", "ap_mass": "replay",
              "ap_n_cells": "replay", "ap_empty": "replay", "ap_centre": "replay"})
    s.update({"ap_" + f: "replay" for f in AP})
    return s


SCHEMA = {
    "host": _host_schema(),
    "core": {f: ("P1" if f in ("members", "mass", "floor", "centre") else "replay") for f in CORE},
    "labelled": {f: ("P1" if f in ("members", "mass", "floor", "centre") else "replay") for f in CORE},
    "tracer": {"cell": "P1", "flag": "P1", "mass": "P1", "e1": "replay", "label": "replay"},
    "unit": {"unit": "P1"},
    "p2": {"inputs": "P2"},
}
CLAIMS = ("P1", "P1b", "replay", "P2")
REBUILD_CLAIM = {"outcome": "P1", "feature": "P1", "eligibility": "P1", "bracket": "P1",
                 "coverage": "P1", "R200_flux": "replay", "ledger": "P1"}
P1B_FEATURES = ("offset", "R5")
# reasons that say a field does not apply to this record (a definitional absence, not a gap):
# they are not charged to any claim; every other declared reason is a gap
NOT_APPLICABLE = ("no R_200", "first detection", "aperture empty", "no backward centre velocity")


@dataclass
class Gate:
    schedule_ok: bool = True
    problems: dict = field(default_factory=lambda: {c: [] for c in CLAIMS})

    def fail(self, claim, what):
        self.problems[claim].append(what)

    @property
    def passed(self):
        return {c: not v for c, v in self.problems.items()}


def validate(run, expected, gate, side):
    """expected: the scheduled (time, cycle) of every dump, in order."""
    if not expected:
        raise ValueError("an expected schedule is required")
    got = [(d.get("t"), d.get("cycle")) for d in run]
    if got != list(expected):
        gate.schedule_ok = False
        for c in CLAIMS:
            gate.fail(c, f"{side}: schedule {got[:3]}... differs from the expected grid")
        return
    if len(set(got)) != len(got):
        gate.schedule_ok = False
        for c in CLAIMS:
            gate.fail(c, f"{side}: a dump key repeats")
        return
    for i, d in enumerate(run):
        rec = d.get("records")
        if rec is None:
            for c in CLAIMS:
                gate.fail(c, f"{side} dump {i}: no records ({d.get('reason', 'no reason given')})")
            continue
        seen_tracers = set()
        for k, v in rec.items():
            if not (isinstance(k, tuple) and len(k) == 2 and k[0] in SCHEMA and isinstance(k[1], int)
                    and not isinstance(k[1], bool)):
                for c in CLAIMS:
                    gate.fail(c, f"{side} dump {i}: malformed key {k!r}")
                continue
            if k[0] == "tracer":
                seen_tracers.add(k[1])
            un = v.get("unavailable", {})
            for f, claim in SCHEMA[k[0]].items():
                present, declared = f in v, f in un
                if present and declared:
                    gate.fail(claim, f"{side} dump {i} {k}: {f} both present and declared unavailable")
                elif not present and not declared:
                    gate.fail(claim, f"{side} dump {i} {k}: {f} missing with no reason")
                elif declared and not (isinstance(un[f], str) and un[f].strip()):
                    gate.fail(claim, f"{side} dump {i} {k}: {f} unavailable without a reason")
                elif declared and not un[f].startswith(NOT_APPLICABLE):
                    gate.fail(claim, f"{side} dump {i} {k}: {f} unavailable ({un[f]})")
        if d.get("decision") or d["z"] in (22.0, 18.0):
            units = {k[1] for k in rec if k[0] == "unit"}
            if units != seen_tracers:
                gate.fail("P1", f"{side} dump {i}: unit records do not cover every tracer")


def charge(gate, comparison, where):
    """Charge each one-sided key or field and each disagreement to its claim."""
    def claim_of(k, f=None):
        kind = k[0]
        if kind in SCHEMA:
            return SCHEMA[kind].get(f, "P1") if f is not None else "P1"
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
