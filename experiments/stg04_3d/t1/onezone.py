"""One-zone Grackle runs in T1, through the driver `t1/onezone/grackle_onezone.c`: step 0 of the
x_H2 recompute plan (run sheet `runsheets/t1-xh2-step0.md`; Peter, 2026-12-20 17:06 UTC:
"Approve the design") and Grackle's table-free cooling check (Request 4, decision 1; Peter,
12:42 UTC: "Table-free check"). The tables, the bookkeeping, the controls, the labels, the H2
cooling observable, convergence and the approved rule are here and tested on synthetic driver
output; nothing here runs Grackle. On yixin `run_driver` calls the binary T1 built."""
import gzip
import json
import math
import os
import re

import numpy as np

from experiments.stg04_3d.inputs import h2_history as h2

M_H = 1.6726e-24
K_B = 1.380649e-16
UNITS = {"density": M_H, "length": 3.0857e21, "time": 3.15576e13}
VELOCITY_UNITS = UNITS["length"] / UNITS["time"]
X = 0.755
GAMMA = 5.0 / 3.0
MYR = 3.15576e13
# the run's Grackle settings (params/generator), and Grackle 3.4.0's defaults otherwise
GRACKLE = {"use_grackle": "1", "primordial_chemistry": "2", "with_radiative_cooling": "1",
           "cmb_temperature_floor": "1", "Compton_xray_heating": "0", "metal_cooling": "0",
           "UVbackground": "0", "h2_on_dust": "0", "HydrogenFractionByMass": "0.755"}
SEED = 4e-10
SEEDS = (0.1 * SEED, SEED, 10 * SEED)
Z_JUDGED = (150.0, 100.0, 60.0, 30.0)
SEGMENTS = ((200.0, 150.0, 58), (150.0, 100.0, 81), (100.0, 60.0, 101), (60.0, 30.0, 136))
Z_FIXTURE = 30.0
FIXTURES = {"baseline": 2.0, "rapid_compression": 0.5, "slow_compression": 8.0}   # ramp, Myr
N_START, N_END, HOLD_MYR, T_START, STEP_MYR = 3.0, 300.0, 6.0, 300.0, 0.01
M12_ARCHIVE = os.path.join(os.path.dirname(__file__), "..", "..", "m12", "cooling-histories.json.gz")
M12_SHA256 = "57195a6f2d7eb5036615e1e0cd04c7043e56f68422d2ea77ab1bd9ba72649613"
T_CUT, X_CUT, RATIO = 400.0, 1e-4, 1.5
CONVERGED_RTOL = 1e-3
RESOLVED_FRACTION = 1e-8
AUDIT_RTOL = 1e-6        # hydrogen, helium and charge balance of a recorded state
GRID_RTOL = 1e-12        # an output row's time, n_H, z and target T against its table row
C2_RTOL = 1e-10          # check c2: recorded T against Grackle's temperature of the recorded state
SPECIES = ("x_HI", "x_HII", "x_HM", "x_H2", "x_H2II", "x_e", "x_HeI", "x_HeII", "x_HeIII")
COLUMNS = ("row", "t_s", "z", "nH", "T_target", "T_pre", "T", "x_HI", "x_HII", "x_HM", "x_H2", "x_H2II",
           "x_e", "x_HeI", "x_HeII", "x_HeIII", "e_code", "tcool_on_code", "tcool_off_code",
           "S", "D", "k27_code", "k28_code")


# ------------------------------------------------------------------ inputs and tables

def m12_fixture(name, archive=M12_ARCHIVE):
    """One M12 case's density and temperature paths from the archive, checked against the
    exponential ramp of experiments/m12/cooling.py (n = 3 exp(q t) over the ramp, 300 held)."""
    import hashlib
    with open(archive, "rb") as f:
        raw = f.read()
    if hashlib.sha256(raw).hexdigest() != M12_SHA256:
        raise ValueError("the M12 archive is not the one the run sheet names")
    hist = json.loads(gzip.decompress(raw))["case_histories"][name]
    ramp = FIXTURES[name]
    t = np.array([s["t_myr"] for s in hist], float)
    n = np.array([s["n_H_cm3"] for s in hist], float)
    q = math.log(N_END / N_START) / ramp
    want = np.where(t >= ramp, N_END, N_START * np.exp(q * np.minimum(t, ramp)))
    if not np.allclose(n, want, rtol=1e-9) or abs(t[-1] - ramp - HOLD_MYR) > 1e-9:
        raise ValueError(f"M12's {name} path is not the ramp its source defines")
    return {"t_myr": t, "T_K": np.array([s["T_K"] for s in hist], float), "ramp_myr": ramp}


def mean_rows(history, bg=h2.Background(), sub=1, rates=False, prescribed=False):
    """The mean history's table, z = 200 to 30 in the frozen segments, each step split `sub`
    times; the judged redshifts are the segments' ends. Rows: (t_end_s, nH, z, T or -1, k27,
    k28). Times from the background's expansion rate, integrated per step."""
    rows, judged, t = [], {}, 0.0
    for z0, z1, n in SEGMENTS:
        lz = np.linspace(math.log1p(z0), math.log1p(z1), n * sub + 1)
        for a, b in zip(lz[:-1], lz[1:]):
            s = np.linspace(a, b, 9)                       # Simpson in ln(1 + z)
            f = 1.0 / bg.hubble_s(np.expm1(s))
            t += abs((s[1] - s[0]) / 3.0 * (f[0] + 4 * f[1:-1:2].sum() + 2 * f[2:-1:2].sum() + f[-1]))
            z = float(np.expm1(b))
            T = history.at(z)[1] if prescribed else -1.0
            rows.append((t, float(bg.n_H(z)), z, T, *cmb_rates(z, rates)))
        judged[z1] = len(rows)                             # output row index (row 0 = start)
    return rows, judged


def cmb_rates(z, on):
    """k27 = H4 and k28 = H9 (LTE) of Galli & Palla 1998 at T_r = 2.7255 (1 + z), in s^-1."""
    if not on:
        return 0.0, 0.0
    Tr = 2.7255 * (1.0 + z)
    return float(h2.k4(Tr)), float(h2.k9(Tr, "LTE"))


