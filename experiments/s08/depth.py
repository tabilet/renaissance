#!/usr/bin/env python3
"""S08 amendment 5, stage A2: the read-only location check. Standard library only.

  python3 -m experiments.s08.depth source --mesa-dir $MESA_DIR [--inlist RUN/inlist_run]
  python3 -m experiments.s08.depth check RUN_DIR --zones Z [Z ...] [--mesa-dir $MESA_DIR]

`source` confirms, in the MESA tree the runs were built with, the facts A2 rests on (where a
retry line's model number and zone come from, that retries keep the step's new mesh, where the
profile's optical depth sits, the T-tau base depth and so the target). It fails closed: a fact
not found is reported and the check cannot pass.

`check` freezes the run's event list from run.log (every retry line naming one of the zones,
with its count and hash) before it evaluates anything, then reports each event: which saved
profiles locate it, its inner-face optical depth against the target where they do, and what a
replay would have to write where they do not. It writes nothing and starts nothing. The replay
of amendment 5's A2 step 5 is a MESA run and needs Peter's go; this script only says whether one
could help.

Mapping (stated before any depth is computed, A2 step 3): MESA builds a step's mesh once, on the
step's first try, and keeps it through its retries (restore_mesh_on_retry = .false.), so a retry
zone lies on the mesh of the attempted model, which is the mesh of that model once accepted. The
event's zone is taken from the accepted attempted model's profile, mapped to the parent's mesh in
exterior mass (outer edge widened outward by the mass the step added), and the deepest inner-face
optical depth of every parent zone the interval touches is compared with the target. An attempted
model that was never accepted has no saved mesh: that event is indeterminate.
"""
import argparse
import hashlib
import json
import math
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from experiments.s08 import reader

RSUN_CM = 6.957e10
TAU_FACTOR_T4 = 100
TAU_BASE_EDDINGTON = Fraction(2, 3)

# (fact, file under MESA_DIR, whitespace-normalised snippets that must all appear)
SOURCE_FACTS = [
    ("retry line prints the attempted model (model_number_old + 1)", "star/private/evolve.f90",
     ["s% model_number = s% model_number_old + 1",
      "' retry: ' // trim(s% retry_message), s% model_number"]),
    ("logT retry message carries the zone k of the try's mesh", "star/private/solver_support.f90",
     ["write(s% retry_message, *) 'logT > hydro_mtx_max_allowed_logT', k"]),
    ("the mesh is built once per step, on the first try", "star/private/evolve.f90",
     ["if (first_try) then ! i.e., not a redo or retry", "do_step_part1 = prepare_for_new_step(s)",
      "prepare_for_new_step = do_mesh(s)"]),
    ("retries keep the step's new mesh by default", "star/defaults/controls.defaults",
     ["restore_mesh_on_retry = .false.", "remesh_dt_limit = -1"]),
    ("profile tau is at the outer face of each zone, tau(1) = tau_factor*tau_base",
     "star/private/star_utils.f90",
     ["! tau(k) is optical depth at outer boundary of cell k", "s% tau(1) = s% tau_factor*s% tau_base"]),
    ("profile column tau is s% tau(k)", "star/private/profile_getval.f90",
     ["case (p_tau)", "val = s% tau(k)"]),
    ("default atmosphere is T_tau with the Eddington relation", "star/defaults/controls.defaults",
     ["atm_option = 'T_tau'", "atm_T_tau_relation = 'Eddington'"]),
    ("Eddington T-tau base depth is 2/3", "atm/private/atm_t_tau_relations.f90",
     ["case (ATM_T_TAU_EDDINGTON)", "tau_base = 2._dp/3._dp"]),
]
INLIST_MUST_NOT_SET = ("restore_mesh_on_retry", "remesh_dt_limit", "atm_option", "atm_t_tau_relation",
                       "tau_factor", "okay_to_remesh")


def _norm(s):
    return " ".join(s.split())


def check_source(mesa_dir, inlist=None):
    """Each fact with where it was found; ok only if every snippet and the inlist check pass."""
    out, ok = [], True
    for fact, rel, snippets in SOURCE_FACTS:
        path = Path(mesa_dir)/rel
        row = {"fact": fact, "file": rel}
        if not path.is_file():
            row.update(found=False, missing=["file not found"])
        else:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            normed = [_norm(l) for l in lines]
            where, missing = [], []
            for snip in snippets:
                n = _norm(snip)
                hit = next((i+1 for i, l in enumerate(normed) if n in l), None)
                (where if hit else missing).append(hit if hit else snip)
            row.update(found=not missing, lines=where, missing=missing)
        ok &= row["found"]
        out.append(row)
    if inlist is not None:
        text = Path(inlist).read_text(encoding="utf-8").lower()
        sets = [k for k in INLIST_MUST_NOT_SET if re.search(r"^\s*" + k + r"\s*=", text, re.M)]
        out.append({"fact": "the run's inlist leaves those controls at their defaults", "file": str(inlist),
                    "found": not sets, "missing": sets})
        ok &= not sets
    target = TAU_BASE_EDDINGTON*TAU_FACTOR_T4
    return {"ok": ok, "facts": out, "tau_base": "2/3", "tau_target": f"{target.numerator}/{target.denominator}"}


