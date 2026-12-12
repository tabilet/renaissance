# M17: from the bound envelope to a hydrostatic seed

[plan.json](plan.json) was frozen on 2026-11-26, before any M17 code, test or solver run; the commit that adds it is the freeze. It fixes the physics, the starting profiles, the known-answer tests and their tolerances, the six phase 1 and four phase 2 runs, the B1–B3 pass and fail rules, the literature comparison windows (comparison only), the cosmic-clock rule and the run budget. It also maps each acceptance line of the [specification](../../tabilet/docs/history/status-M17.md) and each of S04's B1–B3 criteria to a check.

**Not blind to scales.** The literature seed scale (about 0.005–0.01 M☉) and continuum trapping near central n ~ 10¹⁸ cm⁻³ were known from M14's report; no M17 value had been computed.

Choices made at freeze, with reasons:

- **Mass grid:** shell edges uniform in log enclosed mass from 2 × 10⁻⁵ M☉ × 256/N to 19,000 M☉, so the seed holds roughly 80, 165 and 330 shells at N = 256, 512 and 1,024.
- **Support test:** M14's `support`, thresholds unchanged. Its core boundary was M14's imposed EOS knee, which M17 does not have; here it is the first shell whose inner edge infalls supersonically. `min_core_radius` was in code units and is set to 0.
- **Sink at 10 AU:** a Lagrangian shell crosses a sink in about its mass over the inflow rate, so a 10 AU sink keeps phase 2 to a few thousand steps per run; a seed-sized sink would need about 10⁹.
- **Rotation as a diagnostic:** specific angular momentum is carried with no force, so every run gives the centrifugal radius for v_edge = 0, 1 and 4 km/s without extra runs.
- **CIA Rosseland bracket:** collision-induced absorption is gray; its Rosseland term is scaled by 0.1 and 10 in two phase 1 runs to bound the window effect of the real band.

Code, tests, runs and results follow in rows 2–7 of [status-M17.md](../../tabilet/docs/history/status-M17.md).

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

# in this repository, from the root: verify the copies in runs/ and rebuild the phase 1 record
python -m experiments.m17.phase1 --check     # exit 0 when phase1-results.json matches a fresh summary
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

### Hot centre (diagnosis, 2026-11-27)

While `base_256` stalled, its centre was found hotter than a free-fall parcel from about 10⁹ cm⁻³. Only comparison quantities were read; no seed mass or radius.
- **Central track (`base_256`):** in chemical equilibrium from 10¹³ cm⁻³ (x_H₂ at its equilibrium value). H₂ is gone by 10¹⁷; the centre reaches 68,000 K at 10²¹ with x_e 0.87.
- **Thermochemistry is not the cause:** M17's one-zone run on M14's free-fall path gives 2,085 K and x_H₂ 0.44 at 10¹⁵.
- **Compression:** the centre compresses 2–4× faster than free fall at the same density; Larson–Penston theory gives about 3.
- **Artificial viscosity:** its work is 3–7% of the pressure work in the collapsing centre (`base_512`, `base_1024` checkpoints), falling with resolution.

No code defect was found: the hot path follows from the runaway compression of this starting state. Peter approved the remediation on 2026-11-27: keep the frozen rules, no code change or rerun, report the results as reduced-model-limited; any physics fix is a new milestone (M19 adds helium ionization).

### Phase 1 results

All six runs ended by 2026-11-28 14:02 UTC. Seed masses and radii were first read on 2026-11-29 at 00:44 UTC, after the last run ended. While runs were going, no seed mass or radius was read; the reads made for the diagnoses are recorded in the status file.

