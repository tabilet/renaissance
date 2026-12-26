# STG-04 3D (M22): plan to recompute the initial x_H₂ (draft, not approved)

Peter, 2026-12-19 19:36 UTC: "I want you proceed by reading the graph, but meanwhile, also plan a
re-computation". The run takes x_H₂ = 4 × 10⁻¹⁰ at z = 200 from Galli & Palla (2013) Figure 2 for
now (prep plan §5 item 4; source notes §16). This document is a plan only. Nothing in it is built
or run, and the minimal-run plan does not change, until Peter approves it.

## 1. Why recompute

- **Cosmology.** The figure is for WMAP7 (Ω_b h² = 0.0226, h = 0.704). The plan uses Planck 2018
  (Ω_b h² = 0.0224, Ω_c h² = 0.120, h = 0.674, Y = 0.245, T_CMB = 2.7255 K).
- **Reading.** ±0.2 dex. At z = 200 the H₂ curve rises about 1.7 decades between 1 + z = 300 and
  150, so the reading is sensitive to where 1 + z = 201 falls.
- **H₂⁺ treatment.** Galli & Palla 2013 (§§4.1–4.2) discuss how H₂⁺ out of equilibrium with the
  CMB suppresses early H₂ (Hirata & Padmanabhan 2006; Coppola et al. 2011). The caveat about
  level populations in equilibrium (LTE) next to that discussion concerns HeH⁺, not H₂⁺. So the
  figure is not called an LTE result here: which H₂⁺ treatment it uses is a question for the
  recomputation's validation, not an assumption (corrected after Dots' review ebd2125, item 7).
- **Grackle's own network (found while planning).** In Grackle 3.4.0 the H⁻ photodetachment
  rate (k27) and the H₂⁺ photodissociation rate (k28) are single photo-rates: from the UV
  background table when `UVbackground = 1`, otherwise whatever the caller stored, zero by
  default (`solve_chemistry.c:105-128`, `initialize_chemistry_data.c:101`,
  `solve_rate_cool_g.F:2287-2294`). I found no CMB term in Grackle, and Enzo 7409c9a's Grackle
  path does not set them (Dots confirmed this in review ebd2125). So the run's chemistry from
  z = 200 to z ≈ 100 forms H₂ without the CMB destruction that the published histories include,
  whatever the starting value. Step 0 measures both effects, the seed and the rates, side by
  side; neither is ranked above the other before it is measured.

## 2. Steps

