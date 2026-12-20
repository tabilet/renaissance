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
COLUMNS = ("row", "t_s", "z", "nH", "T_target", "T", "x_HI", "x_HII", "x_HM", "x_H2", "x_H2II",
           "x_e", "x_HeI", "x_HeII", "x_HeIII", "e_code", "tcool_on_code", "tcool_off_code",
           "S", "D")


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
    """An arm's start: the species fractions its own mean-history run reached at z = 30, set
    to the imposed n_H = 3 and T = 300 K with no chemical step across the jump (helium
    neutral, as the driver starts it)."""
    last = {k: v[-1] for k, v in mean_out.items()}
    return {"nH": N_START, "T": T_START, "z": Z_FIXTURE, "x_HII": last["x_HII"],
            "x_HM": last["x_HM"], "x_H2": last["x_H2"], "x_H2II": last["x_H2II"]}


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

def labels(out, start, end):
    """The labels of one coupled compression over rows start..end: initial occupancy, a
    downward entry to T <= 400 K after having been above it, an upward entry to x_H2 >= 1e-4
    from below, and the endpoint label (cooled: both at the end of the hold)."""
    T, x = out["T"][start:end + 1], out["x_H2"][start:end + 1]
    above = False
    t_entry = False
    for v in T:
        if v > T_CUT:
            above = True
        elif above:
            t_entry = True
    x_entry = bool(np.any((x[:-1] < X_CUT) & (x[1:] >= X_CUT)))
    return {"start_cold": bool(T[0] <= T_CUT), "start_molecular": bool(x[0] >= X_CUT),
            "T_entry": t_entry, "x_entry": x_entry,
            "cooled": bool(T[-1] <= T_CUT and x[-1] >= X_CUT)}


def judged_values(out, judged):
    c = h2_line_cooling(out)
    return {k: {"x_H2": float(out["x_H2"][i]), "T": float(out["T"][i]), "x_e": float(out["x_e"][i]),
                "t_H2": float(c["t_h2"][i]), "resolved": bool(c["resolved"][i])}
            for k, i in judged.items()}


def converged(results):
    """results: three judged-value dicts (base, half, quarter step) with optional labels. Every
    recorded value within 0.1% between the half and quarter step, every resolved flag and every
    label the same at all three."""
    base, half, quarter = results
    for k in quarter["values"]:
        for q in ("x_H2", "T", "x_e", "t_H2"):
            a, b = half["values"][k][q], quarter["values"][k][q]
            if quarter["values"][k]["resolved"] or q != "t_H2":
                if not (math.isfinite(a) and math.isfinite(b)) or abs(a - b) > CONVERGED_RTOL * abs(b):
                    return False
        if len({r["values"][k]["resolved"] for r in results}) != 1:
            return False
    return len({json.dumps(r.get("labels"), sort_keys=True) for r in results}) == 1


# ------------------------------------------------------------------ the approved rule

def compare(arms):
    """The approved decision rule on one history and treatment. arms: {(seed, rates): {"values",
    "labels", "converged"}}. Rates are compared at fixed seed, seeds at fixed rates. Material if
    the larger to smaller ratio of x_H2 or of t_H2 is strictly above 1.5 at any judged point,
    or the cooled status or either entry changes; unresolved if any value is undefined
    (zero, non-finite or not resolved) or a run did not converge. Never a negative finding
    from an unresolved value."""
    groups = [[(s, r) for r in (False, True)] for s in SEEDS] + \
             [[(s, r) for s in SEEDS] for r in (False, True)]
    found = []
    for g in groups:
        arm = [arms[k] for k in g]
        what = "rates at seed %g" % g[0][0] if g[0][0] == g[1][0] else "seeds with rates %s" % ("on" if g[0][1] else "off")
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
                elif max(v) / min(v) > RATIO:
                    found.append({"comparison": what, "point": k, "quantity": q, "result": "material",
                                  "ratio": max(v) / min(v)})
        if all(a.get("labels") for a in arm):
            for lab in ("cooled", "T_entry", "x_entry"):
                if len({a["labels"][lab] for a in arm}) > 1:
                    found.append({"comparison": what, "label": lab, "result": "material"})
    material = [f for f in found if f["result"] == "material"]
    unresolved = [f for f in found if f["result"] == "unresolved"]
    return {"material": material, "unresolved": unresolved,
            "to_peter": bool(material or unresolved)}