**Run records.** [runs/](runs/) holds each run as written on yixin. [runs/SHA256SUMS](runs/SHA256SUMS) lists all 50 files there, hashed on yixin before copying. The copies match it. Two changes from yixin's layout:
- each `history.json` is stored as `history.json.gz` (`gzip -n -9`), and its hash is checked after decompression;
- the 30-minute checkpoints (`checkpoint.pkl`, `checkpoint_state.npz`) are not copied. They are superseded by `final_state.npz`, and for the two deadline runs `checkpoint_state.npz` is identical to it. The originals were kept on yixin under `/srv/kinet-data/renaissance/m17/runs/` until 2026-11-29, when they were deleted on Peter's approval after `sha256sum -c` of [runs/SHA256SUMS](runs/SHA256SUMS) passed for every file there; their hashes stay in that manifest.

`be_512_attempt1/` keeps the crashed attempt's `initial.npz` and log. [phase1.py](phase1.py) verifies the copies, applies the plan's qualification rule, scores B3 with `run.score` unchanged, and writes [phase1-results.json](phase1-results.json); [test_phase1.py](test_phase1.py) checks it and that the committed record matches a fresh summary.

**Runs.** All six qualify under the plan (energy ledger ≤ 10⁻², radii increasing, every shell's mass unchanged, no non-finite state). The equilibrium solver's warm-start array `y` is NaN by design (`collapse.py`) on shells never in equilibrium; that is not state, and it is finite on every equilibrium shell.

| Run | `collapse.py` | End | Steps | t / t_ff | Wall (h) | Retries | Worst ledger | Centre at end |
|---|---|---|---|---|---|---|---|---|
| `base_256` | 7ed973ac | 24 h wall limit, **no seed by deadline** | 4,969,134 | 0.5420 | 24.0 | 17 | 3.9 × 10⁻⁸ | 2.0 × 10²¹ cm⁻³, 128,000 K |
| `base_512` | 7ed973ac | confirmed support | 355,169 | 0.5444 | 1.74 | 142 | 3.9 × 10⁻⁸ | 1.2 × 10²¹ cm⁻³, 104,000 K |
| `base_1024` | 7ed973ac | confirmed support | 839,412 | 0.5456 | 4.87 | 1,006 | 2.3 × 10⁻⁷ | 1.6 × 10²¹ cm⁻³, 127,000 K |
| `be_512` (attempt 2) | 7f5470f1 | 24 h wall limit, **no seed by deadline** | 4,406,736 | 0.3500 | 24.0 | 166 | 9.5 × 10⁻¹⁴ | 1.2 × 10²² cm⁻³, 148,000 K |
| `cia_lo_512` | 7ed973ac | confirmed support | 363,191 | 0.5444 | 1.84 | 132 | 4.0 × 10⁻⁸ | 9.1 × 10²⁰ cm⁻³, 86,000 K |
| `cia_hi_512` | 7ed973ac | confirmed support | 356,836 | 0.5444 | 1.54 | 139 | 4.0 × 10⁻⁸ | 1.0 × 10²¹ cm⁻³, 101,000 K |

The two deadline runs reached high central density, but their time steps fell to about 15 s (`base_256`) and 3 s (`be_512`), and the support test never held in any saved history row. At its last step `be_512` failed on inner Mach (1.01; limit 0.25), with the force residual 0.022 and viscous fraction 0.034 passing; `base_256`'s test could not be evaluated (too few interior or rim edges at N = 256). Under `phase_1.deadline` both are recorded as no seed by deadline and are not rerun. Class R use: row 4 consumed 2 of its 3 attempts, and 7 of the plan's 12 solver runs: the 6 planned plus 1 spare for `be_512` attempt 2. Phase 2's 4 planned runs would leave 1 spare.

**Seeds at first confirmed support.**

| Run | Mass (M☉) | Radius (cm) | Shells | ρ_c (g cm⁻³) | T_c (K) | Model-limited mass | s(0)/R | s(edge)/R |
|---|---|---|---|---|---|---|---|---|
| `base_512` | 0.0598 | 3.52 × 10¹¹ (5.07 R☉) | 209 | 2.69 × 10⁻³ | 103,700 | 100% | 20.88 | 23.98 |
| `base_1024` | 0.0592 | 2.83 × 10¹¹ (4.07 R☉) | 436 | 3.45 × 10⁻³ | 127,000 | 100% | 21.00 | 23.11 |
| `cia_lo_512` | 0.0650 | 4.80 × 10¹¹ (6.90 R☉) | 211 | 2.03 × 10⁻³ | 85,700 | 100% | 20.83 | 25.17 |
| `cia_hi_512` | 0.0650 | 3.91 × 10¹¹ (5.61 R☉) | 211 | 2.23 × 10⁻³ | 100,600 | 100% | 21.11 | 24.46 |

**B3 (seed terms), scored by the frozen rule.**
- Seed mass: |X(1024) − X(512)| / X(1024) = 1.0%, within the 20% tolerance.
- Seed radius: 24.3%, outside the tolerance, so it is **resolution-limited**.
- Because the radius is, the plan labels **the seed resolution-limited, and the literature seed stays the only usable one**.
- The 256 to 512 trend (information) cannot be given: `base_256` has no seed.
- The sink-rate windows of B3 belong to phase 2 (row 5).

**Findings for the next rows (not scored here).**
- **Model-limited seeds.** Every seed shell is between 39,000 and 127,000 K, above 2 × 10⁴ K, the plan's limit for omitted helium ionization, so 100% of each seed's mass is model-limited. That meets B2's fail clause ("more than half of the seed mass model-limited"); B2 is scored in row 5.
- **CIA bracket.** Scaling the CIA Rosseland term by 0.1 or 10 moves the seed radius by +36% and +11% against `base_512`. Both variants hold two more shells than `base_512`, so their seed masses are equal at +8.7%. The tracked mass is a whole number of shells.
- **Rotation bracket (information).** Each shell keeps the j of rigid rotation from the start. For the seed's own material at first support, the largest centrifugal radius j²/(Gm) is 3,000–5,000 × the seed radius at v_edge = 1 km/s and 48,000–79,000 × at 4 km/s; it equals the seed radius only below v_edge ≈ 0.014–0.018 km/s. The plan's B2 verdict uses the material that reaches the sink in phase 2, which starts farther out and so carries more j.
- **Phase 2 starts.** The plan restarts `base_256`, `base_512`, `base_1024` and `be_512` from their phase 1 end states. Two of those end states have no confirmed support.

## Row 5: phase 2 sink runs

Row 5 is worked by Claude Duet after local Claude Code's handoff (`tabilet/comms/to-duet.md`, 2026-11-29 01:00 UTC). Results are under [Phase 2 results](#phase-2-results).

**Host (plan amendment 4, Peter, 2026-11-29).** Phase 2 may also run on Claude Duet's cloud machine: Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1 (installed with Peter's approval on 2026-11-27), against yixin's Python 3.14.4 and NumPy 2.3.5. Outputs and 30-minute checkpoints go to `/mnt/project-files/m17/<run>_phase2`, which outlives the session; a run interrupted by a host replacement is resumed, not restarted. The m17 suite passed there on 2026-11-29 (71 tests, 296 s) before the driver was added.

