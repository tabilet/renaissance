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

## Row 3: coupled collapse code

[collapse.py](collapse.py) is the spherical Lagrangian code; [vec.py](vec.py) holds array versions of the row 2 EOS and opacity and of the reused M12, M02 and M14 rate functions, each tested against its scalar original ([test_vec.py](test_vec.py)). [test_collapse.py](test_collapse.py) holds the plan's known-answer tests. These are code checks, not physical evidence.

```bash
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/m17      # all 61 M17 tests, about 11 minutes
```

**Each step**, split into three operators:
1. **Hydro.** A time-centred leapfrog. Pressure (gas, artificial viscosity and radiation E/3) and gravity are evaluated at mid-step, and the step iterates until the geometry and energy repeat to 10⁻¹². M14's `radial_accelerations` gives the pressure and viscosity terms. It is called with r̃² = (r₀² + r₀r₁ + r₁²)/3, so the pressure work equals P ΔV exactly. Gravity is −Gm/(r₀r₁), whose work equals the change of the edge potential −Gm·m_dual/r exactly. Kinetic, internal, radiation and potential energy are conserved to round-off: 2 × 10⁻¹⁶ of |W| over 3,000 steps of a polytrope.
2. **Chemistry** at fixed density and fixed total energy per gram. The binding energies sit inside that energy, so formation and dissociation change T, not the total.
   - **Kinetic shells:** M12's H⁻ route and recombination, and M14's three-body formation and dissociation, by backward Euler solved together with T.
   - **Equilibrium shells:** `eos.composition` at (n, T).
3. **Radiation.** Gray two-temperature flux-limited diffusion, solved implicitly in one tridiagonal system:
   - the Levermore–Pomraning limiter, with the Rosseland mean, and free streaming at the edge;
   - gas–radiation exchange through the Planck mean;
   - H₂ line cooling, linearized in T.

   Every joule exchanged or radiated is booked.

### Implementation choices made before any scored run

The plan does not fix the choices below; each was made in this row, before any scored run.

| Choice | What the code does | Why |
|---|---|---|
| Hydro integrator | Time-centred leapfrog with fixed-point passes. A step that does not converge, or would cross shells, is retried at half the time step, and the retries are counted. The plan said "explicit leapfrog". | Exact energy conservation. The plan's ledger is then a test of the operators, not of the integrator's truncation error. |
| Edge mass of the central sphere | Edge 1 carries 0.6 of the central shell's mass, not M14's 0.5. | The central sphere's pressure is its mass average (⟨r²⟩ = 3/5 r₁²). With a half share, edge 1 is about 20% out of hydrostatic balance in a uniform core at any resolution; 0.6 balances it as shells become thin. |
| Time step | Courant number 0.24 on \|v\| + c_s (the plan), plus M14's compression and acceleration criteria. At most 10% temperature change per step from radiation, and growth of at most 1.5× per step. | Plan, and stability of the implicit radiation step. |
| Sound speed | Adiabatic at frozen composition, √(γ_f P/ρ + 4E/9ρ). Used for the time step and for the support test's Mach numbers, sound-crossing time and supersonic core boundary. | Conservative for stability. The equilibrium sound speed is up to about 13% lower during dissociation. |
| Equilibrium switch | Enter when M14's relaxation measure (with the shell's free-fall time as M14's compression time) is at least 1,000 and \|x_eq − x\| < 0.003; leave below 100 (M14's exit). Shells at T ≥ 5,000 K are put in Saha equilibrium; those not otherwise relaxed are counted (`saha_forced`) as information. | M14's criteria, unchanged; the 5,000 K rule is the plan's. |
| Opacity | **Planck mean:** each absorption term is linear in one species product, so it is tabulated per unit product in T alone and evaluated with the shell's own composition; CIA is analytic. **Rosseland mean:** tabulated at LTE composition on log n 0–26 (step 0.1) by log T 1–5.3 (step 0.005); interpolation errs by at most 2% between nodes. **Kinetic shells:** H⁻ in its M12 steady state, for opacity only. | κ_R enters only the diffusion coefficient, and the limiter makes that independent of κ_R where the gas is thin. Where it is thick, the gas is in LTE. |
| Line cooling | M02's bridge evaluated at T clipped to its fit range, 10–10⁴ K. M12's rates use M12's own clip, 10–4,000 K. | The fit ranges. |
| Sink (phase 2) | The innermost active shell is carried rigidly by its outer edge (constant volume) and exerts no pressure. It is absorbed when its outer edge enters r_sink (the plan). | With a free inner edge, that edge fell to r = 0 inside the sink and the potential diverged. The first sink test showed an energy error of 2 × 10⁷ \|W\|. |
| B1 and stop diagnostics | Ṁ = −4πr²ρv on edges (edge density the average of its two shells), interpolated linearly in log r. "Bound" uses v²/2 + thermal + radiation − Gm/r at the shell centre, with chemical binding excluded. | Plan B1 measure and phase 2 stop. |
| Restart | `save` and `load` write and read the full state as `.npz` with JSON metadata; a restarted model steps bit-identically. | Phase 2 starts from saved phase 1 states. |