def compression_rows(name, sub=1, rates=False, prescribed=False, archive=M12_ARCHIVE):
    """One frozen compression at the fixed bath z = 30: n_H on M12's ramp, in steps of
    0.01 Myr / sub; with T prescribed, M12's temperature path interpolated in time. Judged rows:
    the end of the ramp, 1 Myr after it and the end of the hold."""
    fx = m12_fixture(name, archive)
    ramp = fx["ramp_myr"]
    n_steps = int(round((ramp + HOLD_MYR) / STEP_MYR)) * sub
    q = math.log(N_END / N_START) / ramp
    k27, k28 = cmb_rates(Z_FIXTURE, rates)
    rows = []
    for i in range(1, n_steps + 1):
        tm = i * (ramp + HOLD_MYR) / n_steps
        n = N_END if tm >= ramp - 1e-12 else N_START * math.exp(q * tm)
        T = float(np.interp(tm, fx["t_myr"], fx["T_K"])) if prescribed else -1.0
        rows.append((tm * MYR, n, Z_FIXTURE, T, k27, k28))
    per = n_steps / (ramp + HOLD_MYR)
    judged = {"ramp_end": int(round(ramp * per)), "ramp_plus_1": int(round((ramp + 1) * per)),
              "hold_end": n_steps}
    return rows, judged


def params_text(init, grackle=None, rate_check=False, rate_conversion=True):
    g = dict(GRACKLE, **(grackle or {}))
    lines = [f"grackle.{k} {v}" for k, v in g.items()]
    lines += [f"units.{k} {v!r}" for k, v in UNITS.items()]
    lines += [f"init.{k} {float(init[k])!r}" for k in ("nH", "T", "z", "x_HII", "x_HM", "x_H2", "x_H2II")]
    lines += [f"init.{k} {float(init[k])!r}" for k in ("x_HeII", "x_HeIII") if k in init]
    lines += [f"driver.gamma_work {GAMMA!r}", f"driver.rate_conversion {int(rate_conversion)}",
              f"driver.rate_check {int(rate_check)}"]
    return "\n".join(lines) + "\n"


def table_text(rows):
    return "".join(" ".join(repr(float(x)) for x in r) + "\n" for r in rows)


def mean_start(history, seed, bg=h2.Background()):
    xe, T = history.at(200.0)
    return {"nH": float(bg.n_H(200.0)), "T": T, "z": 200.0, "x_HII": xe, "x_HM": 0.0,
            "x_H2": seed, "x_H2II": 0.0}


def compression_start(mean_out):
    """An arm's start: the species fractions its own mean-history run reached at z = 30,
    helium ions included, set to the imposed n_H = 3 and T = 300 K with no chemical step across
    the jump. The inherited state is audited first (hydrogen, helium and charge balance); a
    state that fails raises (Dots' 19:00 UTC review of 182edc8, item 4)."""
    a = audit(mean_out, -1)
    if not a["ok"]:
        raise ValueError(f"the inherited state at z = 30 does not balance: {a}")
    last = {k: float(mean_out[k][-1]) for k in SPECIES}
    return {"nH": N_START, "T": T_START, "z": Z_FIXTURE, "x_HII": last["x_HII"],
            "x_HM": last["x_HM"], "x_H2": last["x_H2"], "x_H2II": last["x_H2II"],
            "x_HeII": last["x_HeII"], "x_HeIII": last["x_HeIII"]}


def audit(out, i):
    """Hydrogen nuclei, helium nuclei and charge of row i, as relative residuals: x_HI + x_HII
    + x_HM + 2 x_H2 + 2 x_H2II = 1; x_HeI + x_HeII + x_HeIII = (1 - X) / (4 X); x_e = x_HII -
    x_HM + x_H2II + x_HeII + 2 x_HeIII (the driver's bookkeeping: x_H2 and x_H2II are molecules,
    x_He* atoms, per H nucleus)."""
    v = {k: float(out[k][i]) for k in SPECIES}
    h = v["x_HI"] + v["x_HII"] + v["x_HM"] + 2 * v["x_H2"] + 2 * v["x_H2II"] - 1.0
    he = (v["x_HeI"] + v["x_HeII"] + v["x_HeIII"]) / ((1 - X) / (4 * X)) - 1.0
    q = v["x_HII"] - v["x_HM"] + v["x_H2II"] + v["x_HeII"] + 2 * v["x_HeIII"]
    charge = (q - v["x_e"]) / max(abs(v["x_e"]), abs(v["x_HII"]), 1e-30)
    r = {"hydrogen": h, "helium": he, "charge": charge}
    r["ok"] = all(math.isfinite(x) and abs(x) <= AUDIT_RTOL for x in r.values())
    r["charge_absolute"] = q - v["x_e"]          # kept for weakly ionized states (per H nucleus)
    return r


# ------------------------------------------------------------------ the driver's output

def parse_output(path):
    with open(path) as f:
        head = f.readline().split()
        if tuple(head) != COLUMNS:
            raise ValueError(f"{path}: unexpected header {head}")
        rows = [[float(x) for x in line.split()] for line in f if line.strip()]
    if not rows:
        raise ValueError(f"{path}: no rows")
    a = np.array(rows)
    if a.shape[1] != len(COLUMNS):
        raise ValueError(f"{path}: rows of {a.shape[1]} columns")
    return {c: a[:, i] for i, c in enumerate(COLUMNS)}


def check_grid(out, rows, init):
    """The output's rows are the table's: one row per table row after the start, each with
    the table's time, n_H, z and target T, and the start with the start state's. Raises: a
    mismatch is a driver fault, not a finding (Dots' 19:00 UTC review of 182edc8, item 3)."""
    n = len(rows)
    if len(out["t_s"]) != n + 1 or not np.array_equal(out["row"], np.arange(n + 1)):
        raise ValueError(f"{len(out['t_s'])} output rows for a table of {n}")
    want = np.array([(0.0, init["nH"], init["z"], init["T"])] + [r[:4] for r in rows], float)
    for k, c in enumerate(("t_s", "nH", "z", "T_target")):
        if not np.allclose(out[c], want[:, k], rtol=GRID_RTOL, atol=0.0):
            raise ValueError(f"the output's {c} is not the table's")


