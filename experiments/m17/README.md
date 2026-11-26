# M17: from the bound envelope to a hydrostatic seed

[plan.json](plan.json) was frozen on 2026-11-26, before any M17 code, test or solver run; the commit that adds it is the freeze. It fixes the physics, the starting profiles, the known-answer tests and their tolerances, the six phase 1 and four phase 2 runs, the B1–B3 pass and fail rules, the literature comparison windows (comparison only), the cosmic-clock rule and the run budget. It also maps each acceptance line of the [specification](../../tabilet/memory-bank/milestone.md#m17---bridge-the-bound-envelope-to-a-hydrostatic-seed) and each of S04's B1–B3 criteria to a check.

**Not blind to scales.** The literature seed scale (about 0.005–0.01 M☉) and continuum trapping near central n ~ 10¹⁸ cm⁻³ were known from M14's report; no M17 value had been computed.

Choices made at freeze, with reasons:

- **Mass grid:** shell edges uniform in log enclosed mass from 2 × 10⁻⁵ M☉ × 256/N to 19,000 M☉, so the seed holds roughly 80, 165 and 330 shells at N = 256, 512 and 1,024.
- **Support test:** M14's `support`, thresholds unchanged. Its core boundary was M14's imposed EOS knee, which M17 does not have; here it is the first shell whose inner edge infalls supersonically. `min_core_radius` was in code units and is set to 0.
- **Sink at 10 AU:** a Lagrangian shell crosses a sink in about its mass over the inflow rate, so a 10 AU sink keeps phase 2 to a few thousand steps per run; a seed-sized sink would need about 10⁹.
- **Rotation as a diagnostic:** specific angular momentum is carried with no force, so every run gives the centrifugal radius for v_edge = 0, 1 and 4 km/s without extra runs.
- **CIA Rosseland bracket:** collision-induced absorption is gray; its Rosseland term is scaled by 0.1 and 10 in two phase 1 runs to bound the window effect of the real band.

Code, tests, runs and results follow in rows 2–7 of [status-M17.md](../../tabilet/memory-bank/status-M17.md).

## Row 2: EOS and opacity

[eos.py](eos.py) and [opacity.py](opacity.py), with [test_eos.py](test_eos.py) and [test_opacity.py](test_opacity.py) (33 tests, about 1.4 s):

```bash
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/m17
```

- **EOS.** H, H₂, H⁺, H⁻, e⁻ and neutral He per H nucleus, with M14's H₂ partition sum and equilibrium constant unchanged. Binding (−4.48 eV per H₂), ionization (+13.598 eV per H⁺) and the H⁻ affinity (−0.754 eV) each enter once. Statistical weights include nuclear spin, as M14's equilibrium constant does. The tests check that equilibrium balances the chemical potentials (H₂ = 2H, H = H⁺ + e⁻, H⁻ = H + e⁻). They also check that the entropy stays constant along an equilibrium adiabat, the 5/3 and 7/5 limits, and that γ falls below 4/3 during dissociation at 10¹⁶–10²² cm⁻³.
- **Opacity.** Planck and Rosseland means by quadrature on a grid in hν/kT (1,200 points plus each edge), converged to better than 0.5% against 4,800 points.

| Term | Source | Checked against full text | Validity used |
|---|---|---|---|
| H⁻ bound-free, free-free | John (1988), A&A 193, 189, Eqs. 3–6, Tables 2, 3a, 3b | Yes, 2026-11-26, from the ADS scan Peter downloaded (sha256 0690edd97eebfa79…, not committed). Every coefficient matches; they were first transcribed from the pyratbay code because ADS was failing for automated requests. | bf 0.125–1.6419 µm; ff λ ≥ 0.1823 µm, 1,400–10,080 K |
| H bound-free (n ≤ 8), free-free | Kramers forms, Gaunt factor 1; constants from CODATA | Derived (2.8154 × 10²⁹ and 3.692 × 10⁸ cgs) | Gaunt 1 overestimates the Lyman edge by about 26% |
| H₂ CIA (gray) | Ripamonti & Abel (2004), Eq. 36, A = 0.054, α = 4; Planck mean by Kirchhoff | Yes (arXiv astro-ph/0311355) | 400–7,000 K (their H₂–H₂ data range) |
| Rayleigh, atomic H | Lee & Kim (2004), Eq. 14, Table 1 c₀–c₉ | Yes (arXiv astro-ph/0402023) | ω/ω_l ≤ 0.6, held constant to the Lyman limit |
| Thomson | σ_T (CODATA) | — | — |
| Rayleigh, H₂ | Dalgarno & Williams (1962) | **No**: not retrieved (ADS failing for automated requests) | **left out** under the plan's citation rule; where the gas is opaque, the gray CIA term dominates it |

**How the validity clause is applied.** A term outside its stated range marks a shell model-limited if it carries at least 1% of either mean, and the shell's Planck optical depth to the edge is at least 0.01. A shell hotter than 2 × 10⁴ K (helium ionization omitted) is always marked. Thinner gas is not marked, because there the continuum enters only through the thin CIE power. Without the depth condition the whole 345 K envelope would be marked, since the CIA fit starts at 400 K. This rule was set before any run.

**Two findings from John (1988).**
- Table 1 (his recommended totals) disagrees with his Eqs. 3–4. Where free-free dominates (λ ≥ 1.8 µm), Eq. 6 reproduces Table 1 read in units of 10⁻²⁶ cm⁴ dyn⁻¹. Where bound-free dominates, Table 1 is a uniform 10× above Eqs. 3–4 + 6. Eqs. 3–4 are used, for three reasons:
  - they reproduce the free-free shares John states in his text (up to 34% at 10,080 K, about 6% at 5,040 K, under 1% at 2,520 K);
  - his Saha constant 0.750 equals (1/4)(h²/2πm_e k)^1.5/k;
  - the cross-section peaks at 3.99 × 10⁻¹⁷ cm² near 0.85 µm, as his text says.

  A test records the factor of 10.
- John says Eq. 6 reproduces Bell & Berrington "to 1% and better", but it misses his own Table 1 by up to 1.2% (the 2.5 µm row, digits re-read at 300 dpi). The test uses 1.5%.

John (1988) does not say whether Eq. 6 includes stimulated emission; it is used as given.
