# Run sheet: T1 step 0, the starting-H₂ sensitivity check (x_H₂ recompute plan §2 step 0)

**Status:** written, not run. Peter approved the design and its decision rule on 2026-12-20 at
17:06 UTC ("Approve the design"). That yes covers this design only. Running it is part of the T1
request, which needs Peter's own yes; nothing here is built, downloaded or run before it. This
sheet freezes every input, history, sample point, control and limit before any output exists.

- **What it does:** one-zone Grackle with the run's own chemistry settings, from z = 200 to 30
  on the mean-density history and then through three frozen compressions at z = 30, with the
  starting x_H₂ at 0.1, 1 and 10 × 4 × 10⁻¹⁰ and the CMB photo-rates for H⁻ and H₂⁺ off (as the
  run is now) and on. It measures whether the seed or the missing rates change the cooling
  results, under the approved rule. It changes no setting of the run.
- **Driver:** `t1/grackle_onezone.c`, a small C program built in T1's `build` step with the same
  compiler against the T1 Grackle install (`/srv/kinet-data/renaissance/stg04-3d/opt/grackle`),
  its binary hashed in the build record. It reads a plain-text history table (one row per step:
  time in s, n_H in cm⁻³, z, and T in K or −1 when T responds), calls `solve_chemistry` once per
  row, and writes every row's state. The Python side (`t1/xh2_step0.py`) writes the tables,
  runs the driver and judges. The table-free Grackle cooling check Peter chose (Request 4,
  decision 1) uses the same driver.
- **Grackle settings:** those of the run (`params/generator`): `primordial_chemistry = 2`,
  `with_radiative_cooling = 1`, `cmb_temperature_floor = 1`, `Compton_xray_heating = 0`,
  `metal_cooling = 0`, `UVbackground = 0`, `h2_on_dust = 0`, every other parameter at Grackle
  3.4.0's default; no data file is set. The driver prints its parameter set with Grackle's own
  `show_parameters`, and it must equal, apart from the units and `comoving_coordinates`, the set
  Grackle prints on the root when the T1 Enzo build starts a run (Enzo sets `grackle_verbose` on
  the root, `enzo.C:294-297`).
- **Units:** proper, `comoving_coordinates = 0`; `density_units` = 1.6726 × 10⁻²⁴ g cm⁻³ (code
  density = n_H / X, with X the run's `HydrogenFractionByMass` as Grackle prints it, 0.76 by
  default; T1 checks it against Y = 0.245, plan §1), `length_units` = 3.0857 × 10²¹ cm,
  `time_units` = 3.15576 × 10¹³ s (1 Myr), `a_units` = 1, `a_value` = 1/(1 + z) at each row so
  that Grackle's CMB temperature and Compton term follow the row's z. γ = 5/3 for the work term.
- **Rates on:** each row's k27 = H4 and k28 = H9 (LTE) of Galli & Palla 1998 at
  T_r = 2.7255 (1 + z) K, from `inputs/h2_history.k4` and `k9`, stored as rate × time_units
  (Grackle copies them with no unit conversion when `UVbackground = 0`,
  `solve_chemistry.c:105-129`). Rates off: both zero, Grackle's default.
- **Inputs:** CAMB 2.0.5 (the M07 build) through `inputs/h2_history.camb_history` at the plan's
  cosmology (Planck 2018: Ω_b h² = 0.0224, Ω_c h² = 0.120, h = 0.674, Y = 0.245,
  T_CMB = 2.7255 K), giving x_e(z) and T_m(z) from z = 1500 to 10; its table's SHA-256 is
  recorded. This is a CAMB run, covered by Peter's T1 yes if he gives it.
- **Mean history:** z = 200 to 30 in steps of Δln(1 + z) = 0.005 (375 rows, both ends included), n_H the mean
  hydrogen density at each z. Start state at z = 200: x_H₂ = the seed, H⁺ = CAMB's x_e, H⁻,
  H₂⁺, He⁺ and He⁺⁺ zero, T = CAMB's T_m. Two temperature treatments: *prescribed*, T reset to
  CAMB's T_m at every row (chemistry alone); *coupled*, T starting at CAMB's T_m and responding
  to Grackle's heating and cooling and to the expansion work, applied by the driver as
  e ← e (n_new / n_old)^(γ−1) before each call.