def invalid_values(out, rate_check=False):
    """The reasons an output cannot be judged: a value that is not finite, a nonpositive T or
    energy, a negative species, a prescribed temperature that was not imposed before the solve,
    or a state whose hydrogen, helium or charge does not balance. Checked before any label or
    comparison; an output with any is unresolved, never labelled."""
    bad = []
    cols = [c for c in COLUMNS if rate_check or c not in ("S", "D")]
    for c in cols:
        if not np.all(np.isfinite(out[c])):
            bad.append(f"{c} not finite")
    if bad:
        return bad
    for c in ("T", "T_pre", "e_code", "nH"):
        if not np.all(out[c] > 0):
            bad.append(f"{c} not positive")
    for c in SPECIES:
        if not np.all(out[c] >= 0):
            bad.append(f"{c} negative")
    pre = out["T_target"] > 0
    if np.any(np.abs(out["T_pre"][pre] / out["T_target"][pre] - 1) > GRID_RTOL * 10):
        bad.append("a prescribed temperature was not imposed before the solve")
    for i in range(len(out["t_s"])):
        a = audit(out, i)
        if not a["ok"]:
            bad.append(f"row {i} does not balance: {a}")
            break
    return bad


def parameter_listing(text):
    """The "Grackle run-time parameters:" listing Grackle prints at initialization
    (initialize_chemistry_data.c:367-368, show_parameters: "%-33s = value"), as a dict."""
    lines = text.splitlines()
    try:
        i = next(k for k, l in enumerate(lines) if l.strip() == "Grackle run-time parameters:")
    except StopIteration:
        raise ValueError("no Grackle parameter listing")
    out = {}
    for l in lines[i + 1:]:
        m = re.match(r"^(\w+)\s+= (.*)$", l)
        if not m:
            break
        if m.group(1) in out:
            raise ValueError(f"{m.group(1)} listed twice")
        out[m.group(1)] = m.group(2).strip()
    if not out:
        raise ValueError("an empty Grackle parameter listing")
    return out


def no_table_read(stdout_text, listing):
    """No Cloudy table opened: no data file set, UV background and metal cooling off, and none
    of Grackle's own table-reading messages printed (initialize_cloudy_data.c:63, 223-300)."""
    bad = [l for l in stdout_text.splitlines() if "Cloudy" in l or l.startswith("Reading")]
    ok = (listing.get("grackle_data_file") in ("(null)", "") and listing.get("UVbackground") == "0"
          and listing.get("metal_cooling") == "0" and not bad)
    return {"verdict": ok, "messages": bad[:5],
            "data_file": listing.get("grackle_data_file")}


def same_parameters(driver_listing, enzo_listing):
    """The driver's Grackle parameters equal those Grackle printed on Enzo's root."""
    keys = sorted(set(driver_listing) | set(enzo_listing))
    diff = {k: (driver_listing.get(k), enzo_listing.get(k)) for k in keys
            if driver_listing.get(k) != enzo_listing.get(k)}
    return {"verdict": not diff and bool(keys), "differs": diff,
            "HydrogenFractionByMass": driver_listing.get("HydrogenFractionByMass")}


def h2_line_cooling(out):
    """Per row: L_H2 = e (1/t_off - 1/t_on) per unit mass (erg g^-1 s^-1), from Grackle's signed
    cooling times with ih2co on and off on the identical state, t_H2 = e / L_H2 (s), and
    whether it is resolved (L > 0 and L >= 1e-8 of the larger |e/t|; a zero or non-finite e or
    time is unresolved before any subtraction)."""
    e = out["e_code"] * VELOCITY_UNITS ** 2
    ton = out["tcool_on_code"] * UNITS["time"]
    toff = out["tcool_off_code"] * UNITS["time"]
    with np.errstate(divide="ignore", invalid="ignore"):
        good = np.isfinite(e) & np.isfinite(ton) & np.isfinite(toff) & (e != 0) & (ton != 0) & (toff != 0)
        L = np.where(good, e * (1.0 / toff - 1.0 / ton), np.nan)
        scale = np.where(good, np.maximum(np.abs(e / ton), np.abs(e / toff)), np.nan)
        resolved = good & (L > 0) & (L >= RESOLVED_FRACTION * scale)
        t_h2 = np.where(resolved, e / L, np.nan)
    return {"L": L, "t_h2": t_h2, "resolved": resolved}


# ------------------------------------------------------------------ labels

def labels(out, start, end, prescribed=False):
    """The labels of one compression over rows start..end: initial occupancy, a downward entry
    to T <= 400 K after having been above it, an upward entry to x_H2 >= 1e-4 from below, and
    the endpoint label (cooled: both at the end of the hold). A prescribed run carries only the
    x_H2 labels (its temperature is imposed, so no cooled label is awarded). A non-finite T or
    x_H2 raises: invalid values are rejected before any label."""
    T, x = out["T"][start:end + 1], out["x_H2"][start:end + 1]
    if not (np.all(np.isfinite(T)) and np.all(np.isfinite(x))):
        raise ValueError("a label on non-finite values")
    x_entry = bool(np.any((x[:-1] < X_CUT) & (x[1:] >= X_CUT)))
    if prescribed:
        return {"start_molecular": bool(x[0] >= X_CUT), "x_entry": x_entry}
    above = False
    t_entry = False
    for v in T:
        if v > T_CUT:
            above = True
        elif above:
            t_entry = True
    return {"start_cold": bool(T[0] <= T_CUT), "start_molecular": bool(x[0] >= X_CUT),
            "T_entry": t_entry, "x_entry": x_entry,
            "cooled": bool(T[-1] <= T_CUT and x[-1] >= X_CUT)}


def judged_values(out, judged, camb_xe):
    """At each judged point: x_H2, T (and the T imposed before the solve), x_e beside CAMB's,
    Grackle's raw signed cooling times with ih2co 1 and 0 (s), L_H2 and t_H2 with the resolved
    flag (the run sheet's "Recorded at each judged point", Dots' 19:00 UTC review, item 3)."""
    c = h2_line_cooling(out)
    tu = UNITS["time"]
    return {k: {"x_H2": float(out["x_H2"][i]), "T": float(out["T"][i]), "T_pre": float(out["T_pre"][i]),
                "x_e": float(out["x_e"][i]), "x_e_camb": float(camb_xe[k]),
                "tcool_on_s": float(out["tcool_on_code"][i] * tu),
                "tcool_off_s": float(out["tcool_off_code"][i] * tu),
                "L_H2": float(c["L"][i]), "t_H2": float(c["t_h2"][i]), "resolved": bool(c["resolved"][i])}
            for k, i in judged.items()}


