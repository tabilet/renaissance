# Cosmological validation targets for rule-S: a preliminary set, fixed before rule-S changes again

**Status: draft 7, 2026-12-19, accepted by Dots in "2026-12-19 · Cosmological validation targets draft 7 review" (308aeb7), with the minor editorial corrections that review flagged made afterwards without further review. Acceptance covers the scientific design; predictive performance remains to be demonstrated. Draft 7 was revised after Dots' review "2026-12-19 · Cosmological validation targets draft 6 review" (2f627af) of draft 6 (672a836). Draft 6 answered the draft 5 review (15b1f43). Draft 5 answered the draft 4 review (8855af8). Draft 4 answered the draft 3 review (4b18470). Draft 3 answered the draft 2 review (9a642b0). Draft 2 answered the draft 1 review (7318514), covered what the parallel drafts added, and set up Peter's three-way comparison with Hazlett et al. 2026 (his message of 22:25 UTC). Draft 3 also takes in parts of an outside analysis of a hybrid Rule-S that Peter shared at 22:59 UTC (`analyses/hybrid-rule-s-analysis.md` in the project files), as input and not as a change of roles. A note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. It answers Peter's request of 2026-12-18 (00:13 UTC, agreed at 00:22 UTC) to "establish a preliminary set of cosmological validation targets now, before further adjustments to Rule-S", covering the scales of his section 5 table: individual cloud, stellar system, halo population, cosmological volume, reionization and the later Universe. Building or scoring anything here would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision.

