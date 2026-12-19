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
- **H₂⁺ levels.** The figure assumes the H₂⁺ levels in equilibrium with the CMB. Galli & Palla
  name departures from that, and CMB photodissociation of H₂⁺, as the main limit on early H₂
  (Hirata & Padmanabhan 2006; Coppola et al. 2011). Both change x_H₂ at z = 200.
- **Grackle's own network (found while planning).** In Grackle 3.4.0 the H⁻ photodetachment
  rate (k27) and the H₂⁺ photodissociation rate (k28) are single photo-rates: from the UV
  background table when `UVbackground = 1`, otherwise whatever the caller stored, zero by
  default (`solve_chemistry.c:105-128`, `initialize_chemistry_data.c:101`,
  `solve_rate_cool_g.F:2287-2294`). I found no CMB term in Grackle, and Enzo 7409c9a's Grackle
  path does not set them. If that holds, the run's chemistry from z = 200 to z ≈ 100
  forms H₂ without the CMB destruction that the published histories include, whatever the
  starting value. This matters more than the start value and is tested in step 0.

## 2. Steps

0. **Sensitivity, with the run's own Grackle (T1, on yixin), revised for Dots' H₂ review.**
   One-zone Grackle with the run's settings, on one expansion history with density, T and x_e
   from CAMB, from z = 200 to 30.
   - *Rates.* With `UVbackground` off, Grackle copies k27 and k28 from its rate storage with no
     unit conversion, while its UV-table path multiplies physical s⁻¹ by `time_units`
     (`solve_chemistry.c:105-129`, `update_UVbackground_rates.c`). The driver sets each step's
     thermal CMB rates (Galli & Palla 1998 H4 and H9) in code units, rate × time_units, written
     out in the driver. Before any comparison, a controlled check: a single nonzero k27 with
     formation off must deplete H⁻ as exp(−k t) over a known physical time, to 1%.
   - *Thermal rates only.* The recombination-distortion photons (Hirata & Padmanabhan 2006) are a
     separate, later variant, labelled as such.
   - *Pairs, on identical histories.* Seed × 0.1, 1 and 10 with the rates off (as the run is
     now); and seed × 1 with the rates on. Then, if the rate effect is material by the frozen
     criteria below, the same pairs on representative compression histories (the one-zone
     trajectories of M12) or on a matched development case.
   - *Recorded:* x_H₂, T and the H₂ cooling time at z = 150, 100, 60 and 30, the convergence
     at z = 200 and through the fast rise as well as on the plateau, and whether any change
     would move a parcel across the cooled label's x_H₂ ≥ 10⁻⁴ or T ≤ 400 K cuts.
   - *Escalation criteria, frozen before any output is opened (proposed, for Dots and Peter):*
     the rate effect is material if, on any history, x_H₂ or the H₂ cooling time at z = 30
     differs by more than a factor 1.5 between rates off and on, or the cooled label changes.
     A material effect goes to Dots and Peter as a plan question; a mean-density agreement alone
     is not taken to show that seeds or rates are irrelevant to every patch.
   Equilibrium-level and ground-state H₂⁺ rates are a sensitivity comparison, not a proven
   bound on a level-resolved solution. Dots' review authorizes no radiation setting,
   recomputation or T1 work; all of it waits for Peter.
1. **Recombination history.** CAMB 2.0.5 (the M07 build) with its default recombination code
   gives x_e(z) and T_m(z) from z = 3000 to 10, at three cosmologies: the plan's, WMAP7
   (Galli & Palla 2013) and WMAP5 (Coppola et al. 2011). Tabulated at Δln(1 + z) ≤ 0.005.
2. **Network.** H, H⁺, e, H⁻, H₂⁺, H₂ with the rates of Galli & Palla 1998 (A&A 335, 403)
   Table 1, transcribed from the arXiv version: their minimal model's hydrogen reactions with H6
   and H11. CMB photodetachment of H⁻ and photodissociation of H₂⁺ at T_r = T_CMB(1 + z). Two
   variants for H₂⁺ photodissociation, as a sensitivity comparison: the equilibrium-level (LTE)
   rate, their standard choice, and the ground-state rate. Left out and named as limits: the HeH⁺ route, the 2013 updates,
   and non-thermal photons.
3. **Integration.** x_e and T_m taken from CAMB, not evolved, since H₂ does not feed back on them
   at this level. H⁻ and H₂⁺ in steady state, with one run integrating them in full to show the
   two agree to 1%. NumPy only: an implicit (backward Euler with Newton) step in ln(1 + z),
   halved until x_H₂ changes by less than 0.1% at z = 200, through the fast rise and on the
   plateau. Start at z = 2000, where molecules are
   negligible (start value 0, and 10⁻²⁰ as a check).
4. **Validation (at their cosmologies, before any use).**
   - WMAP7: x_H₂(z = 10) within 10% of Galli & Palla's 6.3 × 10⁻⁷, and x_H₂ at 1 + z = 201 inside
     the figure reading's range, with the equilibrium-level variant.
   - WMAP5: x_H₂(z = 10) within 10% of Coppola et al.'s 5.76 × 10⁻⁷.
   - Tests here on fixed tables: rates against hand values at three temperatures, the steady
     state against full integration, conservation of hydrogen nuclei to 10⁻¹².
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
  below H₂⁺ + H, so H₂⁺ turns into H₂ freely. The 2013 histories suppress this with H₂⁺ out of
  equilibrium (Hirata & Padmanabhan 2006; Coppola et al. 2011). So the step 4 validation at
  z = 200 will probably fail with this network, and an honest recomputation needs a
  level-resolved H₂⁺ treatment, which is more than "a published network on CAMB's x_e".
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
