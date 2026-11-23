# S05: Accreting stellar model bring-up

**Disposition: open (pending review/closure); MESA r26.04.1 Z = 0 growing-star baseline, fresh-build replay, cross-machine replay, normalized export checks (commit `88d918b`), and post-hoc sensitivity checks are complete.** Bulky native outputs live outside Git under `~/mesa-runs/s05/`. S05 is not closed here, S06 scope is unchanged, and no sustained hydrogen-burning claim is made (that classification belongs to S02). A deuterium-on (`h2 = he3 = 3e-5`) companion run is not an S05 requirement and is deferred to S06/S02.

## Prior engine controls (GENEC and cloud SDK smoke)

The pinned public [GENEC source](https://github.com/GESEG/GENEC/tree/214efa2f475587a6fe64d95aa7152d110f715723) built from source. Its upstream initial-model generator and evolution solver completed two non-accreting controls starting at 15 solar masses: a solar-composition model (Z = 0.014) and a zero-metallicity model. Each completed ten converged stellar models and wrote a radial structure and evolution history. A second fresh build/run reproduced the native outputs used for the checks. These are actual stellar-evolution controls. Their non-accreting, main-sequence-scale starts do not represent the 0.01-solar-mass S01 accreting seed. The inspected release has a Pop III option but no verified growing-star accretion route; its wind mass-loss routine is not an accretion boundary.

The MESA SDK compiler earlier passed a standalone Fortran compile/run smoke on a cloud workspace that lacked C-shell/X11 prerequisites and 20 GB free disk.

## MESA r26.04.1 installation and accretion smoke test

MESA **r26.04.1** (Zenodo record `19722306`, `mesa-26.04.1.zip` MD5 `994fd28f38da92efc80e38ca11d8317b`) and **MESASDK `x86_64-linux-26.6.1`** (`GNU Fortran (GCC) 15.2.0`, Zenodo record `20598423`) were installed and built (`./install`) outside the repository on the local Linux `x86_64` host (Intel N100, 4 cores; `~/mesa/mesa-26.04.1`, `~/mesasdk-26.6.1`) and independently from the same MD5-verified Zenodo archives on `yixin` (8-vCPU Haswell VPS).

As a software smoke test (not a science run), the shipped `star/test_suite/accreted_material_j` case ran on N100 (`~/mesa-runs/s05/accreted_material_j`, `MESA_SKIP_OPTIONAL=t`, `OMP_NUM_THREADS=1`), evolving `standard_zams.mod` from `20.0010` to `25.000747 Msun` over `5,000.75 yr` in 452 models with 0 retries (`termination code: star_mass_max_limit`).

## Declared growing-star baseline (`pop3_baseline_cox`)

**Pilot setup and explicit departures from [Omukai & Palla (2003)](https://arxiv.org/pdf/astro-ph/0302345):**

- **Seed (`seed_1msun.mod`):** nonrotating, metal-free, pure H + He pre-main-sequence seed (`X = 0.753`, `Y = 0.247`, `h2 = 0`, `he3 = 0`, `Z = 0`), built with `create_pre_main_sequence_model = .true.`, `pre_ms_T_c = 1d5`, `pre_ms_relax_to_start_radiative_core = .false.`, `years_for_initial_dt = 1d-2`, `MLT_option = 'Cox'`, `mixing_length_alpha = 2.0`, `Zbase = 0`, and `pp_and_cno_extras.net` (15 steps, 0 retries). Recorded seed state: `M = 1.000 Msun`, `R = 84.437 Rsun`, `log_cntr_T = 5.00405`, `log_cntr_Rho = -4.57271`, central entropy `28.755 k_B/baryon`, `X_c = 0.753`. Using a `1.0 Msun` pre-MS seed instead of OP03's `0.01 Msun` seed (inspired by [Sharda et al., Appendix A](https://arxiv.org/html/2501.12734v2#A1)) is a declared pilot departure.
- **Accretion and physics controls:** constant `mass_change = 1.1025d-3` (`0.0011025 Msun/yr`, quarter-rate S01 reference) with pure H + He accreted composition (`accretion_h1 = 0.753`, `accretion_he4 = 0.247`, `accretion_h2 = 0`, `accretion_he3 = 0`, `Z = 0`), cold/surface-state accretion boundary (no spherical radiative-precursor shock model — a second declared pilot departure), `MLT_option = 'Cox'` and `mixing_length_alpha = 2.0` throughout (no mid-run switch to TDC and no sticky-`gradr` workaround), `pp_and_cno_extras.net` (25 isotopes including 3-alpha and CN/CNO reactions from zero initial carbon), `use_gold2_tolerances = .true.`, `varcontrol_target = 1d-4`, `mesh_delta_coeff = 1.0`, `delta_lg_star_mass_limit = 5d-4`, `delta_lg_star_mass_hard_limit = 1d-3`, `max_number_retries = 150`, stall guard (`dt < 1e-3 yr` for 200 consecutive models past step 50), and `OMP_NUM_THREADS = 2`.
- **Termination:** terminated cleanly at the declared mass cap `star_mass_max_limit = 100.0 Msun` (`final M = 100.014 Msun`, `age = 89,808.6 yr`, `5,554` models, `7` retries; `LOGS/checkpoint_16msun.mod` and `final_baseline.mod` saved). The provisional in-run diagnostic `s05_sustained_kh` reached `1.1955` at `100 Msun` (`t_kh = 48,981 yr`); its thresholds (`L_nuc / L_intr >= 0.90`, `L_grav <= 0.15 L_intr`, `3 t_KH`) are provisional run controls, not an S02 sustained-burning definition.
- **Power and central H-1 bookkeeping (`run_star_extras.f90`):** hydrostatic outer model radius `r(1)/Rsun` is exported separately from `photosphere_r` in `LOGS/history.data`. In MESA's `dedt` energy equation mode, `L_intrinsic_lsun = s%L(1)/Lsun`, `L_nuclear_net_lsun = sum(eps_nuc * dm)/Lsun` (already net of nuclear neutrinos), `L_other_internal_lsun = sum((eps_mdot - non_nuc_neu) * dm)/Lsun`, and `L_gravothermal_lsun = L_intrinsic - L_nuclear_net - L_other_internal`. Because this surface-state pilot does not model an external radiative shock, escaping shock power is **unavailable** from this run. The normalized JSON stores `L_shock_lsun = 0.0` only because the version-1 schema requires a number; that zero is a placeholder, not a measured zero, while dimensional `GM*Mdot/R` is logged separately in `LOGS/history.data` as `s05_L_shock_scale_lsun` and never substituted as measured escaping power. Central H-1 nuclear destruction is integrated step-by-step from `s%dxdt_nuc(ih1, k)` inside the fixed Lagrangian `m <= 0.1 Msun` region (exact finite-volume cell split at `0.1 Msun`, no chemistry interpolation), keeping nuclear destruction separate from mixing/remeshing transport.

**Observed baseline track sequence below `100 Msun`** (using `s05_L_intrinsic_lsun` and `s05_L_nuclear_net_lsun`):

- Pre-swelling contraction minimum: `R = 14.186 Rsun` at `M = 6.13 Msun` (model 1770).
- Luminosity-wave swelling peak: `R = 31.13 Rsun` at `M = 8.60 Msun` (model 2150, `log_L = 4.110`, `log_cntr_T = 6.657`).
- Self-produced 3-alpha carbon from zero initial metals: `center_c12 = 5.25e-12` at `41.50 Msun`, `1.95e-11` at `58.74 Msun`, `3.23e-11` at `100.01 Msun`.
- `CNO` surpasses `pp` at `M = 41.50 Msun` (`36,735 yr`, `log_cntr_T = 8.096`).
- `L_nuc / L_intr` crosses `0.5 / 0.9 / 1.0` at `42.22 / 42.77 / 43.08 Msun` (at `42.77 Msun`, `L_grav / L_intr = 0.001`; at `43.08 Msun`, `L_grav` turns negative).
- Post-KH contraction radius minimum: `R = 3.395 Rsun` at `M = 58.74 Msun` (model 5100, `log_cntr_T = 8.107`), rising to `4.37 Rsun` at `100.01 Msun`.
- Central `0.1 Msun` nuclear H-1 destruction rate reaches `2.78e-7 Msun/yr` at `100.01 Msun` (`center_h1`: `0.75300 → 0.74425`).

## Reproducibility and cross-machine replay

- **Same-host fresh-build replay (`~/mesa-runs/s05/pop3_replay_cox`, N100, `OMP_NUM_THREADS = 2`):** fresh `./mk` build and rebuilt `seed_1msun.mod` from byte-identical inputs (`inlist_seed`, `inlist_baseline`, `src/run_star_extras.f90`) reproduced all five native outputs with identical SHA-256 digests (`5,554` models, `7` retries):
  - `seed_1msun.mod`: `bc15c08fd17a1653fe245015cdb407d8dc1c842a81fb056cf0969c0ec87c51a3`
  - `LOGS/checkpoint_16msun.mod`: `5b990679052c92a19b3d4a5d95ca9c4bb7a73afa51786ec09605d237a507cca2`
  - `final_baseline.mod`: `658c2939c4b97c99c851ee620c5a34894f31cb5199f927e90c49f9ee60cf0213`
  - `LOGS/s05_export.dat`: `b3a446ec9df985a03d3af8114bd17988408a2391f0038f5b19674bbd8b891304`
  - `LOGS/history.data`: `cbdc95b60c2c1807ab8d6ccca5d7d4668759adb4e397f07a49d3b5b761aea4b1` (same run date `20261122`).
- **Cross-machine replay (`~/mesa-runs/s05/yixin/yx_baseline`, run on `yixin` and verified locally):** reproduced `seed_1msun.mod`, `LOGS/checkpoint_16msun.mod`, `final_baseline.mod`, and `LOGS/s05_export.dat` with the exact same SHA-256 digests above. `LOGS/history.data` has a different full-file SHA-256 (`b768002498d8d2e8691f2031ac018497b0a3bb84e246e29fe28007aee550d515`) **solely** because MESA writes the wall-clock run date into header line 3 (`20261122` vs `20261123`); lines 1–2 and lines 4 onward are byte-identical (`lines 4+` SHA-256 `bbf2ecc1dc3747427b0402cb80ca1669f989b0c41465309fba34c10e2d419c3e` across `pop3_baseline_cox`, `pop3_replay_cox`, and `yx_baseline`). Cross-day replays of `LOGS/history.data` must therefore be compared from line 4 onward.

## Post-hoc numerical sensitivity checks

The mesh-only and capped-timestep runs below were chosen **after** the combined factor-2 refinement failed and were **not** frozen in advance. They are recorded strictly as post-hoc sensitivity checks: they do not replace S06's convergence tests (whose windows, tolerances, and resolution tests must be frozen before tuning), and they do not validate the physical model. All runs were archived locally under `~/mesa-runs/s05/yixin/` (SHA-256 verified against `yixin`, excluding the rebuildable `star` binary, `.mesa_temp_cache`, and `make` objects; the capped runs were removed from `yixin` after transfer).

**Measured track values across runs** (recomputed directly from local `LOGS/history.data` using `s05_L_intrinsic_lsun` and `s05_L_nuclear_net_lsun`):

| Run | Models (retries) | Pre-swell `R_min` (`Rsun@Msun`) | Swell peak (`Rsun@Msun`) | `CNO > pp` (`Msun`) | `L_nuc / L_intr` `0.5 / 0.9 / 1.0` (`Msun`) | Post-KH `R_min` (`Rsun@Msun`, `lgTc`) | At `100 Msun` (`X_c`, `C12`) |
|---|---|---|---|---|---|---|---|
| `pop3_baseline_cox` (N100) | 5,554 (7) | `14.186 @ 6.13` | `31.13 @ 8.60` | `41.50` | `42.22 / 42.77 / 43.08` | `3.395 @ 58.74` (`8.107`) | `0.74425`, `3.23e-11` |
| `pop3_replay_cox` (N100) | 5,554 (7) | `14.186 @ 6.13` | `31.13 @ 8.60` | `41.50` | `42.22 / 42.77 / 43.08` | `3.395 @ 58.74` (`8.107`) | `0.74425`, `3.23e-11` |
| `yixin/yx_baseline` | 5,554 (7) | `14.186 @ 6.13` | `31.13 @ 8.60` | `41.50` | `42.22 / 42.77 / 43.08` | `3.395 @ 58.74` (`8.107`) | `0.74425`, `3.23e-11` |
| `yixin/yx_meshonly` (`mesh_delta_coeff = 0.5`) | 5,760 (8) | `14.182 @ 6.12` | `31.12 @ 8.61` | `41.51` | `42.19 / 42.70 / 42.99` | `3.394 @ 59.09` (`8.107`) | `0.74423`, `3.23e-11` |
| `yixin/yx_dtcap10` (`max_years_for_timestep = 10d0`) | 10,583 (7) | `14.186 @ 6.13` | `31.13 @ 8.60` | `41.43` | `41.98 / 42.75 / 42.97` | `3.382 @ 59.07` (`8.107`) | `0.74436`, `3.21e-11` |
| `yixin/yx_dtcap5` (`max_years_for_timestep = 5d0`) | 18,887 (6) | `14.185 @ 6.14` | `31.09 @ 8.62` | `41.37` | `41.97 / 42.69 / 42.91` | `3.379 @ 58.79` (`8.107`) | `0.74440`, `3.22e-11` |

- **Measured shifts (no pass/fail threshold applied here):**
  - Mesh-only (`yx_meshonly` vs baseline; single refinement): `CNO > pp` `+0.01 Msun`, `L_nuc / L_intr = 0.5 / 0.9 / 1.0` shifts `-0.03 / -0.07 / -0.09 Msun` (`-0.07%` to `-0.21%`), post-KH `R_min` `-0.001 Rsun` (`+0.35 Msun`, `+0.6%` in mass).
  - Capped timesteps (`yx_dtcap10` / `yx_dtcap5` vs baseline): `CNO > pp` shifts `-0.07 / -0.13 Msun`, `L_nuc / L_intr = 0.5` shifts `-0.24 / -0.25 Msun` (`-0.57% / -0.59%`), `0.9` shifts `-0.02 / -0.08 Msun`, `1.0` shifts `-0.11 / -0.17 Msun`, and post-KH `R_min` shifts `-0.013 / -0.016 Rsun` (`+0.33 / +0.05 Msun`). Because `CNO > pp` and `L_nuc / L_intr = 1.0` still move downward by `~0.06 Msun` between the 10-yr and 5-yr caps and the mesh was refined only once, these runs do not establish numerical convergence and no zero-`dt` extrapolation is claimed.
- **Measured timestep cap binding (`dt` in yr at nearest `LOGS/history.data` rows):**

| Mass (`Msun`) | `pop3_baseline_cox` | `yx_meshonly` | `yx_dtcap10` | `yx_dtcap5` |
|---:|---:|---:|---:|---:|
| 5 | 5.22 | 5.06 | 5.22 | 5.00 |
| 10 | 9.54 | 9.28 | 9.54 | 5.00 |
| 15 | 10.19 | 10.15 | 10.00 | 5.00 |
| 20 | 8.42 | 8.20 | 8.66 | 5.00 |
| 22 | 9.87 | 9.48 | 9.81 | 5.00 |
| 25 | 11.20 | 10.80 | 10.00 | 5.00 |
| 30 | 14.00 | 13.71 | 10.00 | 5.00 |
| 40 | 18.07 | 17.36 | 10.00 | 5.00 |
| 60 | 63.41 | 62.73 | 10.00 | 5.00 |

  - `yx_dtcap10` first briefly touches `10.0 yr` at `M = 10.91 Msun`, drops below `10 yr` through `~20–25 Msun` (last below-cap row above `5 Msun` at `25.55 Msun`), and binds steadily at `10.00 yr` thereafter; before it binds steadily, it says little about earlier timestep sensitivity.
  - `yx_dtcap5` first hits `5.0 yr` at `M = 4.81 Msun` and binds at `5.00 yr` throughout above `5 Msun` apart from a brief dip near the swelling transition (last below-cap row at `7.58 Msun`).

## Failed and stopped attempts (preserved nonconvergence records)

1. **TDC pre-MS stall (`~/mesa-runs/s05/pop3_accretion`, with `h2 = he3 = 3e-5` and MESA default `MLT_option = 'TDC'`):** after a clean `1 → 2 Msun` check (789 models, 0 retries), extending past `2 Msun` (`run_1to16.log`) stalled at model `2150` (`M = 2.0925 Msun`, `age = 990.94 yr`, `312` retries, `dt` collapsed to `1e-4`–`1e-8 yr`). Solver diagnostics on `photos/2000` (`diag_2030.log`) isolated a Newton 2-cycle in `equL` at interior convective zones 547–548 (`max corr lnd` alternating `±2.58e-4`, `max resid equL` alternating `1.1e-2` / `3.9e3`). A diagnostic-only restart with `MLT_option = 'Cox'` (`diag_2030_cox.log`, excluded from the science record) ran 30 steps with 0 new retries.
2. **Stopped combined factor-2 refinement (`~/mesa-runs/s05/pop3_refined_cox`):** set `mesh_delta_coeff = 0.5`, `varcontrol_target = 5d-5`, and halved `delta_lg_star_mass_*` limits (requiring the inlist fix `min_allowed_varcontrol_target = 1d-5` after MESA's `1d-4` default rejected step 1). Stopped intentionally at model `24460` (`M = 27.058 Msun`, `age = 23,635.5 yr`, `log_dt = -0.7424`, `dt = 0.181 yr`, `5` retries; `STOPPED.txt`) after `dt` shrank monotonically past `~16 Msun` (~38× shorter than baseline at `25 Msun` with no retries). Up to `25 Msun`, it agreed with the baseline within `0.64%` in `R` (`R_min1 = 14.159` vs `14.186 Rsun`; swelling peak `31.02` vs `31.13 Rsun`) and `0.0032 dex` in `log_cntr_T`.
3. **Stopped timestep-only refinement (`~/mesa-runs/s05/yixin/yx_timeonly`):** baseline mesh with `varcontrol_target = 5d-5`, `min_allowed_varcontrol_target = 1d-5`, and halved `delta_lg_star_mass_*`. Reproduced the same `dt` collapse (`log_dt = +0.0718` at `20 Msun`, `-0.4597` at `24.6 Msun`) and was stopped at model `14990` (`M = 24.698 Msun`, `4` retries; `STOPPED.txt`). **Untested hypothesis:** a step-size-independent per-step variation (for example from surface remeshing during mass addition) may lie between `5e-5` and `1e-4`, making a halved `varcontrol_target` collapse `dt` instead of refining smoothly.

## Reproducible diagnostic interface and deferred work

The normalized S05 contract checker and receipt verifier at repository commit **`88d918b`** (`experiments/s05/validate.py`, `experiments/s05/receipt.py`; 14/14 unit tests passing via `python3 -B -m unittest discover -s experiments/s05`) were run on the baseline export (`~/mesa-runs/s05/saved-baseline/`):

- `validate.py`: **`reported_engine_output_contract_pass`** (`pass: true`, 119 snapshots, 118 intervals, `maximum_observed_gap_yr = 981.09 yr`, `central_region_mass_msun = 0.1`).
- `receipt.py`: **`reported_engine_artifacts_match`** (`pass: true`, all 6 provenance SHA-256 digests verified against saved local files). Two of the version-1 keys bind less than their names suggest: `rate_data_sha256` is the 121-byte network file `pp_and_cno_extras.net`, not the rate, EOS or opacity tables (those are fixed only by the MESA release's MD5), and `mesh_controls_sha256` is `run_star_extras.f90`, whose mesh settings are in the inlist covered by `config_sha256`. `inlist_seed` is kept in the run directory, not in this manifest.

A schema or file-integrity pass verifies internal bookkeeping and byte identity; it does not authenticate provenance by itself, validate the physical model against Omukai & Palla (2003), or assess sustained hydrogen burning.

**What these checks do and do not test.** Two checks in `validate.py` pass by construction for this export and are not independent evidence:

- *Intrinsic-power closure:* `run_star_extras.f90` defines `L_gravothermal_lsun` as `L_intrinsic - L_nuclear_net - L_other_internal`, so the identity the validator tests always balances.
- *Central H-1 budget:* the exported transport change is the observed change minus the integrated nuclear change, so the two always sum to the observed change.

The mass budget, the match between reported and profile-integrated nuclear power, the profile geometry and the rate-extrema brackets are independent of those definitions. The baseline `history.data` has no energy-conservation column, so a diagnostics-only rerun supplied the missing evidence.

**Diagnostics-only rerun (`~/mesa-runs/s05/yixin/yx_energy`).** Same `inlist_seed` and `inlist_baseline` (SHA-256 `532d2c2a…`, `7b05a652…`); `run_star_extras.f90` gains output columns and run-cumulative accumulators only, plus extra entries in `history_columns.list`. The inputs, exporter and analysis script are in `experiments/s05/mesa/`. It is a replay: `seed_1msun.mod`, `checkpoint_16msun.mod`, `final_baseline.mod` and `s05_export.dat` are byte-identical to the baseline, and all 69 baseline `history.data` columns agree in all 557 rows. Measured by `experiments/s05/mesa/encheck.py`:

- *Energy:* MESA's total-energy accounting error (energy at the end of a step against the energy before it plus sources and sinks), relative to `L_intrinsic * dt`, is at most `3.3e-5` in any step (reached by `M = 7.55 Msun`, in the swelling phase) and about `1e-10`–`1e-9` in the sampled rows above `8.6 Msun`. Summed over the run as absolute values it is `2.5e-10` of the radiated energy. MESA's separate gravitational-energy column is zero in the `dedt` energy mode, so this tests the energy budget of the whole star. It does not measure the gravothermal power of individual zones, and `L_gravothermal_lsun` remains defined as the difference above.
- *Central H-1:* within `m <= 0.1 Msun`, the change in H-1 equals MESA's integrated nuclear term plus its own mixing term (`dxdt_mix`) to `6.4e-10 Msun` at worst over the run, or `1.1e-7` of the nuclear term wherever that exceeds `1e-9 Msun`. The mixing term is negligible before `M = 40.4 Msun` and then refuels the centre: to `100 Msun` the region burned `1.300e-2 Msun` of H-1 and received `1.213e-2 Msun` by mixing. Both terms come from MESA's composition solver, so this shows that the exported transport term is mixing and that remeshing and mass addition contribute nothing at this level. It does not test MESA's reaction rates or mixing physics.

- *Energy per hydrogen burned:* summing the exported profiles, net nuclear power divided by H-1 destruction gives `20.0 MeV` per four H-1 at `40 Msun`, `23.2` at `42`, `24.2` at `45` and `24.65` at `96 Msun`. Treating CNO burning as `25.03 MeV` net of neutrinos (a literature value, not computed here), the remainder assigned to pp burning is about `18`–`20 MeV`. That fits pp burning through branches with larger neutrino losses. The branch shares were not exported, so this is a consistency check and not a measurement.

These tests check the code's bookkeeping. They do not validate the physical model or show that hydrogen burning is sustained.

**Deferred beyond S05:**

- **Deferred D-on companion run:** a sensitivity variant with primordial Big Bang traces (`h2 = he3 = 3e-5`) is deferred to S06 (comparison against OP03, which included deuterium) and S02 (control). The S05 specification does not require it, and it does not block S05.
- **S06 validation (unchanged scope):** S06 must freeze its own comparison windows, tolerances, and resolution tests before tuning, and evaluate the declared `1.0 Msun` seed and cold/surface-state accretion departures against the S01 reference curves without tuning an ignition label.
