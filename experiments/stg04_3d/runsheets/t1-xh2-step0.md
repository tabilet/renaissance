# Run sheet: T1 step 0, the starting-H₂ sensitivity check (x_H₂ recompute plan §2 step 0)

**Status:** written, not run. Peter approved the design and its decision rule on 2026-12-20 at
17:06 UTC ("Approve the design"). That yes covers this design only. Running it is part of the T1
request, which needs Peter's own yes; nothing here is built, downloaded or run before it. This
sheet freezes every input, history, sample point, control, label and limit before any output
exists. Revised for Dots' review of 17:11 UTC.

- **What it does:** one-zone Grackle with the run's own chemistry settings, from z = 200 to 30
  on the mean-density history and then through three named compression fixtures at z = 30, with
  the starting x_H₂ at 0.1, 1 and 10 × 4 × 10⁻¹⁰ and the CMB photo-rates for H⁻ and H₂⁺ off (as
  the run is now) and on. It screens whether the seed or the missing rates change the cooling
  results, under the approved rule. It changes no setting of the run.
- **Driver:** `t1/grackle_onezone.c`, a small C program built in T1's `build` step with the same
  compiler against the T1 Grackle install (`/srv/kinet-data/renaissance/stg04-3d/opt/grackle`),
  its binary hashed in the build record. It reads a plain-text table (one row per step: the
  step's end time in s, n_H in cm⁻³, z, T in K or −1 when T responds), performs each step as
  below, and writes every row's state. The Python side (`t1/xh2_step0.py`) writes the tables,
  runs the driver and judges. The table-free Grackle cooling check Peter chose (Request 4,
  decision 1) uses the same driver.
- **Grackle settings:** those of the run (`params/generator`): `primordial_chemistry = 2`,
  `with_radiative_cooling = 1`, `cmb_temperature_floor = 1`, `Compton_xray_heating = 0`,
  `metal_cooling = 0`, `UVbackground = 0`, `h2_on_dust = 0`, `HydrogenFractionByMass = 0.755`
  (`params/generator.ADDED`, Y = 0.245), every other parameter at Grackle 3.4.0's default; no data
  file is set. The driver prints its parameter set with Grackle's own `show_parameters`, and it
  must equal, apart from the units and `comoving_coordinates`, the set Grackle prints on the root
  when the T1 Enzo build starts a run (Enzo sets `grackle_verbose` on the root,
  `enzo.C:294-297`), including X = 0.755.
- **Units:** proper, `comoving_coordinates = 0`; `density_units` = m_H = 1.6726 × 10⁻²⁴ g cm⁻³,
  `length_units` = 3.0857 × 10²¹ cm, `time_units` = 3.15576 × 10¹³ s (1 Myr), `a_units` = 1;
  `a_value` = 1/(1 + z) of the row, so that Grackle's CMB temperature and Compton term follow it.
  Code times from Grackle are signed and are converted to seconds with `time_units`.
- **State bookkeeping (mass densities in units of m_H cm⁻³):** total ρ = n_H / X; H₂I =
  2 n_H x_H₂; H⁻ = n_H x_H⁻; H₂II = 2 n_H x_H₂⁺; HII = n_H x_HII; HI = X ρ − HII − H₂I − H⁻ − H₂II;
  HeI = (1 − X) ρ, HeII = HeIII = 0; the electron field as Grackle defines it (true electron mass
  density × m_p/m_e), i.e. the free-electron number density n_HII + n_HeII + 2 n_HeIII − n_H⁻ +
  n_H₂⁺ in cm⁻³; DI, DII and HDI at Grackle's defaults (not used at `primordial_chemistry = 2`).
  The initial charge balance is checked to 10⁻¹² before the first step. CAMB's x_e sets HII at
  z = 200 only; afterwards electrons evolve with Grackle's network and are not prescribed
  (CAMB's x_e is recorded beside them for comparison).
- **One step (right-point convention):** (1) if n_H changes from the previous row, every species
  density and the total density are scaled by n_new/n_old, and the specific internal energy by
  (n_new/n_old)^(γ−1) with constant γ = 5/3, an approximation for the work term (Grackle's own
  temperature uses its γ with H₂; this is not a claim about Enzo's equation of state); (2) z, and
  with it `a_value` and the CMB rates, take the row's end value; (3) with T prescribed, the
  internal energy is set so that Grackle's temperature equals the row's T; (4) `solve_chemistry`
  advances the step; (5) the state after the call is the row's recorded state.
- **Rates on:** each row's k27 = H4 and k28 = H9 (LTE) of Galli & Palla 1998 at
  T_r = 2.7255 (1 + z) K, from `inputs/h2_history.k4` and `k9` (checked against hand values in
  `inputs/test_h2_history.py`), stored as rate × time_units (Grackle copies them with no unit
  conversion when `UVbackground = 0`, `solve_chemistry.c:105-129`). Rates off: both zero,
  Grackle's default.
- **Inputs:** CAMB 2.0.5 (the M07 build) through `inputs/h2_history.camb_history` at the plan's
  cosmology (Planck 2018: Ω_b h² = 0.0224, Ω_c h² = 0.120, h = 0.674, Y = 0.245,
  T_CMB = 2.7255 K), giving x_e(z) and T_m(z) from z = 1500 to 10; its table's SHA-256 is
  recorded. This is a CAMB run, covered by Peter's T1 yes if he gives it.
- **Mean history:** z = 200 to 30 in four segments ending on the judged redshifts, each split
  into equal steps in ln(1 + z) of at most 0.005: 200 → 150 in 58, 150 → 100 in 81, 100 → 60 in
  101, 60 → 30 in 136 (376 steps). The half and quarter step split every step in two and four, so
  every grid holds every judged point. n_H is the mean hydrogen density at each row's z. Start at
  z = 200: x_H₂ = the seed, HII from CAMB's x_e, H⁻ and H₂⁺ zero, T = CAMB's T_m. Two temperature
  treatments: *prescribed*, T = CAMB's T_m at every row (chemistry alone); *coupled*, T starting
  at CAMB's T_m and responding to Grackle's heating and cooling and to the expansion work.
- **Compression fixtures (named stress fixtures, not a resimulation of M12):** the density paths
  of three archived M12 cases, `baseline` (n_H 3 → 300 cm⁻³ over 2 Myr, then 6 Myr held),
  `rapid_compression` (over 0.5 Myr) and `slow_compression` (over 8 Myr), exponential ramps as
  `experiments/m12/cooling.py` defines them, read from `experiments/m12/cooling-histories.json.gz`
  (SHA-256 `57195a6f…`) and checked against the formula. M12 ran them at z = 20; here z, the CMB
  temperature and the photo-rates are held fixed at z = 30 through each ramp and hold, a fixed
  bath chosen for screening and comparability. It is not evidence that a real parcel's background
  changes little, or that a result carries over to z = 20; a matched z = 20 or evolving-background
  fixture can be proposed later if the choice matters. Each arm starts from the species
  *fractions* its own mean-history run (same seed, rates and treatment) reached at z = 30, set to
  the imposed n_H = 3 cm⁻³ and T = 300 K with no chemical step across the jump; nothing of M12's
  chemistry is carried over. *Prescribed:* T follows that case's archived M12 temperature path,
  interpolated linearly in time. *Coupled:* T starts at 300 K and responds, with the compression
  work as in step (1). Steps of 0.01 Myr (halved and quartered), so the end of the ramp, 1 Myr
  after it and the end of the hold are on every grid.
- **Runs:** 3 seeds × 2 rate settings × 2 treatments on the mean history (12), and the same on
  each compression (36): 48 runs, each at the base, half and quarter step (144 driver runs),
  plus the controls. Minutes on one core.
- **Known-answer controls, before any comparison** (each pinned in `t1/xh2_step0.py` and run at
  the base, half and quarter step; if one fails, no comparison is made and step 0 reports it):
  - *(a) k27, H⁻ photodetachment.* A neutral, nonnegative planted state: z = 200, the mean n_H
    there, T = 550 K held, x_H⁻ = 10⁻⁸, x_HII = 1.0001 × 10⁻⁸ (so free electrons start at
    10⁻¹² n_H and the charge balance holds), x_H₂ = x_H₂⁺ = 0, helium neutral. Run with
    k27 = H4(T_r) over 3/k27 of physical time in 1000 steps: H⁻(t)/H⁻(0) must equal exp(−k27 t)
    to 1% at every tenth of the time, and agree to 1% at half and a quarter of the step. The
    other channels are bounded, not assumed: (i) the same state with k27 = 0 must keep H⁻ within
    10⁻⁴ of itself over the interval (every other H⁻ loss); (ii) the same bath with x_H⁻ = 0 and
    the free electrons the k27 run ends with (x_HII = 10⁻⁸ + 10⁻¹², x_e = 10⁻⁸ + 10⁻¹²) must
    form less than 10⁻³ of the k27 run's final H⁻ over the interval (formation late in the
    interval, after most H⁻ is gone). Both bounds are recorded with the result.
  - *(b) k28, H₂⁺ photodissociation, against independently computed values.* The same bath with
    x_HII = 10⁻⁴, x_H₂ = 10⁻⁶, H⁻ = 0 and the electrons that balance the charge, one step of
    10⁻⁶ s so that the other species move by less than 10⁻⁸ of themselves (the step's input and
    output species are both recorded). The driver evaluates Grackle's algebraic H₂⁺ source S and
    sink D (`solve_rate_cool_g.F:2297-2307`) from Grackle's own stored rate tables, interpolated
    at the step's T as Grackle does, and the recorded species. At the physical H9(T_r) the
    expected effect, k28/D, is about 10⁻¹⁰ at z = 200, far below any tolerance; that value is
    recorded as a finding, not as a test. The test plants k28 = D and 2D, given in s⁻¹ and
    converted with `time_units`: H₂II must equal S/(D + k28) to 1%, that is, half and a third of
    its k28 = 0 value, an effect far above the tolerance. Negative controls that must fail:
    k28 ignored (left at zero while the expected value assumes it), and k28 passed in s⁻¹
    without the `time_units` conversion.
  - *(c) Work update.* (c1) With `with_radiative_cooling = 0` and the photo-rates zero, on the
    baseline compression, the internal energy must equal e₀ (n/n₀)^(2/3) to 10⁻¹² at every row: a
    known answer for the driver's work term. (c2) At every row the recorded T must equal Grackle's
    `calculate_temperature` on that row's recorded composition and energy, to 10⁻¹⁰: a
    consistency check of the evolving molecular weight and Grackle's equation of state, not a
    known answer, and labelled so.
  - *(d) Labels.* Synthetic tables with known answers for each label below, including a parcel
    that starts below the T cut and never leaves it, one that leaves and re-enters, and one that
    reaches x_H₂ = 10⁻⁴ exactly.
- **The H₂ cooling observable:** at each judged point, Grackle's `calculate_cooling_time` twice
  on the identical state, with `ih2co` = 1 (as the run) and 0. In pinned Grackle 3.4.0 `ih2co`
  gates every H₂ line-cooling branch of `cool1d_multi_g.F` (lines 545, 594 and 639) and nothing
  else; CIE cooling (`cie_cooling`, off) is separate. Grackle returns t = e/ė, with ė < 0 for net
  cooling, so with t_on and t_off in seconds the positive H₂ line loss per unit mass is
  L_H₂ = e (1/t_off − 1/t_on), and t_H₂ = e / L_H₂. A value is *resolved* only if L_H₂ > 0 and
  L_H₂ ≥ 10⁻⁸ max(|e/t_on|, |e/t_off|); otherwise it is unresolved (zero, the wrong sign, or lost
  in the subtraction). A zero or non-finite e, t_on or t_off is unresolved before any subtraction.
  The raw signed times are recorded. Net-heating and net-cooling states are both in the tests.
- **Recorded at each judged point:** x_H₂, T, x_e (and CAMB's), Grackle's signed cooling time,
  L_H₂ and t_H₂ with their resolved flag.
- **Judged points:** on the mean history, z = 150, 100, 60 and 30; on each compression, the end
  of the ramp, 1 Myr after it, and the end of the hold.
- **Labels (coupled runs on the compressions; prescribed runs carry only the x_H₂ labels):**
  - *initial occupancy:* whether the start state is at or below 400 K and at or above
    x_H₂ = 10⁻⁴ (it starts at 300 K, below the T cut);
  - *T entry:* an actual downward entry to T ≤ 400 K after having been above 400 K, within the
    window from the start of the ramp to the end of the hold;
  - *x_H₂ entry:* an actual upward entry to x_H₂ ≥ 10⁻⁴ from below, within the same window;
  - *endpoint label (cooled):* T ≤ 400 K and x_H₂ ≥ 10⁻⁴ at the end of the hold, as M12's
    "cold at residence end", reported separately from the entries.
- **Convergence:** a run is converged if every recorded value at every judged point changes by
  less than 0.1% between the half and the quarter step, every resolved flag is the same, and
  every label is the same at all three steps; otherwise its comparisons are unresolved.
- **Decision rule (approved by Peter, 17:06 UTC):** rates are compared at fixed seed, and seeds
  at fixed rates, on each history and treatment. The effect is material if the larger to smaller
  ratio of x_H₂ or of the H₂ cooling time is strictly above 1.5 at any judged point (exactly 1.5
  is not), or the cooled status (the endpoint label) changes, or whether either cut is entered
  within the window changes. A ratio that is undefined (a zero, non-finite or unresolved value)
  or a run that is not converged is unresolved, never a negative finding. Material or unresolved
  results go to Peter, through Dots, and no M22 cooling outcome relies on the run's chemistry
  until he decides; a mean-history agreement alone is not taken to show that seeds or rates are
  irrelevant on every compression.
- **What it does not show:** the thermal CMB rates only (recombination-distortion photons are a
  later, labelled variant); equilibrium-level H₂⁺ photodissociation is a sensitivity comparison,
  not a bound on a level-resolved result; the compressions are fixed-bath stress fixtures at
  z = 30, not any particular halo, and not M12's results.
- **Budget:** minutes on one core, inside T1's six-hour cap.
- **Outputs:** `/srv/kinet-data/renaissance/stg04-3d/t1/xh2-step0/`: the CAMB table and its
  hash, every history table and driver output, the controls, the convergence table, and
  `record-step0.json` with each comparison's verdict, with its SHA-256.
- **Stops:** a failed control, a driver whose parameters differ from the run's, or a missing
  input stops step 0 with its evidence kept; T1's other steps go on, and the result is reported
  as not measured.
- **Still to write:** `t1/grackle_onezone.c`, `t1/xh2_step0.py` and their tests here (the
  tables and grids, the bookkeeping, the labels, the observable's sign and guard, and the rule on
  synthetic outputs), for Dots' review before the T1 request.
