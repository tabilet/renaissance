"""M17 row 6: the literature comparison and the cosmic clock (plan literature_comparison,
cosmic_clock). Comparison only: nothing here is a gate on B1-B3 or tuned toward.

    python -m experiments.m17.compare            # write compare-results.json and track.svg
    python -m experiments.m17.compare --check    # recompute; fail if either committed file differs

Literature values are those recorded in docs/m14-primordial-protostar.md, re-checked
against the full texts on 2026-11-29 (LITERATURE gives where each was found). The
published T-n track (Omukai & Nishi 1998, Fig. 3a) is not traced from the figure; the
plot shows the points their text states, labelled as such.
"""
import argparse
import gzip
import json
import os
import sys
from math import log10

import numpy as np

from experiments.m13 import clock
from experiments.m17 import collapse as cl, eos, run

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "compare-results.json")
TRACK = os.path.join(HERE, "track.svg")
SEEDED = ("base_512", "base_1024", "cia_lo_512", "cia_hi_512")
TRACKS = ("base_256", "base_512", "base_1024", "be_512", "cia_lo_512", "cia_hi_512")
PHASE2 = ("base_256", "base_512", "base_1024", "be_512")
ENVELOPE_AGE_MYR = 138.5519560067     # plan inputs.envelope: cosmic age at phase 1's t = 0
ENVELOPE_Z = 23.794245570062
S02_ONSET_MSUN = 42.5

LITERATURE = {
    "seed_mass_msun": dict(
        recorded="0.005-0.01", low=.005, high=.01, window=[.005/3, .01*3],
        check=["Omukai & Nishi 1998, abstract, sect. 3.2 and sect. 4: a hydrostatic core of about 5e-3 Msun",
               "Yoshida, Omukai & Hernquist 2008, p. 5: a protostar of 0.01 solar masses at the final output"]),
    "seed_radius_cm": dict(
        recorded="5e11", value=5e11, window=[5e11/3, 5e11*3],
        check=["Yoshida et al. 2008, p. 5: an initial radius of about 5e11 cm",
               "Omukai & Nishi 1998 give no radius, only that it is close to present-day cores"]),
    "central_density_at_support_g_cm3": dict(
        recorded="0.01", value=1e-2, window=[1e-3, 1e-1],
        check=["Omukai & Nishi 1998, abstract and sect. 4: stellar densities of about 1e-2 g/cm^3; "
               "sect. 3.2 gives n_c about 1e22 cm^-3 and T_c 3e4 K, which is 1.7e-2 g/cm^3 with n = rho/m_H",
               "Yoshida et al. 2008, p. 5: central n about 1e21 cm^-3, T well above 1e4 K (information)"]),
    "continuum_trapping_n_cm3": dict(
        recorded="1e18", value=1e18, window=[1e17, 1e19],
        check=["Yoshida et al. 2008, p. 5: completely optically thick to continuum at central n about 1e18 cm^-3 "
               "(docs/m14 says 'near-total'; the value stands)",
               "Omukai & Nishi 1998, sect. 3.2: a small central part becomes opaque at 3e16 cm^-3, 2000 K "
               "(information: not the recorded value, so not a window)"]),
}
# Omukai & Nishi 1998 sect. 3.2, central (n_H cm^-3, T K) stated in the text; Fig. 3a holds the curve.
ON98_TEXT_POINTS = [(1e11, 900., "lines thick"), (3e13, 1600., "CIA cooling starts"),
                    (3e16, 2000., "continuum opaque"), (1e22, 3e4, "hydrostatic core")]
YOH08_TEXT_POINTS = [(1e18, None, "continuum thick"), (1e21, 1e4, "protostar (T well above)")]


def history(name, base=HERE):
    with gzip.open(os.path.join(base, "runs", name, "history.json.gz"), "rt") as fh:
        return json.load(fh)


def central_optical_depth(name, base=HERE):
    """Planck-mean optical depth of the central shell (collapse.optical_depth, centre to the
    outer edge) and n_H there, at the end of phase 1. The phase 1 history records no
    optical depth, so the density of the first crossing of 1 is bounded, not measured."""
    m = cl.Collapse.load(os.path.join(base, "runs", name, "final_state.npz"))
    rho = m.density()
    n = rho/eos.MASS_PER_H
    sl = slice(m.k, None)
    kP, _ = m.opacities(n, sl)
    return float(m.optical_depth(rho, kP, sl)[0]), float(n[0])


def within(x, window):
    return None if x is None else bool(window[0] <= x <= window[1])


def literature(base=HERE):
    with open(os.path.join(base, "phase1-results.json")) as fh:
        p1 = json.load(fh)["runs"]
    out = {}
    for name in TRACKS:
        seed = p1[name].get("seed")
        tau, n = central_optical_depth(name, base)
        row = dict(seed=bool(seed), continuum_trapping=dict(
            measured=None, tau_planck_centre_at_end=tau, n_c_at_end=n,
            bound=f"the first crossing of 1 is at n_c below {n:.3g} cm^-3" if tau > 1 else None))
        if seed:
            row.update(seed_mass_msun=seed["mass_msun"], seed_radius_cm=seed["radius_cm"],
                       central_density_at_support_g_cm3=seed["rho_c"], T_c_at_support=seed["T_c"])
            for q in ("seed_mass_msun", "seed_radius_cm", "central_density_at_support_g_cm3"):
                row[q+"_in_window"] = within(row[q], LITERATURE[q]["window"])
        out[name] = row
    return out


def ages(t_s):
    """Cosmic age (Myr) and redshift at phase 1 time t_s, on M13's clock from the envelope."""
    dt = t_s/run.MYR
    return dict(t_since_envelope_myr=dt, cosmic_age_myr=ENVELOPE_AGE_MYR+dt,
                z=clock.elapsed_to_redshift(ENVELOPE_Z, dt))


