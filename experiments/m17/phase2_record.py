"""M17 row 5: the phase 2 record. Verifies the run copies in runs/ against the hashes
taken where the runs were written (runs/SHA256SUMS-phase2), applies phase2.qualify's
record, scores B1 and B3's sink windows with phase2.score unchanged, and gives B2:
the seed report from the phase 1 runs with its uncertainty, the entropy contrast
against S01, and the angular-momentum verdicts from the material reaching the sink.

    python -m experiments.m17.phase2_record            # write phase2-results.json
    python -m experiments.m17.phase2_record --check    # recompute; fail if the committed file differs

Plan amendment 5: base_256 and be_512 start without a seed and are information only.
"""
import argparse
import json
import os
import sys

import numpy as np

from experiments.m17 import phase2 as P2

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "phase2-results.json")
SUMS = os.path.join("runs", "SHA256SUMS-phase2")
S01_BETA = 7.488                 # experiments/s01/structure.py ENTROPY_BETA_OVER_R: s/R contrast (m / 0.01 Msun)^2
MODEL_LIMITED_FAIL = .5          # plan scoring.B2.fail: more than half the seed mass model-limited


def verify(base=HERE):
    """Every file in runs/SHA256SUMS-phase2: 'ok' when present with that hash, 'not copied'
    when absent (the checkpoints, identical to final_state.npz at the end). A mismatch raises."""
    out = {}
    with open(os.path.join(base, SUMS)) as fh:
        for line in fh:
            digest, path = line.rstrip("\n").split("  ", 1)
            full = os.path.join(base, path)
            if not os.path.exists(full):
                out[path] = "not copied"
                continue
            if P2.sha256(full) != digest:
                raise ValueError(f"{path}: hash differs from {SUMS}")
            out[path] = "ok"
    return out


def load(name, base=HERE):
    with open(os.path.join(base, "runs", f"{name}_phase2", "result.json")) as fh:
        return json.load(fh)


def seed_report(name, base=HERE):
    """B2 seed terms of one phase 1 run (plan scoring.B2.report), and its entropy contrast
    s(m) - s(0) against S01's 7.488 (m / 0.01 Msun)^2 at the seed's edge (op03_comparison)."""
    with open(os.path.join(base, "runs", name, "result.json")) as fh:
        seed = json.load(fh)["seed"]
    if seed is None:
        return None
    s = np.array(seed["entropy_per_gram_over_R"])
    m = np.array(seed["shell_mass_msun"])
    contrast = s-s[0]
    s01 = S01_BETA*(m/.01)**2
    return dict(mass_msun=seed["mass_msun"], radius_cm=seed["radius_cm"], rho_c=seed["rho_c"], T_c=seed["T_c"],
                entropy_centre_over_R=float(s[0]), entropy_edge_over_R=float(s[-1]),
                model_limited_mass_fraction=seed["model_limited_mass_fraction"],
                entropy_contrast_edge=float(contrast[-1]), s01_contrast_edge=float(s01[-1]),
                contrast_over_s01_edge=float(contrast[-1]/s01[-1]))


def b2(base=HERE):
    seeds = {k: seed_report(k, base) for k in ("base_512", "base_1024", "be_512", "cia_lo_512", "cia_hi_512")}
    lo, hi = seeds["base_512"], seeds["base_1024"]
    unc = {q: (abs(hi[q]-lo[q])/abs(hi[q]) if lo and hi else None)
           for q in ("mass_msun", "radius_cm", "entropy_edge_over_R")}
    cia = {q: [seeds[k][q] if seeds[k] else None for k in ("cia_lo_512", "cia_hi_512")]
           for q in ("mass_msun", "radius_cm")}
    rotation = {}
    for name in P2.SCORED:
        r = load(name, base)
        initial = np.load(os.path.join(base, "runs", name, "initial.npz"))
        rotation[name] = P2.rotation_verdicts(r["absorbed"], initial, seeds[name]["radius_cm"])
    limited = max(s["model_limited_mass_fraction"] for s in (lo, hi) if s)
    fails = []
    if not (lo and hi):
        fails.append("no confirmed support in base_512 or base_1024")
    if limited > MODEL_LIMITED_FAIL:
        fails.append(f"{limited:.0%} of the seed mass is model-limited (limit: more than half fails)")
    return dict(seeds=seeds, uncertainty_512_1024=unc, uncertainty_be_512="unavailable: be_512 has no seed "
                "(plan amendment 5)", cia_bracket=cia, rotation=rotation, fail_reasons=fails, passes=not fails,
                eos_check="by construction; asserted by test_collapse SupportAndEOS.test_pressure_comes_from_the_coupled_eos")


def after_creation(absorbed, t_creation):
    """Information only (review finding, 2026-11-29): window rates from the absorptions
    after sink creation, so a window no longer starts inside the mass the sink takes at
    once when it is created. The scored rates are phase2.window_rates, frozen before the runs."""
    return P2.window_rates([a for a in absorbed if a[1] > t_creation])


def summarize(base=HERE):
    files = verify(base)
    results, runs = [], {}
    for name in P2.RUNS:
        r = load(name, base)
        runs[name] = dict(role=r["role"], start=r["start"], reason=r["reason"], steps=r["steps"],
                          t_since_sink_yr=r["t_since_sink"]/P2.cl.YEAR, wall_s=r["wall_s"], retries=r["retries"],
                          sink_mass_at_creation_msun=r["creation"]["sink_mass"]/P2.cl.MSUN,
                          shells_at_creation=r["creation"]["shells"], sink_mass_at_stop_msun=r["sink_mass"]/P2.cl.MSUN,
                          collapse_sha256=r["code"]["collapse.py"], phase2_sha256=r["code"]["phase2.py"],
                          toolchain=dict(python=r["python"], numpy=r["numpy"], scipy=r["scipy"]),
                          qualification=r["qualification"], b1=r["b1"], window_rates_msun_per_yr=P2.window_rates(r["absorbed"]),
                          window_rates_after_creation_information=after_creation(r["absorbed"], r["creation"]["t"]))
        results.append(r)
    return dict(files=dict(ok=sum(v == "ok" for v in files.values()),
                           not_copied=sorted(p for p, v in files.items() if v != "ok")),
                runs=runs, score=P2.score(results), b2=b2(base),
                notes=["B1 and B3 score base_512 and base_1024; base_256 and be_512 are information only (plan amendment 5).",
                       "The 0.1-1 Msun window is missing in every base run: the sink is created above 1 Msun.",
                       "A scored window that starts below the sink's creation mass includes the mass taken at "
                       "creation in zero time; window_rates_after_creation_information leaves it out (information).",
                       "The sink-rate integral equals the sink mass gain by construction (README, row 5).",
                       "B2's entropy contrast is given at the seed edge, where S01's curve is largest; the absolute "
                       "value on OP03's zero point is information only and is not computed here."])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="recompute and compare with the committed file")
    a = ap.parse_args(argv)
    text = json.dumps(summarize(), indent=1, sort_keys=True, default=float)+"\n"
    if a.check:
        with open(RESULTS) as fh:
            same = fh.read() == text
        print("phase2-results.json matches" if same else "phase2-results.json differs")
        sys.exit(0 if same else 1)
    with open(RESULTS, "w") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