**Differences from reused code.** Reused functions are imported unchanged. Where one could not serve, M17 has its own:
- **Gravity:** −Gm/(r₀r₁) instead of M14's −Gm/r², for exact work.
- **Central edge share:** 0.6 instead of 0.5.
- **Inner sink edge:** carried rigidly (M14 has no sink).
- **Vectorized ports in `vec.py`:** M12's `reaction_coefficients`, M02's `h2_power_per_molecule`, M14's line LTE power, three-body rates and relaxation measure. They are checked against the scalar originals to 10⁻⁶ or better. M14's scalar `chemical_rates` overflows in `math.exp` for arrays at low T.
- **`forms`:** `"m14"` swaps in M14's line and CIE cooling and its neutral-only composition. `"m12"` swaps in M12's line cooling and returns the H₂ formation heat that M12 does not have. Both are used only in the consistency tests.
- **No CMB term.** The plan sets the radiation background to zero, so the M12 comparison runs M12 with `cmb=False`.

### Known-answer tests

| Test | Set-up (choices not fixed by the plan) | Result |
|---|---|---|
| Polytropes n = 1.5, 3 | Lane–Emden solution truncated at 0.7 ξ₁, radius grid log-spaced from 0.1 of the edge, external pressure set for discrete balance at the edge; ideal gas γ = 1 + 1/n; N = 256; 5 sound crossings | n = 1.5: rms residual ≤ 3 × 10⁻⁵, drift 6 × 10⁻⁵. n = 3: rms ≤ 2.1 × 10⁻⁴, drift 0.29%. Truncated at 0.9 ξ₁, the n = 3 sphere breathes slowly (a nearly neutral γ = 4/3 mode) and drifts 4.9%; 0.8 gives 1.4%, 0.7 gives 0.29%. The 0.7 truncation was chosen for that reason. |
| Bonnor–Ebert ξ = 5 | Equilibrium edge pressure held fixed, every density raised 1% by homologous compression, N = 256 | Within 5% for 5 sound crossings |
| Bonnor–Ebert ξ = 8 ([amendment 1](plan.json)) | As above, inner edge at 0.03 ξ_max. Linear mode: radial wave equation shot for σ², Lagrangian δP = 0 at the edge; ξ = 6.45 gives σ² = 2 × 10⁻⁵ (marginal) | **(a)** The eigenmode seeded at 10⁻⁴ grows with e-folding time 3.11 central free-fall times, against 3.145 from linear theory. **(b)** From +1%, ×100 at 14.4 free-fall times (limit 15; the linear estimate is 14.5) |
| Larson–Penston ([amendment 2](plan.json)) | ξ = 8, N = 512, log-mass grid from 10⁻⁷ of the mass, +10% start, scored at 10¹⁰ × the starting central density | At 10¹⁰: peak ρr²/(c_s²/2πG) 4.00; within 30% of 4.43 over 3.09 decades (need 1); peak infall 2.84 c_s (need 2.5–3.6). The same run gave 0.81 decades and 2.18 c_s at 10⁶ and 1.87 and 2.57 at 10⁸. At 10⁶, separate runs at N = 512 and 1,024, and with and without artificial viscosity, agree within 0.05 in ρr². About 400 s. |
| Diffusion | Static uniform sphere, constant κ, κ_P = 0, Gaussian σ 0.03 R → 0.1 R, 2,000 fixed steps, N = 256 | L2 error within 2%; energy closed to 10⁻¹⁰ |
| Energy ledger | Adiabatic collapse (primordial EOS, chemistry and radiation off) to 1.2 free-fall times; full physics with kinetic chemistry (10¹² cm⁻³, 1,000 K) and in equilibrium (10¹⁷ cm⁻³, 2,000 K) to 0.9 free-fall times; every other dynamic test | Within 10⁻³ and 10⁻² of max \|ΔW\| |
| Chemistry vs M14 | M14 `run()` density path, 3,001 steps uniform in ln n, `forms="m14"`, ionization off | T within 0.3%, x_H₂ within the plan tolerance |
| Chemistry vs M12 | M12 `evolve(cmb=False)`, 2,000 steps, `forms="m12"` | T within 0.16%, x_H₂ within 0.20%. With M17's own formation heat the T miss is 1.16%, beyond the 1% tolerance. That difference is physics M12 leaves out, recorded here as information. |
| Sink | Isothermal 1 M☉ sphere, sink at 0.02 R after 0.9 free-fall times | Mass budget closed to 10⁻¹⁰, ledger to 10⁻⁶ of \|W\|, absorbed masses increase |
| EOS check (B2) | 20 full-physics steps | Pressure equals `eos.pressure` at the shell's (n, T, composition) to 10⁻⁹ |
| Support | M14 thresholds unchanged; a static polytrope core inside a supersonic envelope | The core boundary falls on the first shell whose inner edge is supersonic; first confirmation after one sound crossing |
| Diagnostics | Inflow rate, bound mass, entropy, model-limited flag, restart | Each against an independent formula; restart bit-identical |