# ---------------------------------------------------------------- events (A2 step 1)

RETRY_LIKE = re.compile(r"^\s*retry\b")
RETRY_ZONE = re.compile(r"^\s*retry:\s*(?P<msg>.*\S)\s+(?P<zone>\d+)\s+(?P<model>\d+)\s*$")
RETRY_PLAIN = re.compile(r"^\s*retry(?::\s*(?P<msg>.*?))?\s+(?P<model>\d+)\s*$")


def parse_events(text, zones):
    """(events naming the zones, unparsed retry-like lines). A retry line ending in two integers
    is 'retry: <message> <zone> <model>'; one ending in one integer has no zone."""
    events, unparsed, zones = [], [], set(zones)
    for n, line in enumerate(text.splitlines(), 1):
        if not RETRY_LIKE.match(line):
            continue
        m = RETRY_ZONE.match(line)
        if m:
            z = int(m["zone"])
            if z in zones:
                model = int(m["model"])
                events.append({"line": n, "zone": z, "attempted_model": model, "parent_model": model-1,
                               "message": _norm(m["msg"])})
        elif not RETRY_PLAIN.match(line):
            unparsed.append({"line": n, "text": line.strip()})
    return events, unparsed


def event_hash(events):
    key = [(e["line"], e["zone"], e["attempted_model"]) for e in events]
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


# ---------------------------------------------------------------- profiles

def parse_profile(path):
    """(header dict, zone rows from the surface inward) of one MESA profile."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = dict(zip(lines[1].split(), lines[2].split()))
    i = next(i for i, l in enumerate(lines) if l.split()[:1] == ["zone"])
    names = lines[i].split()
    rows = [dict(zip(names, map(float, l.split()))) for l in lines[i+1:] if len(l.split()) == len(names)]
    return head, rows


def profiles_index(logs):
    """{model number: profile file} from LOGS/profiles.index."""
    p = Path(logs)/"profiles.index"
    if not p.is_file():
        return {}
    out = {}
    for line in p.read_text(encoding="utf-8").splitlines()[1:]:
        f = line.split()
        if len(f) >= 3:
            out[int(f[0])] = Path(logs)/f"profile{int(f[2])}.data"
    return out


def photo_models(run):
    """Models of the photos whose name is the full model number (MESA writes those at multiples of
    10**photo_digits); wrapped names (x + last digits) do not say their model and are skipped."""
    d = Path(run)/"photos"
    return sorted(int(p.name) for p in d.iterdir() if p.name.isdigit()) if d.is_dir() else []


def depth_columns(rows):
    """'tau' or 'logtau' (faces, MESA's convention), 'opacity' (centres, for a reconstruction), or None."""
    keys = set(rows[0]) if rows else set()
    if "tau" in keys:
        return "tau"
    if "logtau" in keys:
        return "logtau"
    if {"opacity", "log_opacity"} & keys and ({"logRho", "rho"} & keys) and ({"logR", "radius"} & keys):
        return "opacity"
    return None


def _radius_cm(r):
    return (10**r["logR"] if "logR" in r else r["radius"])*RSUN_CM


def _kap_rho(r):
    kap = r["opacity"] if "opacity" in r else 10**r["log_opacity"]
    rho = r["rho"] if "rho" in r else 10**r["logRho"]
    return kap*rho


def _finite(xs):
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in xs)


def face_taus(rows, tau_boundary=None):
    """Optical depth at the outer face of each zone (index 0 = zone 1), or None if undefined.

    A tau or logtau column is used as written (MESA: outer face). Otherwise the depth is
    reconstructed from the outer face inward: start at tau_boundary, take kappa*rho constant from
    the outer face to the first centre, piecewise-linear in r between centres (centre radius =
    the volume midpoint of the zone's faces) and constant from the last centre to the inner face.
    """
    kind = depth_columns(rows)
    if kind == "tau":
        t = [r["tau"] for r in rows]
    elif kind == "logtau":
        t = [10**r["logtau"] for r in rows]
    elif kind == "opacity" and tau_boundary is not None:
        r_face = [_radius_cm(r) for r in rows] + [0.0]
        if not _finite(r_face) or any(a <= b for a, b in zip(r_face, r_face[1:])):
            return None
        c = [((a**3 + b**3)/2)**(1/3) for a, b in zip(r_face, r_face[1:])]
        f = [_kap_rho(r) for r in rows]
        if not _finite(f) or any(x < 0 for x in f):
            return None
        t = [float(tau_boundary)]
        acc = (r_face[0] - c[0])*f[0]                    # outer face to first centre
        for k in range(1, len(rows)):                    # face k (outer face of zone k+1)
            fk = f[k-1] + (f[k]-f[k-1])*(c[k-1]-r_face[k])/(c[k-1]-c[k])
            t.append(float(tau_boundary) + acc + (c[k-1]-r_face[k])*(f[k-1]+fk)/2)
            acc += (c[k-1]-c[k])*(f[k-1]+f[k])/2
        return t
    else:
        return None
    if not _finite(t) or any(a > b for a, b in zip(t, t[1:])):
        return None
    return t