- **Compressed histories (frozen from M12):** the density paths of three archived M12 cases,
  `baseline` (n_H 3 → 300 cm⁻³ over 2 Myr, then 6 Myr held), `rapid_compression` (over 0.5 Myr)
  and `slow_compression` (over 8 Myr), exponential ramps as `experiments/m12/cooling.py` defines
  them, read from `experiments/m12/cooling-histories.json.gz` (SHA-256 `57195a6f…`) and checked
  against the formula. M12 ran them at z = 20; here they run at z = 30, the end of the mean
  history, with Grackle's own chemistry, so they are used as density paths and not as M12's
  results. Each starts from M12's T = 300 K and from the composition the mean history with the
  same seed, rates and treatment reached at z = 30. *Prescribed:* T follows that case's archived
  M12 temperature path, interpolated in time. *Coupled:* T starts at 300 K and responds, with the
  compression work applied as above. Steps of 0.01 Myr.
- **Runs:** 3 seeds × 2 rate settings × 2 treatments on the mean history (12), and the same on
  each compression (36): 48 runs, each at the base step, half and a quarter of it (144 driver
  runs), plus the controls. Minutes on one core.
- **Controlled checks, before any comparison (plan step 0):** (a) one nonzero k27 with formation
  off must deplete H⁻ as exp(−k t) over a known physical time to 1%, and agree to 1% at half and
  a quarter of the step; (b) one nonzero k28 must give the H₂⁺ fraction of Grackle's own
  algebraic balance (`solve_rate_cool_g.F:2286-2307`) computed by hand from that step's rates, to
  1%. If either fails, no comparison is made and step 0 reports the failure.
- **Recorded at each judged point:** x_H₂, T, x_e, Grackle's cooling time
  (`calculate_cooling_time`), and the H₂ cooling time, from Grackle on the same state twice:
  Λ_H₂ = e/t_cool − e/t_cool(x_H₂ → 0), t_H₂ = e/Λ_H₂ (undefined where Λ_H₂ ≤ 0).
- **Judged points:** on the mean history, z = 150, 100, 60 and 30; on each compression, the end
  of the ramp, 1 Myr after it, and the end of the hold.
- **Cuts and cooled status (coupled runs on the compressions):** whether x_H₂ ≥ 10⁻⁴ is
  crossed, and whether T ≤ 400 K is crossed, each reported separately, within the window from
  the start of the ramp to the end of the hold; the parcel is *cooled* if it ends the hold with
  both, as M12's "cold at residence end".
- **Convergence:** a run is converged if every recorded value at every judged point changes by
  less than 0.1% between the half and the quarter step and every cut crossing and the cooled
  status are the same at all three steps; otherwise its comparisons are unresolved.
- **Decision rule (approved by Peter, 17:06 UTC):** rates are compared at fixed seed, and seeds
  at fixed rates, on each history and treatment. The effect is material if the larger to smaller
  ratio of x_H₂ or of the H₂ cooling time is strictly above 1.5 at any judged point (exactly 1.5
  is not), or the cooled status changes, or whether either cut is crossed within the window
  changes. A ratio that is undefined (a zero or non-finite value) or a run that is not converged
  is unresolved. Material or unresolved results go to Peter, through Dots, and no M22 cooling
  outcome relies on the run's chemistry until he decides; a mean-history agreement alone is not
  taken to show that seeds or rates are irrelevant on every compression.
- **What it does not show:** the thermal CMB rates only (recombination-distortion photons are a
  later, labelled variant); equilibrium-level H₂⁺ photodissociation is a sensitivity comparison,
  not a bound on a level-resolved result; M12's density paths at z = 30 stand for compressed gas,
  not for any particular halo.
- **Budget:** minutes on one core, inside T1's six-hour cap.
- **Outputs:** `/srv/kinet-data/renaissance/stg04-3d/t1/xh2-step0/`: the CAMB table and its
  hash, every history table and driver output, the controls, the convergence table, and
  `record-step0.json` with each comparison's verdict, with its SHA-256.
- **Stops:** a failed control, a driver whose parameters differ from the run's, or a missing
  input stops step 0 with its evidence kept; T1's other steps go on, and the result is reported
  as not measured.
- **Still to write:** `t1/grackle_onezone.c`, `t1/xh2_step0.py` and their tests here (the tables,
  the judging and the rule on synthetic outputs), for Dots' review before the T1 request.
