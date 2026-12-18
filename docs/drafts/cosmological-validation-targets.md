# Cosmological validation targets for rule-S: a preliminary set, fixed before rule-S changes again

**Status: draft 2, 2026-12-18, revised after Dots' review "2026-12-18 · Cosmological validation targets draft 1 review" (7318514) of draft 1 (7f34208), and updated the same day to cover what Rule-S general draft 2 and population model draft 2 added, and to set up Peter's three-way comparison with Hazlett et al. 2026 (his message of 22:25 UTC). A note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. It answers Peter's request of 2026-12-18 (00:13 UTC, agreed at 00:22 UTC) to "establish a preliminary set of cosmological validation targets now, before further adjustments to Rule-S", covering the scales of his section 5 table: individual cloud, stellar system, halo population, cosmological volume, reionization and the later Universe. Building or scoring anything here would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision.

**What it sits on.** The count design note, draft 7 (`docs/drafts/threshold-free-count-model-design.md` at e0f3414 on `claude/threshold-free-count-design`, accepted in Dots' review ed57b80), whose **Shared definitions** this note uses by label (S-E, S-O, S-M, S-B, S-R, S-U, S-F) and does not change; and the rule-S note, draft 5 (`docs/drafts/rule-s-note.md` at 54ae62c on `claude/rule-s-note`), whose §1 comparisons and §4 fitted and imported inputs it keeps. Two drafts written beside this one follow its split: Rule-S as a general prescription, draft 2 (`docs/drafts/rule-s-general.md` at 7dc32de on `claude/rule-s-note`, its §7.2), and the population model design note, draft 2 (`docs/drafts/population-model-design.md` at 817bf28 on `claude/population-model-design`, its §6). §2 gives every component those drafts name a role in the split between calibration and testing; where they and this note differ, this note governs the split and they follow it.

**Sources.** Literature claims come from papers opened on 2026-12-18, mostly abstracts and the tables or sections named, several through stored copies of the arXiv pages. Where this draft relies on a page Dots checked in 7318514, it says so. This was a targeted selection, not a survey. Papers cited through the design note, the rule-S note or the population model are marked as such and were not reopened. Anything marked *inference* or *proposal* is mine, not a published or measured result.

**Roles.** Every target carries one role:

- **C, calibration:** designated data that one named component may be fitted to (§2).
- **T, independent test:** held back; scored once, after the rules and declarations are frozen, never used to tune.
- **D, dependent test:** scored and shown, but not credited as independent evidence, because it reuses a calibration source's or an input's fit, data or method; the dependency is named in the row.
- **I, input:** a source the framework imports. It cannot also test the framework.
- **R, reported only:** compared and shown, not scored, because it is contested, unconfirmed or descriptive in a way named in the row.

**Groups.** Test rows that share observations or one simulation form a group (§3.7) and count as one independent confirmation.

**Reach.** *Now* means the first implementation (H₂ cooling in minihaloes, the reduced model's domain of about 10–4,000 K and n_H ≤ 10⁴ cm⁻³, radiation in the LW band and below it only, S-U1) could be scored on it. *General* means it needs what the first implementation leaves out: atomic cooling (design note §5 item 8), enriched star formation, ionizing radiation and photoheating (rule-S §4.3), or galaxy assembly.

## Short answer

- **Thirty-seven targets** across the six scales (§3). Under the S2b closure: 4 calibration, 21 independent tests in 15 groups, 3 dependent tests, 3 inputs and 6 reported only. The first implementation can be scored on 9 of the 15 groups, at the cloud, stellar-system and halo-population scales and in small boxes at z ≥ 15. Reionization and later-Universe targets are fixed now so that no adjustment can be made with them in view.
- **No occupation curve, crossing mass, Pop III host count or cosmological quantity calibrates anything in the first implementation.** Tuning rule-S on them would put the threshold back by another route, which rule-S draft 5 §1 already counts against the approach. The two calibrations proposed for the general form (K7, K8) are proposals only, each conditional on declared fixed inputs, and would need Peter's approval (§2.3).
- **Every component has one stated role** (§2): fitted to one named calibration set, imported, run as a sensitivity or structural variant, or open. In the first implementation the only fitted number is f_frag, and its calibration on Sugimura et al. 2023 stands only if that paper gives per-system data compatible with rule-S's definitions; otherwise f_frag stays open and is run as a sensitivity. The summary selection s(H) and anything fitted from the 3D run use development data only.
- **Dependencies are named, not hidden.** The GLIMPSE upper estimate rescales the Bouwens luminosity function proposed for calibration, so it is a dependent test; under S2b, Hirano et al. 2026's inferred stellar masses rest on a Hirano et al. 2014 fit; Skinner & Wise's stars per halo come from an assumed mass function; Gaikwad et al. 2023 reuse Bosman et al.'s forest data.
- **A first failing scale suggests where to look, not the cause** (§4). A cause is assigned only after isolating one component at a time. Scores have three outcomes, agree, disagree or inconclusive, and the first score stays visible after any revision (§6).

## Changes for the comparison with Hazlett et al. 2026

1. **Baseline 2 is Hazlett et al. 2026's calibrated threshold** (§2.4), with what it fitted on AEOS and on Renaissance listed, so each target's standing for it is clear.
2. **A new section sets up Peter's three-way comparison** (§2.5): Hazlett et al.'s threshold, Rule-S on modelled supply, and Rule-S on supply measured in 3D, run on the same halo histories and under the same radiation and streaming assumptions. Pop III onset is scored first, then the UV background.
3. **The data split.** Renaissance is the held-out test. AEOS is a test for both Rule-S variants, but for Hazlett et al.'s threshold it measures only the quality of the fit. Hazlett et al. fitted their Pop III threshold on AEOS. Their Pop II pieces were fitted on Renaissance, so a common Pop II module and an imposed radiation field keep those pieces out of the onset comparison. A new target, HP5, records the onset of Pop III formation in Renaissance, which needs data access that only Peter can approve.
4. **Streaming.** AEOS ran with no streaming, and Hazlett et al. matched that. The three-way comparison is therefore scored at zero streaming. Streaming rests on HP1, HP2 and ST2a, where only Kulkarni et al.'s dependence is in play for the baseline.

## Changes in the update to draft 2, from the parallel drafts

1. **Five parts added by Rule-S general draft 2** now have rows (§2.1, §2.4): the forward birth hazard (K12), the general form's delivery closure from aperture to stars (K13), the conversion horizon τ, the gas-seeded centre, and the two baseline threshold models Rule-S is compared with.
2. **Streaming-dependent gas transfers.** Draft 2 listed them as imported from M07, which is wrong: M07 has no coherent streaming background in its small-scale equations. They are now a method imported from Tseliakhovich & Hirata 2010's moving-background equations, computed as a build item and not fitted (§2.2), as population model draft 2 §1.2 says.
3. **K10 covers both choices of summaries:** Rule-S's s(H) and the surrogate's summaries in the population model, chosen on the same development records. The surrogate's tabulation and the comparison tolerances have their own row, as internal checks (§2.2).

## Changes from draft 1, by Dots' review finding (7318514)

1. **GLIMPSE and the luminosity functions (CV4, LU1b).** CV4 is split: the single-candidate lower estimate (CV4a) is reported only, with its assumptions, and the upper estimate, which rescales the Bouwens z ≈ 6 luminosity function used by K7, is a dependent test (CV4b). Neither is a population measurement. LU1b keeps out the calibration redshifts but shares LU1a's survey and is now a dependent test; CV5 (JWST, z ≈ 9–16) is the held-out test of K7.
2. **Stellar tests (ST1–ST3).** ST2 is split into cloud counts and environmental trends (ST2a, a test) and inferred stellar masses and multiplicity (ST2b, a dependent test under S2b, because its mapping from inflow to stellar mass uses a Hirano et al. 2014 fit). ST3 draws stars from an assumed mass function and is descriptive only for fragmentation. ST1 is three clouds with mergers and surviving systems, not a single object; K1 is fitted to it only with per-system multiplicity, largest share, epoch and a compatible total and seed definition, and is otherwise left open.
3. **Calibration scope (§§1–2).** K7 and K8 are proposals for the general form, each conditional on declared fixed inputs whose uncertainties are propagated or reported as conditional sensitivities; LW and ionizing escape are separate components, each applied once. §2 now gives a role to every component the rule-S, Rule-S general and population-model drafts name, including release and delay, growth and its termination, coolant and summary selection, route B barriers and profiles, and spectra and transfer. Rule-S general draft 1 §7.2 needs to scope its exclusion of cosmological calibration to the first implementation, or decline K7 and K8 (§2.3).
4. **Halo comparisons (HP1, HP2).** HP1's fit is written as Kulkarni et al.'s Eq. 1, M_crit = M_20 [(1 + z)/21]^(−α), with the Table 2 caption's different form kept as a warning. HP2 lists everything to match, flags the paper's printed density unit, is scored only to 2σ_rms streaming, and is described as first qualification, distinct from current occupation and from release.
5. **Groups (§3.7).** Gaikwad et al. 2023 reuse the Bosman forest data behind LU4 and RE4: one group. LU2 is earlier and at another redshift: shared forest assumptions are flagged without treating the observations as shared. Planck's τ is scored conditional on the shared cosmological fit. Skinner & Wise (ST3, HP3, CV1a) and AEOS (HP4, CV1b) each form a group; CV1a uses the matched z ≥ 15 subset of the 688 stars; a model tuned on AEOS never counts as AEOS confirmation.
6. **Scoring (§§4, 6).** A first failing scale points where to investigate; cause is assigned only after isolating one component at a time. Quadrature only for independent standard errors; a grid width is resolution and HP1's 25–75% span describes the curve, and neither is a Gaussian error. Matched curves, uncertainty and covariance, selection and censoring, one-sided limits, a margin and an inconclusive outcome are declared before scoring; the first score stays visible, and repeats after a revision are diagnostics until tested on fresh data.

## 1. Rules that stop errors from compensating

1. **One component, one role, at its own scale.** A fitted component is fitted only to data at the scale where it acts: fragmentation to resolved disks, a galaxy efficiency to a galaxy luminosity function, an escape fraction to an ionizing emissivity. No component is fitted to a large-scale result that many components produce together.
2. **Inputs are not tests.** A source the framework imports cannot then confirm it. A test that reuses an input's or a calibration source's fit, data or method is a dependent test (D), shown but not credited.
3. **No calibration on occupation or cosmology in the first implementation.** If a test of occupation fails, the cause is traced (§4) and the component responsible is revised against its own calibration data, never against the occupation curve. In the general form, only K7 and K8 (§2.3) are proposed exceptions, at the galaxy and emissivity scales, never on occupation.
4. **Freeze first.** The target table, the matching definitions, the scoring declarations (§6) and the roles are frozen, with a recorded hash, before rule-S is adjusted again, as [AGENTS.md](../../AGENTS.md) requires: freeze comparison rules, tolerances and holdouts before tuning, and never retune after a holdout is scored.
5. **Scored tests are spent, and stay visible.** The first score of a T or D target is recorded and kept. If that score influences a revision, later comparisons with the same target are labelled diagnostics, not tests, until the revised framework is tested on data not yet scored.
6. **Groups count once.** Rows that share observations or a simulation form a group (§3.7); agreement within a group is one confirmation.
7. **Matched definitions.** A simulation comparison reproduces the simulation's own cuts, halo mass definition, cosmology, box size, streaming speed, LW intensity, cadence and redshifts before scoring, as rule-S draft 5 §1 requires. Current occupation (S-O1), cumulative ancestry (S-O2), first qualification (the halo mass at a first event) and release (S-E3) are different quantities, compared only with their own counterparts. A star formation rate density is stellar mass formed per comoving volume per unit time, distinct from the site-event rate (S-R3) and the birth rate (S-R4).
8. **Every revision re-scores every scale**, as a report of what the change did; rule 5 still decides what counts as a test.

## 2. Every component and its role

Roles of a component: **fitted** (one calibration set, named), **imported** (a named source, which then cannot test it), **sensitivity** (a stated range or set of values, reported as a spread, never chosen to match a target), **structural variant** (alternative forms, each run and labelled, disagreement reported, not averaged) or **open** (no role settled yet; it may not be fitted until it has one). Picking the value or variant that best matches a T or D target is fitting and is not allowed.

### 2.1 Rule-S (rule-S draft 5; Rule-S general draft 1)

| ID | Component | Role | Calibration set or source | Then cannot test it |
|---|---|---|---|---|
| K1 | Fragmentation f_frag (draft 5 §4.1; general §3.3) | Fitted, *conditional*, as a function of the ratio of total to seed mass (general §3.3) | ST1, only if Sugimura et al. 2023 give per-system multiplicity, largest share, the epoch they are counted at, and a total and seed definition compatible with rule-S's. Otherwise **open**, run as a sensitivity | ST1 |
| — | Share law: Dirichlet concentration 1; fragment floor at the M20 seed mass; fallback to the largest share | Declared assumptions (the floor's seed mass is an M20 result) | — | — |
| — | Release test and E3 (design note §2.2) | Fixed definition, not adjusted | — | — |
| — | p_star = 1; P(star \| E3) | Sensitivity; P(star \| E3) open until paired histories exist (draft 5 §2.5) | — | — |
| — | Release-to-seed delay (general §3.1) | Sensitivity: not predicted in the first implementation; the one chained example (about 5.83 Myr) is illustrative and not applied to every branch (S-E5) | — | — |
| K2 | Growth closure S2a, S2b or S2c (draft 5 §3.2; general §3.2) | Structural variant. Under S2b, Hirano et al. 2015's scaling is imported, with Hirano et al. 2014 in the same group | S2b: CL4 (I), ST4 (I) | CL4, ST4; ST2b becomes dependent |
| — | Disk ledger: drain time and drain tolerance (general §3.2, §6) | Sensitivity | — | — |
| — | Growth termination: the feedback stop (draft 5 §3.2; general §3.2) | First implementation: imported as draft 5 §3.2 names it. General form: the stop law is a structural variant (general §6) | Draft 5 §3.2's source | That source |
| — | Lifetimes and photon rates (draft 5 §4.2) | Imported | ST6, Schaerer 2002 Tables 3–5 | ST6 |
| — | Spectral template: blackbody at the zero-age T_eff against model atmospheres (draft 5 §4.2; general §6) | Structural variant | — | — |
| — | Transfer: Lyα screening at 10.2–11.2 eV and Lyman-series screening in the LW band, against line transfer (draft 5 §4.3; S-U3; general §6) | Structural variant | — | — |
| — | Constant emission box over the lifetime | Approximation, labelled | — | — |
| K3 | LW and sub-LW escape fraction (draft 5 §4.3 step 2) | Sensitivity, applied once to the intrinsic LW and sub-LW rates (S-U2). Separate from ionizing escape (K8) | — | — |
| K4 | Missing emissivity ε_miss(z) (draft 5 §4.4) | Sensitivity, stated shapes and amplitudes | — | — |
| — | Coolant (general §3.1, §3.2) | First implementation: H₂ only, with S-E1's cuts fixed. The general form's coolant-specific conditions use imported cooling physics and a critical metallicity to be imported (general §3.3); not fitted | To be named in the general form | That source |
| K10 | Choice of summaries: Rule-S's s(H) (general §2.2) and the surrogate's summaries in the population model (population §2.2) | Fitted on **development records only**: the reduced model's own development histories and the 3D development run (CL2a), then scored on held-out records, from independent families of histories, against a version given more of the history. One row for both, because both are chosen on the same development records; a summary chosen by looking at a test spends that test (general §2.2) | CL2a and reduced-model development histories | None of §3's T or D targets may enter the selection |
| K12 | Forward birth hazard (general §1.2 step 3, §3.3) | First implementation: **not built**; draft 5's retrospective partition (K1) stands. General form, once built: it replaces K1 and takes over K1's calibration conditions, fitted only on resolved disk data with per-system births, multiplicity, largest share and epoch (ST1 if Sugimura et al. 2023 give them); otherwise **open**, run as a structural variant. K1 and K12 are never both fitted to the same data | ST1, under K1's conditions | ST1; ST2a stays a test and ST2b dependent as before |
| K13 | General form's delivery closure from aperture to stars (general §3.2, §2.4) | Structural variant (draft 5's disk ledger and the alternatives the general form names), not fitted. A fitted parameter would make it **open** until a calibration set at the disk scale is named, which must not be CL1 or any other T or D target | — | — |
| — | Conversion horizon τ (general §3.1) | Fixed definition, frozen with this table before any test and not adjusted afterwards; results at other values of τ are reported as diagnostics, never used to choose τ | — | — |
| — | Gas-seeded centre for candidates with no dark matter peak (general §2.4) | Fixed definition, using S-F1's convergence rule unchanged. The choice between gas and dark matter seeding is a structural variant, and the comparison of the two seeds on 3D hosts uses CL2a only, so CL2b keeps its endpoints | CL2a, as a check of method | CL2b keeps its endpoints |
| — | No-anticipation test and the forward ledger's closure tolerance (general §1.2, §1.4) | Checks of the method, frozen before use; not data and not fitted | — | — |

### 2.2 Population model and count design (design note draft 7; population model draft 1)

| ID | Component | Role | Calibration set or source | Then cannot test it |
|---|---|---|---|---|
| K5 | High-redshift merger trees, abundance and the merger kernel of population §3.2 (design note §5 item 1; population §3.1) | Open: dark-matter-only trees at 10⁵–10⁶ M☉ and z = 15–30, not yet chosen, independent of the boxes in HP1–HP4 and CV1 unless only their dark matter is used, which is flagged | To be chosen | Those trees |
| — | Abundance under streaming (population §3.1) | Imported, with sensitivity | Tseliakhovich, Barkana & Hirata 2011 via the population model, or another source it names | That source |
| — | v_bc-dependent small-scale gas transfers (population §1.2) | Imported method, computed as a build item: M07 has no coherent streaming background in its small-scale equations, so the transfers follow Tseliakhovich & Hirata 2010's moving-background equations and are checked against them; not fitted. M07's zero-streaming transfers stay an input. Streaming enters once, either through these transfers or through zero-streaming transfers plus an explicit offset of gas against dark matter (population §1.2) | Tseliakhovich & Hirata 2010, via the population model | — |
| — | RMS streaming speed | Imported (Tseliakhovich & Hirata 2010, 30 km/s at recombination), with M07's relative-velocity transfer as a check | Tseliakhovich & Hirata 2010 | — |
| K6 | Gas-supply ledger, the η distribution (design note §1.2; population §1.4) | Hypotheses tested (design note §4 V2). Any fitted parameter is fitted on the 3D development run only | CL2a | CL2b keeps its specified endpoints |
| — | Start-state rule (design note §2.3) | Imposed and varied; any adjustment from CL2a only. V0 on the main run is a test | CL2a | CL2b |
| — | Profile-infall model (population §1.4) | Structural variant; checked on CL2a only | CL2a | CL2b |
| K11 | Route B barriers and pressure term (population §4.2), and route B's candidate criterion where it uses them (general §2.3), which is fixed before any test | Imported in form from Shen et al. 2006 (dark matter barriers), with sensitivity; the gas barrier's difference from them is a stated limit. If a barrier parameter is ever fitted: **open** until a calibration set is named, which must not be any T or D target here | Shen et al. 2006 via the population model | — |

| — | Surrogate's own tabulation; the analytic tiers' tolerances; route matching rules, class definitions and swap overlap fraction (population §2.2, §3.2, §5) | Not fitted to any target. The surrogate is accepted only against full Rule-S on held-out development records, an internal check, not evidence; the rest are frozen with their comparison before any outcome. If any acquires a fitted parameter, it needs its own row first | — | — |

### 2.3 Proposed for the general form only

| ID | Component | Proposed role | Calibration set | Fixed inputs to declare, with uncertainties propagated or reported as conditional sensitivities | Then cannot test it |
|---|---|---|---|---|---|
| K7 | Enriched (Pop II) star formation efficiency | Fitted, *proposal* | LU1a, Bouwens et al. 2021 at z ≈ 6–7 | A luminosity function constrains more than efficiency: the dust correction, the conversion from UV to star formation and its mass function, halo abundance and the duty cycle | LU1a; LU1b and CV4b dependent |
| K8 | Ionizing escape fraction | Fitted, *proposal* | LU2, Becker & Bolton 2013 at z = 4.75 | LU2 constrains total emissivity: intrinsic ionizing production and its spectra, other sources including AGN, and LU2's own spectral and temperature–density assumptions (Dots' check, p. 9) | LU2 |
| K9 | X-ray heating efficiency | Open | None; RE6 is a bound | — | — |

**Scope.** In the first implementation no cosmological-volume, reionization or later-Universe data calibrate anything, which matches Rule-S general draft 2 §7.2. If Peter admits K7 and K8 for the general form, that section's exclusion has to be scoped to the first implementation; otherwise K7 and K8 are declined, and LU1a and LU2 become tests.

### 2.4 Comparison models

| Model | Role | Source | Scored only on |
|---|---|---|---|
| Baseline 1: a fixed threshold M_crit(z) as a step (general §5.5) | Imported from a published fit, named at freeze; not fitted to any T or D target | A published fit | T targets independent of its source |
| Baseline 2: an environment-dependent threshold M_crit(z, J, v_bc) with log-normal scatter (general §5.5) | Imported, not refitted: **Hazlett et al. 2026's calibrated threshold** (§3.2.1). Kulkarni et al.'s Eq. 1 with M_20 multiplied by 2.25 and α lowered by 0.8, the floor being the smaller of M_crit and the atomic-cooling mass. A log-normal scatter of 0.4 dex is drawn at halo formation and kept, and after a merger the descendant takes one progenitor's draw. Streaming is set to zero, and the LW background is taken from AEOS | [Hazlett et al. 2026](https://arxiv.org/html/2510.11629v1) (ApJ 1009, 3; read through its arXiv version) | T targets independent of what it was fitted on (below). A fit made on one simulation is never scored on that simulation |

**What Hazlett et al. 2026 fitted, and on what** (read from the paper's §§2.2, 3.2.1–3.2.2 and Table 1, through a stored copy):

- **On AEOS:** the threshold's normalization and slope, the 0.4 dex scatter, the Pop III stellar masses (a fit to AEOS's star-forming cells per event, with a Salpeter-slope mass function), the Pop II delay, and the Pop II burst mass for haloes below 4 × 10⁶ M☉. The LW background is AEOS's own.
- **On Renaissance:** the Pop II burst mass for haloes of 4 × 10⁶ M☉ and above, the steady-stage efficiency of 1% per free-fall time and, as Table 1 groups it, the quiescent period. Their earlier model (Hazlett et al. 2025) was compared with Renaissance over 11 < z < 25.
- **Not fitted:** the atomic-cooling floor, the critical metallicity, the escape fractions and the rule for ionized regions. The paper's own comparisons with AEOS are with the haloes it was fitted on, and it defines no held-out set.

**Its standing on each target.**
- **AEOS (HP4, CV1b):** in-sample, so it is reported as fit quality only and left out of the comparison. These stay tests for Rule-S.
- **Renaissance:**
  - **Pop III onset (HP5):** held out for the threshold, provided the comparison holds Pop II and the radiation field common to all models (§2.5).
  - **Anything set by its Renaissance-fitted Pop II pieces:** dependent for the baseline. This covers the full model's LW and UV output and late Pop III formation, so CV3's Renaissance part is dependent for it too.
  - **The 2025 model:** it was compared with Renaissance, so it is not used as a baseline here.
- **HP1:** comes from Kulkarni et al.'s own simulations, which Eq. 1 was fitted to, so it is left out of the comparison.
- **HP2 and HP3:** independent of all of this.

Rule-S itself is still scored on every T target; the exclusions apply only to the comparison with the baseline. The margin that counts as a gain over baseline 2 is frozen with §6.

### 2.5 The three-way comparison with Hazlett et al. 2026 (*proposal*, from Peter's message of 22:25 UTC)

**Models.**
- **M-H:** baseline 2 as above.
- **M-S0:** Rule-S on supply histories modelled from halo assembly by the reduced model and the gas ledger (route A, K6).
- **M-S1:** the same frozen Rule-S on supply measured through each candidate's aperture in the test simulation's own gas.

No model is refitted on the test data. Rule-S's own fitted parts stay as §2.1 sets them: K1 on ST1, and K10 on CL2a and the development histories.

**Held common to all three.**
- **Halo histories:** the same catalogue and merger trees, built from the test simulation's own dark matter. This is the case K5 flags.
- **Conditions:** the same cosmology and box, and zero streaming.
- **Radiation, stage 1:** the same imposed LW and ionizing field, the simulation's own history, used as an input and not a fit.
- **Pop II and enrichment:** the same treatment, either imposed from the simulation or one common module.
- **Host definition:** a Pop III host defined as the simulation defines one.

**M-S1's inflow.**
- **Causal:** read only from the history up to each time.
- **Cut at the first star:** stops at the candidate's first star particle or Pop III formation.
- **No outcome information:** contains no field that marks star particles, so it carries no information about the outcome. The no-anticipation check (general §1.4) is run on it.
- **Data access:** this needs gas data from the test simulation, which only Peter can approve.

**Stage 1, when and where Pop III formation begins.**
- **Held-out data:** HP5 in Renaissance. M-H's threshold was fitted on AEOS, not Renaissance, and Rule-S on neither.
- **Statistics:** declared before scoring as §6 requires.
  - **When:** first-host counts against redshift.
  - **Halo mass:** the host mass at first Pop III formation.
  - **Where:** a halo-by-halo match, scored as hits, false hosts and missed hosts within a redshift window frozen in advance, as Hazlett et al.'s Figure 6 does in-sample.
- **Secondary checks, not the decisive test:**
  - **AEOS, a test for M-S0 and M-S1:** for M-H it measures fit quality.
  - **A spatial split of AEOS:** M-H's three threshold parameters are refitted on one half and all three models are scored on the other. One 1 cMpc box with 216 hosts gives halves that are small and spatially correlated.
- **Which gain is which:**
  - **Effective mass scale:** a gain of M-S0 over M-H, by the margin frozen with §6, says the halo mass scale emerges from gas history.
  - **Inflow:** a gain of M-S1 over M-S0 says inflow carries the improvement. That is the 3D plan's P1 question, scored here on onset rather than on P1's own endpoint.

**Stage 2, the UV background.**
- **Setup:** each model's stage-1 output is carried forward with one common stellar module (Rule-S's mass draw and Schaerer 2002's emission, ST6) and one common radiation step. The field is solved self-consistently (S-R7) rather than imposed.
- **Variant:** each model with its own stellar treatment is shown as a secondary variant, labelled as such.
- **Target:** the simulation's own LW and ionizing history.
- **Dependent pieces:** the absolute level is a dependent test in Renaissance for all three models, because any Pop II module that fits Renaissance shares Hazlett et al.'s Renaissance calibration.
- **The test:** the differences between the three models, with Pop II held common. These are scored over the redshifts where Pop III supplies a stated share of the LW output, reported beside each score as §4 requires.
- **Reach:** observational UV and reionization targets (§§3.4–3.6) wait for the general form.

**Streaming.** AEOS has no streaming, and Hazlett et al. set it to zero to match, saying themselves that this is not typical. Whether Renaissance included streaming is to be checked. If it did not, stage 1 and stage 2 are scored at zero streaming only. Streaming is then tested on HP1's 30 km/s row, HP2 to 2σ_rms and ST2a, where M-H's streaming dependence is only Kulkarni et al.'s, untouched by the AEOS adjustment. M-H is not compared on HP1, because HP1 is Eq. 1's own source.

**Left open for Peter.** Data access to Renaissance and AEOS outputs (the halo catalogues, the gas through apertures and the LW history). Which Renaissance regions and redshifts are used; Hazlett et al.'s text does not name them.

**New components.** A component added by any later draft gets a row here before it is fitted, with its role and, if fitted, its one calibration set at its own scale and the targets that then cannot test it.

## 3. The targets, by scale

### 3.1 Individual cloud: cooling, collapse, retention and accretion

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| CL1 | Protostellar accretion rate and single-core outcome in one cosmological cloud | [Yoshida et al. 2006](https://arxiv.org/abs/astro-ph/0606106), abstract | 10⁻³–10⁻² M☉/yr; no fragmentation of the core to n = 10¹⁶ cm⁻³; M_ZAMS 60–100 M☉. One cloud: a range, checked for containment | T (S2's supply) | Now |
| CL2a | The STG-04 development run (T2, a different seed) | 3D plan; design note §4 | Development data | C, for K6, K10, the start-state rule and the profile-infall model only | Now, once run |
| CL2b | E1 and E2 timing, recovery of cooled gas by z = 16, initialization and gas ledger in the main run | Design note §4, checks V0–V3, with the plan's own frozen rules | As the plan freezes them. One box, one streaming speed; E3 is not validated there | T, for its specified endpoints | Now, once run |
| CL3 | Release-test mechanics against M13's recorded outcomes | Design note §2.2, `experiments/m13/binding-results.json` | Exposure 0.25 at 4.92 Myr for `filament_supply`, and the other recorded cases | R: a known-answer regression, not evidence (AGENTS.md) | Now |
| CL4 | Stellar mass against infall rate over many clouds | Hirano et al. 2015 via the design note §3.1 (1,540 clouds; 264 M☉ scaling with Ṁ^0.7, H₂ branch) | As published | I under S2b; otherwise T (group H) | Now |
| CL5 | Gas content against streaming | Naoz, Yoshida & Gnedin 2013 via the design note §1.2 | Characteristic mass about 1.7 × 10⁴ M☉ with no streaming to about 3 × 10⁶ M☉ at 3.4σ near z ≈ 15 (rounded). Content, not inflow | T for the ledger's gas content; I if a later draft adopts this fit as an input | Now |

*Inference:* no source in this set gives a cloud-scale target for retention (E2) or lasting collapse (E3) with this project's definitions, so those rest on the 3D main run (E2 only) and on the reduced model's own release test, as the design note says.

### 3.2 Stellar system: mass, multiplicity, lifetime and UV output

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| ST1 | Per-system multiplicity, largest share and total at a stated epoch | [Sugimura et al. 2023](https://arxiv.org/abs/2307.15108), abstract | Three clouds followed for about 10⁵ yr, with mergers and surviving systems; wide binaries or small multiples; totals above 30 M☉, separations above 2,000 au; total rises with cloud-scale accretion rate; individual masses lowered by sharing. Per-system values not yet read | C for K1, conditional (§2.1) | Now |
| ST2a | Star-forming clouds per halo, and their trends with halo mass, redshift and streaming | [Hirano, Sakai & Umeda 2026](https://arxiv.org/abs/2602.20690), abstract | 138 zooms; low-mass, low-streaming haloes form one or a few; massive, high-streaming haloes many; large halo-to-halo scatter at fixed environment | T | Now |
| ST2b | Inferred stellar masses and multiplicity, including the ≳10³–10⁴ M☉ tail | Hirano, Sakai & Umeda 2026; the mapping from cloud inflow to stellar mass uses a Hirano et al. 2014 fit on the feedback-limited branch (Dots' check, §2) | As published | D under S2b (group H); under S2a or S2c, T, labelled inferred rather than resolved | Now |
| ST3 | Pop III stars per halo in a cosmological box | [Skinner & Wise 2020](https://arxiv.org/abs/2001.04480), abstract and body | Median 4 per halo, at most 16; 16% single. Stars are drawn from an assumed mass function (Dots' check, Eq. 5) | R, descriptive only for fragmentation (group SW) | Now |
| ST4 | Range of final Pop III masses | [Hirano et al. 2014](https://arxiv.org/abs/1308.4456), abstract | 100 stars, 10–1,000 M☉; low accretion rates self-limit at several tens of M☉, high rates grow past 100 M☉ | I under S2b; otherwise T (group H) | Now |
| ST5 | Low-mass end of the Pop III mass function, from the absence of metal-free survivors | [Hartwig et al. 2015](https://www.arxiv.org/abs/1411.1238v1), abstract | No survivor in 4 × 10⁶ (2 × 10⁷) halo stars excludes an extension below 0.8 M☉ at 68% (99%); Hamburg/ESO tentatively excludes below 0.65 M☉ at 95%, with significant uncertainties | T, one-sided | General (needs survival to z = 0 and galaxy assembly) |
| ST6 | Lifetimes and time-averaged photon rates by mass | Schaerer 2002 Tables 3–5, via rule-S §4.2 | As tabulated | I | — |

*Inference:* ST5 is a sharp test of rule-S's fragment floor. M20's seed masses (0.0088–0.065 M☉, rule-S §4.1) are far below 0.8 M☉, so a rule-S that keeps many small fragments as survivors would predict metal-free stars that should still be shining.

### 3.3 Halo population: occupation, effective cooling mass and scatter

All tests; none calibrates (§1 rule 3). Rule-S draft 5 §1's comparison of the emergent curves with a conventional threshold model stands, with that model scored only on data not used to calibrate it.

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| HP1 | Current occupation (S-O1) under the paper's cell mask: at least one highest-level cell with T < 0.5 T_vir and n > 100 cm⁻³; M_crit is the mass bin where half the haloes qualify, with 25% and 75% masses | [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169), §3, Eq. 1, Table 2 | At z = 20: J21 = 0, v_bc = 0: 2.05 × 10⁵ M☉ (Q1 1.76 × 10⁵, Q3 2.81 × 10⁵); J21 = 30, v_bc = 0: 3.73 × 10⁶ (rule-S §4.3's first test); J21 = 0, v_bc = 30 km/s: 6.71 × 10⁵. Fit M_crit = M_20 [(1 + z)/21]^(−α) (Eq. 1), which returns M_20 at z = 20; the Table 2 caption prints a different form, a warning kept. The bin width is the mass resolution of M_crit. The 25–75% span, 0.2–0.3 dex and called a likely lower limit by the authors (split samples give about 0.1 dex), describes the occupation curve | T | Now |
| HP2 | Halo mass at first qualification with the E1 cuts, inclusive (n ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴ per H nucleus), each halo counted at its first qualifying snapshot: the fitted minimum (M_min) and mean log mass (M_ave) | [Schauer et al. 2021](https://arxiv.org/pdf/2008.05663), §§2.4, 4.3–4.4 | M_min ≃ 3 × 10⁵ M☉ with no LW and no streaming. log M_ave = 6.0174(1 + 0.166√J21) + 0.4159 v_bc/σ_rms; log M_min = 5.562(1 + 0.279√J21) + 0.614(1 − 0.560√J21) v_bc/σ_rms; J21 ≤ 0.1. The fitted minimum overtakes the mean near 2.5σ_rms, which the authors attribute to poor statistics | T for 0 ≤ v_bc ≤ 2σ_rms; R above | Now |
| HP3 | Pop III host masses with LW and self-shielding | [Skinner & Wise 2020](https://arxiv.org/abs/2001.04480), abstract and body | 84% of hosts below the Machacek et al. 2001 threshold; mean host mass below 10⁶ M☉ until z ≈ 15; spread over more than an order of magnitude | T (group SW) | Now |
| HP4 | Count of haloes hosting first Pop III formation against redshift in AEOS | [Hazlett et al. 2026](https://arxiv.org/html/2510.11629v1) (ApJ 1009, 3; read through its arXiv version), §3.1 (sample) and §3.2.1 (threshold) | 216 first hosts to z = 14.6 in 1 comoving Mpc, with no streaming; an unmodified Kulkarni threshold with scatter gives about three times as many at z > 17 | T for rule-S (group AEOS). A model tuned on AEOS, such as Hazlett et al.'s, never counts as AEOS confirmation; for it, HP4 is fit quality only | Now |
| HP5 | Onset of Pop III formation in Renaissance: first-host counts against redshift, host mass at first formation, and which haloes host it | Renaissance outputs, to be read; Hazlett et al. 2026 §2.2 for what they used | Values not yet read; regions and redshifts to be chosen and frozen | T for rule-S and for Hazlett et al.'s AEOS-fitted threshold, under §2.5's common Pop II and radiation (group REN). Needs data access, which only Peter can approve | Now, once data are approved |

**What each one compares.** HP1 is current occupation (S-O1), judged from each host's gas at the snapshot, over all hosts. HP2 is first qualification, the halo mass distribution at a first event, P(M | first E1) in the design note's §3.3 terms; it is distinct from current occupation and from release (S-E3), and is compared with the model's masses at first E1. HP3, HP4 and HP5 count hosts of stars, so they need rule-S's births (S-B1) and the simulations' own definition of a Pop III host.

**Matching.** HP1: σ₈ = 1 (raised from 0.83), a 0.5 h⁻¹ Mpc box, M200c masses, the paper's snapshot redshifts, and the model binned in the same log-mass bins. HP2: any qualifying gas cell, the paper's halo mass floor, its cadence and first-snapshot ancestry rule, its redshift pooling, its fitted statistic in log mass and, for the minimum, the sample size behind it; a 1 h⁻¹ Mpc box; streaming in units of σ_rms at z = 200; J21 from 0 to 0.1, switched on at z ≤ 24. The paper prints its density threshold with a typo in the unit (Dots' check); the cut is 100 per cubic centimetre. The values of each item are copied from the papers at freeze. The model is run in each simulation's conditions, not the reverse.

### 3.4 Cosmological volume: star formation and UV emissivity

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| CV1a | Pop III stars formed against redshift, z ≥ 15 subset | Skinner & Wise 2020 (688 stars between z ≈ 27.2 and 9.4 in 1 comoving Mpc³) | The z ≥ 15 subset, counted at freeze; one small box | T (group SW), in a matched box | Now |
| CV1b | Pop III formation against redshift in AEOS, by a statistic other than first hosts (stars or stellar mass formed) | Hazlett et al. 2026's comparison with AEOS (§4) | Values not yet read; to z = 14.6 | T (group AEOS), in a matched box | Now |
| CV2 | Pop III star formation rate density across published models | [Klessen & Glover 2023](https://ar5iv.labs.arxiv.org/html/2303.12500), Figure 2 | Peak at z ~ 15–20 then decline; wide spread across six simulations and five semi-analytic models; numerical values not read | R: a compilation of models | Now (z ≳ 15) |
| CV3 | Late Pop III formation | [Xu, Wise & Norman 2016](https://arxiv.org/abs/1604.03586) (Renaissance, z = 7.6); [Venditti et al. 2023](https://arxiv.org/abs/2301.10259) | Xu: 14 Pop III galaxies with recent formation in about 220 comoving Mpc³; LW suppresses Pop III in primordial haloes below about 3 × 10⁷ M☉. Venditti: Pop III rate density about 10^−3.4–10^−3.2 M☉ yr⁻¹ cMpc⁻³, continuing to z ~ 6–8 | T | General |
| CV4a | Single-candidate lower estimate of the Pop III rate density at z = 5.6–6.6 | [Fujimoto et al. 2025, GLIMPSE](https://arxiv.org/pdf/2501.11678), §4.4, Table 6 | log ρ_Pop III about −5.81 M☉ yr⁻¹ cMpc⁻³ from the one candidate, GLIMPSE-16043; its photometric redshift, lensing correction and Pop III spectral templates are assumed; not confirmed spectroscopically | R, not a population measurement | General |
| CV4b | Upper estimate, same redshifts | GLIMPSE §4.4 | log ρ_Pop III about −3.82, from rescaling the Bouwens et al. 2021 z ≈ 6 luminosity function; about 1% of the total | D on LU1a (group UV-HST); not a population measurement | General |
| CV5 | Total star formation rate density and UV luminosity functions at z ≈ 9–16 | [Harikane et al. 2023](https://arxiv.org/abs/2208.01612v3), abstract | 23 candidates; the density declines from z ~ 9 to 12 and possibly to 16, more slowly than a constant-efficiency model predicts | T; the held-out test of K7 | General |
| CV6 | Sky-averaged 21-cm absorption at cosmic dawn | [Singh et al. 2022, SARAS 3](https://arxiv.org/pdf/2112.06778) against EDGES | SARAS 3 rejects the EDGES best-fitting profile at 95.3% confidence (55–85 MHz, which I convert to z ≈ 15.7–24.8) | R: contested | Now, in principle |

*Inference:* CV1a and CV1b matter most for the first implementation, because a 1 Mpc box at the mean density is not a cosmic average; Barkana & Loeb 2004 (via the design note §1.1) find small periodic boxes undercount early haloes by up to an order of magnitude at z = 20. They are scored in matched boxes at δ_L = 0 and the simulation's streaming, with the cosmic mean reported separately.

### 3.5 Reionization: ionized fraction, optical depth and thermal history

All need the general form.

| ID | Quantity | Source | Value and uncertainty | Role |
|---|---|---|---|---|
| RE1 | CMB optical depth to reionization | [Planck 2018 VI](https://arxiv.org/abs/1807.06209v3), abstract | τ = 0.054 ± 0.007 | T (group IH), conditional on the shared cosmological fit: τ comes from the same Planck analysis as the base parameters the model takes as inputs, so their covariance is carried |
| RE2 | Neutral fraction from quasar damping wings | [Davies et al. 2018](https://ar5iv.arxiv.org/html/1802.06066), abstract | ⟨x_HI⟩ = 0.48 ± 0.26 at z = 7.09; 0.60 +0.20/−0.23 at z = 7.54 (68%, two quasars) | T (group IH) |
| RE3 | Neutral fraction from dark pixels | [McGreer, Mesinger & D'Odorico 2015](https://arxiv.org/pdf/1411.5375), abstract | x_HI ≤ 0.06 + 0.05 (1σ) at z = 5.9 and ≤ 0.04 + 0.05 at z = 5.6; 22 quasars | T (group IH), one-sided |
| RE4 | End of reionization | [Bosman et al. 2022](https://arxiv.org/pdf/2108.03699) | Not over before z = 5.3; uniform-background models excluded at more than 3.5σ at z ≥ 5.4 | T (group F) |
| RE5 | IGM temperature at mean density | [Gaikwad et al. 2020](https://arxiv.org/abs/2001.10018), abstract | T₀ = 11,000 ± 1,600, 10,500 ± 2,100 and 12,000 ± 2,200 K at z = 5.4, 5.6 and 5.8 | T (needs photoheating) |
| RE6 | IGM heating before reionization | [HERA Collaboration 2023](https://arxiv.org/abs/2210.04912v1), abstract | Heated above the adiabatic-cooling limit by z = 10.4; Δ² ≤ 457 mK² at k = 0.34 h Mpc⁻¹, z = 7.9, and ≤ 3,496 mK² at k = 0.36, z = 10.4 (95%) | R until X-ray sources are modelled (K9) |

### 3.6 The later Universe: galaxies and the Lyα forest

| ID | Quantity | Source | Value and uncertainty | Role |
|---|---|---|---|---|
| LU1a | UV luminosity functions at z ≈ 6–7 | [Bouwens et al. 2021](https://ar5iv.labs.arxiv.org/html/2102.07775), Table 5 | The z ~ 6 and 7 Schechter fits, copied at freeze | C for K7, a proposal (group UV-HST) |
| LU1b | UV luminosity functions at z ≈ 8–9 | Bouwens et al. 2021, Table 5 | z ~ 8: M* = −20.93 ± 0.28, φ* = 0.09 +0.09/−0.05 × 10⁻³ Mpc⁻³, α = −2.23 ± 0.20; z ~ 9: M* fixed at −21.15, φ* = 0.021 +0.014/−0.009 × 10⁻³, α = −2.33 ± 0.19 | D on LU1a: other redshifts, same survey and systematics (group UV-HST) |
| LU2 | Ionizing emissivity after reionization | [Becker & Bolton 2013](https://ar5iv.arxiv.org/html/1307.2259) | About 5 ionizing photons per atom per Gyr at z = 4.75; total error +0.454/−0.355 dex in log Ṅ_ion; depends on the assumed temperature–density slope and spectral index | C for K8, a proposal |
| LU3 | Photoionization rate and mean free path, z = 5.0–6.1 | [Gaikwad et al. 2023](https://arxiv.org/html/2312.08464v1), §§3–4, Table 1 | Γ_HI about 0.6 × 10⁻¹² s⁻¹ at z = 5.0 falling to about 0.15 × 10⁻¹² at z = 6.1 (posterior medians; total errors larger than statistical); mean free path a lower limit of about 28–43 comoving Mpc at z ≤ 5.2 and below about 22 at z ≥ 6.0 | T (group F, which reuses Bosman et al.'s data; Dots' check, p. 7); shares forest modelling assumptions with LU2, flagged |
| LU4 | Lyα effective optical depth distribution | Bosman et al. 2022, Table 4 | 67 sightlines, 5.0 < z < 6.1; mean flux 0.1031 at z = 5.3 and 0.0801 at z = 5.4 | T (group F) |

**Inputs, not targets.** The cosmology is Planck 2018's base ΛCDM (H₀ = 67.4 ± 0.5 km/s/Mpc, Ω_m = 0.315 ± 0.007, σ₈ = 0.811 ± 0.006, n_s = 0.965 ± 0.004), as the 3D plan uses. RE1 is scored conditional on it.

### 3.7 Groups

| Group | Rows | What they share | Counts as |
|---|---|---|---|
| H | CL4, ST2b, ST4 | Hirano et al.'s simulations and accretion-to-mass fits | Under S2b: inputs and a dependent test, no confirmation; otherwise one confirmation |
| SW | ST3, HP3, CV1a | One simulation (Skinner & Wise 2020) | One confirmation (HP3, CV1a); ST3 descriptive |
| AEOS | HP4, CV1b | One simulation (AEOS) | One confirmation |
| REN | HP5, CV3's Renaissance part (Xu et al. 2016) | One simulation (Renaissance) | One confirmation; CV3's Venditti et al. part counts separately |
| IH | RE1, RE2, RE3 | One ionization history | One confirmation |
| F | RE4, LU3, LU4 | Bosman et al.'s forest data, reused by Gaikwad et al. 2023 | One confirmation; forest assumptions shared with LU2 are flagged |
| UV-HST | LU1a, LU1b, CV4b | Bouwens et al. 2021's survey and luminosity functions | LU1a calibrates K7 (proposal); LU1b and CV4b dependent, no confirmation |

So the 21 T rows under S2b form 15 independent groups: CL1, CL2b, CL5, ST2a, ST5, HP1, HP2, SW, AEOS, REN, CV3 (Venditti et al.), CV5, IH, F and RE5.

## 4. Where to look when a test fails

A first failing scale, with the scales below it passing, suggests where to investigate; it does not assign the cause. A cause is assigned only after isolating one component at a time: holding the others at their frozen values and swapping or imposing the suspect (an imposed J_LW, v_bc = 0, measured histories in place of modelled ones, one structural variant at a time).

| First failing scale | Scales below pass | Places to investigate first | Isolation step |
|---|---|---|---|
| Cloud (CL1, CL2b) | — | Rule A or the growth closure; the start-state rule (V0) | V0 alone, before any event; conditional replay with the measured supply (design note §2.3) |
| Stellar system (ST2a, ST2b, ST5) | Cloud | Growth totals or fragmentation | Hold K1 fixed and vary the closure variant; then hold the closure and vary K1 within its sensitivity, across several ratios of total to seed mass |
| Halo population (HP1–HP5) | Cloud, stellar | Gas supply and start state; the LW field | Imposed J_LW and v_bc = 0 (rule-S §4.3 test a), which removes the feedback loop and streaming; then measured histories in place of modelled ones |
| Cosmological volume (CV1a, CV1b, CV3) | Halo population | Tree abundance and weights, the mass floor, regional averaging; missing populations; the coupled UV loop | Matched box first; then vary K5's trees and K4's ε_miss one at a time |
| Reionization or later (RE, LU) | Cosmological volume | The general form's K7–K9 before rule-S, unless Pop III supplies a large share of the photons | Report the Pop III share of the photon budget beside each score |

**Possible compensation.** A pass at a large scale over a failure at a smaller one is reported as possible compensation, never as success.

## 5. What the first implementation can reach

| Scale | Groups it can score | Waiting for the general form |
|---|---|---|
| Individual cloud | CL1, CL2b (once run), CL5 | — |
| Stellar system | ST2a; ST2b as a dependent test | ST5 |
| Halo population | HP1, HP2 (to 2σ_rms), SW, AEOS, REN (once data are approved) | — |
| Cosmological volume | SW and AEOS through CV1a and CV1b, z ≥ 15 | CV3, CV5; CV4a and CV4b shown |
| Reionization | — | IH, F, RE5 |
| Later Universe | — | F (LU3, LU4) |

That is 9 of the 15 groups.

## 6. Scoring declarations (proposal, frozen with the table)

For every scored target, the following are declared before scoring and frozen with the table:

1. **The matched statistic.** The full curve or distribution where one exists (an occupation curve against mass, a first-qualification mass distribution, counts against redshift), computed with the target's own definitions (§3.3, Matching), and its summaries only where the target defines them.
2. **Uncertainty and covariance, by kind.** The model's sampling uncertainty from its tree and assignment ensemble (design note §3.3), with covariance across bins and redshifts. The target's uncertainty by its kind: a statistical error with its stated confidence; a resolution, such as HP1's mass-bin width, handled by binning the model identically, never added as an error; a description of the curve, such as HP1's 25–75% span, compared as a property of the model's curve, never used as an error bar. Uncertainties are combined in quadrature only when they are independent standard errors.
3. **Selection and censoring.** The selection that defines the sample on both sides, and how unknown coverage, losses and censoring (S-R5) enter.
4. **One-sided limits** are scored as limits at their stated confidence (RE3, ST5).
5. **A comparison margin**, including rule-S draft 5 §1's margin for "at least as well as the threshold model".
6. **Three outcomes:** agree, disagree, or inconclusive when the declared uncertainties exceed the margin or the support does not overlap. An inconclusive score is reported as such, not as agreement.
7. **Ranges from few objects** (CL1 from one cloud, ST1 from three systems) are checked for containment, not fitted as scatter.
8. **The first score stays visible** (§1 rule 5); repeats after a revision it influenced are diagnostics until tested on data not yet scored.

## 7. Fit with the other drafts

- **Design note draft 7.** HP1 uses current occupation (S-O1), HP2 first qualification, kept apart as S-O and §3.3 require. The rate a star formation rate density target compares is stellar mass formed per unit time, distinct from S-R3 and S-R4. Radiation stays within S-U's bands in the first implementation. E3 has no target here beyond the reduced model's own release test, as the design note's division of evidence states. Tree calibration (its §5 item 1) is K5; gas outside haloes (item 7) has no target in this set and stays unmeasured.
- **Rule-S draft 5.** Its §1 comparisons are HP1 and HP4, with Hazlett et al.'s threshold model as baseline 2, scored as §§2.4–2.5 set out: in-sample on AEOS, held out on Renaissance's Pop III onset. Its §4.1 fit of f_frag becomes K1 on ST1, conditional on per-system data. Schaerer 2002 stays an input (ST6). Its §4.3 test (a) is HP1's J21 = 30, zero-streaming row.
- **Rule-S general draft 2.** §2.1 gives a role to each part it names: conversion, the horizon and delay, growth, delivery and its stop, births and draft 5's partition, emission, coolant, the gas-seeded centre, the structural variants of its §6 and the summary selection s(H); §2.4 covers its two baselines. Its §7.2 copies these roles and already scopes cosmological calibration to the first implementation if K7 and K8 are admitted (§2.3).
- **Population model draft 2.** §2.2 gives a role to each component in its §6 table: gas statistics including the streaming transfers, population statistics including the merger kernel and route B's barriers, gas dynamics including the ledger, start state and profile infall, and the surrogate. This update answers the two points its §6 raised: the streaming transfers' source, and K10's scope.
- **Neither scientific draft fits rule-S to a reserved target** (Dots, 7318514). Should a revision propose a fit to a target marked T or D here, that is a change to this table, made before any fit and recorded as such.

## 8. Open items

1. **K1's calibration data.** Whether Sugimura et al. 2023 give per-system multiplicity, largest share, epoch and a compatible total and seed definition has to be read from the paper body; until then f_frag stays open and is run as a sensitivity.
2. **Tree validation data (K5)** are not chosen.
3. **CV1b's statistic and values** in AEOS, and the CV1a subset count, are to be read and frozen.
4. **Renaissance's own Pop III hosts (HP5)** were read only through Xu et al.'s abstract and Hazlett et al. HP5, the 3D inflow for M-S1 and the LW histories need data access, which only Peter can approve. Whether Renaissance included streaming, and which regions and redshifts to use, are to be checked.
5. **Under S2b, no independent stellar-mass target remains** in group H; a multiplicity and mass target from another group would strengthen the test.
6. **No Lyα forest target below z = 5** was read.
7. **The margins and declarations of §6** are proposals until frozen.
8. **Depth of reading.** Most sources were read at the abstract and named tables, some through stored copies; values, including HP1's and HP2's matching items, should be rechecked against the full papers at freeze.

## Sources

Opened 2026-12-18; abstracts and the sections or tables named. Pages Dots checked in 7318514 are cited as Dots' checks where this draft relies on them: Hirano et al. 2026 §2, Skinner & Wise Eq. 5, Schauer et al.'s density unit, Gaikwad et al. 2023 p. 7 and Becker & Bolton p. 9.

- [Becker & Bolton 2013](https://ar5iv.arxiv.org/html/1307.2259), ionizing background and emissivity at 2 < z < 5
- [Bosman et al. 2022](https://arxiv.org/pdf/2108.03699), Lyα optical depth from XQR-30, end of reionization
- [Bouwens et al. 2021](https://ar5iv.labs.arxiv.org/html/2102.07775), UV luminosity functions at z ~ 2–9
- [Davies et al. 2018](https://ar5iv.arxiv.org/html/1802.06066), damping wings of two quasars at z > 7
- [Fujimoto et al. 2025, GLIMPSE](https://arxiv.org/pdf/2501.11678), Pop III candidate and luminosity function at z ≈ 6–7
- [Gaikwad et al. 2020](https://arxiv.org/abs/2001.10018), IGM temperature at z > 5
- [Gaikwad et al. 2023](https://arxiv.org/html/2312.08464v1), photoionization rate and mean free path at z = 5–6
- [Harikane et al. 2023](https://arxiv.org/abs/2208.01612v3), galaxies at z ~ 9–16 from early JWST data
- [Hartwig et al. 2015](https://www.arxiv.org/abs/1411.1238v1), Pop III mass function from stellar archaeology
- [Hazlett et al. 2026](https://arxiv.org/html/2510.11629v1), ApJ 1009, 3: semi-analytic Pop III model calibrated with AEOS and Renaissance (read through its arXiv version)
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

Cited through the design note, the rule-S note or the population model, not reopened: Barkana & Loeb 2004, Hirano et al. 2015, M07, Naoz, Yoshida & Gnedin 2013, Schaerer 2002, Shen et al. 2006, Tseliakhovich & Hirata 2010, Tseliakhovich, Barkana & Hirata 2011.