0. **Sensitivity, with the run's own Grackle (T1, on yixin), revised for Dots' reviews of the
   H₂ value and of the code (ebd2125, item 7).** One-zone Grackle with the run's settings,
   from z = 200 to 30. No Grackle setting of the run changes now.
   - *Rates.* With `UVbackground` off, Grackle copies k27 and k28 from its rate storage with no
     unit conversion, while its UV-table path multiplies physical s⁻¹ by `time_units`
     (`solve_chemistry.c:105-129`, `update_UVbackground_rates.c`). The driver sets each step's
     thermal CMB rates (Galli & Palla 1998 H4 and H9) in code units, rate × time_units, written
     out in the driver.
   - *Controlled checks, before any comparison.* (a) k27: one nonzero k27 with formation off
     must deplete H⁻ as exp(−k t) over a known physical time, to 1%, and the same within 1% when
     the step is halved and halved again. (b) k28: with one nonzero k28, the H₂⁺ fraction must
     match Grackle's own algebraic H₂⁺ balance (`solve_rate_cool_g.F:2286-2307`) evaluated by
     hand from that step's rates, to 1%.
   - *Thermal rates only.* The recombination-distortion photons (Hirata & Padmanabhan 2006) are a
     separate, later variant, labelled as such.
   - *Histories.* Always two: the mean-density expansion history (density, T and x_e from CAMB)
     and a compressed history, the one-zone trajectories of M12 at the predeclared compression
     stages. Each is run twice: with T prescribed, which isolates the chemistry, and with T
     responding to cooling, in matched compression runs.
   - *Pairs, on identical histories.* All three seeds (× 0.1, 1 and 10 of 4 × 10⁻¹⁰), each with
     the rates off (as the run is now) and on: six runs per history and temperature treatment.
   - *Recorded:* x_H₂, T and the H₂ cooling time at z = 150, 100, 60 and 30 and at each
     compression stage; convergence at z = 200, through the fast rise and on the plateau; and,
     reported separately for each cut, whether a parcel crosses x_H₂ ≥ 10⁻⁴ or T ≤ 400 K.
   - *Decision rule (Dots accepted it as a screening rule in its third review, 2026-12-20;
     Peter approved step 0's design and this rule on 2026-12-20 at 17:06 UTC, "Approve the
     design"; running it waits for T1's approval):* rates are compared at fixed seed, and seeds at fixed rates.
     The effect is material if, on any history, the larger to smaller ratio of x_H₂ or of the H₂
     cooling time is strictly above 1.5 at any of z = 150, 100, 60 or 30 or at any named
     compression stage (a ratio of exactly 1.5 is not), or if the cooled status changes, or
     whether either cut is crossed within the time window changes. A ratio that is undefined
     (a zero or non-finite value) or a run that does not converge is unresolved. Material or
     unresolved results go to Peter, through Dots, before any M22 cooling outcome is relied on;
     a mean-density agreement alone is not taken to show that seeds or rates are irrelevant to
     every patch.
   - *Frozen before any output is opened:* the M12 one-zone trajectories used as compressed
     histories, the compression stages sampled on them, and the time window for the cut
     crossings, each named in the step 0 run sheet, `experiments/stg04_3d/runsheets/
     t1-xh2-step0.md` (written after Peter's approval of the design; it is run only with T1's).
   Equilibrium-level and ground-state H₂⁺ rates are a sensitivity comparison, not a proven
   bound on a level-resolved solution. Dots' reviews authorize no radiation setting,
   recomputation or T1 work; all of it waits for Peter.
1. **Recombination history.** CAMB 2.0.5 (the M07 build) with its default recombination code
   gives x_e(z) and T_m(z) from z = 1500 to 10, at three cosmologies: the plan's, WMAP7
   (Galli & Palla 2013) and WMAP5 (Coppola et al. 2011). Tabulated at Δln(1 + z) ≤ 0.005
   (1000 points, the code's default). The network is never evaluated outside the table.
2. **Network.** H, H⁺, e, H⁻, H₂⁺, H₂ with the rates of Galli & Palla 1998 (A&A 335, 403)
   Table 1, transcribed from the arXiv version: their minimal model's hydrogen reactions with H6
   and H11. CMB photodetachment of H⁻ and photodissociation of H₂⁺ at T_r = T_CMB(1 + z). Two
   variants for H₂⁺ photodissociation, as a sensitivity comparison: the equilibrium-level (LTE)
   rate, their standard choice, and the ground-state rate. Left out and named as limits: the HeH⁺ route, the 2013 updates,
   and non-thermal photons.
3. **Integration.** x_e and T_m taken from CAMB, not evolved, since H₂ does not feed back on them
   at this level. H⁻ and H₂⁺ in steady state, with one run integrating them in full to show the
   two agree to 1%. NumPy only: a backward-Euler step in ln(1 + z) for the coupled system (H⁻,
   H₂⁺, H₂ and neutral H solved together, iterated within each step until no species changes by
   more than 10⁻¹² of itself, then the step's residuals checked and every species, neutral H
   included, required finite and nonnegative); the step count doubled until x_H₂ changes by less
   than 0.1% at z = 200, 150, 100 and 30 and at the last point. Start at z = 1500 (start value 0,
   and 10⁻²⁰ as a check). *Helium:* H⁺ is taken as x_e, capped at the hydrogen not in molecules.
   Helium's second recombination is essentially complete by z = 1500, and H₂ formed there is
   destroyed again long before z = 200, since the CMB photodetaches H⁻ and dissociates H₂⁺ above
   z ≈ 400. A test requires x_H₂(z = 200) to agree to 0.1% when started at z = 1500 and at 1200.
4. **Validation (at their cosmologies, before any use).**
   - WMAP7: x_H₂(z = 10) within 10% of Galli & Palla's 6.3 × 10⁻⁷, and x_H₂ at 1 + z = 201 inside
     the figure reading's range, with the equilibrium-level variant.
   - WMAP5: x_H₂(z = 10) within 10% of Coppola et al.'s 5.76 × 10⁻⁷.
   - Tests here on fixed tables: rates against hand values at three temperatures, the steady
     state against full integration, conservation of hydrogen nuclei to 10⁻¹².
   Both checks are required; a run is refused for validation unless it is a converged run of
   the LTE variant with the CMB rates, on a CAMB table bound to that paper's cosmology and
   composition (never a stand-in), covering z = 200 to 10, with this network and these rates
   (a fingerprint of every rate is in the record), converged at z = 200, 150, 100 and 30 to
   0.1%, with a passing start check from two distinct starts on that same table. A release
   takes only those records, judges them again from the recorded abundances against the
   current targets (never from a pass flag), needs each table's SHA-256 to match the CAMB table
   on record for that paper, and waits until both papers' cosmologies are transcribed. The start check
   (z = 1500 against 1200) is repeated on each intended table before any physical use. Until both pass, every
   recomputed value is labelled exploratory and is not a value for `--x-h2` (Coppola et al.'s
   check refuses to run until its cosmology is transcribed from the paper).
   *If validation fails,* the figure value stays and the failure is reported, with no tuning of
   rates to match.
5. **Result.** x_H₂(z = 200) at the plan's cosmology, given as the equilibrium-level value with
   the ground-state value beside it as a sensitivity comparison, recorded with the CAMB tables' hashes and the rate
   table's source.

## 2a. Written (Peter, 2026-12-19 19:59 UTC: "Write the code")

`inputs/h2_history.py` with `inputs/test_h2_history.py`: the rates, the integrator (steady state
and full), convergence by step doubling, the LTE and ground-state variants, a variant with no CMB
photo-rates, the validation targets, and `camb_history`, which runs CAMB and is not called here.
Tested on a stand-in recombination history (x_e and T_gas shaped by hand), which checks the code
and gives orders of magnitude only:

- With the LTE rate, the network gives x_H₂ ≈ 2 × 10⁻⁷ at z = 200 on the stand-in, about 500 times
  the figure's 4 × 10⁻¹⁰, and about 2 × 10⁻⁶ at z = 10, three times the 2013 value. A hand
  estimate agrees: at T_r ≈ 550 K the LTE H₂⁺ photodissociation rate is about 4 × 10⁻¹⁹ s⁻¹, far
  below H₂⁺ + H, so H₂⁺ turns into H₂ freely. One possible explanation of the gap is H₂⁺ out of
  equilibrium in the 2013 histories (Hirata & Padmanabhan 2006; Coppola et al. 2011); this
  comparison, on a stand-in history, does not isolate the cause. The step 4 validation at
  z = 200 may well fail with this network, and if it does, a recomputation that can be used
  probably needs a level-resolved H₂⁺ treatment, which is more than "a published network on
  CAMB's x_e".
- With no CMB photo-rates (Grackle's case), started at z = 200 from 4 × 10⁻¹⁰, x_H₂ at z = 30 comes
  out about 1.4 × 10⁻⁵, against 1.6 × 10⁻⁶ with them: roughly ten times more. These are this
  network's rates, not Grackle's, so step 0 with Grackle itself is still the measurement.

## 3. What changes, and approvals

- **Plan wording.** §1's "a published primordial chemistry history for x_H₂" would become "x_H₂
  recomputed with a published network (Galli & Palla 1998/2013 rates) on CAMB's x_e and T_m,
  validated against Galli & Palla 2013 and Coppola et al. 2011". That needs Peter's approval
  and Dots' review.
- **Code and tests here** (steps 2 to 4's local tests): repository work, for Peter's yes.
- **CAMB runs** (step 1): CAMB is not installed here. Either on yixin through T1 (CAMB is
  already built there for the transfer table), or a local build of the M07 CAMB here. Either
  needs Peter's yes.
- **Step 0** runs with T1 on yixin and needs T1's approval; it adds about one Grackle one-zone
  integration per variant, minutes on one core.
- Until then, `--x-h2 4e-10` from the figure is the run's input.