```bash
export OPENBLAS_NUM_THREADS=1
python -m experiments.m17.phase2 base_512                     # writes /mnt/project-files/m17/base_512_phase2
python -m experiments.m17.phase2 base_512 --resume            # only after a host interruption
python -m experiments.m17.phase2 score --runs DIR1 DIR2 ...   # B1, B3 sink windows
```

**Driver.** `phase2.py` imports `collapse.py` (amended, 7f5470f1…) and `run.py` unchanged. It checks the start state against `runs/SHA256SUMS`, creates the sink at 10 AU with `Collapse.create_sink`, and steps to the first of the plan's stops (sink 100 M☉, 1 Myr after sink creation, no bound infalling shell, 5 × 10⁶ steps, 24 h wall). Each saved row holds the mass budget split into sink, bound infalling, bound outflowing and unbound mass, the inflow rate at the plan's radii from `Collapse.inflow_rates`, and the energy ledger against the phase 1 starting W. Progress lines show time, steps and time step only, since the sink mass and the rates are scored. `test_phase2.py` checks it on synthetic isothermal collapses only.

Choices the plan leaves open, made before any phase 2 run:
- The 5 × 10⁶ step limit counts phase 2 steps, not the phase 1 counter carried in the state.
- `Collapse.inflow_rates` returns no value at 10 AU itself, because every active edge lies outside the sink. The "rate at the sink" is therefore the sink's own rate from its mass history, as the plan also names; its time integral equals the sink's mass gain by construction, so that B1 closure is satisfied trivially. The mass-budget closure (10⁻¹⁰) also holds by construction in 1D unless mass is lost; what it adds is that every active shell is classed as bound infalling, bound outflowing or unbound, so outflow is measured, not assumed zero.
- B3's time-averaged sink rate in a window is the mass gained between the first absorptions that reach the window's two edges, over the time between them. A window the sink never reaches is missing, so that quantity is resolution-limited by the plan's rule.
- B2's rotation verdict uses every shell absorbed while the sink mass is at most 42.5 M☉, including those absorbed when the sink is created, with the enclosed mass at the shell centre as `phase1.rotation` uses.