def judged_item(out, judged, camb_xe, prescribed):
    """One run's judged record: invalid (with its reasons, no values and no labels), or its
    values and labels. A prescribed compression carries only the x_H2 labels; a mean history
    none."""
    bad = invalid_values(out)
    if bad:
        return {"invalid": bad, "values": None, "labels": None}
    item = {"invalid": [], "values": judged_values(out, judged, camb_xe), "labels": None}
    if "hold_end" in judged:
        item["labels"] = labels(out, 0, judged["hold_end"], prescribed=prescribed)
    return item


NUMERIC_CONVERGED = ("x_H2", "T", "T_pre", "x_e", "x_e_camb", "tcool_on_s", "tcool_off_s")
RESOLVED_ONLY = ("L_H2", "t_H2")    # numeric only where resolved at all three steps, else the flag


def converged(results):
    """results: three judged records (base, half, quarter step). Converged if every recorded
    value at every judged point changes by strictly less than 0.1% between the half and the
    quarter step (a change of exactly 0.1% does not pass), every resolved flag and every label
    is the same at all three, and no output is invalid. The fields compared numerically are
    NUMERIC_CONVERGED, always, and RESOLVED_ONLY (L_H2, t_H2) where resolved at all three steps;
    an unresolved L_H2 or t_H2 is undefined, so only its flag is compared (Dots' 20:16 UTC
    review, item 3)."""
    if any(r.get("invalid") or r.get("values") is None for r in results):
        return False
    base, half, quarter = results
    for k in quarter["values"]:
        if len({r["values"][k]["resolved"] for r in results}) != 1:
            return False
        fields = NUMERIC_CONVERGED + (RESOLVED_ONLY if quarter["values"][k]["resolved"] else ())
        for q in fields:
            a, b = half["values"][k][q], quarter["values"][k][q]
            if not (math.isfinite(a) and math.isfinite(b)) or not abs(a - b) < CONVERGED_RTOL * abs(b):
                return False
    return len({json.dumps(r.get("labels"), sort_keys=True) for r in results}) == 1


# ------------------------------------------------------------------ the approved rule

def compare(arms):
    """The approved decision rule on one history and treatment, at one step size. arms:
    {(seed, rates): {"values", "labels", "converged", "invalid"}}. Rates are compared at fixed
    seed, seeds at fixed rates. Material if the larger to smaller ratio of x_H2 or of t_H2 is
    strictly above 1.5 at any judged point, or the cooled status or either entry changes;
    unresolved if an output was invalid, a value is undefined (zero, non-finite or not
    resolved) or a run did not converge. Never a negative finding from an unresolved value.
    Every ratio is recorded, material or not."""
    groups = [[(s, r) for r in (False, True)] for s in SEEDS] + \
             [[(s, r) for s in SEEDS] for r in (False, True)]
    found, ratios = [], []
    for g in groups:
        arm = [arms[k] for k in g]
        what = "rates at seed %g" % g[0][0] if g[0][0] == g[1][0] else "seeds with rates %s" % ("on" if g[0][1] else "off")
        if any(a.get("invalid") or a.get("values") is None for a in arm):
            found.append({"comparison": what, "result": "unresolved", "why": "an output was invalid"})
            continue
        if not all(a["converged"] for a in arm):
            found.append({"comparison": what, "result": "unresolved", "why": "a run did not converge"})
            continue
        for k in arm[0]["values"]:
            for q in ("x_H2", "t_H2"):
                v = [a["values"][k][q] for a in arm]
                ok = all(math.isfinite(x) and x > 0 for x in v) and \
                    (q != "t_H2" or all(a["values"][k]["resolved"] for a in arm))
                if not ok:
                    found.append({"comparison": what, "point": k, "quantity": q, "result": "unresolved"})
                    continue
                ratio = max(v) / min(v)
                ratios.append({"comparison": what, "point": k, "quantity": q, "ratio": ratio})
                if ratio > RATIO:
                    found.append({"comparison": what, "point": k, "quantity": q, "result": "material",
                                  "ratio": ratio})
        if all(a.get("labels") for a in arm):
            for lab in ("cooled", "T_entry", "x_entry"):
                if all(lab in a["labels"] for a in arm) and len({a["labels"][lab] for a in arm}) > 1:
                    found.append({"comparison": what, "label": lab, "result": "material"})
    material = [f for f in found if f["result"] == "material"]
    unresolved = [f for f in found if f["result"] == "unresolved"]
    return {"material": material, "unresolved": unresolved, "ratios": ratios,
            "to_peter": bool(material or unresolved)}


def _finding_keys(c):
    return sorted((f["comparison"], f.get("point", ""), f.get("quantity", f.get("label", "")))
                  for f in c["material"])


def decide(steps):
    """The decision on one history and treatment from its arms at the three step sizes
    ({(seed, rates): [base, half, quarter]} with "converged"): the rule applied to the finest
    (quarter-step) values, every step size's comparison recorded beside it, and unresolved if
    the material findings differ between the half and the quarter step (the verdict is then
    sensitive to refinement around the threshold)."""
    by_step = {}
    for i, sub in enumerate(SUBS):
        by_step[sub] = compare({k: dict(v["steps"][i], converged=v["converged"]) for k, v in steps.items()})
    d = dict(by_step[SUBS[-1]])
    if _finding_keys(by_step[SUBS[-2]]) != _finding_keys(by_step[SUBS[-1]]):
        d["unresolved"] = d["unresolved"] + [{"result": "unresolved",
                                              "why": "the material findings change between the half and quarter step",
                                              "half": _finding_keys(by_step[SUBS[-2]]),
                                              "quarter": _finding_keys(by_step[SUBS[-1]])}]
        d["to_peter"] = True
    return {"decision": d, "by_step": {str(k): v for k, v in by_step.items()}}


# ------------------------------------------------------------------ the known-answer controls

def _finite(*arrays):
    return all(np.all(np.isfinite(np.asarray(a, float))) for a in arrays)