**Findings from building the tests**, each recorded before any scored run:
- **Bonnor–Ebert at ξ = 8 could not pass as first frozen** (×100 within 3 free-fall times). The independent linear calculation proves that impossible from a 1% perturbation.
- **The approach to Larson–Penston is slow.** At 10⁶ × the starting central density, a converged run gives a peak ρr²/(c_s²/2πG) of 3.34 and a peak infall of 2.17 c_s. Both rise steadily, reaching 4.11 and 2.96 by 10¹². Peter approved both amendments on 2026-11-26.
- **The first sink implementation was wrong.** It left the innermost edge free, and that edge fell through r = 0.
- **The first Bonnor–Ebert set-up raised the external pressure** along with the compression, which shifts the sphere's equilibrium. That is not the plan's "bounded by their edge pressure".

## Row 4: phase 1 runs

[run.py](run.py) builds each run's starting state from the M13 envelope, steps it, and stops at the first of:
- first confirmed support;
- 3 initial free-fall times (1.34 Myr);
- 5 × 10⁶ steps;
- 24 h wall time.

It writes the results and scores the B3 seed terms. [test_run.py](test_run.py) checks four things:
- the starting states against the envelope and the plan;
- the rigid-rotation j against a quadrature;
- that an interrupted and resumed run matches an uninterrupted one bit for bit;
- the B3 arithmetic.

