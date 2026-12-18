# Cosmological validation targets for rule-S: a preliminary set, fixed before rule-S changes again

**Status: draft 1, 2026-12-18. A note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. It answers Peter's request of 2026-12-18 (00:13 UTC, agreed at 00:22 UTC) to "establish a preliminary set of cosmological validation targets now, before further adjustments to Rule-S", covering the scales of his section 5 table: individual cloud, stellar system, halo population, cosmological volume, reionization and the later Universe. Building or scoring anything here would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision.

**What it sits on.** The count design note, draft 7 (`docs/drafts/threshold-free-count-model-design.md` at e0f3414 on `claude/threshold-free-count-design`, accepted in Dots' review ed57b80), whose **Shared definitions** this note uses by label (S-E, S-O, S-M, S-B, S-R, S-U, S-F) and does not change; and the rule-S note, draft 5 (`docs/drafts/rule-s-note.md` at 54ae62c on `claude/rule-s-note`), whose §1 comparisons and §4 fitted and imported inputs it keeps. Two pieces of work run beside this one: a general form of rule-S and an analytical population model. Both will add adjustable components; §2 says how each must be entered here before it is tuned.

**Sources.** Literature claims come from papers opened on 2026-12-18, mostly abstracts and the tables or sections named, several through stored copies of the arXiv pages. This was a targeted selection, not a survey. Papers cited through the design note or the rule-S note are marked as such and were not reopened. Anything marked *inference* or *proposal* is mine, not a published or measured result.

**Roles.** Every target carries one role:

- **C, calibration:** designated data that one named adjustable component may be fitted to (§2).
- **T, independent test:** held back; scored once, after the rules and tolerances are frozen, never used to tune.
- **I, input:** a source the framework imports. It cannot also test the framework.
- **R, reported only:** compared and shown, but not scored, because it is contested, unverified in a way named in the row, or too dependent on a calibration target.

**Reach.** *Now* means the first implementation (H₂ cooling in minihaloes, the reduced model's domain of about 10–4,000 K and n_H ≤ 10⁴ cm⁻³, radiation in the LW band and below it only, S-U1) could be scored on it. *General* means it needs what the first implementation leaves out: atomic cooling (design note §5 item 8), enriched star formation, ionizing radiation and photoheating (rule-S §4.3), or galaxy assembly.

## Short answer

- **Thirty-two targets** across the six scales (§3): 3 calibration, 21 independent tests, 3 inputs (two of them only if the S2 closure imports Hirano et al. 2015's scaling, in which case they are tests otherwise) and 5 reported only. Cloud, stellar-system and halo-population targets can be scored on the first implementation; reionization and later-Universe targets are fixed now so that no adjustment can be made with them in view, but can only be scored once the general form exists.
- **No occupation curve, crossing mass or Pop III host count is ever calibration data.** Tuning rule-S until it reproduces a simulation's occupation would put the threshold back by another route, which rule-S draft 5 §1 already counts against the approach. Every halo-population target is an independent test.
- **One adjustable component, one calibration target, at that component's own scale** (§1, §2). In the first implementation only fragmentation (f_frag) is fitted, to Sugimura et al. 2023's three clouds; the S2 closure's choice of imported scaling ties up Hirano et al. 2014 and 2015; the gas-supply ledger, if it is ever fitted, is fitted to the 3D run's development data only.
- **Dependent data count once.** τ, damping-wing neutral fractions and dark-pixel limits all constrain one ionization history; the z = 5–6 forest measurements form one family close to the emissivity used for calibration. Agreement across a family is one confirmation, not several.
- **A disagreement is traced from the bottom up** (§4): the first scale that fails, with every scale below it passing, points to the link between them. A pass at a large scale over a failure at a smaller one is reported as possible compensation, not as success.

## 1. Rules that stop errors from compensating

1. **One component, one calibration target, at its own scale.** A component is fitted only to data at the scale where it acts: fragmentation to resolved disks, a galaxy efficiency to a galaxy luminosity function, an escape fraction to an ionizing emissivity. No component is fitted to a large-scale result that many components produce together.
2. **Inputs are not tests.** A source the framework imports (Schaerer 2002 for lifetimes and photon rates, a scaling adopted for the S2 closure, Planck's cosmology) cannot then confirm it. A source in the same family as an input, such as another paper from the same simulation suite and method, is flagged as partly dependent.
3. **Occupation is never calibration** (Short answer). If a test of occupation fails, the cause is traced (§4) and the physical component responsible is revised against its own calibration data, never against the occupation curve.
4. **Freeze first.** The target table, the matching definitions, the agreement criteria (§6) and the split between C and T are frozen, with a recorded hash, before rule-S is adjusted again, as [AGENTS.md](../../AGENTS.md) requires: freeze comparison rules, tolerances and holdouts before tuning, and never retune after a holdout is scored. *Proposal:* once a T target has been scored and rule-S is then revised, that target is spent; later comparisons with it are labelled "after revision, not independent". New independent evidence must come from a target not yet scored.
5. **Families count once.** Targets that constrain the same underlying quantity form a family (§3 marks them). A family member cannot be a test of a component calibrated on another member, and agreement within a family is one confirmation.
6. **Matched definitions.** A simulation comparison reproduces the simulation's own cuts, halo mass definition, cosmology, box size, streaming speed, LW intensity and redshifts before scoring; rule-S draft 5 §1 already requires this for Kulkarni et al. and AEOS. Current occupation (S-O1), cumulative ancestry (S-O2) and the halo mass distribution at a first event are different quantities and are compared only with their own counterparts. A star formation rate density is stellar mass formed per comoving volume per unit time, distinct from the site-event rate (S-R3) and the birth rate (S-R4).
7. **Every revision re-scores every scale.** An adjustment is reported with its effect on every target already scored and every calibration fit, so a change that fixes one scale and breaks another shows. This is a reporting rule; it does not license scoring a spent target as independent.

## 2. What may be adjusted, and against what

The first implementation has few fitted numbers; most uncertain choices are labelled assumptions run as sensitivities. Those stay sensitivities: running an assumption at several values and reporting the spread is not calibration, and picking the value that best matches a T target would be.

| Component | Where it lives | Calibration target (role C or I) | Then cannot test it |
|---|---|---|---|
| K1. Fragmentation f_frag | rule-S draft 5 §4.1, the one fitted number | ST1, Sugimura et al. 2023 (C) | ST1 |
| K2. S2 closure choice (S2a grid, S2b imported scaling, S2c new closure) | rule-S draft 5 §3.2 | If S2b: Hirano et al. 2015's scaling, design note §3.1 (I), with Hirano et al. 2014 in the same family (CL4, ST4) | CL4, ST4; ST2 flagged partly dependent |
| K3. Escape fraction per band | rule-S draft 5 §4.3 step 2 | None. Run as a sensitivity; no direct measurement of escaping LW light exists in this set | — |
| K4. Missing emissivity ε_miss(z) | rule-S draft 5 §4.4 | None. Run as stated shapes and amplitudes | — |
| K5. High-redshift merger trees | design note §3.1 step 1, §5 item 1 | *Open:* independent dark-matter-only trees at 10⁵–10⁶ M☉ and z = 15–30, not yet chosen. They must not come from the boxes whose gas is a T target (HP1–HP4) unless only their dark matter is used, which is flagged | — |
| K6. Gas-supply ledger, if a parameter is fitted | design note §1.2, §4 V2 | *Proposal:* the 3D plan's development run (T2, a different seed), never the main run | CL2 is then the test |
| Introduced by the general form (not the first implementation): | | | |
| K7. Enriched (Pop II) star formation efficiency | general form | LU1a, Bouwens et al. 2021 UV luminosity functions at z ≈ 6–7 only (C) | LU1a |
| K8. Ionizing escape fraction | general form | LU2, Becker & Bolton 2013 emissivity at z = 4.75 (C) | LU2; LU3 and LU4 flagged partly dependent |
| K9. X-ray heating efficiency | general form | None designated; RE6 is a bound, not a calibration | — |

**Rule for new components.** A component added by the general rule-S, the population model or any later draft gets a row here, with its calibration target at its own scale and the targets that then cannot test it, before it is fitted. If no clean calibration target exists, it stays a sensitivity.

## 3. The targets, by scale

### 3.1 Individual cloud: cooling, collapse, retention and accretion

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| CL1 | Protostellar accretion rate and single-core outcome in one cosmological cloud | [Yoshida et al. 2006](https://arxiv.org/abs/astro-ph/0606106), abstract | 10⁻³–10⁻² M☉/yr; no fragmentation of the core to n = 10¹⁶ cm⁻³; M_ZAMS 60–100 M☉. One cloud: a range, not a scatter | T (S2's supply) | Now |
| CL2 | E1 and E2 timing, recovery of cooled gas by z = 16, initialization and gas ledger in 3D | Design note §4, checks V0–V3, with the STG-04 plan's own frozen rules | As the plan freezes them. One box, one streaming speed; E3 is not validated there | T (project-internal) | Now, once run |
| CL3 | Release-test mechanics against M13's recorded outcomes | Design note §2.2, `experiments/m13/binding-results.json` | Exposure 0.25 at 4.92 Myr for `filament_supply`, and the other recorded cases | R: a known-answer regression, not evidence (AGENTS.md) | Now |
| CL4 | Stellar mass against infall rate over many clouds | Hirano et al. 2015 via the design note §3.1 (1,540 clouds; 264 M☉ scaling with Ṁ^0.7, H₂ branch) | As published | I if S2b is chosen; otherwise T | Now |
| CL5 | Gas content against streaming | Naoz, Yoshida & Gnedin 2013 via the design note §1.2 | Characteristic mass about 1.7 × 10⁴ M☉ with no streaming to about 3 × 10⁶ M☉ at 3.4σ near z ≈ 15 (rounded) | T for the ledger's gas content; I if a later draft adopts this fit as the ledger's input. Content, not inflow (design note §1.2) | Now |

*Inference:* the literature in this set offers no cloud-scale target for retention (E2) or lasting collapse (E3) with this project's definitions, so those rest on the 3D run (E2 only) and on the reduced model's own release test, as the design note already says.

### 3.2 Stellar system: mass, multiplicity, lifetime and UV output

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| ST1 | System total mass, multiplicity and separations at about 10⁵ yr | [Sugimura et al. 2023](https://arxiv.org/abs/2307.15108), abstract | Three clouds; wide binaries or small multiples; totals above 30 M☉, separations above 2,000 au; total rises with cloud-scale accretion rate; individual masses lowered by sharing | C for K1 | Now |
| ST2 | Multiplicity and high-mass tail across haloes, and their trends with halo mass, redshift and streaming | [Hirano, Sakai & Umeda 2026](https://arxiv.org/abs/2602.20690), abstract | 138 zooms; low-mass, low-streaming haloes form one or a few stars; massive, high-streaming haloes form clusters with stars of ≳10³–10⁴ M☉; large halo-to-halo scatter at fixed environment | T, joint prediction of multiplicity and largest share (rule-S §4.1). Partly dependent on CL4 and ST4 if S2b is chosen (same lead author, accretion-profile mapping) | Now |
| ST3 | Pop III stars per halo in a cosmological box | [Skinner & Wise 2020](https://arxiv.org/abs/2001.04480), abstract and body | Median 4 per halo, at most 16; 16% single, 54% with two to five | R: I did not check how that simulation assigns individual stellar masses, so whether its multiplicity is resolved or prescribed is unverified | Now |
| ST4 | Range of final Pop III masses | [Hirano et al. 2014](https://arxiv.org/abs/1308.4456), abstract | 100 stars, 10–1,000 M☉; low accretion rates self-limit at several tens of M☉, high rates grow past 100 M☉ | Same family as CL4: I if S2b, otherwise T | Now |
| ST5 | Low-mass end of the Pop III mass function, from the absence of metal-free survivors | [Hartwig et al. 2015](https://www.arxiv.org/abs/1411.1238v1), abstract | No survivor in 4 × 10⁶ (2 × 10⁷) halo stars excludes an extension below 0.8 M☉ at 68% (99%); Hamburg/ESO tentatively excludes below 0.65 M☉ at 95%, with significant uncertainties | T | General (needs survival to z = 0 and galaxy assembly) |
| ST6 | Lifetimes and time-averaged photon rates by mass | Schaerer 2002 Tables 3–5, via rule-S §4.2 | As tabulated | I | — |

*Inference:* ST5 is a sharp test of rule-S's fragment floor. M20's seed masses (0.0088–0.065 M☉, rule-S §4.1) are far below 0.8 M☉, so a rule-S that keeps many small fragments as survivors would predict metal-free stars that should still be shining; the floor and its fallback set how many.

### 3.3 Halo population: occupation, effective cooling mass and scatter

All independent tests; none calibrates (§1 rule 3). The comparison of rule-S's emergent curves with a conventional threshold model is rule-S draft 5 §1's, and that threshold model is scored only on data not used to calibrate it.

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| HP1 | Current occupation (S-O1) with the paper's cuts: at least one highest-level cell with T < 0.5 T_vir and n > 100 cm⁻³; M_crit = mass bin where half the haloes qualify; 25% and 75% masses | [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169), §3, Table 2 | At z = 20: J21 = 0, v_bc = 0: 2.05 × 10⁵ M☉ (Q1 1.76 × 10⁵, Q3 2.81 × 10⁵); J21 = 30, v_bc = 0: 3.73 × 10⁶ (rule-S §4.3's first test); J21 = 0, v_bc = 30 km/s: 6.71 × 10⁵. Fit M_crit = M_z=20 (1 + z/21)^−α; the text's 21 differs from the table caption's 20. Uncertainty: the bin width; 25–75% spread 0.2–0.3 dex, which the authors call likely a lower limit (split samples give about 0.1 dex) | T | Now |
| HP2 | Halo mass at first cooling with the E1 cuts (n ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴), each halo counted at its first qualifying snapshot: the minimum (M_min) and mean (M_ave) | [Schauer et al. 2021](https://arxiv.org/pdf/2008.05663), §§2–4 | M_min ≃ 3 × 10⁵ M☉ with no LW and no streaming. log M_ave = 6.0174(1 + 0.166√J21) + 0.4159 v_bc/σ_rms; log M_min = 5.562(1 + 0.279√J21) + 0.614(1 − 0.560√J21) v_bc/σ_rms. Valid for 0–3σ_rms and J21 ≤ 0.1; within 4% at 0 and 1σ; poor statistics at 3σ | T | Now |
| HP3 | Pop III host masses with LW and self-shielding | [Skinner & Wise 2020](https://arxiv.org/abs/2001.04480), abstract and body | 84% of hosts below the Machacek et al. 2001 threshold; mean host mass below 10⁶ M☉ until z ≈ 15; host masses spread over more than an order of magnitude | T | Now |
| HP4 | Pop III host count against redshift in AEOS | [Hazlett et al. 2025](https://arxiv.org/html/2510.11629v1), §III | 216 haloes hosting first Pop III formation to z = 14.6 in 1 comoving Mpc; an unmodified Kulkarni threshold with scatter gives about three times as many Pop III haloes as AEOS at z > 17 | T for rule-S. It cannot test Hazlett et al.'s threshold model, which was calibrated on AEOS | Now |

**What each one compares.** HP1 is a current-occupation curve (S-O1), judged from each host's gas at the snapshot, over all hosts. HP2 is the halo mass distribution at a first event, P(M | first E1) in the design note's §3.3 terms; it is compared with the model's distribution of masses at first E1, never with an occupation fraction. HP2's cuts match E1 exactly (S-E1), which makes it the cleanest test of the cooling step. HP3 and HP4 count hosts of stars, so they need rule-S's births (S-B1) and are matched to the simulations' own definitions of a Pop III host.

**Matching.** Kulkarni et al. ran with σ₈ = 1 (raised from 0.83) in a 0.5 h⁻¹ Mpc box, with M200c halo masses; Schauer et al. used a 1 h⁻¹ Mpc box with streaming in units of σ_rms at z = 200 and J21 from 0 to 0.1, switched on at z ≤ 24. The model is run in each simulation's cosmology and conditions, not the reverse.

### 3.4 Cosmological volume: star formation and UV emissivity

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| CV1 | Pop III formation history in a matched small box: stars formed against redshift | Skinner & Wise 2020 (688 Pop III stars between z ≈ 27.2 and 9.4 in 1 comoving Mpc³); AEOS through Hazlett et al. 2025 (HP4) | Counts and redshifts as published; cosmic variance of one small box | T, scored in a matched box, not as a cosmic mean | Now (z ≳ 15) |
| CV2 | Pop III star formation rate density across published models | [Klessen & Glover 2023](https://ar5iv.labs.arxiv.org/html/2303.12500), Figure 2 | Peak at z ~ 15–20 then decline; a wide spread across six simulations and five semi-analytic models. I did not read numerical values | R: a compilation of models, not evidence | Now (z ≳ 15) |
| CV3 | Late Pop III formation | [Xu, Wise & Norman 2016](https://arxiv.org/abs/1604.03586) (Renaissance, z = 7.6); [Venditti et al. 2023](https://arxiv.org/abs/2301.10259) | Xu: 14 Pop III galaxies with recent formation in about 220 comoving Mpc³; LW suppresses Pop III in primordial haloes below about 3 × 10⁷ M☉. Venditti: Pop III rate density about 10^−3.4–10^−3.2 M☉ yr⁻¹ cMpc⁻³, continuing to z ~ 6–8 | T | General (atomic cooling) |
| CV4 | Observed Pop III UV luminosity function and rate density at z ≈ 6–7 | [Fujimoto et al. 2025, GLIMPSE](https://arxiv.org/pdf/2501.11678), §4.4, Table 6 | log ρ_Pop III between −5.81 and −3.82 M☉ yr⁻¹ cMpc⁻³; about 0.01–1% of the total; photometric candidates, not yet confirmed spectroscopically | T, as a bound | General |
| CV5 | Total star formation rate density and UV luminosity functions at z ≈ 9–16 | [Harikane et al. 2023](https://arxiv.org/abs/2208.01612v3), abstract | 23 candidates; the density declines from z ~ 9 to 12 and possibly to 16, more slowly than a constant-efficiency model predicts | T | General |
| CV6 | Sky-averaged 21-cm absorption at cosmic dawn | [Singh et al. 2022, SARAS 3](https://arxiv.org/pdf/2112.06778) against EDGES | SARAS 3 rejects the EDGES best-fitting profile at 95.3% confidence (55–85 MHz, which I convert to z ≈ 15.7–24.8) | R: contested, not scored until resolved | Now, in principle |

*Inference:* CV1 matters most for the first implementation, because a 1 Mpc box at the mean density is not a cosmic average. Barkana & Loeb 2004 (via the design note §1.1) show small periodic boxes undercounting early haloes by up to an order of magnitude at z = 20, so CV1 is scored in a matched box, with the model run at that box's δ_L = 0 and streaming, and the cosmic mean reported separately. *Inference:* the 21-cm absorption timing depends on Lyα coupling from early stars, which the S-U bands between 10.2 and 13.6 eV touch, so CV6 becomes useful if the observations converge.

### 3.5 Reionization: ionized fraction, optical depth and thermal history

All need the general form. RE1–RE3 form one family, the ionization history: none calibrates, and their agreement counts as one confirmation.

| ID | Quantity | Source | Value and uncertainty | Role |
|---|---|---|---|---|
| RE1 | CMB optical depth to reionization | [Planck 2018 VI](https://arxiv.org/abs/1807.06209v3), abstract | τ = 0.054 ± 0.007 | T (family: ionization history) |
| RE2 | Neutral fraction from quasar damping wings | [Davies et al. 2018](https://ar5iv.arxiv.org/html/1802.06066), abstract | ⟨x_HI⟩ = 0.48 ± 0.26 at z = 7.09; 0.60 +0.20/−0.23 at z = 7.54 (68%, two quasars) | T (same family) |
| RE3 | Neutral fraction from dark pixels | [McGreer, Mesinger & D'Odorico 2015](https://arxiv.org/pdf/1411.5375), abstract | x_HI ≤ 0.06 + 0.05 (1σ) at z = 5.9 and ≤ 0.04 + 0.05 at z = 5.6; 22 quasars | T (same family) |
| RE4 | End of reionization | [Bosman et al. 2022](https://arxiv.org/pdf/2108.03699) | Not over before z = 5.3; uniform-background models excluded at more than 3.5σ at z ≥ 5.4 | T (family: z = 5–6 forest) |
| RE5 | IGM temperature at mean density | [Gaikwad et al. 2020](https://arxiv.org/abs/2001.10018), abstract | T₀ = 11,000 ± 1,600, 10,500 ± 2,100 and 12,000 ± 2,200 K at z = 5.4, 5.6 and 5.8 | T (needs photoheating) |
| RE6 | IGM heating before reionization | [HERA Collaboration 2023](https://arxiv.org/abs/2210.04912v1), abstract | Heated above the adiabatic-cooling limit by z = 10.4; Δ² ≤ 457 mK² at k = 0.34 h Mpc⁻¹, z = 7.9, and ≤ 3,496 mK² at k = 0.36, z = 10.4 (95%) | R until X-ray sources are modelled (K9) |

### 3.6 The later Universe: galaxies and the Lyα forest

| ID | Quantity | Source | Value and uncertainty | Role |
|---|---|---|---|---|
| LU1a | UV luminosity functions at z ≈ 6–7 | [Bouwens et al. 2021](https://ar5iv.labs.arxiv.org/html/2102.07775), Table 5 | The z ~ 6 and 7 Schechter fits, copied at freeze | C for K7 |
| LU1b | UV luminosity functions at z ≈ 8–9 | Bouwens et al. 2021, Table 5 | z ~ 8: M* = −20.93 ± 0.28, φ* = 0.09 +0.09/−0.05 × 10⁻³ Mpc⁻³, α = −2.23 ± 0.20; z ~ 9: M* fixed at −21.15, φ* = 0.021 +0.014/−0.009 × 10⁻³, α = −2.33 ± 0.19 | T |
| LU2 | Ionizing emissivity after reionization | [Becker & Bolton 2013](https://ar5iv.arxiv.org/html/1307.2259) | About 5 ionizing photons per atom per Gyr at z = 4.75; total error +0.454/−0.355 dex in log Ṅ_ion; depends on the assumed temperature–density slope and spectral index | C for K8 |
| LU3 | Photoionization rate and mean free path, z = 5.0–6.1 | [Gaikwad et al. 2023](https://arxiv.org/html/2312.08464v1), §§3–4, Table 1 | Γ_HI about 0.6 × 10⁻¹² s⁻¹ at z = 5.0 falling to about 0.15 × 10⁻¹² at z = 6.1 (posterior medians; total errors larger than statistical); mean free path a lower limit of about 28–43 comoving Mpc at z ≤ 5.2 and below about 22 at z ≥ 6.0 | T, flagged partly dependent on LU2 (family: z = 5–6 forest) |
| LU4 | Lyα effective optical depth distribution | Bosman et al. 2022, Table 4 | 67 sightlines, 5.0 < z < 6.1; mean flux 0.1031 at z = 5.3 and 0.0801 at z = 5.4 | T, same family as LU3 and RE4 |

**Inputs, not targets.** The cosmology is Planck 2018's base ΛCDM (H₀ = 67.4 ± 0.5 km/s/Mpc, Ω_m = 0.315 ± 0.007, σ₈ = 0.811 ± 0.006, n_s = 0.965 ± 0.004), as the 3D plan uses. Using its τ as RE1 is not circular: no structure-formation input is taken from τ.

## 4. Tracing a disagreement to its source

Scores are read from the bottom up. The first scale that fails, with every scale below it passing, points to the link between them; a failure with an earlier failure below it is attributed to the lower one first.

| Fails first at | Every scale below passes | First suspects | How to separate them |
|---|---|---|---|
| Cloud (CL1, CL2) | — | Rule A or the S2 closure; the initialization rule (V0) | V0 alone before any event; conditional replay with the measured supply (design note §2.3) |
| Stellar system (ST2, ST5) | Cloud | S2's totals or S3's fragmentation (rule-S) | Hold K1 at its calibrated value and vary S2; compare the joint prediction of multiplicity and largest share |
| Halo population (HP1–HP4) | Cloud, stellar | Gas dynamics: the supply ledger and initialization; the LW field | Rerun with an imposed J_LW (rule-S §4.3 test a) and v_bc = 0, which removes the feedback loop and streaming |
| Cosmological volume (CV1, CV3) | Halo population | Population statistics: tree abundance and weights, the mass floor, regional averaging; missing populations (atomic cooling, gas outside haloes); the coupled UV loop | Score CV1 in a matched box first; vary the tree prescription (K5) and ε_miss (K4) |
| Reionization or later (RE, LU) | Cosmological volume | The general form's components K7–K9, before rule-S, unless Pop III contributes a large share of the photons | Report the Pop III share of the photon budget beside each score |

**Possible compensation.** A pass at a large scale over a failure at a smaller one is reported as possible compensation, never as success; that is the case Peter's section 5 warns about.

## 5. What the first implementation can reach

| Scale | Targets it can score | Targets that wait for the general form |
|---|---|---|
| Individual cloud | CL1, CL2 (once the 3D run exists), CL4, CL5 | — |
| Stellar system | ST1 (fit), ST2 | ST5 |
| Halo population | HP1–HP4, in their simulations' conditions | — |
| Cosmological volume | CV1 at z ≳ 15 | CV3, CV4, CV5 |
| Reionization | — | RE1–RE5 (RE6 needs X-ray sources) |
| Later Universe | — | LU1–LU4 |

*Inference:* most targets beyond the halo population need sources rule-S's first implementation does not model. Fixing them now still matters: it stops the general form's new components from being tuned with these data in view.

## 6. Agreement criteria (proposal, to be frozen with the table)

- **Simulation targets.** The model's statistic, with its own sampling uncertainty from the tree and assignment ensemble (design note §3.3), is compared with the published value and its stated uncertainty. *Proposal:* agreement means the difference is within the two uncertainties combined in quadrature plus an allowance for definitional mismatch fixed before scoring. For HP1 the published uncertainty is the mass-bin width. For scatter, the model's 25–75% spread is compared with 0.2–0.3 dex treated as a lower limit.
- **Observational targets.** Inside the stated confidence interval; one-sided limits as stated; families scored once (§1 rule 5).
- **Ranges from single objects** (CL1, ST1) are checked for containment, not fitted as scatter.
- **Contested or unverified targets** (role R) are shown and not scored.
- **Margins.** Rule-S draft 5 §1's comparison with a threshold model needs a margin that counts as better; it is frozen with these criteria.

## 7. Fit with the other drafts and the parallel work

- **Design note draft 7.** HP1 uses current occupation (S-O1) and HP2 the distribution at a first event, kept apart as S-O and §3.3 require. The rate a star formation rate density target compares is stellar mass formed per unit time, distinct from S-R3 and S-R4. Radiation stays within S-U's bands in the first implementation; ionizing targets wait for the general form. E3 has no target here beyond the reduced model's own release test, as the design note's division of evidence states. Tree calibration (its §5 item 1) is K5; gas outside haloes (item 7) has no target in this set and stays unmeasured.
- **Rule-S draft 5.** Its §1 comparisons are HP1 and HP4, with Hazlett et al.'s threshold model scored only away from AEOS and Renaissance. Its §4.1 fit of f_frag "on one set of simulations" becomes K1 on ST1, with ST2 held out. Schaerer 2002 stays an input (ST6). Its §4.3 test (a) is HP1's J21 = 30, zero-streaming row.
- **The general rule-S and the population model,** running now, will introduce components. Each gets a row in §2 before it is fitted. If either proposes calibrating on a target marked T here, that is a change to this table, made before any fit and recorded as such.

## 8. Open items

1. **Tree validation data (K5)** are not chosen.
2. **Renaissance's own Pop III hosts** were read only through Xu et al.'s abstract and Hazlett et al. A matched occupation target from Renaissance snapshots would need data access, which only Peter can approve.
3. **Hirano family dependence.** If S2b is chosen, ST2 is partly dependent on its own input; an independent multiplicity target from another group would strengthen the test.
4. **ST3's multiplicity** needs a check of how Skinner & Wise assign stellar masses before it can be scored.
5. **No Lyα forest target below z = 5** was read; the later-Universe forest test is the z = 5–6 family only.
6. **Tolerances, the definitional allowances and the comparison margin** are proposals until frozen.
7. **Depth of reading.** Most sources were read at the abstract and named tables, some through stored copies; values should be rechecked against the full papers when the table is frozen.

## Sources

Opened 2026-12-18; abstracts and the sections or tables named.

- [Becker & Bolton 2013](https://ar5iv.arxiv.org/html/1307.2259), ionizing background and emissivity at 2 < z < 5
- [Bosman et al. 2022](https://arxiv.org/pdf/2108.03699), Lyα optical depth from XQR-30, end of reionization
- [Bouwens et al. 2021](https://ar5iv.labs.arxiv.org/html/2102.07775), UV luminosity functions at z ~ 2–9
- [Davies et al. 2018](https://ar5iv.arxiv.org/html/1802.06066), damping wings of two quasars at z > 7
- [Fujimoto et al. 2025, GLIMPSE](https://arxiv.org/pdf/2501.11678), Pop III candidate and luminosity function at z ≈ 6–7
- [Gaikwad et al. 2020](https://arxiv.org/abs/2001.10018), IGM temperature at z > 5
- [Gaikwad et al. 2023](https://arxiv.org/html/2312.08464v1), photoionization rate and mean free path at z = 5–6
- [Harikane et al. 2023](https://arxiv.org/abs/2208.01612v3), galaxies at z ~ 9–16 from early JWST data
- [Hartwig et al. 2015](https://www.arxiv.org/abs/1411.1238v1), Pop III mass function from stellar archaeology
- [Hazlett et al. 2025](https://arxiv.org/html/2510.11629v1), semi-analytic Pop III model calibrated with AEOS and Renaissance
- [HERA Collaboration 2023](https://arxiv.org/abs/2210.04912v1), 21-cm power spectrum limits and IGM heating
- [Hirano et al. 2014](https://arxiv.org/abs/1308.4456), one hundred first stars
- [Hirano, Sakai & Umeda 2026](https://arxiv.org/abs/2602.20690), Pop III mass functions from 138 zooms
- [Klessen & Glover 2023](https://ar5iv.labs.arxiv.org/html/2303.12500), review of the first stars
- [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169), critical halo mass and its spread
- [McGreer, Mesinger & D'Odorico 2015](https://arxiv.org/pdf/1411.5375), dark-pixel limits on the neutral fraction
- [Planck Collaboration 2020, VI](https://arxiv.org/abs/1807.06209v3), cosmological parameters
- [Schauer et al. 2021](https://arxiv.org/pdf/2008.05663), streaming and LW radiation in first-star formation
- [Singh et al. 2022, SARAS 3](https://arxiv.org/pdf/2112.06778), test of the EDGES absorption profile
- [Skinner & Wise 2020](https://arxiv.org/abs/2001.04480), self-shielding, host masses and multiplicity
- [Sugimura et al. 2023](https://arxiv.org/abs/2307.15108), Pop III binaries and small multiples
- [Venditti et al. 2023](https://arxiv.org/abs/2301.10259), Pop III star-forming environments during reionization
- [Xu, Wise & Norman 2016](https://arxiv.org/abs/1604.03586), late Pop III formation in Renaissance
- [Yoshida et al. 2006](https://arxiv.org/abs/astro-ph/0606106), primordial star formation in ΛCDM

Cited through the design note or rule-S note, not reopened: Barkana & Loeb 2004, Hirano et al. 2015, Naoz, Yoshida & Gnedin 2013, Schaerer 2002.