def control_k27(on, off, form, k27):
    """(a), on the three step sizes of each run: H-(t)/H-(0) = exp(-k27 t) to 1% at every tenth
    of the time (`on`), agreeing to 1% across the step sizes; the k27 = 0 runs (`off`) keep H-
    within 1e-4 (other losses); the no-H- bath (`form`) forms, at its largest, under 1e-3 of the
    smallest final H- of the k27 runs (late formation), and its electrons stay at or above the
    largest electron abundance any k27 run reaches (the witness that the bath forms at least as
    fast). Every input must be finite. A failed bound makes the control inconclusive (Dots'
    19:00 UTC review of 182edc8, item 2)."""
    runs = [*on, *off, *form]
    if not all(_finite(o["t_s"], o["x_HM"], o["x_e"]) for o in runs) or \
            not all(o["x_HM"][0] > 0 for o in (*on, *off)):
        return {"verdict": False, "why": "a control input is not finite or H- starts at zero"}
    decay = []
    for o in on:
        m = len(o["t_s"]) - 1
        idx = [i * m // 10 for i in range(1, 11)]
        decay.append(np.array([o["x_HM"][i] / o["x_HM"][0] for i in idx]))
        want = np.exp(-k27 * np.array([o["t_s"][i] for i in idx]))
        if not np.all(np.abs(decay[-1] / want - 1) <= 0.01):
            return {"verdict": False, "why": "H- does not decay as exp(-k27 t)"}
    if not all(np.all(np.abs(d / decay[0] - 1) <= 0.01) for d in decay[1:]):
        return {"verdict": False, "why": "the step sizes disagree"}
    other = max(float(np.max(np.abs(o["x_HM"] / o["x_HM"][0] - 1))) for o in off)
    final_min = min(float(o["x_HM"][-1]) for o in on)
    formed = max(float(np.max(o["x_HM"])) for o in form) / final_min
    e_on = max(float(np.max(o["x_e"])) for o in on)
    e_form = min(float(np.min(o["x_e"])) for o in form)
    witness = bool(e_form >= e_on * (1 - 1e-12))
    rec = {"other_losses": other, "late_formation": formed, "electron_witness": witness,
           "x_e_on_max": e_on, "x_e_form_min": e_form, "final_HM_min": final_min}
    if other > 1e-4 or formed >= 1e-3 or not witness:
        return {"verdict": None, "why": "inconclusive: a nuisance channel is not bounded", **rec}
    return {"verdict": True, "why": "H- decays as exp(-k27 t), other channels bounded", **rec}


def k28_arm(zero, planted, k28_code, drift_floor=1e-20):
    """One grid of (b): S and D (code units) from Grackle's own tables at the start (the
    driver's rate check, row 0 of the k28 = 0 run). The zero arm's final H2+ per H nucleus must
    equal S / D / (2 n_H), and each planted arm's S / (D + k28) / (2 n_H) with k28 = factor x D,
    to 1%; the k28 the driver applied (its k28_code column) must be the planted one to 1e-6;
    every other species moves by at most 1e-8 of itself or the floor (per H nucleus);
    every value used is finite and positive. The applied k28 is the driver's own record of the
    rate it held over the step (column k28_code), not inferred from D. A failure is named:
    "input" (unusable inputs), "wiring" (the applied k28 is not the judged one) or "response"
    (H2+ is not S/(D + k28)/(2 n_H)). `planted` maps the factor (1, 2) to its run;
    `k28_code` maps it to the k28 the arm is judged against, in code units."""
    S, D, nH = float(zero["S"][0]), float(zero["D"][0]), float(zero["nH"][0])
    if not (math.isfinite(S) and math.isfinite(D) and S > 0 and D > 0 and nH > 0):
        return {"verdict": False, "failure": "input", "why": "no source or sink recorded"}
    got = {}
    for f, out in ((0, zero), *planted.items()):
        k = 0.0 if f == 0 else k28_code[f]
        h = float(out["x_H2II"][-1])
        if not (math.isfinite(h) and h > 0):
            return {"verdict": False, "failure": "input", "why": f"H2+ at factor {f} is not finite and positive"}
        if f == 0 and not h > 1e3 * drift_floor:
            return {"verdict": False, "failure": "input", "why": "H2+ is at the floor"}
        want = S / (D + k) / (2.0 * nH)
        applied = np.asarray(out["k28_code"][1:], float)
        used = float(applied[-1]) if len(applied) else float("nan")
        got[f] = {"x_H2II": h, "expected": want, "k28_applied_code": used, "k28_judged_code": k}
        if not (len(applied) and np.all(np.isfinite(applied)) and np.all(applied == applied[0])):
            return {"verdict": False, "failure": "input", "why": f"the applied k28 at factor {f} is not one finite value",
                    "arms": got}
        for c in ("x_HI", "x_HII", "x_HM", "x_H2", "x_e"):
            a, b = float(out[c][0]), float(out[c][-1])
            if not (math.isfinite(a) and math.isfinite(b)) or abs(b - a) > max(1e-8 * abs(a), drift_floor):
                return {"verdict": False, "failure": "input", "why": f"{c} drifted in the step", "arms": got}
        if abs(used - k) > 1e-6 * max(k, D):
            return {"verdict": False, "failure": "wiring", "why": f"the driver applied k28 = {used:.4g}, "
                    f"not {k:.4g}", "arms": got}
        if abs(h / want - 1) > 0.01:
            return {"verdict": False, "failure": "response", "why": f"H2+ at factor {f} is {h:.4g}, not "
                    f"S/(D + k28)/(2 n_H) = {want:.4g}", "arms": got}
    return {"verdict": True, "why": "H2+ is S/(D + k28)/(2 n_H) at k28 = 0, D and 2D", "arms": got,
            "S_code": S, "D_code": D}


def control_k28(grids, negatives):
    """(b) on every step size, and its negative controls run and rejected: `grids` is a list of
    (zero, planted) runs, one per step size, each judged by k28_arm against the planted
    k28 = factor x D; the final planted H2+ must agree to 1% across the step sizes. `negatives`
    maps a name ("ignored": k28 left at zero in the table; "unconverted": k28 given in s^-1
    without the time_units conversion) to its (zero, planted) runs, judged against the planted
    values the arm assumed; each must fail on k28's wiring or response, not on unusable inputs.
    A negative that passes, or fails for another reason, means the control cannot tell, and
    fails it."""
    arms = []
    for zero, planted in grids:
        D = float(zero["D"][0])
        arms.append(k28_arm(zero, planted, {f: f * D for f in planted}))
    if not all(a["verdict"] is True for a in arms):
        return {"verdict": False, "why": "a grid failed: " + "; ".join(a["why"] for a in arms
                                                                      if a["verdict"] is not True),
                "grids": arms}
    last = [{f: g[1][f]["x_H2II"][-1] for f in g[1]} for g in grids]
    if not all(abs(l[f] / last[0][f] - 1) <= 0.01 for l in last[1:] for f in l):
        return {"verdict": False, "why": "the step sizes disagree", "grids": arms}
    neg = {}
    for name, (zero, planted) in negatives.items():
        D = float(zero["D"][0])
        neg[name] = k28_arm(zero, planted, {f: f * D for f in planted})
    passed = [n for n, r in neg.items() if r.get("failure") not in ("wiring", "response")]
    if passed or set(neg) != {"ignored", "unconverted"}:
        return {"verdict": False, "why": "a negative control was not rejected on k28's wiring or response: "
                + ", ".join(passed or ["missing"]), "grids": arms, "negatives": neg}
    return {"verdict": True, "why": "H2+ follows S/(D + k28) on every step size; both negatives rejected",
            "grids": arms, "negatives": {n: r["why"] for n, r in neg.items()},
            "physical_estimate_k28_over_D": None}


def control_work(outs, grackle_T):
    """(c1), on each step size: with radiative cooling off, e follows e0 (n/n0)^(2/3) to 1e-12
    at every row, a known answer for the driver's work term. (c2): at every row the recorded T
    equals Grackle's calculate_temperature of the state rebuilt from the recorded columns alone
    (the driver's --temperature mode, `grackle_T`, one array per output) to 1e-10, a
    consistency check of the recorded composition and Grackle's equation of state, not a known
    answer. Both are required."""
    c1, c2 = [], []
    for out, Tg in zip(outs, grackle_T):
        want = out["e_code"][0] * (out["nH"] / out["nH"][0]) ** (GAMMA - 1)
        c1.append(bool(_finite(out["e_code"], want) and np.all(np.abs(out["e_code"] / want - 1) <= 1e-12)))
        Tg = np.asarray(Tg, float)
        c2.append(bool(len(Tg) == len(out["T"]) and _finite(Tg, out["T"])
                       and np.all(np.abs(out["T"] / Tg - 1) <= C2_RTOL)))
    ok = bool(outs) and len(outs) == len(grackle_T) and all(c1) and all(c2)
    return {"verdict": ok, "work_exact": c1, "eos_consistency": c2,
            "why": "the work term is exact and T is Grackle's of the recorded state" if ok else
            "the energy left the adiabat or T is not Grackle's of the recorded state"}


# ------------------------------------------------------------------ the table-free cooling check

def grackle_check(cool, nocool, logs, enzo_listing, judged):
    """Grackle's table-free cooling check (Request 4, decision 1), on the coupled baseline
    compression in the run's setting at seed 1 with the rates off: `cool` its three step sizes,
    `nocool` the same at the finest step with radiative cooling off, `logs` {run name: (driver
    log text, its parameter listing)} for every one of these runs. Every output is valid and
    its cooling samples over the hold are finite and nonzero; H2 forms under the compression
    (x_H2 at the end of the hold at least ten times its start); the hold's measured radiative
    energy change matches the trapezoid of e/t_cool to 5% and is a loss of at least 1% of e,
    converged to 1% between the half and quarter step (both signed integrals recorded); H2
    line cooling is resolved at the end of the ramp; the run without cooling ends at least 10%
    hotter; no run read a table; and every run's parameters equal those Grackle printed on
    Enzo's root, the no-cooling run's apart from with_radiative_cooling."""
    r = {}
    c = cool[-1]
    r["valid_outputs"] = not any(invalid_values(o) for o in (*cool, nocool))
    integrals, finite = {}, True
    for name, o in zip(("half", "quarter"), cool[1:]):
        s, e_ = judged_index(o, "ramp_end"), len(o["e_code"]) - 1
        e, tc = o["e_code"], o["tcool_on_code"]
        if not (_finite(e[s:], tc[s:]) and np.all(tc[s:] != 0) and np.all(e[s:] > 0)):
            finite = False
            continue
        dt = np.diff(o["t_s"]) / UNITS["time"]
        pred = float(np.sum(0.5 * (e[s:e_] / tc[s:e_] + e[s + 1:e_ + 1] / tc[s + 1:e_ + 1]) * dt[s:e_]))
        integrals[name] = {"measured_code": float(e[e_] - e[s]), "predicted_code": pred,
                           "e_start_code": float(e[s])}
    r["finite_cooling_samples"] = finite
    if finite:
        m2, m4 = integrals["half"]["measured_code"], integrals["quarter"]["measured_code"]
        p4, e2 = integrals["quarter"]["predicted_code"], integrals["half"]["e_start_code"]
        r["energy_budget"] = bool(abs(m4 - p4) <= 0.05 * abs(p4) and m4 < 0 and abs(m4) >= 0.01 * e2
                                  and abs(m4 - m2) <= 0.01 * abs(m4))
    else:
        r["energy_budget"] = False
    r["h2_forms"] = bool(c["x_H2"][judged["hold_end"]] >= 10 * c["x_H2"][0])
    r["h2_line_cooling"] = bool(h2_line_cooling(c)["resolved"][judged["ramp_end"]])
    r["cooling_matters"] = bool(nocool["T"][-1] >= 1.1 * c["T"][-1])
    tables = {n: no_table_read(t, L) for n, (t, L) in logs.items()}
    r["no_table"] = bool(logs) and all(v["verdict"] for v in tables.values())
    same = {}
    for n, (_, L) in logs.items():
        if n == "nocool":
            want = dict(enzo_listing, with_radiative_cooling="0")
            same[n] = same_parameters(L, want)["verdict"] and enzo_listing.get("with_radiative_cooling") == "1"
        else:
            same[n] = same_parameters(L, enzo_listing)["verdict"]
    r["same_parameters_as_enzo"] = "nocool" in logs and len(logs) >= len(cool) + 1 and all(same.values())
    ok = all(r.values())
    return {"verdict": ok, "why": "the table-free check passed" if ok else
            "failed: " + ", ".join(k for k, v in r.items() if not v), **r,
            "integrals": integrals, "tables": tables, "parameters": same}


def judged_index(out, key):
    """The judged rows of a compression, from its own step count (base, half or quarter)."""
    n = len(out["t_s"]) - 1
    total = out["t_s"][-1] / MYR
    ramp = total - HOLD_MYR
    per = n / total
    return {"ramp_end": int(round(ramp * per)), "ramp_plus_1": int(round((ramp + 1) * per)),
            "hold_end": n}[key]


# ------------------------------------------------------------------ running on yixin

SUBS = (1, 2, 4)
RUN_TIMEOUT_S = 600


def run_driver(name, workdir, init, rows, execute, binary, grackle=None, rate_check=False,
               rate_conversion=True):
    """One driver run in its own directory: the parameters and the table written, the binary
    run, its output parsed and its rows checked against the table. Returns (output, stdout
    text, listing) or raises on any failure."""
    d = os.path.join(workdir, name)
    os.makedirs(d)
    with open(os.path.join(d, "params.txt"), "w") as f:
        f.write(params_text(init, grackle, rate_check, rate_conversion))
    with open(os.path.join(d, "table.txt"), "w") as f:
        f.write(table_text(rows))
    log = os.path.join(d, "driver.log")
    r = execute([binary, os.path.join(d, "params.txt"), os.path.join(d, "table.txt"),
                 os.path.join(d, "out.txt")], d, log, RUN_TIMEOUT_S)
    if r.get("returncode") != 0 or r.get("timed_out"):
        raise RuntimeError(f"{name}: the driver failed ({r.get('returncode')})")
    with open(log, errors="replace") as f:
        text = f.read()
    out = parse_output(os.path.join(d, "out.txt"))
    check_grid(out, rows, init)
    return out, text, parameter_listing(text)


def recompute_T(name, workdir, execute, binary):
    """Check c2's input: Grackle's temperature of each recorded row of run `name`, rebuilt from
    the recorded columns alone by the driver's --temperature mode."""
    d = os.path.join(workdir, name)
    res = os.path.join(d, "temperature.txt")
    r = execute([binary, os.path.join(d, "params.txt"), "--temperature", os.path.join(d, "out.txt"), res],
                d, os.path.join(d, "temperature.log"), RUN_TIMEOUT_S)
    if r.get("returncode") != 0 or r.get("timed_out"):
        raise RuntimeError(f"{name}: the temperature recheck failed ({r.get('returncode')})")
    with open(res) as f:
        rows = [l.split() for l in f if l.strip()]
    if [int(x[0]) for x in rows] != list(range(len(rows))):
        raise ValueError(f"{name}: the temperature recheck's rows are out of order")
    return np.array([float(x[1]) for x in rows])


def require_parameters(name, listing, enzo, allowed=None):
    """A step-0 run's Grackle parameters must be the run's (those Grackle printed on Enzo's
    root), apart from the `allowed` differences a control declares; else step 0 stops."""
    want = dict(enzo, **(allowed or {}))
    r = same_parameters(listing, want)
    if not r["verdict"]:
        raise ValueError(f"{name}: the driver's Grackle parameters differ from the run's: {r['differs']}")


def control_runs(workdir, execute, binary, enzo, bg=h2.Background()):
    """The three known-answer controls, at the base, half and quarter step, with (b)'s negative
    controls run; before any comparison. Each run's parameters are checked against the run's."""
    z = 200.0
    nH = float(bg.n_H(z))
    k27, _ = cmb_rates(z, True)
    base = {"nH": nH, "T": 550.0, "z": z, "x_HM": 1e-8, "x_HII": 1.0001e-8, "x_H2": 0.0, "x_H2II": 0.0}

    def go(name, init, rows, **kw):
        out, _, listing = run_driver(name, workdir, init, rows, execute, binary, **kw)
        bad = invalid_values(out, kw.get("rate_check", False))
        if bad:                         # a control's state is audited as the arms' are
            raise ValueError(f"{name}: an invalid control output: {bad}")
        allowed = {"with_radiative_cooling": "0"} if (kw.get("grackle") or {}).get("with_radiative_cooling") == "0" else None
        require_parameters(name, listing, enzo, allowed)
        return out

    def held(n, k, span):
        return [(span * i / n, nH, z, 550.0, k, 0.0) for i in range(1, n + 1)]
    span = 3.0 / k27
    form0 = dict(base, x_HM=0.0, x_HII=1e-8 + 1e-12)
    on = [go(f"k27-on-{s}", base, held(1000 * s, k27, span)) for s in SUBS]
    off = [go(f"k27-off-{s}", base, held(1000 * s, 0.0, span)) for s in SUBS]
    form = [go(f"k27-formation-{s}", form0, held(1000 * s, 0.0, span)) for s in SUBS]
    rec = {"k27": control_k27(on, off, form, k27)}

    b = dict(base, x_HM=0.0, x_HII=1e-4, x_H2=1e-6)

    def step(n, k):
        return [(1e-6 * i / n, nH, z, 550.0, 0.0, k) for i in range(1, n + 1)]
    grids, D_s = [], None
    for sub in SUBS:
        zero = go(f"k28-0-{sub}", b, step(sub, 0.0), rate_check=True)
        D_s = float(zero["D"][0]) / UNITS["time"]
        planted = {f: go(f"k28-{f}D-{sub}", b, step(sub, f * D_s), rate_check=True) for f in (1, 2)}
        grids.append((zero, planted))
    zero = grids[0][0]
    D_s = float(zero["D"][0]) / UNITS["time"]
    negatives = {
        "ignored": (zero, {f: go(f"k28-ignored-{f}D", b, step(1, 0.0), rate_check=True) for f in (1, 2)}),
        "unconverted": (zero, {f: go(f"k28-unconverted-{f}D", b, step(1, f * D_s), rate_check=True,
                                     rate_conversion=False) for f in (1, 2)})}
    rec["k28"] = control_k28(grids, negatives)
    rec["k28"]["physical_estimate_k28_over_D"] = cmb_rates(z, True)[1] / D_s if D_s > 0 else None

    work_init = {"nH": N_START, "T": T_START, "z": Z_FIXTURE, "x_HII": 1e-4, "x_HM": 0.0,
                 "x_H2": 1e-6, "x_H2II": 0.0}
    outs, temps = [], []
    for sub in SUBS:
        rows, _ = compression_rows("baseline", sub=sub)
        outs.append(go(f"work-{sub}", work_init, rows, grackle={"with_radiative_cooling": "0"}))
        temps.append(recompute_T(f"work-{sub}", workdir, execute, binary))
    rec["work"] = control_work(outs, temps)
    rec["verdict"] = all(rec[k]["verdict"] is True for k in ("k27", "k28", "work"))
    return rec


def _json_default(o):
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return o.item()
    raise TypeError(type(o))


def step0(history, workdir, execute, binary, enzo_log, requested=False):
    """Step 0 under its run sheet, only when this invocation asks for it (`requested`, T1's
    --step0; the design approval is not a run approval): otherwise an explicit skip is
    recorded. The controls first; then every arm at three step sizes, each run's parameters
    checked against the run's, its rows against its table and its values before any label;
    judged at the frozen points; the approved rule on each history and treatment from the
    finest step, with every step's comparison and the refinement check beside it. The
    comparison and convergence record is written apart as record-step0.json, and its SHA-256
    returned. A failed control, a parameter mismatch, or any run that cannot be read, reports
    step 0 as not measured."""
    if not requested:
        return {"measured": False, "skipped": True,
                "why": "step 0 was not asked for at this invocation (T1 runs it only with --step0)"}
    rec = {"requested": True, "controls": None, "comparisons": {}, "arms": {}, "measured": False}
    try:
        with open(enzo_log, errors="replace") as f:
            enzo = parameter_listing(f.read())
        rec["controls"] = control_runs(workdir, execute, binary, enzo)
        if not rec["controls"]["verdict"]:
            rec["why"] = "a control failed or was inconclusive; no comparison is made"
            return _write_step0(workdir, rec)
        xe_mean = {f"z{z:g}": history.at(z)[0] for z in Z_JUDGED}
        xe_fx = history.at(Z_FIXTURE)[0]
        arms = {}
        for prescribed in (True, False):
            tr = "prescribed" if prescribed else "coupled"
            for seed in SEEDS:
                for rates in (False, True):
                    runs = {}
                    for sub in SUBS:
                        rows, jz = mean_rows(history, sub=sub, rates=rates, prescribed=prescribed)
                        tag = f"{tr}-{seed:g}-{'on' if rates else 'off'}-{sub}"
                        start = mean_start(history, seed)
                        mean, _, listing = run_driver(f"mean-{tag}", workdir, start, rows, execute, binary)
                        require_parameters(f"mean-{tag}", listing, enzo)
                        item = judged_item(mean, {f"z{z:g}": i for z, i in jz.items()}, xe_mean, prescribed)
                        runs.setdefault("mean", []).append(item)
                        for fx in FIXTURES:
                            if item["invalid"]:
                                runs.setdefault(fx, []).append(
                                    {"invalid": ["its mean-history run was invalid"], "values": None, "labels": None})
                                continue
                            crow, jc = compression_rows(fx, sub=sub, rates=rates, prescribed=prescribed)
                            cstart = compression_start(mean)
                            out, _, listing = run_driver(f"{fx}-{tag}", workdir, cstart, crow, execute, binary)
                            require_parameters(f"{fx}-{tag}", listing, enzo)
                            runs.setdefault(fx, []).append(judged_item(out, jc, {k: xe_fx for k in jc}, prescribed))
                    for hist, three in runs.items():
                        arms.setdefault((hist, tr), {})[(seed, rates)] = {"steps": three,
                                                                          "converged": converged(three)}
        for (hist, tr), a in arms.items():
            name = f"{hist} {tr}"
            rec["comparisons"][name] = decide(a)
            rec["arms"][name] = {f"seed {s:g}, rates {'on' if r else 'off'}": v for (s, r), v in a.items()}
        rec["measured"] = True
        rec["to_peter"] = any(c["decision"]["to_peter"] for c in rec["comparisons"].values())
    except Exception as e:
        rec["why"] = f"not measured: {type(e).__name__}: {e}"
    return _write_step0(workdir, rec)


def _write_step0(workdir, rec):
    """The step-0 comparison and convergence record, written apart, with its SHA-256; the
    returned summary keeps the verdicts and points to the file."""
    import hashlib
    os.makedirs(workdir, exist_ok=True)
    path = os.path.join(workdir, "record-step0.json")
    raw = json.dumps(rec, indent=1, sort_keys=True, default=_json_default).encode()
    with open(path, "wb") as f:
        f.write(raw)
    summary = {k: rec[k] for k in ("requested", "measured", "why", "to_peter") if k in rec}
    summary["controls"] = {k: v.get("verdict") if isinstance(v, dict) else v
                           for k, v in (rec.get("controls") or {}).items()}
    summary["decisions"] = {k: v["decision"]["to_peter"] for k, v in rec["comparisons"].items()}
    summary.update(record=path, record_sha256=hashlib.sha256(raw).hexdigest())
    return summary


def run_grackle_check(workdir, execute, binary, history, enzo_log):
    """The table-free check's runs: the coupled baseline compression at seed 1 with the rates
    off, at three step sizes, and once at the finest step with radiative cooling off; judged by
    grackle_check with every run's own log and the parameters Grackle printed on Enzo's root in
    `enzo_log`."""
    try:
        with open(enzo_log, errors="replace") as f:
            enzo = parameter_listing(f.read())
        cool, logs = [], {}
        for sub in SUBS:
            rows, _ = mean_rows(history, sub=sub)
            mean, t, L = run_driver(f"check-mean-{sub}", workdir, mean_start(history, SEED), rows,
                                    execute, binary)
            logs[f"mean-{sub}"] = (t, L)
            crow, jc = compression_rows("baseline", sub=sub)
            out, t, L = run_driver(f"check-baseline-{sub}", workdir, compression_start(mean),
                                   crow, execute, binary)
            logs[f"baseline-{sub}"] = (t, L)
            cool.append(out)
        nocool, t, L = run_driver("check-nocool", workdir, compression_start(mean), crow, execute, binary,
                                  grackle={"with_radiative_cooling": "0"})
        logs["nocool"] = (t, L)
        r = grackle_check(cool, nocool, logs, enzo, jc)
        return r
    except Exception as e:
        return {"verdict": False, "why": f"could not run the check: {type(e).__name__}: {e}"}
