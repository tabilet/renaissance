"""Reduced primordial cooling test (cgs; hydrogen-nucleus abundances)."""
import argparse
import json
import math
from pathlib import Path

KB = 1.380649e-16
MYR = 1e6 * 365.25 * 86400
CV_H = 1.5 * (1 + 0.083) * KB  # fixed neutral monatomic H + He heat capacity per H nucleus
T0 = 300.0
XE0 = 2e-4
XH20 = 2e-6
N0 = 3.0
N1 = 300.0


def h2_power_per_molecule(T, n_hi):
    """H–H2 losses: Galli & Palla A.7 low density, bridged to HM79 LTE."""
    if not 10 <= T <= 1e4:
        raise ValueError(f"T={T} outside cooling fit range")
    l = math.log10(T)
    low = 10 ** (-103 + l * (97.59 + l * (-48.05 + l * (10.80 - 0.9032 * l))))
    t3 = T / 1e3
    rot = 9.5e-22 * t3**3.76 / (1 + 0.12 * t3**2.1) * math.exp(-(0.13/t3)**3)
    rot += 3e-24 * math.exp(-0.51/t3)
    vib = 6.7e-19 * math.exp(-5.86/t3) + 1.6e-18 * math.exp(-11.7/t3)
    return n_hi * low / (1 + n_hi * low / (rot + vib))


def integrate(duration_myr, radiative, nsteps, xe_initial=XE0, hold_myr=0.0):
    """Density is prescribed, log-linear in physical time. RK4 advances T, species and energy ledger."""
    duration = duration_myr * MYR
    q = math.log(N1 / N0) / duration

    def rhs(t, s, holding):
        T, xe, xh2, _, _ = s
        n = N1 if holding else N0 * math.exp(q * t)
        xhi = 1 - xe - 2*xh2
        if not 0 <= xe <= 1 or not 0 <= xh2 <= 0.5 or xhi < 0 or not 10 <= T <= 1e4:
            raise ValueError(f"Out of bounds: T={T}, xe={xe}, xH2={xh2}")
        # GP98 radiative attachment; immediate associative detachment assumed.
        k_attach = 1.4e-18 * T**0.928 * math.exp(-T/16200)
        lam = 315614.0 / T
        alpha_b = 2.753e-14 * lam**1.5 / (1 + (lam/2.740)**0.407)**2.242
        power_compress = 0.0 if holding else CV_H * (2/3) * T * q
        power_h2 = xh2 * h2_power_per_molecule(T, n * xhi) if radiative else 0.0
        return ((power_compress-power_h2)/CV_H, -alpha_b*n*xe*xe,
                k_attach*n*xhi*xe, power_compress, power_h2)

    s = (T0, xe_initial, XH20, 0.0, 0.0)
    first_cross_myr = None
    min_T = T0

    def meets(t, y):
        return N0 * math.exp(q * min(t, duration)) > 100 and y[0] <= 500 and y[2] >= 1e-4

    ramp_entry = None
    for start, span, holding in ((0.0, duration, False), (duration, hold_myr * MYR, True)):
        if not span:
            continue
        h = span / nsteps
        for i in range(nsteps):
            t = start + i*h
            a = rhs(t, s, holding)
            b = rhs(t+h/2, tuple(v+h*k/2 for v,k in zip(s,a)), holding)
            c = rhs(t+h/2, tuple(v+h*k/2 for v,k in zip(s,b)), holding)
            d = rhs(t+h, tuple(v+h*k for v,k in zip(s,c)), holding)
            s = tuple(v+h*(k1+2*k2+2*k3+k4)/6 for v,k1,k2,k3,k4 in zip(s,a,b,c,d))
            if first_cross_myr is None and meets(t+h, s):
                first_cross_myr = (t+h)/MYR
            min_T = min(min_T, s[0])
        if not holding:
            ramp_entry = dict(T_K=s[0], x_e=s[1], x_H2=s[2])
    T, xe, xh2, work, loss = s
    thermal_change = CV_H * (T-T0)
    error = abs(thermal_change-work+loss)/max(abs(work), abs(loss), abs(thermal_change))
    end_rhs = rhs(duration + hold_myr * MYR, s, bool(hold_myr))
    t_cool_myr = CV_H*T/end_rhs[-1]/MYR if end_rhs[-1] > 0 else None
    return dict(T_K=T, min_T_K=min_T, x_e=xe, x_H2=xh2, n_H_cm3=N1,
                thermal_change_erg_per_H=thermal_change, pdv_work_erg_per_H=work,
                radiated_erg_per_H=loss, energy_relative_residual=error,
                H2_cooling_time_Myr=t_cool_myr, proxy_first_cross_Myr=first_cross_myr,
                at_ramp_end=ramp_entry)


def experiment():
    cases = []
    adiabatic_T = T0*(N1/N0)**(2/3)
    for duration in (2.0, 8.0, 24.0):
        for radiative in (False, True):
            all_steps = [integrate(duration, radiative, n) for n in (250, 500, 1000)]
            low, mid, high = all_steps
            deltas = {f: abs(high[f]-mid[f])/max(abs(high[f]), 1e-30)
                      for f in ("T_K", "x_e", "x_H2")}
            coarse_deltas = {f: abs(mid[f]-low[f])/max(abs(mid[f]), 1e-30) for f in deltas}
            assert max(deltas.values()) < 1e-4
            assert max(coarse_deltas.values()) < 1e-3
            assert all(row["energy_relative_residual"] < 1e-10 for row in all_steps)
            if not radiative:
                assert abs(high["T_K"]/adiabatic_T - 1) < 1e-9
                assert high["radiated_erg_per_H"] == 0
            cases.append(dict(duration_Myr=duration, radiative_H2=radiative, steps=1000,
                              result=high, fine_mid_relative_delta=deltas,
                              mid_coarse_relative_delta=coarse_deltas))
        assert cases[-1]["result"]["T_K"] < cases[-2]["result"]["T_K"]
    no_e = integrate(8, True, 1000, xe_initial=0.0)
    assert no_e["x_e"] == 0 and no_e["x_H2"] == XH20
    assert no_e["T_K"] > cases[3]["result"]["T_K"]
    plateau = []
    for hold in (0.25, 6.0):
        for radiative in (False, True):
            all_steps = [integrate(2.0, radiative, n, hold_myr=hold) for n in (250, 500, 1000)]
            _, mid, fine = all_steps
            delta = max(abs(fine[f]-mid[f])/max(abs(fine[f]), 1e-30)
                        for f in ("T_K", "x_H2", "x_e"))
            assert delta < 1e-4
            assert all(row["energy_relative_residual"] < 1e-10 for row in all_steps)
            if not radiative:
                assert abs(fine["T_K"]/adiabatic_T - 1) < 1e-9
            plateau.append(dict(hold_Myr=hold, radiative_H2=radiative,
                                steps_per_segment=1000, result=fine,
                                fine_mid_max_relative_delta=delta))
    for i in (0, 1):
        assert plateau[i]["result"]["at_ramp_end"] == plateau[2+i]["result"]["at_ramp_end"]
    assert plateau[-1]["result"]["T_K"] < plateau[1]["result"]["T_K"]
    return dict(adiabatic_exact_T_K=adiabatic_T, cases=cases, identical_2Myr_ramp_hold=plateau,
                no_electrons_8Myr_control=no_e)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    summary = json.dumps(experiment(), indent=2, allow_nan=False) + "\n"
    if args.json:
        args.json.write_text(summary)
    else:
        print(summary, end="")