def cosmic_clock(base=HERE):
    out = {}
    for name in PHASE2:
        with open(os.path.join(base, "runs", f"{name}_phase2", "result.json")) as fh:
            r = json.load(fh)
        t_sink = r["creation"]["t"]
        t42 = next((t for _, t, m in r["absorbed"] if m >= S02_ONSET_MSUN*cl.MSUN), None)
        t_stop = t_sink+r["t_since_sink"]
        with gzip.open(os.path.join(base, "runs", f"{name}_phase2", "history.json.gz"), "rt") as fh:
            last = json.load(fh)[-1]["budget"]
        out[name] = dict(role=r["role"], sink_creation=ages(t_sink),
                         sink_42_5_msun=ages(t42) if t42 is not None else None,
                         years_sink_to_42_5=(t42-t_sink)/cl.YEAR if t42 is not None else None,
                         stop=dict(ages(t_stop), reason=r["reason"]),
                         supply_end="not reached: the runs stop at a 100 Msun sink with "
                                    f"{last['bound_infalling']/cl.MSUN:.0f} Msun still bound and infalling",
                         bound_infalling_at_stop_msun=last["bound_infalling"]/cl.MSUN)
    return dict(runs=out, envelope=dict(cosmic_age_myr=ENVELOPE_AGE_MYR, z=ENVELOPE_Z,
                                        clock_age_at_z_myr=clock.age_myr(ENVELOPE_Z)),
                statement="Supply only, spherical, no feedback: the delivered mass is an upper bound on supply. "
                          "This does not date the start of hydrogen burning.")


def svg(base=HERE):
    """Central log T against log n_H for every phase 1 run, with the text points."""
    W, H, L, B = 640, 440, 60, 50
    x0, x1, y0, y1 = 2., 23., 1.5, 5.5
    X = lambda n: L+(log10(n)-x0)/(x1-x0)*(W-L-20)
    Y = lambda T: H-B-(log10(T)-y0)/(y1-y0)*(H-B-20)
    colors = dict(base_256="#9aa0a6", base_512="#1a73e8", base_1024="#0b3d91", be_512="#e37400",
                  cia_lo_512="#188038", cia_hi_512="#a142f4")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           'font-family="sans-serif" font-size="11">', f'<rect width="{W}" height="{H}" fill="white"/>',
           f'<rect x="{L}" y="20" width="{W-L-20}" height="{H-B-20}" fill="none" stroke="#333"/>']
    for k in range(int(x0), int(x1)+1, 2):
        out.append(f'<text x="{X(10**k):.1f}" y="{H-B+15}" text-anchor="middle">{k}</text>')
    for k in (2, 3, 4, 5):
        out.append(f'<text x="{L-6}" y="{Y(10**k)+4:.1f}" text-anchor="end">{k}</text>')
    out.append(f'<text x="{(W+L)/2:.0f}" y="{H-12}" text-anchor="middle">log central n_H (cm^-3)</text>')
    out.append(f'<text x="16" y="{(H-B)/2:.0f}" transform="rotate(-90 16 {(H-B)/2:.0f})" '
               'text-anchor="middle">log central T (K)</text>')
    for i, name in enumerate(TRACKS):
        h = history(name, base)
        pts = " ".join(f"{X(r['n_c']):.1f},{Y(r['T_c']):.1f}" for r in h if r["n_c"] > 10**x0)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{colors[name]}" stroke-width="1.3"/>')
        out.append(f'<text x="{L+10}" y="{34+14*i}" fill="{colors[name]}">{name} (this work)</text>')
    for n, T, label in ON98_TEXT_POINTS:
        out.append(f'<circle cx="{X(n):.1f}" cy="{Y(T):.1f}" r="4" fill="none" stroke="#c5221f"/>')
    for n, T, label in YOH08_TEXT_POINTS:
        if T:
            out.append(f'<rect x="{X(n)-3.5:.1f}" y="{Y(T)-3.5:.1f}" width="7" height="7" fill="none" stroke="#c5221f"/>')
        else:
            out.append(f'<line x1="{X(n):.1f}" y1="20" x2="{X(n):.1f}" y2="{H-B}" stroke="#c5221f" stroke-dasharray="3,3"/>')
    i = len(TRACKS)
    out.append(f'<text x="{L+10}" y="{34+14*i}" fill="#c5221f">circles: Omukai &amp; Nishi 1998, values stated in the text (not traced)</text>')
    out.append(f'<text x="{L+10}" y="{34+14*(i+1)}" fill="#c5221f">square, dashed line: Yoshida et al. 2008, text (T a lower bound; continuum thick)</text>')
    out.append("</svg>")
    return "\n".join(out)+"\n"


def summarize(base=HERE):
    return dict(literature_values=LITERATURE, runs=literature(base), cosmic_clock=cosmic_clock(base),
                rule="comparison only: never a gate on B1-B3, never tuned toward",
                track="track.svg: the central T-n tracks of every phase 1 run beside the points Omukai & Nishi 1998 "
                      "and Yoshida et al. 2008 state in their text; no curve is traced from a figure")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="recompute and compare with the committed files")
    a = ap.parse_args(argv)
    text = json.dumps(summarize(), indent=1, sort_keys=True, default=float)+"\n"
    picture = svg()
    if a.check:
        with open(RESULTS) as fh, open(TRACK) as fs:
            same = fh.read() == text and fs.read() == picture
        print("compare-results.json and track.svg match" if same else "compare-results.json or track.svg differs")
        sys.exit(0 if same else 1)
    with open(RESULTS, "w") as fh:
        fh.write(text)
    with open(TRACK, "w") as fh:
        fh.write(picture)


if __name__ == "__main__":
    main()