**Runs without a seed (plan amendment 5, Peter, 2026-11-29, "Run all four").** `base_256` and `be_512` reached no confirmed support in phase 1. They restart from their deadline end state with the same sink, as information only: B1 and B3 are scored on `base_512` and `base_1024`, `base_256` gives the 256 to 512 trend, and `be_512` shows how the inflow depends on the starting profile. B2's uncertainty is the `base_512` to `base_1024` difference alone; the `be_512` term is unavailable. Each `result.json` records its role and start.

### Phase 2 results

One attempt, 2026-11-29: all four runs started at 01:38 UTC on the cloud machine (Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1) with `phase2.py` 602d78dc… and `collapse.py` 7f5470f1…, one thread each. Every run stopped at the plan's first stop, a sink of 100 M☉, within 12–18 s of wall time. Progress lines were the only look while they ran; the sink masses and rates were first read after all four had ended. Class R: 1 attempt of 3 for phase 2, 11 of 12 runs used.

```bash
export OPENBLAS_NUM_THREADS=1
python -m experiments.m17.phase2_record            # rebuild phase2-results.json from runs/
python -m experiments.m17.phase2_record --check    # compare with the committed file
```

`phase2_record.py` checks the copies in `runs/<run>_phase2/` and `runs/<run>_phase2.log` against `runs/SHA256SUMS-phase2`, taken in `/mnt/project-files/m17/` when the runs ended: 16 files match; the 8 checkpoints are identical to each run's `final_state.npz` and were not copied. It scores with `phase2.score` unchanged and writes [phase2-results.json](phase2-results.json). `test_phase2_record.py` checks the committed record against a fresh summary.

| Run | Role | Sink at creation | Steps | Years from sink to 100 M☉ | Rate 1–10 M☉ | Rate 10–42.5 M☉ |
|---|---|---|---|---|---|---|
| `base_256` | information | 2.00 M☉ (143 shells) | 216 | 106.5 | 0.67 M☉/yr | 0.86 M☉/yr |
| `base_512` | scored | 1.70 M☉ (289 shells) | 461 | 56.5 | 0.95 M☉/yr | 1.61 M☉/yr |
| `base_1024` | scored | 2.31 M☉ (606 shells) | 833 | 31.1 | 1.76 M☉/yr | 2.73 M☉/yr |
| `be_512` | information | 0.77 M☉ (270 shells) | 566 | 531.7 | 0.20 M☉/yr | 0.20 M☉/yr |