def inner_face_tau(taus, zone):
    """Optical depth at the inner face of zone (1-based) = outer face of the next zone."""
    return taus[zone] if zone < len(taus) else None


def bound_from_centres(tau_centres, zone):
    """Inner-face bound for a centre-only column: the next deeper centre, under verified
    monotonicity; None if not monotonic or no deeper centre."""
    if any(a > b for a, b in zip(tau_centres, tau_centres[1:])) or zone >= len(tau_centres):
        return None
    return tau_centres[zone]


def exterior_mass_faces(rows, zone):
    """(outer, inner) exterior mass in Msun of a zone's faces; 'mass' is m at each outer face."""
    M = rows[0]["mass"]
    outer = M - rows[zone-1]["mass"]
    inner = M - rows[zone]["mass"] if zone < len(rows) else M
    return outer, inner


def mapped_depth(child_rows, zone, parent_rows, parent_taus):
    """Deepest inner-face optical depth of the parent zones that the child zone's exterior-mass
    interval touches (outer edge widened outward by the mass the step added), or None."""
    if zone >= len(child_rows):
        return None
    masses = [r["mass"] for r in child_rows], [r["mass"] for r in parent_rows]
    if any(not _finite(m) or any(a <= b for a, b in zip(m, m[1:])) for m in masses):
        return None
    added = max(0.0, child_rows[0]["mass"] - parent_rows[0]["mass"])
    lo, hi = exterior_mass_faces(child_rows, zone)
    lo -= added
    best = None
    for k in range(1, len(parent_rows)+1):
        o, i = exterior_mass_faces(parent_rows, k)
        if i >= lo and o <= hi:
            t = inner_face_tau(parent_taus, k)
            if t is None:
                return None
            best = t if best is None else max(best, t)
    return best


# ---------------------------------------------------------------- check