**What it sits on.** The count design note, draft 7 (`docs/drafts/threshold-free-count-model-design.md` at e0f3414 on `claude/threshold-free-count-design`, accepted in Dots' review ed57b80), whose **Shared definitions** this note uses by label (S-E, S-O, S-M, S-B, S-R, S-U, S-F) and does not change; and the rule-S note, draft 5 (`docs/drafts/rule-s-note.md` at 54ae62c on `claude/rule-s-note`), whose §1 comparisons and §4 fitted and imported inputs it keeps. Two drafts written beside this one follow its split: Rule-S as a general prescription, draft 9 (`docs/drafts/rule-s-general.md` at fd4ad27 on `claude/rule-s-note`, accepted in Dots' review 567940b; its §§5.5–5.8 and 7.2), and the population model design note, draft 7 (`docs/drafts/population-model-design.md` at 7169f4b on `claude/population-model-design`, accepted in Dots' review bc9851b; its §§5.6 and 6). §2 gives every component those drafts name a role in the split between calibration and testing; where they and this note differ, this note governs the split and they follow it.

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
- **Matching AEOS's or Renaissance's star formation is not evidence that inflow drives collapse.** Both simulations create stars only where the gas is converging, so a model that forecasts their star formation from inflow reproduces that recipe (Dots, 9a642b0). Evidence for inflow's physical role comes only from endpoints that no convergence rule decides, with inflow separated from what travels with it (§2.6). In the first implementation that means the project's own 3D run: P1's recovery of cooled gas, and E1 and E2 under their own protocols. HP1 and HP2 count too, if those simulations' gas can be read. Even then, held-out evidence with isolated flux can still be confounded. A run that cuts the supply is a proposal for Peter.
- **No occupation curve, crossing mass, Pop III host count or cosmological quantity calibrates anything in the first implementation.** Tuning rule-S on them would put the threshold back by another route, which rule-S draft 5 §1 already counts against the approach. The two calibrations proposed for the general form (K7, K8) are proposals only, each conditional on declared fixed inputs, and would need Peter's approval (§2.3).
- **Every component has one stated role** (§2): fitted to one named calibration set, imported, run as a sensitivity or structural variant, or open. In the first implementation the only fitted number is f_frag, and its calibration on Sugimura et al. 2023 stands only if that paper gives per-system data compatible with rule-S's definitions; otherwise f_frag stays open and is run as a sensitivity. The summary selection s(H) and anything fitted from the 3D run use development data only.
- **Dependencies are named, not hidden.** The GLIMPSE upper estimate rescales the Bouwens luminosity function proposed for calibration, so it is a dependent test; under S2b, Hirano et al. 2026's inferred stellar masses rest on a Hirano et al. 2014 fit; Skinner & Wise's stars per halo come from an assumed mass function; Gaikwad et al. 2023 reuse Bosman et al.'s forest data.
- **A first failing scale suggests where to look, not the cause** (§4). A cause is assigned only after isolating one component at a time. Scores have three outcomes, agree, disagree or inconclusive, and the first score stays visible after any revision (§6).

## Changes in draft 7, by Dots' review finding (2f627af)

1. **The ionization rule is corrected (§2.4 items 1 and 3).** Hazlett et al.'s Eq. 7 raises the Pop III threshold for a pristine halo in an ionized region to 1.5 × 10⁸ [(1 + z)/11]^(−3/2) M☉. It does not forbid formation there. Draft 6's eligibility, which excluded ionized hosts, was wrong.
   - **The event:** T is the first Pop III birth in the ancestry under the reference simulation's own label, kept apart from the comparison domain.
   - **The domain:** the first implementation has no ionizing radiation, so its comparison is a common neutral domain frozen in advance, as Rule-S general draft 9 chose. Membership is decided at each forecast time from permitted inputs only, never from later ionization.
   - **Where ionized regions are compared later:** H uses Eq. 7 there, and Rule-S arms without ionizing physics are flagged as outside their domain.
   - **H's threshold:** one threshold is used in the ordinary forecast, the analytic zero and the fallback alike.
2. **The fallback is executable without seeing the outcome (§2.4 item 5).**
   - **Trigger:** only the arm's own zero survival through t, or no survivors at N_max. The arm is never asked whether the record shows onset.
   - **Order:** forecasts are computed first, and only then does the scorer apply the observed risk mask, which matters before matching in B.
   - **The Rule-S rebuild:** a temporary starless state is built at the last permitted record s < t, evolved to t under the frozen forcing rule, and the forecast is taken from its surviving paths. It matches Rule-S general draft 9.
   - **Limits:** the fixed fallback is used once if no such path survives. There is no recursive restart, no undoing of feedback in the live state, and the rebuilt state never enters the physical census.
   - **Missing data:** a host missing its measured columns stays unsupported under §2.5 and is not given a fallback.
3. **0.5 is a last-resort scoring convention only (§2.4 item 5).**
   - **Fixed:** it is frozen without fitting.
   - **What it does to the scores:** it gives a Brier score of 0.25 and a log loss of ln 2 ≈ 0.6931 whatever the outcome. That minimizes the worst-case loss but need not approximate a rare onset probability: at a 1% event rate a calibrated constant would score an expected Brier of 0.0099.
   - **Reporting:** the full paired score is kept and shown again after removing the union of both arms' fallback rows, with counts and contributions by fallback type. Gains that rely on the fallback are flagged.
   - **Never physical:** it is never turned into fractional births, light or an inferred rate.
4. **B-H uses the same rule as M-H.** §7 is updated to Rule-S draft 9 (fd4ad27) and population draft 7 (7169f4b).

The counts are unchanged: 37 planned rows, under S2b 4/21/3/3/6 in C/T/D/I/R, and 21 tests in 15 accounting groups.

## Changes in draft 6, by Dots' review finding (15b1f43)

1. **One clock and one event for the scoring rule (§2.4 items 1–3).**
   - **Event and clock:** the forecast now uses survival S(u) = P(T > u) on the forecast time's own risk history, where T is the time of the first eligible onset. The interval is (t, t + Δt], with survival through t inclusive, so a crossing exactly at t + Δt falls in this forecast.
   - **Future inputs:** future forcing and tree branches are predicted or integrated out from permitted pre-t inputs.
   - **Draws:** both endpoints use nested paths or the same draws.
   - **Experiment B:** forecasts are computed on generated histories before matching.
   - **The baseline's eligibility:** its pristine and ionized-region rules are included, or the comparison is restricted explicitly to eligible histories.
   - **Zero support:** requires an eligible crossing, and must hold almost surely over the allowed paths.
2. **A fallback for each arm, and exact 0 or 1 kept apart (§2.4 items 4–7).**
   - **The baseline's fallback:** the probability of meeting the eligible condition within the interval, with inherited draws but no conditioning on earlier survival. This replaces "unconditional probability of a first event", which is zero when every path crossed earlier.
   - **Rule-S's counterpart:** a forward state with no earlier onset, built under each arm's own physics from permitted inputs, with a fixed fallback probability where no such state exists. No new calibration role is needed.
   - **Exact 0 and 1:** an exact p = 0 or 1 with positive support is a valid forecast. Only an undefined conditional uses a fallback.
   - **Finite draws and log loss:** N_max is fixed, its sensitivity is shown, and each fallback's share of the paired scores is reported. The Brier score uses raw probabilities, and the clipped log loss is labelled as such.
3. **ST2a(i).** Table 2's grouped core counts and Figure 5 are leads; the raw statistic's time and selection are to be verified before any credit.
4. **References.**
   - **Inheritance:** "as published" now covers random inheritance only, since uniform parent weights are our convention (Hazlett et al. §III.2.1 does not specify them).
   - **Removed:** the old instruction about probability 1.
   - **§7:** brought up to Rule-S draft 7 and population draft 5.

The counts are unchanged: 37 planned rows, under S2b 4/21/3/3/6 in C/T/D/I/R, and 21 tests in 15 accounting groups.

## Changes in draft 5, by Dots' review finding (8855af8)

1. **The flux rule is stated once (§2.5).**
   - **One rule:** the inward-only rule stands, and the sentence in Experiment B that reopened the choice is removed.
   - **Where it can be credited:** S1f and S1 are credited only where gross inward flux is measured. Inward flow is never rebuilt from measured net flux plus modelled outflow. That rebuild brings in the measured outward response and reproduces measured net exactly. Dots' example: measured (in, out) = (10, 7), modelled out = 2, rebuilt inflow 5.
   - **Net-only sources:** these are missing support under one common rule, and any net-flux proxy is reported only as a sensitivity.
   - **Combined sink:** modelled outflow and delivery are checked together against the gas available, not separately.
   - **Mass residuals:** measured mass residuals go to the scorer only, never into selection or the model's state.
   - **The 3D run:** P1a's frozen shell features combine net and gross inward flux and can encode outflow. A P1a gain is therefore not credited to inward flow alone, and the 3D plan's §5.1 and its feature code are left unchanged. S1f separately tests inward supply alone.
2. **One scoring rule for the baseline and for every arm (§2.4).** This note owns the rule.
   - **Survival:** conditioning on survival stays.
   - **Impossible prefixes:** where the observed prefix without onset is impossible, so the survival denominator is zero, the forecast is the unconditional probability of crossing in the next interval. This is population draft 4's convention, adopted as a project scoring rule, with such hosts and their score contribution reported separately.
   - **Finite draws:** a true impossibility is kept apart from a finite draw with no survivors.
   - **Log scores:** exact probabilities of 0 and 1 are handled by a frozen clip.
3. **ST2a's two statistics are separate (§2.6, §3.2).**
   - **Raw gas nodes:** nodes above 10⁶ cm⁻³ linked at 0.25 pc, with masses ≤ 25 M☉ discarded.
   - **Star-forming clouds:** the quiet period and the absence of earlier formation govern the later star assignment, so they belong to the star-forming cloud counts.
   - **Credit:** raw nodes earn inflow credit only once their statistic is shown to be available.
4. **Labels and references.**
   - **Held-common list:** "Held common to all arms" is now Experiment A's list.
   - **History check:** B's direct test of generated histories is a development diagnostic, not a confirmation.
   - **Exclusions:** the baseline's calibration exclusions hold in both experiments.
   - **References:** stale references in §6 item 6 and §7 are updated to Rule-S general draft 6 and population draft 4.

The counts are unchanged: 37 targets, and under S2b 4/21/3/3/6 in C/T/D/I/R, with 21 tests in 15 accounting groups, all planned roles subject to support.

## Changes in draft 4, by Dots' review finding (4b18470)

1. **Experiment B uses only generated histories (§2.5).** Its arms take as input only what is permitted from cosmological initial conditions, and assembly and forcing are generated for every arm from those same inputs. The test simulation's catalogue is used only for predefined matching and scoring, with unmatched hosts and false predictions counted. If true assembly is supplied, the comparison is labelled conditional on assembly and belongs to Experiment A.
   - **M-S1f's role:** the gap between M-S1f and M-S0 in Experiment A no longer serves as a diagnostic of M-SB. Even an exact conditional law can lose to a measurement of the realized history. B's distribution of histories is tested directly instead, and B's arms are compared with each other.
   - **Mass scale:** a score gain over the baseline no longer counts as a recovered mass scale. That needs its own diagnostic, conditioned on halo mass.
2. **Leverage (§6 item 11).** In the two-component model, any epoch with the same Pop III share as the calibration epoch hides the error as well. For τ, 21-cm, feedback or changing spectra, each target now records its response to the parameter, with shared uncertainties and nuisance variation. No universal ranking of information follows from the share difference, and the scatter calculation stays illustrative.
3. **Inflow evidence (§2.6).**
   - **P1:** stated precisely. It asks about tracer recovery, by strict majority, into an assessable 400 K labelled core at sampled dumps by z = 16, above the plan's full baseline including density, shape and tides. E1 and E2 are separate endpoints, each with its own protocol.
   - **Confounding:** held-out evidence with isolated flux can still be confounded.
   - **CL1:** checks inner supply only. It gives no estimate of a flux gain or of how often collapse happens.
   - **ST2a:** split into a gas-node endpoint and the stars assigned to it. The gas-node counts are eligible; the star counts and the masses derived from flux encode a prescription.
   - **HP1 and HP2:** their published summaries alone cannot isolate aperture flux.
4. **Alignment with the other notes (§§2.4–2.5, 7).**
   - **Arm columns:** the measured columns each arm replaces, and the flux and conservation convention, are stated. After alignment with Rule-S general draft 6 and population draft 4, the convention is inward only: the arms take measured inward flux, outward flow is modelled, and an all-measured version gets no credit.
   - **Stage 2:** the warning about fixed histories now covers M-S1f.
   - **The baseline:** its definition now includes conditioning on survival through the ancestry, as our forecast rule, together with the floor min(scattered threshold, atomic-cooling threshold).
   - **References:** updated to Rule-S general draft 5 and population draft 3.
5. **Freeze checks (§2.5, §6).**
   - **Prefix tests:** run from the raw catalogues through tree linking, missingness and feature generation.
   - **Next-interval inputs:** how they are forecast is frozen.
   - **Zero-probability prefixes:** a host whose observed prefix the baseline gives zero probability is kept and scored under a frozen rule.
   - **Decisions:** a paired interval decides gain, precise shortfall or inconclusive against the margin, with equivalence defined separately.

The counts are unchanged: 37 targets, and under S2b 4/21/3/3/6 in C/T/D/I/R, with 21 tests in 15 accounting groups.

## Changes in draft 3 from the outside hybrid Rule-S analysis

Peter shared the analysis as input. Nothing below changes a calibration role, and Dots' findings of 9a642b0 stay in place. Each item says where it lands.

1. **The 3D run's question is narrower (§2.6).** P1 asks whether inflow measured before the binding crossing adds to the halo baseline in recovering gas into the cooled label by z = 16. E1 carries the 500 K cuts, and E2 is secondary. It is not a test of E2 as a whole, of seed formation or of birth.
2. **Aperture flux is not the creation criterion (§2.6).** It differs from local divergence, so forecasting AEOS's or Renaissance's labels from it is informative. It still does not independently establish convergence as collapse physics.
3. **Selected collapse examples cannot measure a collapse fraction (§2.6).** A fit on successful clouds alone cannot learn the failure probability. CL1 and ST1 constrain mechanisms only.
4. **A causal intervention needs consistent physics (§2.6).** Changing mass flux alone is a sensitivity calculation. The supply-cut proposal now requires paired reruns with consistent momentum, energy and chemistry at the boundary.
5. **Hazlett et al.'s 2.25 is a diagnostic (§2.4).** The analysis shows that, for an idealized power law in halo abundance, scatter alone shifts the threshold by an amount comparable to 2.25. So fitting 2.25 is weak evidence for any gas mechanism. Fitting a Hazlett-shaped threshold to Rule-S's own synthetic first-host histories is added as a reported diagnostic.
6. **The baseline's inherited scatter in a forecast (§2.5).** When forecasting at a later time, it is conditioned on survival without an earlier crossing, and never redrawn at each snapshot.
7. **Two experiments (§2.5).** In Experiment A, the gas histories are measured. In Experiment B, they are drawn from the population model's distribution given cosmological fields. Peter's objective needs B. (Draft 4 drops the use of M-S1f as a diagnostic of B; see above.)
8. **Fair calibration (§2.5).** Stage 2 starts with downstream physics fixed. Any later calibration gives every arm the same data, priors and number of adjustable parameters.
9. **Staged fitting (§2.3).** K7 and K8, if admitted, are fitted conditionally on each draw of the early physics, which keeps its weights (modular inference), with failed fits recorded. Each has one normalization, not one per redshift.
10. **Reverse inference is a proposal, not a role (§2.3, K14).** It would let later observations update one early quantity. It needs Peter's approval, an identifiability exercise on synthetic universes first, and scoring on unused data. Any reserved target it used would become calibration.
11. **Population-mix leverage and scoring (§6).** Each reserved target records its expected Pop III share. (Draft 4 corrects how far that share decides a test's information; see above.) Scores use a proper scoring rule, are calibrated by risk, are held out by whole merger families or regions, and report the number of independent regions.
12. **Sources named but not yet read** go to §8 as candidates only: high-redshift clustering, metal-poor abundance patterns, the forest thermal history, velocity-induced acoustic oscillations in 21-cm, HERA Phase II and the eBOSS 1D bispectrum.

**Not adopted, and why.**
- **The summary's split by layer:** it calibrates "unresolved gas transport" on high-resolution simulations, which would re-role published simulations. Here, only development data (CL2a and the reduced model's histories) calibrate transport, and K13 stays open until a development set at the disk scale is named.
- **The proposed central objective:** that is for Peter to decide, not for this note.
- **JWST at z ≈ 9–16 as an independent test:** this agrees with the note. CV5 (Harikane et al.) is already the held-out test of K7. What reuses Bouwens et al. is the GLIMPSE upper estimate at z ≈ 6–7 (CV4b). CV5 still needs a check for fields shared with LU1a at freeze.

## Changes in draft 3, by Dots' review finding (9a642b0)

1. **Leakage and what inflow evidence is (§§2.5–2.6).**
   - **The comparison is a forecast.** All three models score every eligible host, including those that never host Pop III, from common forecast times. Each sees only history strictly before the forecast time and predicts the next interval before its outcome is revealed. Only the scorer uses event times, for censoring.
   - **Invariance checks:** changing future labels, truncating the record and adding fields from after the birth must leave every forecast unchanged.
   - **Frozen in advance:** one common roster and one rule for missing history.
   - **Inflow evidence:** a new §2.6 says what would count as independent evidence for inflow's physical role. Gains on AEOS or Renaissance star formation reproduce their converging-flow recipes.
   - **The S1 bundle:** S1 adds spin and dispersion as well as flux, so the comparison now has a flux-only arm (S1f). Without it, a gain is credited to the bundle.
2. **HP5's support and calibration (§§2.4–2.5, §3.3).**
   - **Baseline inputs:** the baseline uses its frozen threshold alone, with every Renaissance-fitted Pop II piece left out of the onset inputs. Shared external histories make HP5 a conditional comparison, and any Renaissance-fitted pathway into onset is marked dependent.
   - **Resolution:** completeness by region, ancestry, cadence and usable 20 pc support is frozen first, given Hazlett et al.'s warning about poor resolution below about 2 × 10⁶ M☉. All arms then get the same cuts, and unresolved earlier hosts count as unknown. Missing support is reported apart from disagreement. If the minihalo range is not supported, no minihalo claim is made.
   - **Trees:** K5's flag for trees built from a tested simulation's dark matter extends to HP5.
   - **AEOS:** the spatial refit is exploratory, with its training half set apart before any fit.
3. **Stage 2 (§2.5).** A supplied S1 history already responded to the simulation's own field, so stage 2 either recomputes each model's gas response and onset under S-R7 or labels the propagation with fixed histories a sensitivity. The baseline gets the same common inputs after onset. Accuracy is judged by paired errors against the reference, with shared uncertainties. The Pop III window is fixed before scoring and independently of which model wins. Draft 5's backdated survivor light is not used in a forward solution.
4. **Published definitions.**
   - **Quiescent period:** comes through Hazlett et al.'s earlier fit (their §III.2.2); Table 1 does not group rows by simulation.
   - **Figure 6:** a final-snapshot overlay. The hit-and-miss score in a redshift window is ours.
   - **HP1's matching:** uses each run's own volume and resolution. Kulkarni et al. use 1 h⁻¹ Mpc boxes for high LW or streaming.
5. **Roles and counts.**
   - **Groups:** are accounting groups. ST2a and ST2b come from one suite and form group H26 for any joint credit.
   - **No credit for construction targets:** no arm is credited on a target used to choose its construction.
   - **HP5's "Now":** depends on a first-birth clock as well as on data access.
   - **References:** updated to Rule-S general draft 3.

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
9. **No credit for a target used in construction.** A model arm, closure or summary chosen with a target in view gets no credit from that target. Groups (§3.7) are accounting groups for credit, not claims that the rest is independent in every respect.

## 2. Every component and its role

Roles of a component: **fitted** (one calibration set, named), **imported** (a named source, which then cannot test it), **sensitivity** (a stated range or set of values, reported as a spread, never chosen to match a target), **structural variant** (alternative forms, each run and labelled, disagreement reported, not averaged) or **open** (no role settled yet; it may not be fitted until it has one). Picking the value or variant that best matches a T or D target is fitting and is not allowed.

### 2.1 Rule-S (rule-S draft 5; Rule-S general draft 9)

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

### 2.2 Population model and count design (design note draft 7; population model draft 7)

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

**How K7 and K8 would be fitted, if admitted** (*proposal*, after the outside analysis).
- **Modular inference:** the early physics θ is fitted on development data alone. K7 and K8 are then fitted conditionally on each draw of θ, and the draws keep their original weights. In the analysis's notation, p(θ, ψ | D_s, D_l) = p(θ | D_s) p(ψ | θ, D_l). Later data then cannot pull the early physics.
- **Failed fits are kept:** whether each draw of θ allows an acceptable late fit is recorded, and no draw is dropped.
- **One normalization each:** K7 is an effective UV normalization and K8 a conditional normalization of escaping ionizing output, not a free value at each redshift. A free normalization at every redshift would erase the leverage that §6 relies on. Converting K7 into an efficiency per free-fall time needs a separately justified gas and stellar model.

| ID | Component | Proposed role | Conditions | Then cannot test it |
|---|---|---|---|---|
| K14 | One early quantity updated from later observations: for example, a normalization of the escaping Pop III photon yield per released site within a set time window (reverse inference) | **Open**, a proposal, not admitted | Needs Peter's approval and an explicit change of roles here. An identifiability exercise on synthetic universes must succeed first: blind recovery across conversion efficiencies and other physics, including a universe where flux adds nothing and one where enrichment mimics a change in first-star formation. It is then compared with the modular fit on data neither used. *Caution:* the one emissivity measurement (LU2) lies near z ≈ 5, where the Pop III share is small. The epochs where that share is large are seen only through τ (RE1) and 21-cm, both reserved, so the exercise may show that no early parameter can be identified. That would itself be a result | Any reserved target it uses becomes C and is spent |

**Scope.** In the first implementation no cosmological-volume, reionization or later-Universe data calibrate anything, which matches Rule-S general draft 9 §7.2. If Peter admits K7 and K8 for the general form, that section's exclusion has to be scoped to the first implementation; otherwise K7 and K8 are declined, and LU1a and LU2 become tests.

### 2.4 Comparison models

| Model | Role | Source | Scored only on |
|---|---|---|---|
| Baseline 1: a fixed threshold M_crit(z) as a step (general §5.5) | Imported from a published fit, named at freeze; not fitted to any T or D target | A published fit | T targets independent of its source |
| Baseline 2: an environment-dependent threshold M_crit(z, J, v_bc) with log-normal scatter (general §5.5) | Imported, not refitted: **Hazlett et al. 2026's calibrated threshold** (§3.2.1). Kulkarni et al.'s Eq. 1 with M_20 multiplied by 2.25 and α lowered by 0.8. A log-normal scatter of 0.4 dex is drawn at halo formation and kept, and after a merger the descendant takes a uniformly random progenitor's draw. The threshold is min(scattered M_crit, atomic-cooling mass) (§III.2.1). Streaming is set to zero, and the LW background is taken from AEOS. In a forecast, each host's draw is conditioned on survival without an earlier crossing through its whole ancestry; that conditioning is our forecast rule, not Hazlett et al.'s | [Hazlett et al. 2026](https://arxiv.org/html/2510.11629v1) (ApJ 1009, 3; read through its arXiv version) | T targets independent of what it was fitted on (below). A fit made on one simulation is never scored on that simulation |

**What Hazlett et al. 2026 fitted, and on what** (read from the paper's §§2.2, 3.2.1–3.2.2 and Table 1, through a stored copy):

- **On AEOS:** the threshold's normalization and slope, the 0.4 dex scatter, the Pop III stellar masses (a fit to AEOS's star-forming cells per event, with a Salpeter-slope mass function), the Pop II delay, and the Pop II burst mass for haloes below 4 × 10⁶ M☉. The LW background is AEOS's own.
- **On Renaissance:** the Pop II burst mass for haloes of 4 × 10⁶ M☉ and above (the split is in Table 1's note) and the steady-stage efficiency of 1% per free-fall time. The quiescent-period law is tabulated, with its provenance through their earlier fit (their §III.2.2); Table 1 itself does not group rows by calibration simulation (Dots' check). Their earlier model (Hazlett et al. 2025) was compared with Renaissance over 11 < z < 25.
- **Not fitted:** the atomic-cooling floor, the critical metallicity, the escape fractions and the rule for ionized regions. The paper's own comparisons with AEOS are with the haloes it was fitted on, and it defines no held-out set.

**Its standing on each target.**
- **AEOS (HP4, CV1b):** in-sample, so it is reported as fit quality only and left out of the comparison. These stay tests for Rule-S.
- **Renaissance:**
  - **Pop III onset (HP5):** a test of whether the AEOS-calibrated onset rule transfers to Renaissance under stated conditions, not an independent end-to-end prediction (Dots, 9a642b0). The baseline uses its frozen threshold alone, with every Renaissance-fitted Pop II piece left out of the onset inputs. Shared Pop II, radiation and enrichment histories that are strictly earlier than the forecast time make it a conditional comparison. Where a Renaissance-fitted module still influences onset, that pathway is marked dependent (§2.5).
  - **Anything set by its Renaissance-fitted Pop II pieces:** dependent for the baseline. This covers the full model's LW and UV output and late Pop III formation, so CV3's Renaissance part is dependent for it too.
  - **The 2025 model:** it was compared with Renaissance, so it is not used as a baseline here.
- **HP1:** comes from Kulkarni et al.'s own simulations, which Eq. 1 was fitted to, so it is left out of the baseline comparison and gives no confirmation of the baseline.
- **A spatial refit on AEOS:** exploratory only, because the halves share one volume and the model's design already saw all of AEOS. The training half is set apart from every T target before any fit.
- **HP2 and HP3:** independent of all of this.

Rule-S itself is still scored on every T target; the exclusions apply only to the comparison with the baseline. The margin that counts as a gain over baseline 2 is frozen with §6.

**Hazlett et al.'s 2.25 as a diagnostic** (*arithmetic*, from the outside analysis, checked here).
- **The formula:** take a halo abundance N(> M) ∝ M^(−β) and a threshold whose logarithm scatters normally by σ dex, independently of the halo. Then scatter raises the count over a sharp threshold by exp[½(β ln 10 σ)²]. Keeping the count fixed needs the median threshold raised by exp[½β(ln 10 σ)²].
- **At σ = 0.4 dex:** β = 1, 1.5 and 2 give factors of 1.53, 1.89 and 2.34.
- **Inverted:** a threefold count excess from scatter alone would imply β ≈ 1.61 and a factor of about 1.98. But Hazlett et al.'s threefold excess compares two thresholds that both have scatter against AEOS, not scatter against a sharp threshold, so this is an analogy only.
- **What it shows:** the steepness of the halo abundance alone can produce a shift close to 2.25, so fitting 2.25 is weak evidence for any gas mechanism.
- **Diagnostic:** fit a Hazlett-shaped threshold to Rule-S's own synthetic first-host histories, then compare the implied mass scale, redshift trend, residuals, persistence between snapshots and host-by-host errors, holding back whole trees and environments.
- **Role:** reported only, not a test. A threshold that matches counts but picks different hosts can still fail on clustering, feedback and the UV background.

**Implementing the baseline faithfully.** The scatter is drawn once and inherited. After a merger the descendant takes a randomly chosen progenitor's draw, as published (Hazlett et al. §III.2.1). Choosing that progenitor uniformly is our convention, because the paper does not specify the weights; population draft 5 uses the same. Mass-weighted and main-progenitor choices are labelled sensitivities.
**The scoring rule for forecasts (owned here; Rule-S general §§5.5–5.6 and the population model follow it).** It is a project scoring rule, not part of Hazlett et al.'s model. Uniform parent weights and joint survival conditioning are project conventions too. It applies to every arm in both experiments, and it does not change P1a, which keeps its own frozen statistic.

1. **One event and one clock.**
   - **The event:** T is the time of the first Pop III birth in the host's ancestry, under the reference simulation's own label (Renaissance's or AEOS's Pop III star creation).
   - **The event is kept apart from the comparison domain.** Ionization does not forbid Pop III formation. Hazlett et al.'s Eq. 7 raises the threshold in ionized regions (their §3.3), and neither simulation's creation criteria, which are local gas cuts, establish a veto. So the domain below restricts what is compared, and does not redefine the event.
   - **The risk set, the same for every arm:** hosts that are pristine at the forecast time. That means no earlier star formation in the ancestry and no external enrichment above Z_crit = 10⁻⁵ Z☉ in the permitted inputs strictly before t, with these cuts stated explicitly.
   - **The domain in the first implementation: a common neutral domain, as in Rule-S general draft 9 (fd4ad27).** The first implementation propagates no ionizing radiation (S-U1), so its arms cannot respond to ionization. Comparing them on ionized hosts would credit H for physics the Rule-S arms lack.
     - **The rule:** the scored domain is hosts that are neutral at the forecast time. The rule is frozen in advance.
     - **Who belongs, at each forecast time:** decided only from the permitted inputs strictly before t (the common external history in A, the generated field in B), never from later ionization or from a final ionization map.
     - **Leaving the domain:** a host leaves the scored domain at its first ionized forecast time. Its later intervals are reported as outside the domain, neither scored nor dropped from the counts.
   - **A later comparison that includes ionized regions:** H uses its Eq. 7 branch there (item 3), and any Rule-S arm without ionizing physics is flagged as outside its domain.
   - **Survival:** S(u) = P(T > u | I_t) is computed on the same risk history and the same information I_t for every u used.
   - **The interval:** the forecast for forecast time t covers (t, t + Δt], open at t and closed at t + Δt, with survival through t inclusive. An onset exactly at t + Δt belongs to this forecast, and one exactly at t to the previous one.
   - **The forecast:** p = P(t < T ≤ t + Δt | T > t, I_t) = 1 − S(t + Δt)/S(t), when S(t) > 0.
   - **Draws:** S(t) and S(t + Δt) are computed on nested paths or with the same random draws at both endpoints.
2. **Inputs.**
   - **What I_t holds:** only the permitted inputs strictly before t.
   - **The interval itself:** forcing over (t, t + Δt] (LW, ionization, enrichment) and the host's tree branches in it (growth and mergers) are predicted or integrated out under a rule frozen in advance, never read from the record.
   - **The scorer:** the observed risk mask and event times stay with the scorer.
   - **Experiment B:** forecasts are computed on generated histories before any matching to the test catalogue.
3. **The baseline's survival, and when it is zero.**
   - **Survival:** for M-H and B-H, S(u) is taken over the joint draws along the entire ancestry: one 0.4 dex log-normal draw per halo, kept, and a uniformly random progenitor's draw after a merger.
   - **H's threshold at each time (the same in items 1, 3 and 5):**
     - **Neutral:** min(scattered M_crit, M_atomic), with M_atomic = 5.4 × 10⁷ [(1 + z)/11]^(−3/2) M☉ (Eq. 4).
     - **Ionized, pristine host with no prior stars:** Eq. 7's M_ion = 1.5 × 10⁸ [(1 + z)/11]^(−3/2) M☉, which replaces M_crit there (their §3.3).
     - **Scatter on Eq. 7:** the paper does not say whether the scatter applies to it. The primary rule applies none, and applying the inherited draw to M_ion is a labelled sensitivity.
     - **Crossing:** strict, M > threshold. The paper writes "exceeds" and gives no inequality, so the strict reading is our convention.
     - **Ionization:** whether the host is ionized at a time comes from the common external history in Experiment A, strictly before t, and from the generated field in B.
     - *Worked check (Dots):* at z = 10 a pristine halo of 10⁸ M☉ in an ionized region clears M_atomic but not M_ion, while one of 2 × 10⁸ M☉ clears both.
   - **When survival is zero:** S(t) = 0 is established analytically, never from an empty finite sample. On a fixed finite eligible path, a crossing is certain when, at a pristine time at or before t, either of these held. A neutral host's mass exceeded M_atomic, which the positive log-normal scatter and the minimum make certain. Or, under the primary rule, an ionized host's mass exceeded M_ion. A crossing while the host was not pristine does not establish S(t) = 0 for Pop III onset.
   - **Uncertain histories:** where histories are integrated over, S(t) = 0 must hold almost surely over the allowed paths. Otherwise S(t) > 0 and item 1 applies.
4. **Exact 0 and 1 are forecasts, not failures.** Where S(t) > 0, an exact p = 0 or p = 1 is a valid forecast and is scored as given. Only an undefined conditional, where S(t) = 0, uses item 5, with one exception: item 6's finite-draw zero, a numerical flag kept separate, also uses item 5's fallback.
5. **A fallback for each arm, where the conditional is undefined.**
   - **When it triggers:** only on the arm's own result, either S(t) = 0 through t inclusive, so that an arm event exactly at t counts, or no surviving draw at N_max (item 6). The arm is never asked whether the observed record shows onset.
   - **Order:** every arm's forecasts are computed first, and only then does the scorer apply the observed risk mask. In Experiment B forecasts are computed on generated histories before matching to the test catalogue, and the observed risk mask stays on the scorer's side of the matching.
   - **Missing data:** a host missing an arm's measured columns stays unsupported under §2.5 and is not given a fallback.
   - **M-H and B-H:** p is the probability that the host meets H's threshold at that time (item 3) at some pristine time within (t, t + Δt]. It is taken over the inherited draws carried through the interval, without conditioning those draws on earlier survival.
   - **The Rule-S arms (M-S0, M-S1f, M-S1, M-SB, B-S0):** the rebuild proceeds in four steps.
     1. Take s, the last permitted record before t (s < t, since I_t holds only inputs strictly before t).
     2. At s, build a temporary starless state using only that arm's allowed columns: no seed, no released site, the reservoir set by the start-state rule (design note §2.3) applied at s rather than at first detection or floor entry.
     3. Evolve it from s to t under the arm's own physics and item 2's frozen forcing rule.
     4. Keep the paths with no onset by t and forecast (t, t + Δt] from them with item 1's ratio.
   - **Limits on the rebuild:** it is built once per forecast and never restarted recursively. It never undoes earlier feedback in the arm's live state. It never enters the physical census: no births, light, rate or feedback from it reach any other site or output. It uses no fitted parameter beyond §2.1's, so no new calibration role arises, and any that did would need its row first.
   - **Fixed fallback, once:** if the rebuilt state converts again by t on every path, or no starless state can be built at s, p = p_fb = 0.5 for that forecast.
     - **Frozen:** without fitting, before scoring.
     - **What it scores:** a Brier score of 0.25 and a natural-log loss of ln 2 ≈ 0.6931 whatever the outcome. That minimizes the worst-case loss for either score but need not approximate a rare onset probability. *Dots' illustration:* at a 1% event rate a calibrated constant would have an expected Brier of 0.0099.
     - **Scope:** a last-resort scoring convention only. It is never turned into fractional births, light or an inferred physical rate, and never enters any physical prediction of star formation or UV emission.
   - **Reported separately:**
     - **Counts:** for each arm and each fallback type (H's unconditioned threshold, the Rule-S rebuild, the fixed 0.5, finite-draw zeros), the hosts' count and their contribution to the paired scores.
     - **Two comparisons:** the full paired score, and the same comparison with the union of both arms' fallback rows removed.
     - **Flag:** any gain that relies on fallback rows is flagged.
6. **Finite draws.**
   - **Estimating S:** where S is estimated from N draws and none survives but support is not analytically zero, N is raised to a frozen N_max.
   - **Finite-draw zero:** if none survives then either, the host is labelled a finite-draw zero, counted apart from item 3's true zeros, and given item 5's fallback.
   - **Sensitivity:** results for those hosts are also shown at a larger N.
   - *Illustration, not an estimate for these runs (Dots' check):* at a true survival of 0.001, 1,000 independent draws give no survivor with probability 0.999¹⁰⁰⁰ ≈ 0.368.
7. **Scores.**
   - **Brier score:** on raw probabilities.
   - **Clipped log loss:** probabilities clipped to [ε, 1 − ε], with ε = 10⁻⁶ frozen before scoring. The largest loss is then −ln 10⁻⁶ ≈ 13.8155, and the score cannot tell apart probabilities beyond the clip. The number of clipped forecasts is reported for each arm.

### 2.5 The three-way comparison with Hazlett et al. 2026 (*proposal*, from Peter's message of 22:25 UTC)

**Models.** These are Rule-S general draft 3 §5.6's H, S0 and S1, plus one arm that separates inflow from what travels with it:
- **M-H:** baseline 2 as above, its threshold frozen and not refitted.
- **M-S0:** Rule-S on the gas history that the halo history implies (route A, K6), without measured inflow, spin, dispersion or anisotropy.
- **M-S1f:** M-S0 with one measured column, the gross inward mass flux through the moving aperture surface (S-F3). Outward flow stays modelled, and so do spin, dispersion, anisotropy, thermal state and chemistry. This arm isolates the supply.
- **M-S1:** M-S1f plus measured spin J and residual dispersion (S-F2), as Rule-S general draft 6 (a6f8634) and population draft 4 (5c71c96) define it. Outward flow and the rest of the supply table stay modelled.
- **All-measured version:** every column measured, outward flow included. It is reported separately as a diagnostic and gets no credit.

**Flux convention, frozen before scoring: inward only, as in the other two notes.**
- **What is measured:** gross inward and gross outward fluxes are both recorded through the surface moving with the centre (S-F3).
- **What the arms use:** M-S1f and M-S1 take the inward flux only. Outward flow is computed by the model.
- **Why:** outward flow is part of the gas's response, through pressure, heating and, after onset, feedback, which Rule-S and the ledger are meant to predict. Swapping in measured net flux would import the simulation's own response and could carry information about the outcome. The inward supply is the forcing the arms are compared on.
- **Net flux:** a measured net flux appears only in the all-measured version, with no credit.
- **Credited only where gross inward flux is measured.** Inward flow is never rebuilt as measured net flux plus modelled outflow, because that brings in the measured outward response. Dots' example: with measured (in, out) = (10, 7) and modelled outflow 2, the rebuild gives an inflow of 5 and reproduces the measured net exactly.
- **Net-only sources:** a source that records only net flux gives no credited S1f or S1. Under one missing-support rule, frozen with the roster, those hosts are reported as unsupported for S1f and S1, and any net-flux proxy is reported only as a sensitivity.
- **Conservation, on the combined sink:** the ledger adds measured inward mass and removes modelled outflow and delivery to stars, checked **together** against the gas available. Outflow of 6 and delivery of 6 each pass alone against an available 10, but together they exceed it (Dots' example).
- **Mass residuals:** the departure of the modelled aperture mass from the measured one is computed by the scorer only and reported. It never enters selection, the model's state or feedback.

A gain of M-S1 over M-S0 with no gain of M-S1f is credited to the bundle, not to inflow. No model is refitted on test data. Rule-S's fitted parts stay as §2.1 sets them: K1 on ST1, and K10 on CL2a and the development histories. No arm is credited on a target used to choose its construction (§1 rule 9).

**Held common to all arms of Experiment A.**
- **One frozen roster:** every eligible host in the supported domain below, including hosts that never form Pop III.
- **Halo histories:** one catalogue and one set of merger trees, built from the test simulation's own dark matter. K5's flag applies.
- **Conditions:** one cosmology and box, and zero streaming.
- **External histories for onset:** one set of LW, ionizing, Pop II and enrichment histories, each strictly earlier than the forecast time. These are inputs, not fits.
- **Pop III host definition:** the simulation's own.
- **Missing history:** one rule, frozen before scoring, for gaps in the record.

**The forecast protocol, against leakage.** Removing star-particle fields is not enough. When a record stops, what is missing from it and any feedback in the same output can all reveal the birth, and a record that ends at the true birth tells a model when to stop and hides late forecasts (Dots, 9a642b0).
1. **Forecast times:** common times, the same for all arms and all hosts, frozen in advance.
2. **What a model sees:** only the history strictly before each forecast time, masked at that time for every host.
3. **What it predicts:** the probability of Pop III onset in the next interval, and the host's state if none occurs. It does so before that interval's outcome is revealed.
4. **Who sees outcomes:** only the scorer sees event times, and uses them for censoring and scoring. No model ever sees them.
5. **Invariance checks, run before scoring:** every forecast must stay unchanged when labels after the forecast time are changed, when the record is truncated at the forecast time, and when fields from after the birth are added. The no-anticipation test (Rule-S general §1.4) is run on every arm. These prefix tests run over the whole pipeline, from the raw catalogues through tree linking, the missing-history rule and feature generation, not only on the final features.
6. **Inputs for the next interval:** how each arm gets external inputs over the interval it forecasts is frozen in advance, whether by holding them at their last value or by a declared forecast rule. No arm reads them from after the forecast time.
7. **Each endpoint keeps its own protocol:** the prefix principle applies to every endpoint, including E1, E2, P1 and onset, each with its own forecast times and censoring.

**Support and resolution.** Hazlett et al. warn of poor resolution below about 2 × 10⁶ M☉ (their §II.2; Dots' check). Before any outcome is seen, completeness is frozen by region, ancestry, cadence and usable support on 20 pc scales. The same resolution and domain cuts then apply to every arm.
- **Unresolved hosts:** a host whose earlier progenitors are unresolved counts as unknown, not as a first host.
- **Missing support:** reported separately from disagreement on supported data.
- **Minihaloes:** if the supported domain excludes the minihalo range, HP5 is not claimed as a decisive minihalo test.

**Two experiments** (after the outside analysis).
- **Experiment A, conditional on the simulation's histories:** the four arms above. They share the test simulation's trees and its strictly earlier radiation, enrichment and Pop II histories, which are valid conditional inputs here. It asks whether measured motion improves the forecast.
- **Experiment B, a prediction from initial fields:** no measured simulation history enters any arm's predictive inputs.
  - **Inputs:** each arm's only inputs are the permitted cosmological ones, meaning the initial baryon and dark matter fields, the cosmology and the streaming field. Assembly and forcing (trees, radiation, enrichment and Pop II) are generated from those inputs for every arm alike.
  - **Arms:** B-H, the baseline on generated trees; B-S0, Rule-S on supply implied by generated trees; and **M-SB**, Rule-S integrated over supply histories drawn from the population model's conditional distribution.
  - **Integrating over histories:** M-SB is not run on the mean inflow, because a nonlinear release test applied to the mean can erase rare decisive bursts. Correlations over time and between neighbouring candidates are kept, along with selection weights for over- or underdense regions.
  - **The test catalogue:** used only for matching and scoring defined in advance. Unmatched true hosts count as missed, and predicted hosts with no match count as false.
  - **True assembly:** if the true assembly is supplied to any arm, that comparison is labelled conditional on assembly and belongs to Experiment A.
- **Comparing within B:** M-SB is compared with B-H and B-S0, all within B. The gap between M-S1f and M-S0 in Experiment A cannot show what M-SB lacks, because even an exact conditional law can lose to a measurement of the realized history. B's distribution of histories is tested directly, against the distribution of measured histories on development data (CL2a and the reduced model's histories), never on a test target. That check is a development diagnostic and gives no independent confirmation.
- **The baseline's exclusions hold in B too:** HP1 is left out of its comparison, and AEOS is fit quality only for it, whichever experiment it appears in.
- **Mass scale:** a score gain over the baseline does not by itself show that a halo-mass scale was recovered. That needs a separate diagnostic conditioned on halo mass: each arm's onset probability against halo mass and redshift, compared with the reference's.
- **Why B matters:** Peter's aim of predicting from cosmological initial conditions needs B. Predicting from a measured flux is easier than predicting that flux.
- **The flux in M-S1f:** gross inward flux, under the convention above; it is not reopened here.

**Stage 1, onset.**
- **Data:** HP5 in Renaissance, as the conditional comparison described in §2.4.
- **Statistics, declared under §6:**
  - **When:** the forecast hazard against redshift, and the first-host counts it implies.
  - **Halo mass:** the host mass at first Pop III formation.
  - **Where:** which haloes host it, scored as hits, false hosts and missed hosts within a frozen redshift window. That score is ours; Hazlett et al.'s Figure 6 is an overlay at the final snapshot.
- **Secondary checks:** AEOS is a test for the three Rule-S arms but only fit quality for M-H. A spatial refit on AEOS is exploratory (§2.4).
- **What each gain means:**
  - **M-S0 over M-H, by the margin frozen with §6:** gas history forecasts the simulation's onset better than the threshold. Whether a halo-mass scale emerges is judged by the mass-conditioned diagnostic, not by the score gain.
  - **M-S1f over M-S0:** flux improves the forecast of the simulation's onset.
  - **The limit:** because both simulations create stars only in converging gas, neither gain is evidence for inflow's physical role. §2.6 says what is.
  - **P1a:** the 3D plan's P1a uses a different comparison and endpoint and is scored on its own terms.

**Stage 2, the UV background.**
- **Gas response:** a supplied S1 history already responded to the simulation's own radiation field. So each arm's gas response and onset are recomputed under the self-consistent field (S-R7). Where that is not possible for M-S1 or M-S1f, propagating either with fixed histories is labelled a sensitivity, not a test.
- **Fair calibration:** the first comparison keeps downstream physics fixed for every arm. If any later calibration follows, every arm, M-H included, gets the same late data, priors and number of adjustable parameters, all frozen before the independent comparison. A refit of one arm alone would reward flexibility.
- **Common inputs after onset:** the same for every arm, M-H included. That means one stellar module (Rule-S's mass draw and Schaerer 2002's emission, ST6), one radiation step and one Pop II module.
- **Forward solution:** a forward solution does not use draft 5's backdated survivor light. Stars shine only from their own birth times.
- **Scoring:** differences between models alone cannot show which is more accurate. Each arm's error against the simulation's own LW and ionizing history is paired with the others, with shared uncertainties.
- **The Pop III window:** the redshifts where Pop III supplies a stated share of the LW output are fixed before scoring, from the reference alone, and not from any model's output.
- **Absolute levels:** a dependent test in Renaissance wherever a Renaissance-fitted module or an imposed history enters.
- **Reach:** observational UV and reionization targets (§§3.4–3.6) wait for the general form.

**Streaming.** AEOS has no streaming, and Hazlett et al. set it to zero to match. The comparison stays at zero streaming until the chosen Renaissance runs are verified. Streaming is tested on HP1's 30 km/s row, HP2 to 2σ_rms and ST2a, where M-H's streaming dependence is only Kulkarni et al.'s. M-H is not compared on HP1.

**Left open for Peter.**
- **Data access:** Renaissance and AEOS outputs, meaning halo catalogues, gas at apertures, external histories and a first-birth clock.
- **Run choice:** which Renaissance regions and redshifts to use. Hazlett et al.'s text does not name them.

### 2.6 What would count as independent evidence for inflow's physical role

Renaissance ([MNRAS 469, 4863](https://academic.oup.com/mnras/article/469/4/4863/3828091), Dots' check) and AEOS (as Hazlett et al. 2026 §II.1.2 describes it, Dots' check) create star particles only where the gas is converging. So when a model forecasts their star formation from inflow, it measures reproduction of that recipe. It cannot show that convergence is the physics of collapse (Dots, 9a642b0). Skinner & Wise 2020 uses the same code family; whether its Pop III recipe also requires convergence is to be checked, and until then CV1a and HP3 are treated the same way.

**The rule.** A gain from inflow counts as independent evidence for its physical role only when all four of these hold:
1. **Endpoint:** it is defined by the gas's own state, or by resolved collapse well past any creation criterion, and not by a star-particle or sink rule that tests convergence.
2. **Isolated flux:** flux is separated from what correlates with it, by M-S1f's matched controls or by strata of halo mass, spin, dispersion, LW and redshift.
3. **Held out:** it is scored on held-out data under §2.5's forecast protocol.
4. **Not chosen on the target:** the inflow summaries were not chosen on that target (K10).

Even when all four hold, a held-out gain from isolated flux can still be confounded by a variable that is not measured. The credit it earns is evidence, not proof of mechanism.

**Where it can come from, in this note.**

| Source | Endpoint | Why it is not a recipe | Standing |
|---|---|---|---|
| CL2b, the project's 3D main run | P1a: tracer recovery, by strict majority, into an assessable 400 K labelled core at sampled dumps by z = 16, as a gain above the plan's full baseline including density, shape and tides. E1 (the 500 K cuts) and E2 (retention, secondary) are separate endpoints, each with its own protocol | Thermochemical cuts and retention (S-E1, S-E2), not star creation | T; the first implementation's main source. One box at one streaming speed. It tests recovery of cooled gas by a horizon, not E2 as a whole, seeds or births, and it cannot observe E3. P1a's frozen shell features combine net and gross inward flux, which can encode outflow, so a P1a gain is credited to those flux features jointly, not to inward flow alone. The plan's §5.1 and its feature code stay unchanged. S1f tests inward supply alone, separately |
| HP1, Kulkarni et al. 2021 | Current occupation under a cell mask (T < 0.5 T_vir, n > 100 cm⁻³) | A gas state | T. Its published summaries alone cannot isolate aperture flux, which needs their gas read at apertures and data access |
| HP2, Schauer et al. 2021 | First qualification under the E1 cuts | A gas state | T, under the same condition |
| CL1, Yoshida et al. 2006 | Accretion rate and core outcome at protostellar densities | Collapse resolved to 10¹⁶ cm⁻³, far past any creation threshold | T for S2's inner supply. One selected cloud: it gives no estimate of a flux gain or of how often collapse happens |
| CL4 and ST4 (Hirano et al.), under S2a or S2c only | Stellar mass against infall rate | Resolved accretion, with the mass set by radiative feedback | Inputs under S2b, so evidence only if S2b is declined |
| ST2a(i), Hirano et al. 2026 | Raw gas nodes: nodes above 10⁶ cm⁻³ found with 0.25 pc linking, with masses ≤ 25 M☉ discarded, counted per halo at stated times (their §§3.1–3.3, Dots' check) | A gas state; no convergence test in the node definition | Eligible, but only once the paper is shown to give this statistic at stated times. Its Table 2's grouped core counts and Figure 5 are leads, and their time and selection must be verified first; until then no credit. The five-snapshot quiet period and the absence of earlier formation govern the later star assignment, so star-forming cloud counts (ST2a(ii)), assigned stars and flux-derived masses (ST2b) encode a prescription and do not count |
| HP5, HP4, CV1a, CV1b and CV3's Renaissance part | Star-particle formation | The creation rule tests convergence | Agreement with the recipe, not inflow evidence |

**Two limits on what the table's sources can show.**
- **Aperture flux is not the creation criterion.** Flux measured at 20 pc differs from local divergence, so forecasting a simulation's star-particle labels from it is informative. It still reproduces a recipe that tests convergence and is not evidence for it.
- **Selected examples measure mechanisms, not fractions.** CL1 (one cloud) and ST1 (three systems) were chosen because they collapse. A fit on successes alone cannot learn the failure probability. Measuring that needs matched histories of successes and failures across streaming, radiation, overdensity and resolution, with outer flux, inner collapse state, thermal and chemical histories, selection and censoring recorded. No source in this note supplies them.

**A direct test, proposed for Peter.** A causal intervention would be the strongest evidence. It would use paired reruns of the 3D main run's set-up that change the supply through the aperture after a chosen time, with consistent momentum, energy and chemistry at the boundary, and check whether the cooled label, E1 and E2 move as Rule-S predicts. Changing mass flux alone is a sensitivity calculation, not an intervention. A second check is whether the release test E3 forecasts a later, independently resolved collapse milestone, with failed releases followed too. That needs high-resolution collapse data that this note does not have. Both are new work under the requested-change procedure, for Peter's decision.

**What follows for the other notes.** Rule-S general §5.6's "S1 beats S0" and the population model's inflow claims are worded as agreement with the simulation's onset when scored on AEOS or Renaissance star formation. They are evidence for inflow only under this section's rule.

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
| ST2a | Two statistics, kept apart: (i) raw gas nodes (above 10⁶ cm⁻³, 0.25 pc linking, masses ≤ 25 M☉ discarded) per halo at stated times, if the paper gives them; (ii) star-forming cloud counts per halo, after the five-snapshot quiet period and no earlier formation in the ancestry. Each with its trends against halo mass, redshift and streaming | [Hirano, Sakai & Umeda 2026](https://arxiv.org/abs/2602.20690), abstract | 138 zooms; low-mass, low-streaming haloes form one or a few; massive, high-streaming haloes many; large halo-to-halo scatter at fixed environment | T | Now |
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
| HP5 | Onset of Pop III formation in Renaissance: forecast hazard against redshift over a frozen roster including nonhosts, host mass at first formation, and which haloes host it, within the supported domain | Renaissance outputs, to be read; Hazlett et al. 2026 §II.2 for its resolution warning | Values not yet read; regions, redshifts, forecast times and completeness cuts to be frozen first | T as a conditional comparison under §2.5's forecast protocol and common external histories (group REN); for the baseline, a test of the AEOS rule's transfer. Agreement with Renaissance's converging-flow recipe, not inflow evidence (§2.6). K5's flag applies. Needs data access, which only Peter can approve | Now, once data are approved and a first-birth clock exists |

**What each one compares.** HP1 is current occupation (S-O1), judged from each host's gas at the snapshot, over all hosts. HP2 is first qualification, the halo mass distribution at a first event, P(M | first E1) in the design note's §3.3 terms; it is distinct from current occupation and from release (S-E3), and is compared with the model's masses at first E1. HP3, HP4 and HP5 count hosts of stars, so they need rule-S's births (S-B1) and the simulations' own definition of a Pop III host.

**Matching.** HP1: σ₈ = 1 (raised from 0.83), each run's own volume and resolution (0.5 h⁻¹ Mpc boxes, and 1 h⁻¹ Mpc boxes for high LW or streaming; Kulkarni et al. §II, Dots' check), M200c masses, the paper's snapshot redshifts, and the model binned in the same log-mass bins. HP2: any qualifying gas cell, the paper's halo mass floor, its cadence and first-snapshot ancestry rule, its redshift pooling, its fitted statistic in log mass and, for the minimum, the sample size behind it; a 1 h⁻¹ Mpc box; streaming in units of σ_rms at z = 200; J21 from 0 to 0.1, switched on at z ≤ 24. The paper prints its density threshold with a typo in the unit (Dots' check); the cut is 100 per cubic centimetre. The values of each item are copied from the papers at freeze. The model is run in each simulation's conditions, not the reverse.

### 3.4 Cosmological volume: star formation and UV emissivity

| ID | Quantity | Source | Value and uncertainty | Role | Reach |
|---|---|---|---|---|---|
| CV1a | Pop III stars formed against redshift, z ≥ 15 subset | Skinner & Wise 2020 (688 stars between z ≈ 27.2 and 9.4 in 1 comoving Mpc³) | The z ≥ 15 subset, counted at freeze; one small box | T (group SW), in a matched box | Now |
| CV1b | Pop III formation against redshift in AEOS, by a statistic other than first hosts (stars or stellar mass formed) | Hazlett et al. 2026's comparison with AEOS (§4) | Values not yet read; to z = 14.6 | T (group AEOS), in a matched box | Now |
| CV2 | Pop III star formation rate density across published models | [Klessen & Glover 2023](https://ar5iv.labs.arxiv.org/html/2303.12500), Figure 2 | Peak at z ~ 15–20 then decline; wide spread across six simulations and five semi-analytic models; numerical values not read | R: a compilation of models | Now (z ≳ 15) |
| CV3 | Late Pop III formation | [Xu, Wise & Norman 2016](https://arxiv.org/abs/1604.03586) (Renaissance, z = 7.6); [Venditti et al. 2023](https://arxiv.org/abs/2301.10259) | Xu: 14 Pop III galaxies with recent formation in about 220 comoving Mpc³; LW suppresses Pop III in primordial haloes below about 3 × 10⁷ M☉. Venditti: Pop III rate density about 10^−3.4–10^−3.2 M☉ yr⁻¹ cMpc⁻³, continuing to z ~ 6–8 | T | General |
| CV4a | Single-candidate lower estimate of the Pop III rate density at z = 5.6–6.6 | [Fujimoto et al. 2025, GLIMPSE](https://arxiv.org/pdf/2501.11678), §4.4, Table 6 | log ρ_Pop III about −5.81 M☉ yr⁻¹ cMpc⁻³ from the one candidate, GLIMPSE-16043; its photometric redshift, lensing correction and Pop III spectral templates are assumed; not confirmed spectroscopically | R, not a population measurement | General |
| CV4b | Upper estimate, same redshifts | GLIMPSE §4.4 | log ρ_Pop III about −3.82, from rescaling the Bouwens et al. 2021 z ≈ 6 luminosity function; about 1% of the total | D on LU1a (group UV-HST); not a population measurement | General |
| CV5 | Total star formation rate density and UV luminosity functions at z ≈ 9–16 | [Harikane et al. 2023](https://arxiv.org/abs/2208.01612v3), abstract | 23 candidates; the density declines from z ~ 9 to 12 and possibly to 16, more slowly than a constant-efficiency model predicts | T; the held-out test of K7. Fields, catalogues and selection shared with LU1a are checked at freeze | General |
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
| H | CL4, ST4, and ST2b's mass mapping | Hirano et al.'s simulations and accretion-to-mass fits | Under S2b: inputs and a dependent test, no confirmation; otherwise one confirmation |
| H26 | ST2a, ST2b | One suite (Hirano, Sakai & Umeda 2026), whether or not S2b is chosen | One confirmation for any joint credit; ST2b dependent under S2b |
| SW | ST3, HP3, CV1a | One simulation (Skinner & Wise 2020) | One confirmation (HP3, CV1a); ST3 descriptive |
| AEOS | HP4, CV1b | One simulation (AEOS) | One confirmation |
| REN | HP5, CV3's Renaissance part (Xu et al. 2016) | One simulation (Renaissance) | One confirmation; CV3's Venditti et al. part counts separately |
| IH | RE1, RE2, RE3 | One ionization history | One confirmation |
| F | RE4, LU3, LU4 | Bosman et al.'s forest data, reused by Gaikwad et al. 2023 | One confirmation; forest assumptions shared with LU2 are flagged |
| UV-HST | LU1a, LU1b, CV4b | Bouwens et al. 2021's survey and luminosity functions | LU1a calibrates K7 (proposal); LU1b and CV4b dependent, no confirmation |

So the 21 T rows under S2b form 15 accounting groups: CL1, CL2b, CL5, H26 (ST2a), ST5, HP1, HP2, SW, AEOS, REN, CV3 (Venditti et al.), CV5, IH, F and RE5.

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
| Halo population | HP1, HP2 (to 2σ_rms), SW, AEOS, REN (once data are approved and a first-birth clock exists) | — |
| Cosmological volume | SW and AEOS through CV1a and CV1b, z ≥ 15 | CV3, CV5; CV4a and CV4b shown |
| Reionization | — | IH, F, RE5 |
| Later Universe | — | F (LU3, LU4) |

That is 9 of the 15 groups, conditional on feasibility for REN and on the 3D run for CL2b.

## 6. Scoring declarations (proposal, frozen with the table)

For every scored target, the following are declared before scoring and frozen with the table:

1. **The matched statistic.** The full curve or distribution where one exists (an occupation curve against mass, a first-qualification mass distribution, counts against redshift), computed with the target's own definitions (§3.3, Matching), and its summaries only where the target defines them.
2. **Uncertainty and covariance, by kind.** The model's sampling uncertainty from its tree and assignment ensemble (design note §3.3), with covariance across bins and redshifts. The target's uncertainty by its kind: a statistical error with its stated confidence; a resolution, such as HP1's mass-bin width, handled by binning the model identically, never added as an error; a description of the curve, such as HP1's 25–75% span, compared as a property of the model's curve, never used as an error bar. Uncertainties are combined in quadrature only when they are independent standard errors.
3. **Selection and censoring.** The selection that defines the sample on both sides, and how unknown coverage, losses and censoring (S-R5) enter.
4. **One-sided limits** are scored as limits at their stated confidence (RE3, ST5).
5. **A comparison margin**, including rule-S draft 5 §1's margin for "at least as well as the threshold model".
6. **Three outcomes:** agree, disagree, or inconclusive when the declared uncertainties exceed the margin or the support does not overlap. An inconclusive score is reported as such, not as agreement. For a comparison of arms, take [L, U] as the paired interval of the benefit, positive when the challenger does better, and m as the gain margin.
    - **Gain:** L ≥ m.
    - **Precise shortfall:** U < m.
    - **Otherwise:** inconclusive.
    - **Equivalence:** defined separately, by its own margin, before scoring.
    - **Missing support:** reported separately from disagreement on supported data.
    - Rule-S general draft 6 §5.5 now uses these three cases.
7. **Ranges from few objects** (CL1 from one cloud, ST1 from three systems) are checked for containment, not fitted as scatter.
8. **The first score stays visible** (§1 rule 5); repeats after a revision it influenced are diagnostics until tested on data not yet scored.
9. **Forecasts get a proper score** (*after the outside analysis*): a Brier or logarithmic score on held-out interval forecasts, with calibration by risk band, timing, first-host counts and host-mass distributions beside it, and interval-censored histories scored consistently. Unknown coverage is reported separately. P1 keeps its own frozen statistic.
10. **Holdouts are by whole units:** whole merger families, then regions, radiation or streaming regimes and, where possible, other simulation methods. Snapshots of one object are never split at random. The number of independent regions is reported beside the number of objects.
11. **Population-mix leverage, recorded at freeze:** for each reserved late target, the reference Pop III share of the relevant output and the target's response to each early parameter are recorded before any model is scored, with shared uncertainties and nuisance variation.
    - *Arithmetic, from the outside analysis (Dots' check, 4b18470):* take two linear contributions, a fixed multiplicative Pop III error a, and one common rescaling of the rest, with f₁ < 1 and a f₁ ≤ 1. If Pop III supplies a share f₁ at the calibration epoch, the fractional error at a second epoch with share f₂ is (a − 1)(f₂ − f₁)/(1 − f₁). For a = 2, f₁ = 0.05 and f₂ = 0.30 that is 26.3%.
    - *What it does not show:* even in that model, any epoch with f₂ = f₁ hides the error as well. For integrated τ, 21-cm, feedback or spectra that change with time, the share difference is not a sufficient measure. No universal ranking of how informative a test is follows from it, and the response to the parameter decides.
12. **Shared surveys** get correlated likelihoods. A measurement and a parameter derived from it are never counted twice.

## 7. Fit with the other drafts

- **Design note draft 7.** HP1 uses current occupation (S-O1), HP2 first qualification, kept apart as S-O and §3.3 require. The rate a star formation rate density target compares is stellar mass formed per unit time, distinct from S-R3 and S-R4. Radiation stays within S-U's bands in the first implementation. E3 has no target here beyond the reduced model's own release test, as the design note's division of evidence states. Tree calibration (its §5 item 1) is K5; gas outside haloes (item 7) has no target in this set and stays unmeasured.
- **Rule-S draft 5.** Its §1 comparisons are HP1 and HP4, with Hazlett et al.'s threshold model as baseline 2, scored as §§2.4–2.5 set out: in-sample on AEOS, held out on Renaissance's Pop III onset. Its §4.1 fit of f_frag becomes K1 on ST1, conditional on per-system data. Schaerer 2002 stays an input (ST6). Its §4.3 test (a) is HP1's J21 = 30, zero-streaming row.
- **Rule-S general draft 9 (fd4ad27, accepted).** §2.1 gives a role to each part it names, §2.4 its baselines, and §2.5 its comparison (its §5.6) and its cosmology-only experiment (its §5.8). It uses the inward-only flux rule, §6 item 6's three-case rule, generated-only histories in B and the combined-sink check citing §2.5. Its §5.6 already matches draft 7 of §2.4: the event is kept apart from a common neutral domain frozen in advance, Eq. 7 is used where ionized regions are compared, the trigger is the arm's own zero survival, the rebuild happens at s < t, and 0.5 is used once and supplies no star, photon or calibration value. Draft 9 at fd4ad27 already states that domain membership is decided at each forecast time from permitted inputs.
- **Population model draft 7 (7169f4b, accepted).** §2.2 gives a role to each component in its §6 table. It matches this note on the inward-only rule, unsupported net-only hosts, the combined sink, the mass-conditioned diagnostic and the uniform parent, and its starting-epoch accounting class is in place. Its §5.6 follows §2.4's rule as draft 7 states it, including membership timing in the neutral domain, the rebuild at s < t kept out of the census, and the paired scores with fallback rows removed.
- **Neither scientific draft fits rule-S to a reserved target** (Dots, 7318514). Should a revision propose a fit to a target marked T or D here, that is a change to this table, made before any fit and recorded as such.

## 8. Open items

1. **K1's calibration data.** Whether Sugimura et al. 2023 give per-system multiplicity, largest share, epoch and a compatible total and seed definition has to be read from the paper body; until then f_frag stays open and is run as a sensitivity.
2. **Tree validation data (K5)** are not chosen.
3. **CV1b's statistic and values** in AEOS, and the CV1a subset count, are to be read and frozen.
4. **Renaissance's own Pop III hosts (HP5)** were read only through Xu et al.'s abstract and Hazlett et al. HP5, the 3D inflow for M-S1 and M-S1f, the external histories and a first-birth clock need data access, which only Peter can approve. Whether Renaissance included streaming, which regions and redshifts to use, and the resolved support at 20 pc are to be checked.
5. **Creation criteria to check (§2.6):** Skinner & Wise 2020's Pop III recipe, and the cloud and sink criteria of Hirano, Sakai & Umeda 2026.
6. **The supply-cut run (§2.6)** is a proposal for Peter.
7. **Under S2b, no independent stellar-mass target remains** in group H; a multiplicity and mass target from another group would strengthen the test.
8. **No Lyα forest target below z = 5** was read.
9. **The margins and declarations of §6** are proposals until frozen.
10. **Candidate targets named in the outside analysis, not yet read:** high-redshift galaxy clustering, together with the luminosity function; abundance patterns of very metal-poor stars; the forest thermal history (arXiv 1809.06980); velocity-induced acoustic oscillations in the 21-cm signal (Muñoz, arXiv 1904.07881), which come from the large-scale streaming field and not from local flux; HERA Phase II bounds (arXiv 2511.21289); the eBOSS 1D Lyα bispectrum near z ≈ 3 (arXiv 2410.09150); and, for method, A-SLOTH (arXiv 2410.05393), a multiwavelength Pop II and Pop III analysis (arXiv 2502.03525) and the degeneracy of τ (Wu et al., arXiv 2105.08737). None is a target until read. If adopted, each would be reserved as T or R, never calibration.
11. **Depth of reading.** Most sources were read at the abstract and named tables, some through stored copies; values, including HP1's and HP2's matching items, should be rechecked against the full papers at freeze.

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