- **Qualification.** All four qualify: worst energy ledger 1.4 × 10⁻¹⁰ (limit 10⁻²), no shell crossing, no non-finite value. `collapse.py` books the energy of absorbed shells to the sink, so the phase 2 ledger checks the active gas only.
- **B1 passes.** The mass budget (sink, bound infalling, bound outflowing, unbound) closes to 2.5 × 10⁻¹⁶ of the initial mass at every saved row (limit 10⁻¹⁰), and the sink rate is recorded to the stop. Bound outflowing and unbound mass are measured and stay zero at every saved row; about 18,900 M☉ is still bound and infalling at the stop. The sink-rate integral closes by construction (see the choices above).
- **B3 fails.** Between 512 and 1,024 the window rates differ by 46% (1–10 M☉) and 41% (10–42.5 M☉), against the 20% tolerance, and the 0.1–1 M☉ window is missing in every base run because the sink already holds 1.7–2.3 M☉ when it is created. The rates rise with resolution (256 → 512 → 1,024), so none of them is converged. The frozen window rule starts the 1–10 M☉ window at the creation instant, so it counts the 0.7–1.3 M☉ the sink takes at once; leaving that out (information, review finding 2026-11-29) gives 0.89 and 1.50 M☉/yr, still 41% apart, so the verdict is unchanged. All three windows are labelled resolution-limited, as is phase 1's seed radius (24%); only the seed mass (1.0%) is within tolerance, so the seed is resolution-limited and the literature seed stays the only usable one.
- **B2 fails** by its own clause: 100% of the seed mass is model-limited in `base_512` and `base_1024` (limit: more than half). Reported, as the plan asks: seed 0.0598 and 0.0592 M☉, 3.5 and 2.8 × 10¹¹ cm; uncertainty from the 512 to 1,024 difference, 1.0% in mass, 24% in radius and 3.8% in edge entropy; the `be_512` term is unavailable (amendment 5). The CIA bracket (×0.1, ×10) gives 0.065 M☉ both, at 4.8 and 3.9 × 10¹¹ cm. The entropy contrast s(m)/R − s(0)/R at the seed edge is 3.1 and 2.1, about 1% of S01's 7.488 (m / 0.01 M☉)² there (257); the EOS differs, so this compares shapes only.
- **Angular momentum.** For the material reaching the sink up to 42.5 M☉ (366 shells at 512, 740 at 1,024), the largest centrifugal radius is 3.6–4.4 × 10⁴ × the seed radius at v_edge = 1 km/s and 5.7–7.0 × 10⁵ × at 4 km/s: a disk forms and the spherical tracks do not apply. Spherical applies only for v_edge below about 0.005 km/s, including v_edge = 0.
- **Information runs.** `be_512` stops at the same 102.09 M☉ as `base_512` because both use the same 512-shell mass grid and the sink takes whole shells. It accretes 5–8 times more slowly than the uniform runs (0.47, 0.20 and 0.20 M☉/yr in the three windows), and its sink starts at 0.77 M☉, so its 0.1–1 window exists (0.13 M☉/yr after creation; the frozen rule's 0.47 includes the creation mass). `base_256` continues the rising trend with resolution.

**For row 6.** The sink rates of 0.2–2.7 M☉/yr are far above the inflow at 0.1–1 pc in the same runs (about 0.03 M☉/yr uniform, 0.11 M☉/yr Bonnor–Ebert-like at the sink's creation), so the sink empties a dense inner region built during phase 1 rather than a steady envelope inflow. The literature comparison and the cosmic clock should treat these rates as reduced-model results that are not converged.


## Row 6: literature comparison and cosmic clock

Comparison only (plan `literature_comparison`, `cosmic_clock`): nothing here gates B1–B3 or was tuned toward.

```bash
export OPENBLAS_NUM_THREADS=1
python -m experiments.m17.compare            # write compare-results.json and track.svg
python -m experiments.m17.compare --check    # compare with the committed files
```

**Source check (2026-11-29).** Every window value recorded in `docs/m14-primordial-protostar.md` was found in the full texts, so none is dropped. Omukai & Nishi (1998) give a core of about 5 × 10⁻³ M☉ at about 10⁻² g/cm³ (abstract, §3.2, §4; §3.2 also gives n_c ≈ 10²² cm⁻³ and 3 × 10⁴ K) and no radius. Yoshida, Omukai & Hernquist (2008, p. 5) give 0.01 M☉, about 5 × 10¹¹ cm, n_c about 10²¹ cm⁻³ with T well above 10⁴ K, and gas "completely optically thick" to continuum at n ≈ 10¹⁸ cm⁻³ (the docs say "near-total"; the value stands). Omukai & Nishi's own continuum opacity point, 3 × 10¹⁶ cm⁻³ and 2,000 K, is a different event in a different calculation and is shown as information.

| Quantity | Window | `base_512` | `base_1024` | CIA ×0.1, ×10 | In window |
|---|---|---|---|---|---|
| Seed mass | 0.0017–0.03 M☉ | 0.0598 | 0.0592 | 0.065, 0.065 | no (2× above the top) |
| Seed radius | 1.7 × 10¹¹–1.5 × 10¹² cm | 3.5 × 10¹¹ | 2.8 × 10¹¹ | 4.8, 3.9 × 10¹¹ | yes |
| Central density at support | 10⁻³–10⁻¹ g/cm³ | 2.7 × 10⁻³ | 3.5 × 10⁻³ | 2.0, 2.2 × 10⁻³ | yes |
| Continuum trapping n_c | 10¹⁷–10¹⁹ cm⁻³ | not measured | not measured | not measured | — |

- **Continuum trapping is bounded, not measured.** The phase 1 history records the central track but no optical depth, so the density at which the central Planck-mean optical depth first exceeds 1 cannot be read back. At the end of phase 1 that depth is 4–7 × 10¹³ (5 × 10¹⁴ in `be_512`), so the crossing came earlier than n_c ≈ 10²¹ cm⁻³. Measuring it would need a phase 1 replay that records the depth, which would use the last spare run of the 12.
- **Track.** [track.svg](track.svg) plots central T against n_H for all six phase 1 runs, beside the points the two papers state in their text. No curve was traced from Omukai & Nishi's Fig. 3a; Yoshida et al. have no central T–n figure (their Fig. 2 is radial profiles). The M17 centres are about twice as hot as Omukai & Nishi's text points from 10¹¹ to 3 × 10¹⁶ cm⁻³ (`base_512`: 1,750 K against 900 K, 3,760 K against 2,000 K; `be_512` is closer, 1,510 and 2,900 K), and reach about 10⁵ K by support, against their 3 × 10⁴ K at 10²² cm⁻³. That is the hot centre diagnosed in row 4 (runaway compression of this starting state). A hotter centre needs more mass for pressure support, which is consistent with the seed being 6–12 times the literature masses, but no run here isolates that cause.

**Cosmic clock** (M13's `clock.py`, unchanged; envelope at 138.552 Myr, z 23.7942; the clock gives the same age at that z to 10⁻⁸ Myr). Sink creation is at the end of phase 1:

| Run | Sink created | Sink at 42.5 M☉ | Stop (100 M☉) | Bound infalling at stop |
|---|---|---|---|---|
| `base_512` | 138.795 Myr, z 23.7655 (0.2428 Myr after the envelope) | 30.7 yr later | 56.5 yr after creation | 18,898 M☉ |
| `base_1024` | 138.795 Myr, z 23.7654 (0.2433 Myr) | 17.0 yr later | 31.1 yr | 18,899 M☉ |
| `base_256` (information) | 138.794 Myr (phase 1 deadline) | 52.3 yr later | 106.5 yr | 18,894 M☉ |
| `be_512` (information) | 138.708 Myr (phase 1 deadline) | 218.2 yr later | 531.7 yr | 18,898 M☉ |

The envelope never stops supplying the sink within the runs: every run stops at a 100 M☉ sink with about 18,900 M☉ still bound and infalling, so the supply end is not reached and S02's 42.5 M☉ is delivered within 17–220 years of sink creation. With no feedback and spherical infall this is an upper bound on supply, and it times mass delivery only, not the start of hydrogen burning. Because the sink rates are not converged (row 5), these delivery times are reduced-model results that shorten as resolution rises.