# ------------------------------------------------------------------ the known-answer controls

def control_k27(on, off, form, k27):
    """(a): H-(t)/H-(0) = exp(-k27 t) to 1% at every tenth of the time (`on`, three step sizes),
    agreeing to 1% across them; the k27 = 0 run keeps H- within 1e-4 (other losses); the
    no-H- bath forms under 1e-3 of the k27 run's final H- (late formation), and its electrons
    are at least the k27 run's largest. A failed bound makes the control inconclusive."""
    n = len(on[0]["t_s"]) - 1
    marks = [i * n // 10 for i in range(1, 11)]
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
    other = float(np.max(np.abs(off["x_HM"] / off["x_HM"][0] - 1)))
    formed = float(form["x_HM"][-1] / on[0]["x_HM"][-1])
    witness = bool(np.min(form["x_e"]) >= np.max(on[0]["x_e"]) * (1 - 1e-12))
    if other > 1e-4 or formed >= 1e-3 or not witness:
        return {"verdict": None, "why": "inconclusive: a nuisance channel is not bounded",
                "other_losses": other, "late_formation": formed, "electron_witness": witness}
    return {"verdict": True, "why": "H- decays as exp(-k27 t), other channels bounded",
            "other_losses": other, "late_formation": formed, "marks": marks}


def control_k28(zero, planted, drift_floor=1e-20):
    """(b): with S and D from Grackle's own tables (the driver's rate check, row 0), H2+ after
    one step equals S/(D + k28) to 1% at k28 = D and 2D (half and a third of its k28 = 0 value);
    every other species moves by at most 1e-8 of itself or the absolute floor (per H nucleus);
    and H2+ at k28 = 0 is well above Grackle's floor. `planted` maps the factor (1, 2) to the
    run's output. A run that ignored k28 or left it unconverted fails here."""
    S, D = float(zero["S"][0]), float(zero["D"][0])
    if not (math.isfinite(S) and math.isfinite(D) and S > 0 and D > 0):
        return {"verdict": False, "why": "no source or sink recorded"}
    h0 = float(zero["x_H2II"][1])
    if not h0 > 1e3 * drift_floor:
        return {"verdict": False, "why": "H2+ is at the floor"}
    for out in (zero, *planted.values()):
        for c in ("x_HI", "x_HII", "x_HM", "x_H2", "x_e"):
            a, b = out[c][0], out[c][1]
            if abs(b - a) > max(1e-8 * abs(a), drift_floor):
                return {"verdict": False, "why": f"{c} drifted in the step"}
    got = {}
    for f, out in planted.items():
        ratio = float(out["x_H2II"][1]) / h0
        want = D / (D + f * D)
        got[f] = ratio
        if abs(ratio / want - 1) > 0.01:
            return {"verdict": False, "why": f"H2+ at k28 = {f} D is {ratio:.4g} of its k28 = 0 value, "
                    f"not {want:.4g}", "ratios": got}
    return {"verdict": True, "why": "H2+ follows S/(D + k28)", "ratios": got,
            "physical_estimate_k28_over_D": None}


def control_work(out, rtol=1e-12):
    """(c1): with radiative cooling off, e follows e0 (n/n0)^(2/3) exactly at every row;
    (c2): T equals the ideal-gas temperature of the recorded composition at gamma = 5/3 to 0.1%
    where x_H2 < 1e-3, a consistency check of Grackle's equation of state, not a known answer."""
    want = out["e_code"][0] * (out["nH"] / out["nH"][0]) ** (GAMMA - 1)
    c1 = bool(np.all(np.abs(out["e_code"] / want - 1) <= rtol))
    n_part = (out["x_HI"] + out["x_HII"] + out["x_HM"] + out["x_H2"] + out["x_H2II"] + out["x_e"]
              + out["x_HeI"] + out["x_HeII"] + out["x_HeIII"])
    mu = 1.0 / X / n_part                              # mass per particle in m_H
    T_ideal = (GAMMA - 1) * mu * M_H * out["e_code"] * VELOCITY_UNITS ** 2 / K_B
    sel = out["x_H2"] < 1e-3
    c2 = bool(np.all(np.abs(out["T"][sel] / T_ideal[sel] - 1) <= 1e-3)) if sel.any() else None
    return {"verdict": c1, "why": "the work term is exact" if c1 else "the energy left the adiabat",
            "eos_consistency": c2}


# ------------------------------------------------------------------ the table-free cooling check

def grackle_check(cool, nocool, driver_listing, enzo_listing, stdout_text, judged):
    """Grackle's table-free cooling check (Request 4, decision 1), on the coupled baseline
    compression in the run's setting at seed 1 with the rates off: `cool` its three step sizes,
    `nocool` the same with radiative cooling off. H2 forms under the compression (x_H2 at the
    end of the hold at least ten times its start); the hold's radiative energy change matches
    the trapezoid of e/t_cool to 5% and is a loss of at least 1% of e, converged to 1% between
    the half and quarter step; H2 line cooling is resolved at the end of the ramp; the run
    without cooling ends at least 10% hotter; no table is read; and the parameters equal those
    Grackle printed on Enzo's root."""
    r = {}
    c = cool[-1]
    r["h2_forms"] = bool(c["x_H2"][judged["hold_end"]] >= 10 * c["x_H2"][0])
    losses = []
    for o in cool[1:]:
        s, e_ = judged_index(o, "ramp_end"), len(o["e_code"]) - 1
        e = o["e_code"]
        tc = o["tcool_on_code"]
        dt = np.diff(o["t_s"]) / UNITS["time"]
        pred = float(np.sum(0.5 * (e[s:e_] / tc[s:e_] + e[s + 1:e_ + 1] / tc[s + 1:e_ + 1]) * dt[s:e_]))
        meas = float(e[e_] - e[s])
        losses.append((meas, pred, float(e[s])))
    (m2, p2, e2), (m4, p4, _) = losses
    r["energy_budget"] = bool(abs(m4 - p4) <= 0.05 * abs(p4) and m4 < 0 and abs(m4) >= 0.01 * e2
                              and abs(m4 - m2) <= 0.01 * abs(m4))
    r["h2_line_cooling"] = bool(h2_line_cooling(c)["resolved"][judged["ramp_end"]])
    r["cooling_matters"] = bool(nocool["T"][-1] >= 1.1 * c["T"][-1])
    r["no_table"] = no_table_read(stdout_text, driver_listing)["verdict"]
    r["same_parameters_as_enzo"] = same_parameters(driver_listing, enzo_listing)["verdict"]
    ok = all(r.values())
    return {"verdict": ok, "why": "the table-free check passed" if ok else
            "failed: " + ", ".join(k for k, v in r.items() if not v), **r,
            "losses": losses}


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
    run, its output parsed. Returns (output, stdout text, listing) or raises on any failure."""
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
    return parse_output(os.path.join(d, "out.txt")), text, parameter_listing(text)


def control_runs(workdir, execute, binary, bg=h2.Background()):
    """The three known-answer controls, run before any comparison."""
    z = 200.0
    nH = float(bg.n_H(z))
    k27, _ = cmb_rates(z, True)
    base = {"nH": nH, "T": 550.0, "z": z, "x_HM": 1e-8, "x_HII": 1.0001e-8, "x_H2": 0.0, "x_H2II": 0.0}

    def held(n, k):
        span = 3.0 / k27
        return [(span * i / n, nH, z, 550.0, k, 0.0) for i in range(1, n + 1)]
    on = [run_driver(f"k27-on-{s}", workdir, base, held(1000 * s, k27), execute, binary)[0] for s in SUBS]
    off = run_driver("k27-off", workdir, base, held(1000, 0.0), execute, binary)[0]
    form = run_driver("k27-formation", workdir, dict(base, x_HM=0.0, x_HII=1e-8 + 1e-12),
                      held(1000, 0.0), execute, binary)[0]
    rec = {"k27": control_k27(on, off, form, k27)}
    b = dict(base, x_HM=0.0, x_HII=1e-4, x_H2=1e-6)
    zero = run_driver("k28-0", workdir, b, [(1e-6, nH, z, 550.0, 0.0, 0.0)], execute, binary,
                      rate_check=True)[0]
    D_s = float(zero["D"][0]) / UNITS["time"]
    planted = {f: run_driver(f"k28-{f}D", workdir, b, [(1e-6, nH, z, 550.0, 0.0, f * D_s)], execute,
                             binary, rate_check=True)[0] for f in (1, 2)}
    rec["k28"] = control_k28(zero, planted)
    rec["k28"]["physical_estimate_k28_over_D"] = cmb_rates(z, True)[1] / D_s if D_s > 0 else None
    rows, _ = compression_rows("baseline")
    work = run_driver("work", workdir, {"nH": N_START, "T": T_START, "z": Z_FIXTURE, "x_HII": 1e-4,
                                        "x_HM": 0.0, "x_H2": 1e-6, "x_H2II": 0.0},
                      rows, execute, binary, grackle={"with_radiative_cooling": "0"})[0]
    rec["work"] = control_work(work)
    rec["verdict"] = all(rec[k]["verdict"] is True for k in ("k27", "k28", "work"))
    return rec


def step0(history, workdir, execute, binary):
    """Step 0 under its run sheet: the controls first; then every arm at three step sizes,
    judged at the frozen points, and the approved rule on each history and treatment. A failed
    control, or any run that cannot be read, reports step 0 as not measured."""
    rec = {"controls": None, "comparisons": {}, "measured": False}
    try:
        rec["controls"] = control_runs(workdir, execute, binary)
        if not rec["controls"]["verdict"]:
            rec["why"] = "a control failed or was inconclusive; no comparison is made"
            return rec
        arms = {}
        for prescribed in (True, False):
            tr = "prescribed" if prescribed else "coupled"
            for seed in SEEDS:
                for rates in (False, True):
                    runs = {}
                    for sub in SUBS:
                        rows, jz = mean_rows(history, sub=sub, rates=rates, prescribed=prescribed)
                        tag = f"{tr}-{seed:g}-{'on' if rates else 'off'}-{sub}"
                        mean = run_driver(f"mean-{tag}", workdir, mean_start(history, seed), rows,
                                          execute, binary)[0]
                        runs.setdefault("mean", []).append(
                            {"values": judged_values(mean, {f"z{z:g}": i for z, i in jz.items()})})
                        for fx in FIXTURES:
                            crow, jc = compression_rows(fx, sub=sub, rates=rates, prescribed=prescribed)
                            out = run_driver(f"{fx}-{tag}", workdir, compression_start(mean), crow,
                                             execute, binary)[0]
                            item = {"values": judged_values(out, jc)}
                            item["labels"] = labels(out, 0, jc["hold_end"]) if not prescribed else None
                            runs.setdefault(fx, []).append(item)
                    for hist, three in runs.items():
                        arms.setdefault((hist, tr), {})[(seed, rates)] = dict(
                            three[0], converged=converged(three))
        for (hist, tr), a in arms.items():
            rec["comparisons"][f"{hist} {tr}"] = compare(a)
        rec["measured"] = True
        rec["to_peter"] = any(c["to_peter"] for c in rec["comparisons"].values())
    except Exception as e:
        rec["why"] = f"not measured: {type(e).__name__}: {e}"
    return rec


def run_grackle_check(workdir, execute, binary, history, enzo_log):
    """The table-free check's runs: the coupled baseline compression at seed 1 with the rates
    off, at three step sizes, and once with radiative cooling off; judged by grackle_check with
    the parameters Grackle printed on Enzo's root in `enzo_log`."""
    try:
        with open(enzo_log, errors="replace") as f:
            enzo = parameter_listing(f.read())
        cool, text, listing = [], "", None
        for sub in SUBS:
            rows, jz = mean_rows(history, sub=sub)
            mean = run_driver(f"check-mean-{sub}", workdir, mean_start(history, SEED), rows, execute,
                              binary)[0]
            crow, jc = compression_rows("baseline", sub=sub)
            out, text, listing = run_driver(f"check-baseline-{sub}", workdir, compression_start(mean),
                                            crow, execute, binary)
            cool.append(out)
        nocool = run_driver("check-nocool", workdir, compression_start(mean), crow, execute, binary,
                            grackle={"with_radiative_cooling": "0"})[0]
        return grackle_check(cool, nocool, listing, enzo, text, jc)
    except Exception as e:
        return {"verdict": False, "why": f"could not run the check: {type(e).__name__}: {e}"}