def check(run, zones, mesa_dir=None):
    run = Path(run)
    out = {"run": str(run), "zones": list(zones), "writes_nothing": True}
    src = check_source(mesa_dir, run/"inlist_run" if (run/"inlist_run").is_file() else None) if mesa_dir else None
    out["source"] = src
    target = float(TAU_BASE_EDDINGTON*TAU_FACTOR_T4)
    out["tau_target"] = "200/3"
    events, unparsed = parse_events((run/"run.log").read_text(encoding="utf-8", errors="replace"), zones)
    out["events"] = {"count": len(events), "sha256": event_hash(events),
                     "per_zone": {str(z): sum(e["zone"] == z for e in events) for z in zones},
                     "first_line": events[0]["line"] if events else None,
                     "models": [min((e["attempted_model"] for e in events), default=None),
                                max((e["attempted_model"] for e in events), default=None)]}
    out["unparsed_retry_lines"] = unparsed[:20]
    rows, rewinds = reader.retained(reader.parse(run/"LOGS"/"history.data"))
    accepted = {int(r["model_number"]) for r in rows}
    out["history"] = {"last_model": int(rows[-1]["model_number"]) if rows else None, "rewinds": len(rewinds)}
    index = profiles_index(run/"LOGS")
    photos = photo_models(run)
    cache, tau_b = {}, float(TAU_BASE_EDDINGTON)          # original runs: tau_factor 1

    def prof(model):
        if model not in cache:
            p = index.get(model)
            cache[model] = parse_profile(p)[1] if p is not None and p.is_file() else None
        return cache[model]

    results, need = [], set()
    for e in events:
        r = {"line": e["line"], "zone": e["zone"], "attempted_model": e["attempted_model"]}
        if rewinds:
            r["status"] = "indeterminate: the run has rewinds, so the event's branch is not established"
        elif e["attempted_model"] not in accepted:
            r["status"] = "indeterminate: the attempted model was never accepted, so its mesh was never saved"
        else:
            child, parent = prof(e["attempted_model"]), prof(e["parent_model"])
            taus = face_taus(parent, tau_b) if parent else None
            if child is None or parent is None or taus is None:
                r["status"] = "needs replay"
                r["missing"] = [k for k, ok in (("attempted model's profile", child is not None),
                                                ("parent's profile", parent is not None),
                                                ("optical depth or opacity in the parent's profile",
                                                 taus is not None)) if not ok]
                need.update((e["parent_model"], e["attempted_model"]))
            else:
                d = mapped_depth(child, e["zone"], parent, taus)
                if d is None:
                    r["status"] = "indeterminate: geometry or coverage undefined"
                else:
                    r["inner_face_tau"] = d
                    r["status"] = "pass" if d < target else "fail"
        results.append(r)
    out["by_status"] = {}
    for r in results:
        key = r["status"].split(":")[0]
        out["by_status"][key] = out["by_status"].get(key, 0) + 1
    out["events_detail"] = results[:50] + ([{"more": len(results)-50}] if len(results) > 50 else [])
    if need:
        first = min(need)
        start = max((p for p in photos if p < first), default=None)
        out["replay_would_need"] = {"profiles_at_models": [min(need), max(need)], "count": len(need),
                                    "from_photo": start, "models_to_replay": max(need)-start if start else None,
                                    "columns": "the profile's default columns plus tau (MESA's face optical depth)"}
    reasons = []
    if src is not None and not src["ok"]:
        reasons.append("a source fact was not found")
    if src is None:
        reasons.append("source facts not checked (no --mesa-dir)")
    if unparsed:
        reasons.append(f"{len(unparsed)} retry-like line(s) did not parse")
    for z in zones:
        if not any(e["zone"] == z for e in events):
            reasons.append(f"no event for zone {z}")
    bad = [r for r in results if r["status"] == "fail" or r["status"].startswith("indeterminate")]
    if bad:
        reasons.append(f"{len(bad)} event(s) failed or indeterminate")
    if reasons:
        out["verdict"] = "stop: " + "; ".join(reasons)
    elif need:
        out["verdict"] = "replay needed before A2 can decide (a MESA run: needs Peter's go)"
    else:
        out["verdict"] = "pass: every event lies strictly above the target"
    return out


TIMING_ONLY_COLUMNS = ("s08_wall_s",)          # frozen before any replay (amendment 5, A2 step 6)


def history_tokens(path):
    """(column names, {model: tokens}) on the retained branch, values kept as the saved text."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = next(i for i, l in enumerate(lines) if l.split()[:1] == ["model_number"])
    names = lines[head].split()
    kept = {}
    for l in lines[head+1:]:
        t = l.split()
        if len(t) != len(names):
            continue
        m = int(float(t[0]))
        for k in [k for k in kept if k >= m]:      # a rewind drops the abandoned branch
            del kept[k]
        kept[m] = t
    return names, kept


def compare_histories(original, replay, first_model, last_model, exclude=TIMING_ONLY_COLUMNS):
    """Replay check: every model first..last present once in both, and every compared column's saved
    text equal. Differences are reported by model and column name only, never by value."""
    on, orows = history_tokens(original)
    rn, rrows = history_tokens(replay)
    out = {"compared_from": first_model, "compared_to": last_model, "excluded": list(exclude)}
    if last_model < first_model:
        out.update(ok=False, reason="nothing to compare: no newly computed row")
        return out
    if on != rn:
        out.update(ok=False, reason="column lists differ")
        return out
    cols = [i for i, n in enumerate(on) if n not in exclude]
    missing = [m for m in range(first_model, last_model+1) if m not in orows or m not in rrows]
    diffs = []
    for m in range(first_model, last_model+1):
        if m in orows and m in rrows:
            bad = [on[i] for i in cols if orows[m][i] != rrows[m][i]]
            if bad:
                diffs.append({"model": m, "columns": bad[:10]})
    out.update(ok=not missing and not diffs, missing_models=missing[:20], differing=diffs[:20],
               note="equal saved text shows agreement at the saved precision only")
    return out


def pace_gain_below(start_mass_text, end_mass_text, threshold="0.2"):
    """Amendment 5's pace test on the saved decimal text, so roundoff cannot fake a stop."""
    return Decimal(end_mass_text) - Decimal(start_mass_text) < Decimal(threshold)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("source")
    s.add_argument("--mesa-dir", required=True)
    s.add_argument("--inlist")
    c = sub.add_parser("check")
    c.add_argument("run")
    c.add_argument("--zones", type=int, nargs="+", required=True)
    c.add_argument("--mesa-dir")
    a = ap.parse_args()
    if a.cmd == "source":
        print(json.dumps(check_source(a.mesa_dir, a.inlist), indent=1))
    else:
        print(json.dumps(check(a.run, a.zones, a.mesa_dir), indent=1))


if __name__ == "__main__":
    main()
