"""M20 recheck-plan separate.acting_1024_stall: why M19's acting_1024 reached no confirmed support,
read from its saved records only (no run). Compared with acting_2048, which confirmed.

    python -m experiments.m20.stall

Reads each run's history.json, result.json and tracker.pkl. The history keeps one row every
1,000 steps (or every 0.05 dex in central density), so a window's length is known to that row
spacing, and which support test ended a window is not recorded.
"""
import json
import os
import pickle

import numpy as np

from experiments.m19 import run as rn

RUNS = ("acting_1024", "acting_2048")
LOG_N_CORE = 21.


def windows(name):
    d = os.path.join(rn.HERE, "runs", name)
    with open(os.path.join(d, "history.json")) as fh:
        h = json.load(fh)
    with open(os.path.join(d, "result.json")) as fh:
        res = json.load(fh)
    with open(os.path.join(d, "tracker.pkl"), "rb") as fh:
        tr = pickle.load(fh)
    col = lambda k: np.array([row[k] for row in h])
    q, c, t, s, w, n = (col(k) for k in ("qualifies", "crossings", "t", "steps", "wall", "n_c"))
    edge = np.diff(np.r_[0, q.astype(int), 0])
    out = []
    for a, b in zip(np.flatnonzero(edge == 1), np.flatnonzero(edge == -1)):
        out.append(dict(first_step=int(s[a]), last_step=int(s[b-1]), wall_h=[float(w[a]/3600), float(w[b-1]/3600)],
                        max_crossings=float(c[a:b].max()), days=float((t[b-1]-t[a])/86400),
                        log_n_c=[float(np.log10(n[a])), float(np.log10(n[b-1]))]))
    core = int(np.argmax(np.log10(n) >= LOG_N_CORE))
    last = tr.old or {}
    keep = ("core_shells", "core_radius", "core_mass", "sound_crossing_time", "inner_max_mach",
            "inner_force_residual_rms", "inner_viscous_fraction_rms", "outer_infall_mach", "qualifies")
    return dict(run=name, reason=res["reason"], steps=res["steps"], wall_h=res["wall_s"]/3600,
                reached_log_n_21=dict(step=int(s[core]), wall_h=float(w[core]/3600)),
                end=dict(log_n_c=float(np.log10(n[-1])), T_c=float(col("T_c")[-1]), dt=float(col("dt")[-1])),
                windows=out, last_support_test={k: last.get(k) for k in keep})


def main():
    print(json.dumps([windows(r) for r in RUNS], indent=1, default=float))


if __name__ == "__main__":
    main()