```bash
# on yixin, from /srv/kinet-data/renaissance/m17/code (the modules below, copied with hashes checked)
OPENBLAS_NUM_THREADS=2 nice -n 10 /srv/kinet-data/renaissance/venv/bin/python -m experiments.m17.run base_512 --out ../runs/base_512
python -m experiments.m17.run base_512 --out ../runs/base_512 --resume      # only after a host interruption
python -m experiments.m17.run score --runs ../runs/base_256 ../runs/base_512 ../runs/base_1024
```

**Outputs per run.**
- `initial.npz`: the starting edges, masses and j per shell for v_edge = 0, 1 and 4 km/s.
- `history.json`: the central state, time step, retries, energy ledger and support status. One row every 1,000 steps and every 0.05 dex of central density.
- `final_state.npz`: the end state that phase 2 restarts from.
- `tracker.pkl`: the support tracker at the end.
- `result.json`: the stop reason, the seed record, code hashes and versions.

A checkpoint is written every 30 minutes and whenever a run stops at a limit. A resume refuses to continue if any frozen module's hash has changed.

**Seed record.** It follows the plan's seed definition at first confirmed support:
- tracked inner mass and radius;
- central ρ and T;
- s(m)/R per shell (`eos.entropy_per_gram_over_R`);
- the model-limited mass fraction;
- the number of shells forced into Saha equilibrium.

**Host.** yixin, Python 3.14.4 and NumPy 2.3.5 as on the local machine. SciPy 1.18.1 is in `/srv/kinet-data/renaissance/venv`, installed with Peter's approval on 2026-11-27. The m17 suite passed there (65 tests, 1,032 s) before the first scored run.

### Radiation solve amendment (2026-11-27)

`be_512` attempt 1 crashed on its first step with `LinAlgError: singular matrix` in the radiation solve. The cause:
- At the start the radiation field is flat, so every flux-limiter gradient is exactly zero and the limiter takes its diffusion value 1/3.
- In optically thin gas the edge couplings then reach about 1e69. Each row's excess over its couplings (V/dt + dm B) is lost to rounding when the diagonal is assembled: −1.1e-16 of the diagonal.
- The system was near-singular on both hosts. The Bonnor–Ebert grid differs between yixin and this machine by 9e-13, from rounding in the profile solve, and only yixin's grid gives a zero pivot. The uniform grids are bit-identical.

Plan amendment 3, approved by Peter, replaces `scipy.linalg.solve_banded` with `collapse.diffusion_solve`. It is Gaussian elimination on the same matrix, carrying each eliminated row's excess separately, so the excess is never added to and subtracted from the couplings. The equations and discretization are unchanged.

Two class O tests went red on the original code and green after the change:
- `test_flat_field_in_thin_gas_steps_from_recorded_grid` steps once from yixin's grid. The grid is in [fixtures/be_512_yixin_initial.npz](fixtures/be_512_yixin_initial.npz): r, v and dm copied from that run's `initial.npz`.
- `test_solve_keeps_row_excess_far_below_couplings` uses couplings of 1e69 against an excess of 1, and an ordinary system against banded elimination to 1e-12.

**Effect on runs under the original code**, from a 60-digit solve of the systems those runs assembled:
- At step 1, radiation energy is off by 6% (`base_512`), but aT⁴/E ≈ 4.5e18, so the gas exchange error is 0.
- At the mid-run checkpoints of `base_256` (step 302,562) and `base_1024` (step 332,229), the energy error is at most 5e-9, and the gas exchange error is at most 1.4e-5 of cooling plus exchange.
- After 3,000 steps of `base_512` the two codes agree to 4e-15 in radius, 8e-12 in velocity and 4e-14 in temperature. The radiation energy differs by 4e-7, which is the original solve's error.

Runs already under the original code are therefore kept. `base_256`, `base_512`, `base_1024`, `cia_lo_512`, and `cia_hi_512` (queued before the change) use `collapse.py` 7ed973ac…; all five start from the uniform grid, which is bit-identical on both hosts. `be_512` attempt 2 and the phase 2 runs use the amended module, from a separate code directory on yixin. Each `result.json` records its hashes. The new solve costs 2–5% per step.
