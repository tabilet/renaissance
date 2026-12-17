# Rule-S: from collapse sites to stars and their UV light, in place of a halo-mass threshold

**Status: draft 4, 2026-12-17. A note for Peter's reading: not a plan, not a milestone and not a result.** Draft 1 was af3cc28, draft 2 b62b5f5 and draft 3 196b1e7. This draft answers Dots' review of draft 3 (59711e6), which supported its direction; draft 3 answered the draft 2 review (40f62ef) and the objective Peter set out through Dots (cc8afb7). Nothing was computed for it. Rule-S is a proposed *assumption* that turns counted collapse sites into stars and UV light. Under the [AGENTS.md](../../AGENTS.md) rule that cores, protostars and sustained hydrogen-burning stars stay distinct claims, every rule-S output is conditional on it. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision.

**What it sits on.** The count design note, draft 6 (`docs/drafts/threshold-free-count-model-design.md` at 6db0fb6 on `claude/threshold-free-count-design`; its Shared definitions section is unchanged from dddcd25, where it was first settled), whose **Shared definitions** section owns the definitions all three drafts use: events and clocks (S-E1 to S-E5), mergers (S-M1 to S-M6), sites and individual births (S-B1 to S-B5), rates and denominators (S-R1 to S-R7) and the aperture's frames and flags (S-F1 to S-F5). This note cites them by label and matches their wording; where it says more, it adds to them and does not change them. Section numbers of the design note below are those at 6db0fb6. The STG-04 3D run plan is at draft 8 (`docs/drafts/stg04-3d-minimal-run-plan.md` at 3ccd674 on `claude/stg04-3d-minimal`), which matches the same definitions. §7 says where the three meet.

**Labels.** *Result* means a number this repository computed, with the report named. *Imported* means a published input the project would take as given. *Fitted* means a number rule-S would calibrate. *Assumption* means a choice rule-S makes that no calculation here supports. *Proposal* means a choice this note puts forward for a later decision. *Inference* means my reasoning, not a published or measured result. Literature claims come from the repository's own reports ([literature check](../literature/first-stars-vs-halo-models.md), [M21](../m21-supply-clock.md), the design note) unless a source is listed as opened today; Dots' checks of primary sources in 40f62ef are cited as such.

## Short answer

- **The objective.** Replace a prescribed minimum halo mass for star formation with a prediction from the physical history of the gas. Starting from a large-scale cosmological model, predict where and when gas forms stars, how much stellar mass forms, and how the first stars build a UV background that changes later generations (§0).
- **The test of success.** At fixed redshift, radiation field and streaming velocity, the fraction of haloes hosting a stated gas or stellar state, as a function of halo mass, should show an effective mass scale and spread that come *out* of the calculation, and that match held-out simulations at least as well as a conventional threshold model does (§1).
- **Where rule-S sits.** The count model carries cosmology to a candidate site (E3, persistent collapse by release test). Rule-S carries a site to stars and stars to emissivity. The UV background then needs escape, propagation and feedback into later collapse, which closes the loop (§0, §4).
- **The central open question.** The link from E3 to the protostar's supply is only partly built: the project carried M13 end states into imposed spherical clouds (M17, M20), but not the gas's structure, its continuing supply or the delay from E3 to a seed for any branch of a tree. Rule-S makes this link its first research question, not an assumed step (§3). The delay rule-S defines is **release to seed**, from the release time of the first successful candidate (the E3 event time, S-E3) to the seed (E4, S-E4). In the one chained example it is about 5.83 Myr, an illustrative figure conditional on that release and an imposed mapping (§2.6).
- **What changed from draft 3.** Events, clocks, mergers, births and rates now follow the design note's shared definitions by label (§2.1, §2.4, §4.4). One delay, release to seed, is defined, and the worked example shows how confirmation to seed and envelope to seed relate to it (§2.6); the computed UV field is no longer called a lower bound, because missing sources also suppress later stars through feedback (§4.4); individual births stay countable by star through mergers (§2.4, §4.1); the threshold test reports curves, support and absent or multiple crossings, not crossings alone (§1); and the disk ledger, small fragments, out-of-table masses, birth dates, spectrum normalization and the local-versus-escaping UV split are specified (§3.2, §4.1–§4.3).

## 0. The objective and how the pieces divide the work

### 0.1 Four links from cosmology to the UV background

1. **From cosmology to gas supply** (count model). Follow correlated dark matter and baryon fields, halo assembly, gas inflow, compression, and thermal and chemical histories. Halo mass helps set the potential and stays a comparison variable. The 3D run (plan draft 8) tests whether inflow geometry adds predictive information beyond density, tides and halo properties at equal follow-up cost.
2. **From gas to a candidate site** (count model, Rule A). Cooling (E1), retention (E2) and persistent collapse (E3) are judged separately. E3 is a reduced-model release experiment (design note §2.2). Its first success defines a candidate site. **The first deliverable stays the site-event rate.**
3. **From sites to stars** (rule-S, §3 and §4). The probability and delay of forming stars, the supply that reaches protostars, the stellar mass distribution and the feedback that ends growth. Three outputs stay distinct throughout: site events per comoving volume and redshift interval; stellar births per unit time; and stellar mass formed per unit time.
4. **From stars to the later UV background** (rule-S for emissivity, a radiation step for the rest, §4.3). Stellar masses, ages and composition give emissivity. Escape and propagation give the radiation that later gas sees, and that radiation feeds back into later cooling and collapse. Lyman–Werner (LW) suppression of H₂ is kept distinct from ionizing radiation and photoheating. An imposed background can test one part of this chain, the response of collapse to a given field. Predicting the background needs the loop closed causally.

### 0.2 The long-term framework against the first implementation

The **framework** aims to span cloud sizes and epochs. The **first implementation** covers pristine, H₂-cooled gas inside the reduced model's domain: M12's chemistry, M13's one-zone dynamics up to n_H = 10⁴ cm⁻³, LW as the only radiation, no metals. Four places where later physics must enter, each reported as a missing population until it does:

| Entry point | What enters | What the first implementation does instead | What it must report |
|---|---|---|---|
| Atomic cooling | Lyα cooling in haloes above about 10⁴ K virial temperature | censors such branches (design note §5 item 8) | censored fraction per interval, and its effect on J_LW |
| Enrichment | metals from the first supernovae | censors descendants of a host once its first star's lifetime ends (§4.4, proposal) | censored fraction, and that the rule has no metal transport |
| Later stellar populations | Pop II and enriched star formation | none | their absence from the emissivity |
| Radiation transport | escape, shadowing, ionizing photons, photoheating | a uniform LW field with a declared escape fraction and an optically thin horizon (§4.3) | sensitivity to escape and horizon |

The redshift reach and the range of cloud masses the first implementation covers are left to the tests in §1 and §4.4. This note claims neither.

## 1. Testing whether an effective threshold emerges

**The measurement.** At fixed z, J_LW and v_bc, measure the fraction of haloes hosting a stated state as a function of halo mass, with its uncertainty and the halo-mass range actually sampled. Do this separately for each state: E1 (cold gas), E2, E3, a stellar birth under rule-S, and a stellar mass above a stated value. Where the fraction crosses 25%, 50% and 75%, report those masses and how they evolve with z, J_LW and v_bc. **The effective mass scale and its spread should come out of the calculation.**

**Absent and multiple crossings are reported, not read as meaning.** A fraction can rise strictly with mass from 5% to 20% and miss all three levels (Dots, 59711e6 item 4), so a missing crossing does not show that the state is unordered by halo mass. A curve that is not monotonic can cross a level more than once; each crossing is reported. The full occupation curve, with its support and uncertainty, is the primary output; the crossings summarize it where they exist.

**Occupancy window**, defined per state:
- *Cumulative first event* (E1, E2, E3, first birth): the host or any progenitor has had the event by redshift z. This is the occupation Kulkarni et al. measure for cold gas.
- *Current state or recent event* (an E3 release or a birth within an interval): the event falls inside a stated window [z, z + Δz]. These fractions depend on Δz, which is fixed before scoring.

**The comparisons**, fixed before scoring:
- matched simulations, using their own definitions reproduced first: Kulkarni, Visbal & Bryan 2021's cold-gas occupation with their thermal and density cuts (design note §3.3), and Pop III hosts in AEOS and Renaissance through Hazlett et al. 2025;
- a conventional threshold model, scored only on data not used to calibrate it: Hazlett et al.'s fit was calibrated on AEOS and Renaissance, so those data cannot independently validate it;
- the full occupation curve on matched held-out data, compared even where no crossing exists;
- the split between training and held-out data, the score and the margin that counts as better, all frozen first, as AGENTS.md requires.

**What counts as progress.** The emergent curves agree with matched simulations within their scatter, and do so at least as well as the threshold model on held-out data, without the threshold model's per-simulation recalibration. Whether an inflow predictor adds information beyond halo mass is the 3D run's separate question; there, the primary contrast isolates the boundary flux, and the secondary bundle of geometry measures cannot attribute a gain to geometry alone (plan draft 8).

**What would count against it.** The curves match only after tuning that plays the role a threshold played; or the threshold model predicts held-out occupation better.

**Kept apart.**
- **Resolution limits are not physical eligibility.** A halo below the tree's mass resolution, or a branch outside the reduced model's validity, is *unresolved*, not *ineligible*, and is reported as such.
- **Populations excluded by halo selection**, gas that collapses near haloes or before a halo is bound, including supersonically induced gas objects (Chiou et al. 2019, 2021; Lake et al. 2021, 2023), are reported as *unmeasured* unless a separate census of them exists.
- **Occupation is not conversion.** Host statistics and occupation cannot estimate P(star | E3) (Dots, 40f62ef item 1); §2.5 says what can.

## 2. The event timeline, and S1: a site is the first E3 by release test

### 2.1 Six clocks, as S-E5 names them

S-E5 keeps six times separate: release, confirmation, seed, each birth, end of growth and UV onset. Rule-S records all six for each site, because each has a different source and uncertainty:

1. **Release**: the candidate time at which supply and external forces are switched off (design note §2.2). The E3 event is counted at the release time of the earliest successful candidate (S-E3).
2. **Confirmation**: when that released copy's exposure reaches ∫dt/t_ff ≥ 0.25 while cold, bound and contracting. It is kept separately from the event time (S-E3) and comes later.
3. **Seed**: E4, creation of the first sink or protostar from the site (S-E4), dated here by M17–M20's support test.
4. **Each birth**: E5, the birth of one individual star (S-E4), each with its own time. *Proposal:* a site's first birth is at its seed time, since the project has no protostar-to-star criterion (M14, S08); the later births of the same site are dated in §4.1.
5. **End of growth**: when supply ends or feedback stops accretion (S2).
6. **UV onset**: when the star's escaping ionizing and LW output begins at the tabulated rates (S4), which may lag birth if the accreting star is swollen.

**The defined delay, and how delays are named.** As S-E5 requires, every delay in this note is named by its two ends. Rule-S's defined delay is **release to seed**, t_d = (seed time) − (release time of the first successful candidate). The seed time is also the proposed time of the site's first birth (item 4). Confirmation and the end of M13's domain are marks inside t_d, so **confirmation to seed** and **envelope to seed** are later parts of it, not alternative definitions. A delay measured in one case is not applied to every branch (S-E5). §2.6 works one example. S2 starts at the seed, so it cannot supply release to seed; §3 treats it as part of the open link. The design note's timing-uncertainty budget (§2.2 there) has four sources for E3 itself: grid spacing, unresolved candidates, event and merger order, and 3D sampling for E1 and E2. Rule-S adds two, reported separately: release to seed (§3.1) and first birth to UV onset (§4.2).

### 2.2 The rule

**Rule.** A branch becomes a candidate site at its first E3 event (S-E3; design note §2.2): the gas meets M13's cold cuts (n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴), has negative gas-only energy and contracts continuously for ∫dt/t_ff ≥ 0.25 after supply and every external force are switched off. E1 and E2 alone do not count.

**How M13 runs the release** [checked in the code]. In [dynamics.py](../../experiments/m13/dynamics.py) the external surface pressure and host force act only while `t < release_myr` (line 138) and supply only while `t < supply_stop_myr` (line 139). [diagnostics.py](../../experiments/m13/diagnostics.py) (`_unforced`, lines 63–64) counts a row toward persistence only when `external_active` is false and supply is zero. The design note releases a copy of the branch's state at each candidate time (§2.2 there); the switches after release are the same as M13's. The match is one of mechanics, for matched physics **with LW at zero** (Dots, 40f62ef item 1). It is not an identity of conventions: M13 counts exposure from the first unforced sample at which its cold, bound, contracting test holds, which can come well after the switch-off (11.41 Myr against an 8.0 Myr cutoff in `sheet_later_deadline`), while E3 releases only where E2 holds and counts from the release time. So the M13 regression checks the switches and the clock, not E3 itself (design note §2.2). A release under a fixed incident LW intensity, with self-shielding and chemistry evolving and the clock running, is a separate, labelled irradiated experiment, and the regression stays at zero LW.

### 2.3 Regression timing, corrected

Draft 2 said the focused-supply case crossed persistence "about 4.92 Myr after cutoff". That was wrong. In M13's saved results ([binding-results.json](../../experiments/m13/binding-results.json), case `filament_supply`, read today), supply stops at 4.0 Myr and the unforced window opens at 4.0 Myr. The 0.25 t_ff criterion is reached at 4.918 Myr elapsed, **release to confirmation 0.92 Myr** (the cutoff is the release here); 0.5 t_ff at 5.764 Myr and 1.0 t_ff at 7.210 Myr. The window ends at 9.583 Myr, where M13 leaves its domain at n_H = 10⁴ cm⁻³ [result]. The [M13 report](../m13-primordial-binding.md) says "After cutoff it crossed the persistence criterion at about 4.92 Myr", which reads both ways; the saved values settle it. The design note (§2.2) uses the same values for its regression.

### 2.4 First events, censoring, mergers and individual births

S1 uses the design note's first-event rules (§2.2 for candidates, §3.2 for bookkeeping, §3.3 for counts) and its shared definitions, applied to each endpoint separately. In brief, and with the labels as the authority:

- **Candidates are independent.** A failed release at a later time does not clear an earlier censored candidate; every unresolved earlier candidate is kept, including when no later success exists. After a known success the event is certain even if its date is not, and its possible times are carried as assignments (S-M2, S-R6). All-early and all-late assignments are sensitivities, not per-bin bounds; counts are bounded over feasible assignments with consistent ancestry and denominators, otherwise reported as scenarios (design note §3.3). A copy leaving its domain does not stop the live branch, and losses are not censored candidates (S-R6).
- **Mergers, S-M1 to S-M6** (Peter's rule, 17:25 UTC), for each endpoint (E1, the cooled label, E2, E3 and first birth in an ancestry): a known earlier event in any parent means the descendant adds no new first event, though it can still count toward occupation, and the continuing main progenitor (the parent holding the largest share of the descendant's dark matter), if it was at risk, is censored at the merger, which is reported as a competing outcome (S-M1); a known success outranks unknown ancestry from the latest time in its feasible set (S-M2); otherwise unknown stays unknown, never at risk (S-M3); with all parents known at risk, at most one newly observed descendant event is counted, assigned to the continuing main progenitor (S-M4); unresolved event and merger order is carried both ways, as assignments (S-M5); and a prior E1 does not use up E2 or E3, nor a prior E2 E3 (S-M6).
- **First birth in an ancestry** is the birth endpoint a first-star count of ancestries uses, and it is the only birth endpoint that follows S-M's first-event rule (S-B1).
- **Individual births stay countable** (S-B2 to S-B5). Every site has an ID. A pending site, one that has reached E3 but formed no star yet, keeps its ID through any merger, so two E3 sites in progenitors that join before either forms a star remain two sites in one descendant, each with its own release-to-seed delay (S-B2). Every individual star carries its own ID and its site's ID, and enters the birth rate and the emissivity once, whichever halo holds it later (S-B3). A star born after a merger from a site that was pending before it is a birth in the same ancestry, not a second stellar generation (S-B4). The number of stars per site and their birth delays enter the birth rate through each site's own clock (S-B5): a site s with release time t_s contributes its N_s births at t_s + (release to seed)_s + (seed to birth)_{s,k}, for k = 1…N_s, with seed to birth set in §4.1. The **birth rate** is these individual births per comoving volume per unit time (S-R4), kept distinct from the site-event rate (S-R3), from the rate of first births in ancestries (S-B1) and from stellar mass formed per unit time; all are reported.
- **Second generations** are set by enrichment, not by merger order (S-B4). Births from a site's gas after its own stars have enriched it are outside the first implementation and are reported as a missing population.

### 2.5 From site to star: the assumption and how it could be tested

**Assumption.** Each E3 site forms at least one star, with probability p_star, after the release-to-seed delay defined in §2.1. The default proposal is p_star = 1. The delay is not assumed; §3 says where it would come from. No calculation here shows that an E3 core makes a star (M14).

**How P(star | E3) could be tested** (Dots, 40f62ef item 1). A star in a simulation whose gas never passed E3 tests for missed channels. E3 without a star tests conversion only with complete follow-up and a stated delay. Both need paired histories: the same gas followed through a matched release and through star formation in a star-resolving calculation. **This test is deferred** until such paired histories and a matched intervention exist. The planned 3D run cannot provide them, because it has no star formation and defers E3 (plan draft 8, scope; design note §4).

**Falsified if**, once that test exists, a substantial fraction of matched E3 gas forms no star within the stated delay, or stars form from gas that fails E3; then p_star becomes a second fitted number, or E3 is the wrong site criterion.

### 2.6 One worked delay, and how the other two relate to it

The only chain the project has run from a release to a sink is M13's focused-supply case carried into M17, with M20's `base` as a second record of the last step. Each mark, checked against the record today:

| Mark | Elapsed time in the M13 run | Source |
|---|---|---|
| Release (supply cut, no external forces) | 4.000 Myr | M13 [binding-results.json](../../experiments/m13/binding-results.json) `filament_supply`, unforced window start |
| Confirmation (exposure 0.25) | 4.918 Myr | same record, `threshold_crossing_myr` |
| End of M13's domain (n_H = 10⁴ cm⁻³), the **envelope** handed to M17 | 9.583 Myr; cosmic age 138.552 Myr, z 23.794 | same record, window end; [M14 envelopes.json](../../experiments/m14/envelopes.json) `boundary_reported` |
| Seed (sink creation at confirmed support) | 9.826 Myr; cosmic age 138.795 Myr, z 23.765 | [M17 compare-results.json](../../experiments/m17/compare-results.json): 0.2433 Myr after the envelope in all three scored entries |

The delays, each named by its two ends (S-E5):

- **Release to seed, the defined delay: about 5.83 Myr** (9.826 − 4.000 = 5.826 Myr).
- **Release to confirmation: 0.918 Myr.** So **confirmation to seed is about 4.91 Myr** (5.826 − 0.918 = 4.908 Myr).
- **Confirmation to envelope: 4.665 Myr** (9.583 − 4.918).
- **Envelope to seed: 0.243 Myr**, only the last part, from the imposed M17 starting sphere to sink creation. M20's `base`, the same cloud, records support at 7.686 × 10¹² s, 0.2436 Myr ([sweep-score.json](../../experiments/m20/sweep-score.json), `points/base/record/support_time_s`) [result], consistent with M17's 0.2433 Myr and with M21's 0.546 of the initial free-fall time.

So release to seed = (release to confirmation) + (confirmation to envelope) + (envelope to seed) = 0.918 + 4.665 + 0.243 = 5.826 Myr, and the three figures Peter quoted are the whole and two tails of one chain.

**What the 5.83 Myr is and is not.** It is an illustrative chain, conditional on M13's own release at its supply cutoff (not an E3 grid candidate, §2.2) and on M17's imposed uniform sphere (§3.1). Neither the earliest successful release on a tree branch nor a physical stellar birth has been measured. Under S-E5, M17's release to seed is not applied to every branch. Draft 3's test comparing release to seed with 0.243 Myr was wrong; §3.2 now uses 0.243 Myr for envelope to seed only.

## 3. The central research question: from E3 to the protostar's supply

### 3.1 What is built and what is missing

The project has already carried M13 end states into the protostellar calculations, so the link is partly built, not absent as draft 2 said:

- **M17** started from M13's focused-supply end state (19,000 M☉ within 2.40 pc, 345 K, edge speed −5.14 km/s, z 23.794) spread as a uniform homologous sphere, with a Bonnor–Ebert-like sphere as a sensitivity. Envelope to seed was 0.243 Myr [result, [M17](../m17-envelope-to-seed.md)].
- **M20** ran that cloud as its baseline and five of M14's six matched envelope alternatives ([envelopes.json](../../experiments/m14/envelopes.json)), leaving out `rotational_support` because M20 has no centrifugal force. Four had met persistence before their M13 endpoint and all four formed seeds; `turbulent_support` had not, and reached no seed by its 48-hour wall limit, which is censored, not a failure [result, [M20](../m20-sweep-map.md), [M21](../m21-supply-clock.md)]. Five states are not evidence of a pattern.

What is missing, as research questions in order:

1. **Confirmation to envelope** (the end of M13's domain). M13 carries the released gas from confirmation to n_H = 10⁴ cm⁻³; in the focused case confirmation to envelope was 4.665 Myr [result, §2.6]. For a branch of a tree this step needs the successful release copy run on to the domain end; rule-S would need that run for every site, a cost not in the design note's §5.
2. **Envelope to seed.** M13 is one-zone, so M17 and M20 *impose* the radial profile and velocity field. Which imposed choices control the seed time and the supply is untested. In the one chained case, release to seed was about 5.83 Myr (§2.6) [illustrative, from three records]. That is a large fraction of a redshift bin, about 13 Myr for Δz = 1 at z = 20 [inference: dt/dz = 1.5 t/(1 + z) in matter domination, with t ≈ 180 Myr], so the delay cannot be dropped.
3. **Supply after release.** M17 and M20 follow an isolated cloud. A branch's own supply, switched off for the release test, continues in reality. Whether the protostar's supply is set by the released core or by the continuing inflow is open.
4. **Seed to star.** M20's supply is measured through a 10 AU sink, a supply boundary, not a star. How that mass moves through disk storage, losses and accretion onto the star is not specified; Kimura et al. 2021 find early accretion onto the star an order of magnitude below the supply to the disk [from M21's discussion].
5. **The stop.** A simulation's termination condition is not a predictive UV shutdown law (Dots, 40f62ef item 2).

### 3.2 S2: three ways to close the link, none tested

**Rule.** The star grows from the seed on the supply until supply ends or feedback stops it. Growth is driven by one of:

- **S2a, lookup on the M20 grid.** Map a branch's E3 end state onto the grid's cloud mass, density, temperature, infall speed and host. The grid has 18 distinct seeded points (19 seeded entries, with `base_control` identical to `base`) [result, M21]. A sparse grid does not guarantee interpolation in five dimensions. *Validation, proposal:* hold out distinct clouds together with their duplicates, require each prediction to lie inside the grid's support, and test the sink curve separately from the E3-to-cloud mapping.
- **S2b, an imported scaling.** Hirano et al. 2015's stellar mass against cloud-scale infall rate, restricted to the H₂ branch. It replaces the feedback-limited mass on its calibrated branch and gives no growth clock, so it cannot date UV onset or end of growth.
- **S2c, a new reduced closure.** A one-zone or self-similar accretion model driven by the E3 state. New physics, which needs validation independent of the data used to build it.

**What it rests on.**
- **Seed** [result, M20/M21]: 18 distinct seeds of 0.0088–0.065 M☉; whether each was the first uninterrupted confirmation is not auditable from saved states (M21's C1b); 9 of the 19 seeded entries depend on the H⁻ free-free waiver.
- **Supply** [result, no feedback]: computed histories stop 18.6 kyr (`n1e5`) to 4.75 Myr (`warmer_incoming_gas`) after sink creation, with one outermost shell still outside the sink in all 18, so these are when each history ends, not when the gas runs out. Mean rates over the first 100 M☉ gained are 0.093–10.4 M☉/yr; sink masses at 1,000 years are 95–36,308 M☉. One sink, no disk, no feedback, uniform starting clouds.
- **Feedback stop** [imported]: Hosokawa et al. 2011 (disk evaporated at 43 M☉, about 0.1 Myr after protostar formation); Hirano et al. 2014 (growth stopped once the rate falls below 10⁻⁴ M☉/yr); Sugimura et al. 2023 (about 10⁵ yr of growth). Each uses its own criterion. *Assumption:* whichever is imported is a modelling choice, not a shutdown law.

**Mass ledger, proposal.** The cumulative mass through M20's sink boundary is an *input* ledger, not stellar mass (Dots, 59711e6 item 5). Below it:
- disk: dM_disk/dt = Ṁ_in − Ṁ_* − Ṁ_loss, with M_disk ≥ 0;
- star: dM_*/dt = Ṁ_*, set by a declared accretion law from the disk (for example Ṁ_* = M_disk/t_drain, with t_drain imported) [assumption];
- loss: Ṁ_loss, outflow and photoevaporation, set by the imported stop criterion once it applies [assumption];
- drain rule: once supply ends or feedback stops inflow, the disk drains onto the star or is lost by the same two laws until empty, and growth ends then.
Every term except Ṁ_in is assumed until a calculation supports it.

**Test.** (a) With feedback off, S2a reproduces M21's sink masses at held-out grid points within the support. (b) With feedback on, the final-mass against infall-rate relation is compared with Hirano et al. 2014 and 2015 at matched surfaces; [Hirano et al. 2014](https://arxiv.org/pdf/1308.4456) supports the quoted association (Dots' check). (c) Applied to M13's focused end state, the mapping reproduces M17's envelope to seed, 0.243 Myr (M20 `base`: 0.2436 Myr); this checks envelope to seed only, not release to seed.
**Falsified if** masses at matched infall rates fall outside the published spread, or show no correlation with infall rate. A mismatch tests the supply map and the stop together; it cannot isolate the stop law.

**What would answer the central question.** A calculation that starts at E3 end states from many branches, keeps their own continuing supply, and carries them to a seed and a sink history. This is new milestone work; this note only names it.

## 4. From stars to emissivity and the UV background

### 4.1 S3: fragmentation, the one fitted number

**Rule** [proposed for fitting]. A disk may split S2's total mass among N stars. One parameter, f_frag, sets the multiplicity; the system total stays as S2 gives it, which avoids deducting feedback twice.

**How one parameter makes integer stars and normalized shares**, proposal: N = 1 + Poisson(f_frag), and the N mass shares are drawn from a symmetric Dirichlet distribution with concentration 1, a declared assumption that is not fitted. Every draw splits S2's total exactly, since the shares sum to one. With f_frag constant and independent draws, neither N nor the largest fractional share depends on inflow; only the absolute masses do, through S2's total (Dots, 59711e6 item 5). Draft 3 said a constant f_frag "can still give inflow-dependent outcomes"; that holds for absolute masses only. **Survival epoch:** N counts stars surviving at the end of S2's growth. *Approximation:* feedback is computed for the total as if from one star while mass is partitioned (Dots, 40f62ef item 3).

**Small fragments**, proposal: a share below the site's seed mass (the M20 range is 0.0088–0.065 M☉) is not counted as a star; its mass is returned to the other shares in proportion, so the total is still conserved, and N falls by one. The number of fragments returned is reported. **Masses outside S4's tables** are kept as stars with their IDs and flagged (§4.2). **Birth dates of survivors**, proposal: each site's first star is born at the seed (§2.1); the others are born between the seed and the end of growth, uniformly as a declared assumption, with all at the seed as a sensitivity. These dates enter the birth rate through the site's own clock (S-B5) and carry star IDs (S-B3).

**What it rests on.** [Sugimura et al. 2023](https://arxiv.org/abs/2307.15108) support the quoted trends (total stellar mass rising with cloud-scale accretion, individual masses lowered by sharing) for three clouds (Dots' check). [Greif et al. 2012](https://arxiv.org/abs/1202.5552) report survival through the end of their simulation only. Prole et al. 2022 find more sinks starve the most massive while the total holds with resolution [from M21]. Early-protostar counts cannot validate final multiplicity without matched ages, resolution, mergers and feedback.

**Test.** Fit f_frag on one set of simulations and score held-out *joint* predictions, multiplicity together with the largest-star fraction, on another, with the rule frozen first. Because a constant f_frag predicts no inflow trend in N or the largest share, a trend in either on the held-out set is evidence against it.
**Falsified if** the held-out joint predictions fail; Hirano, Sakai & Umeda 2026 report halo-to-halo scatter that rejects a single universal Pop III IMF per halo, so a constant may fail. The fallback, f_frag as a function of S2's rate, adds fitted numbers and must say so.

### 4.2 S4: lifetimes and photon output from published metal-free models

**Rule.** Each star's lifetime and time-averaged photon rates come from Schaerer 2002, by initial mass.

**What it rests on** [imported, checked today against the arXiv text of [Schaerer 2002](https://arxiv.org/abs/astro-ph/0110697), Tables 3–5]:
- **Table 3** gives zero-age main-sequence properties only. Draft 2 used it; draft 3 does not use it for emission.
- **Table 4**, "Time averaged properties calculated from Pop III tracks with no mass loss": lifetime and time-averaged Q(H), Q(He⁰), Q(He⁺) and an H₂-dissociating rate, for 5–500 M☉ (no lifetime is given in its 1,000 M☉ row). Lifetimes include 1.90 Myr at 500 M☉, 2.52 Myr at 120 M☉, 6.46 Myr at 25 M☉, 20.2 Myr at 9 M☉ and 61.9 Myr at 5 M☉.
- **Table 5**, the same quantities from tracks with strong mass loss, 80–1,000 M☉: for example 2.43 Myr at 1,000 M☉ and 3.72 Myr at 80 M☉.
- The lifetime columns carry no unit in the extracted text; years follows from the Table 6 caption, which gives lifetimes in years [inference]. Dots pointed to these tables (40f62ef item 4).

**Choices.** *Assumption:* Table 4 (no mass loss) by default, with Table 5 as a labelled sensitivity above 80 M☉. **Out-of-table masses are flagged**, not extrapolated silently: below 5 M☉ and above 500 M☉ for Table 4. *Proposal:* below 5 M☉ a star is counted by ID with no UV output, with the 5 M☉ row as a sensitivity; above 500 M☉ it takes the 500 M☉ row of Table 4, with Table 5's 1,000 M☉ row as a sensitivity. *Approximation:* time-averaged rates are used with the lifetime, so the escaping output is a constant box of that length starting at UV onset; the real output changes over the star's life.

**Spectra.** Photon totals are not enough for feedback. The H₂ dissociation rate needs the LW-band intensity, and H⁻ photodetachment needs the spectrum at lower energies, which LW photon totals do not give (Dots, 40f62ef item 4). *Proposal:* take each star's spectral shape from Schaerer's effective temperature as a declared approximation, labelled assumed, and report how both reaction rates change with that choice. **Normalization:** the shape is scaled so that its photon rate in the LW band (11.2–13.6 eV) equals the table's H₂-dissociating rate, and the same scale sets the continuum below 11.2 eV that drives H⁻ photodetachment. Q(H) is taken from the table separately and is not propagated in the first implementation. The ratio of the shape's own Q(H) to the table's is reported per star as a check on the shape.

**Accreting phase.** [Hosokawa, Yorke & Omukai 2010](https://arxiv.org/abs/1005.2827) support the quoted swelling, to 30–400 R☉ with low effective temperature and low UV output, and find that above several 10⁻³ M☉/yr the protostar does not contract to the ZAMS (Dots' check; mostly non-primordial). M20's no-feedback rates are far above that. A partial accreting track cannot validate integrated photon rates. *Assumption:* the **escaping** emission that feeds S5 starts at UV onset, the end of S2 growth, when accretion has stopped; the error this introduces is sized in the test below.

**Two uses of UV, kept apart** (Dots, 59711e6 item 2). (i) The **local** UV that stops growth during accretion comes from the imported stop model's own source (§3.2), with its own criterion; it is not S4's output and does not wait for UV onset. (ii) The **escaping** UV that reaches other gas comes from S4 and starts at UV onset. So delaying (ii) to the end of growth does not remove the source that ends growth.

**Test.** (a) Compare the tables with S-lane output where both exist (S02's quarter-rate track). (b) Size the gap between birth and UV onset against the redshift bin and against the lifetime.
**Falsified if** the accreting phase is comparable to the lifetime or the bin for the masses S2 predicts; then S4 needs accreting-star emission, which the project does not have.

### 4.3 S5: from emissivity to the field later gas sees, and back into collapse

**The chain**, each step labelled:
1. **Emissivity** per comoving volume from S2–S4's stars, with their birth times, UV onsets and lifetimes [rule-S].
2. **Escape** from the host, a declared escape fraction per band [assumption, sensitivity reported].
3. **Propagation**, in two bands treated separately [imported treatments, to be chosen; proposal]: (a) the **LW band**: geometric dilution, redshifting and the horizon set by the Lyman-series lines; (b) the **sub-LW continuum** below 11.2 eV that drives H⁻ photodetachment, which the Lyman lines do not absorb: dilution and redshifting only, out to the light-travel horizon. Both are applied to causal source histories, so later gas sees only light emitted earlier inside its horizon. *Alternative:* impose the detachment rate and vary it, labelled as such.
4. **Intensity** J_LW(z) and its spectrum, iterated with the counts until self-consistent.
5. **Both reaction rates**, H₂ photodissociation and H⁻ photodetachment, from that spectrum, fed into Rule A through M12's terms [M12 result for the terms; shielding assumed].

**What it rests on** [result, [M12](../m12-primordial-cooling.md)]. In a matched pair an unshielded LW rate of 3 × 10⁻¹³ s⁻¹ removes the thermal pass, and 1 or 30 pc shielding columns recover it; those lengths bracket an assumption, not a critical field.

**LW is kept apart from ionizing radiation and photoheating.** The first implementation includes LW only. Ionizing photons and photoheating enter through radiation transport (§0.2) and are reported as missing.

**Timing is conditional on the field.** Event-timing bounds hold for a fixed radiation field (S-R7). With feedback, an earlier event can change another tree's later candidates through the shared field, so every feedback-inclusive scenario, including those of §4.4, is solved forward again for each consistent emissivity history.

**Test.** (a) With an imposed local J_LW, Rule A's occupation crossing should move with J_LW as Kulkarni et al. 2021 find; [their](https://arxiv.org/pdf/2010.04169) −5.7 slope in (1+z) holds at J21 = 30 and zero streaming (Dots' check), so the comparison is made there first. An imposed local intensity bypasses escape and propagation, so this tests Rule A's response only. (b) The iteration converges and is insensitive to time step.
**Falsified if** the shift with J_LW disagrees with simulations beyond their scatter. Such a discrepancy tests several assumptions together, M12's shielding, the spectrum and the escape fraction among them; convergence tests only the numerics.

### 4.4 Missing emitters, censoring and where the count stops

- **No lower bound on the field** (Dots, 59711e6 item 2). For fixed other emission and transfer, leaving out positive sources gives a lower field. In the coupled loop it does not: extra early light from the missing sources would suppress later rule-S sources, so the computed field and counts can be too high or too low. Draft 3's statement that the computed J_LW is a lower bound is withdrawn.
- **Missing emitters.** Atomic-cooling haloes are censored (design note §5 item 8), but they emit. [MEGATRON](https://arxiv.org/pdf/2510.06853) finds Pop III formation moving into 10⁷–10⁸ M☉ atomic-cooling haloes by z ≈ 20 as LW builds (Dots' check). *Proposal:* add a missing-emissivity history ε_miss(z) in stated shapes and amplitudes, including cases where the resolved field is zero (no rule-S sources at all), and solve the loop forward again for each (S-R7). Draft 3's multiplier on J_LW is dropped, because it cannot feed back into which sources form.
- **Censoring within the starting cohort.** Censoring fractions and hazards use each interval's starting cohort (S-R1, S-R2). Entrants during the interval, hosts excluded before it (by enrichment or atomic cooling) and the missing emissivity are separate ledger lines (S-R5), not folded into the denominator.
- **Where the reported count stops**, proposal: at the first interval in which the censored fraction of the starting cohort exceeds a value fixed before scoring (proposed 0.5). This is a reporting convention, not evidence that the count is complete above it.
- **Enrichment**, a sensitivity: censoring a host's descendants from the end of its first star's life (S4 lifetime after UV onset). It can miss enrichment from a neighbour's ejecta and can over-exclude hosts that kept no ejecta, so it is reported as one sensitivity, not as the rule; with no metal transport the first implementation has no enrichment rule.
- A complete count to z ≈ 15 is not supported (Dots, 40f62ef item 5).

## 5. Why replace the threshold, and why rule-S

### 5.1 What the reviewed halo models leave open

The halo models in the reviewed sample count first stars by applying a critical halo mass for H₂ cooling to a halo population ([literature check](../literature/first-stars-vs-halo-models.md)). They place the first stars at about z = 25–30 in minihaloes of 10⁵ to a few × 10⁶ M☉, with thresholds taken from 3D simulations of real-shaped haloes. What that sample leaves open:

1. **The threshold has a measured spread, reported as different statistics.** Kulkarni et al. 2021's 25–75% occupation crossing spans about 0.2–0.3 dex; O'Shea & Norman 2007's collapse masses of 1.5–7 × 10⁵ M☉ are a sample range across redshifts, not a spread at fixed redshift; Skinner & Wise 2020 find host masses at a given time spanning more than an order of magnitude.
2. **Whether the spread follows how gas arrives is disputed.** Yoshida et al. 2003 and O'Shea & Norman 2007 tie it to assembly history; Lenoble, Commerçon & Rosdahl 2024 find history and accretion rate play a minor role.
3. **The threshold is calibrated together with a star rule.** Hazlett et al. 2025 ([§3.2.1](https://arxiv.org/html/2510.11629v1#S3.SS2.SSS1)) rescale Kulkarni et al.'s fit and add 0.4 dex scatter to match AEOS.
4. **Small boxes cannot give large-scale counts** (Barkana & Loeb 2004), and the extended Press–Schechter tree tests read so far do not reach 10⁵–10⁶ M☉ at z = 20–30 [inference, design note §1.1].
5. **Gas can collapse where a halo catalogue does not look** (Chiou et al. 2019, 2021; Lake et al. 2021, 2023).

Observationally, as of the literature check of 2026-12-17: no confirmed Pop III star (Venditti et al. 2026), weak 21-cm limits near z = 20 (Bevins et al. 2022), and HERA's heating limit at z = 10.4. These test averaged quantities and test rule-S weakly.

### 5.2 Rule-S against the alternatives

| Star rule | Preset halo mass threshold? | What it reuses | Fitted numbers | Main weakness |
|---|---|---|---|---|
| Threshold plus fixed efficiency | yes | none | efficiency, and in practice the threshold | reintroduces what the count model removes |
| Fixed mass or sampled IMF per site | no | E3 sites | IMF parameters | ignores supply |
| Hirano et al. 2015 mass from infall (S2b alone) | no | site state, if mapped | none | H₂ branch only; no growth clock |
| **Rule-S** | **no** | E3 sites, M13–M20 chain, M12 LW terms | **f_frag** | E3-to-supply link only partly built; no accreting-star emission |

Rule-S is favoured for three reasons:

1. **No preset halo mass threshold.** The site comes from inflow and cooling, the mass from the supply, and feedback acts through chemistry, so any effective threshold is an output that §1 can test.
2. **It reuses the project's chain**, M12 to M21, within its reduced-model scope.
3. **One fitted number, with the rest declared.** The stop criterion, the stellar tables, the spectrum, the escape fraction and p_star are imported or assumed and labelled. Each step has a test, but a discrepancy at the end may test several steps together, so the tests locate problems only as far as §1–§4 say.

What rule-S would add is a star rule attached to threshold-free, release-tested sites. Li, Inayoshi & Qiu 2021, Gurian et al. 2026, Hazlett et al. 2025, Hirano et al. 2015 and Hirano, Sakai & Umeda 2026 already do parts of this. That is a statement about the sample reviewed, not a priority claim.

## 6. What is assumption and what is result

| Element | Status | Source |
|---|---|---|
| E3 definition and release test | result (reduced model); tree-branch test designed, not built | M13; S-E3, design note §2.2 |
| Focused case: release to confirmation 0.918 Myr; confirmation to envelope 4.665 Myr | result | M13 binding-results.json |
| Envelope to seed, 0.243 Myr, one case | result, imposed profile | M17; M20 `base` (0.2436 Myr) |
| Release to seed about 5.83 Myr, confirmation to seed about 4.91 Myr, one illustrative chain | inference from three records | §2.6 |
| p_star = 1 | assumption | this note |
| Seeds 0.0088–0.065 M☉ | result; first confirmation unverified | M20/M21 |
| Supply histories, no feedback | result for 18 distinct imposed clouds (19 seeded entries) | M20/M21 |
| Map from a branch's E3 state to its supply | missing; partly built for M13 end states | §3 |
| Feedback stop | imported, a modelling choice | Hosokawa 2011, Hirano 2014, Sugimura 2023 |
| Disk storage and losses | assumption | §3.2 |
| f_frag; Dirichlet shares | fitted; assumed | §4.1 |
| Fragment floor, survivor birth dates | assumption | §4.1 |
| Lifetimes and time-averaged photon rates | imported | Schaerer 2002, Tables 4 and 5 |
| Spectral shape and its normalization to the LW rate | assumption | §4.2 |
| Constant emission over the lifetime | approximation | §4.2 |
| Escape fraction; LW and sub-LW propagation | assumption; to be chosen | §4.3 |
| Missing emissivity history | sensitivity, assumed shapes | §4.4 |
| LW chemistry | result (reduced model), shielding assumed | M12 |
| Ionizing radiation, photoheating, metals, Pop II | outside the first implementation | §0.2 |

## 7. Fit with the other drafts

This round the design note owns every shared definition. I checked this note against its draft 6 at 6db0fb6 (the Shared definitions section, identical to dddcd25's, and the sections it cites) and against plan draft 8 at 3ccd674. This note asks neither to change.

- **Count design note, draft 6.** This note uses, by label: S-E1 to S-E3 for E1, E2 and E3 and the release and confirmation times (§2.1, §2.2); S-E4 for the seed (E4) and each birth (E5), which this note supplies (§2.1, §4.1); S-E5 for the six clocks and for naming each delay by its two ends (§2.1, §2.6); S-M1 to S-M6 for mergers, per endpoint (§2.4); S-B1 to S-B5 for first birth in an ancestry, site and star IDs, generations and multiplicity (§2.4, §4.1); S-R1, S-R2 and S-R5 for the starting cohort, hazard and ledger (§4.4); S-R3 and S-R4 for the site-event and birth rates (§2.4); S-R6 for losses (§2.4); and S-R7 for timing conditional on the field and for feedback scenarios solved forward again (§4.3, §4.4). S-F1 to S-F5 concern the 3D starting state, which rule-S does not use directly. It also uses the release test with LW at zero for regression and the irradiated test as a separate experiment (§2.2 there), the timing-uncertainty budget (§2.2), the first-event bounds (§3.3), the site-event rate as the first deliverable (its opening, with stars left out of it in §3.4) and atomic-cooling censoring (§5 item 8). Its §3.1 step 5 takes an imposed literature emissivity; rule-S's S2–S4 and §4.3 would be one source for it, for Peter's decision later.
- **3D plan, draft 8.** The run has no star formation, feedback or radiation, so it tests no rule-S step; it tests E1, its cooled label, E2 and inflow prediction, which feed link 1 and the 3D question of §1. It applies S-M, S-R1, S-R2 and S-R5 per endpoint in its §6.1.
- **Distinctions kept:** gas content is not inflow; cooling is not persistent collapse; the mass distribution at collapse is not the collapse probability at a mass; site events, individual births, first births in ancestries and stellar mass formed are separate outputs.

## 8. Open items

Dots' draft-3 findings (59711e6), with where each is answered:

1. Three delays: release to seed defined; confirmation to seed and envelope to seed shown as its parts, each checked against the M13, M17 and M20 records; test (c) restricted to envelope to seed; the chain labelled illustrative and not applied to every branch (§2.1, §2.6, §3.2).
2. Missing sources and feedback: the lower-bound claim withdrawn; a missing-emissivity history solved forward again, including a zero resolved field (§4.4); sub-LW propagation for H⁻ separate from the LW line horizon, or an imposed detachment rate (§4.3); imposed local intensity bypasses escape (§4.3); local UV for the growth stop separated from escaping UV (§4.2).
3. First births and completeness: first birth in an ancestry only follows the merger rule (S-B1); pending sites and stars keep IDs and are counted once; births after a merger are not a second generation; multiplicity and delays enter the birth rate through each site's clock (§2.4, §4.1); starting-cohort censoring with entrants, prior exclusions and missing emissivity separate; the 0.5 stop called a reporting convention; death-based censoring called a sensitivity with its two failure modes (§4.4).
4. Effective threshold: support, uncertainties, absent or multiple crossings, occupancy window, full-curve comparison, Hazlett's calibration data, unmeasured excluded populations and the plan's primary contrast (§1).
5. Physical inputs: rotational alternative excluded from M20 (§3.1); sink throughput as an input ledger with disk storage and a drain rule (§3.2); what a constant f_frag can and cannot vary with inflow (§4.1); small fragments, out-of-table masses and survivor birth dates (§4.1, §4.2); spectrum normalization and the constant emission box labelled an approximation (§4.2).

Draft 2's findings (40f62ef) are answered as draft 3 (196b1e7) recorded them.

Still open after this draft:

1. The link from release to the protostar's supply (§3.1 items 1–5) and the calculation that would answer it.
2. Which feedback stop to import.
3. The disk ledger's accretion and loss laws.
4. The spectral shape, escape fraction and the two propagation treatments.
5. Whether f_frag can be constant, and the fragment floor and birth-date assumptions.
6. The censoring value for where the reported count stops, and the missing-emissivity shapes.
7. The cost of running release copies to the domain end, and of S2 with feedback.
8. Any build is new milestone work for Peter's approval.

## Sources

Opened today (2026-12-17): M13 [dynamics.py](../../experiments/m13/dynamics.py), [diagnostics.py](../../experiments/m13/diagnostics.py) and [binding-results.json](../../experiments/m13/binding-results.json) (`filament_supply`); M14 [envelopes.json](../../experiments/m14/envelopes.json); M17 [compare-results.json](../../experiments/m17/compare-results.json); M20 [sweep-score.json](../../experiments/m20/sweep-score.json) (`base`); [M17](../m17-envelope-to-seed.md), [M20](../m20-sweep-map.md) and [M21](../m21-supply-clock.md) reports; [Schaerer 2002](https://arxiv.org/abs/astro-ph/0110697) Tables 3–5, read through text extraction of the arXiv full text; [Hosokawa, Yorke & Omukai 2010](https://arxiv.org/abs/1005.2827) (abstract).

Checked by Dots against primary sources (40f62ef): Hirano et al. 2014, Sugimura et al. 2023, Greif et al. 2012, Schaerer 2002 Tables 4 and 5, Hosokawa et al. 2010, Kulkarni et al. 2021, MEGATRON (Storck et al. 2025).

Taken from the repository's reports without reopening the papers: [literature check](../literature/first-stars-vs-halo-models.md) (Yoshida et al. 2003, O'Shea & Norman 2007, Skinner & Wise 2020, Chiou et al. 2019 and 2021, Lenoble et al. 2024, Hirano, Sakai & Umeda 2026, Bevins et al. 2022, HERA 2023, Venditti et al. 2026); M21 and its [precedents.json](../../experiments/m21/precedents.json) (Omukai & Nishi 1998, Yoshida et al. 2006 and 2008, Hosokawa et al. 2011, Prole et al. 2022, Kimura et al. 2021); the count design note drafts 4 to 6 (Barkana & Loeb 2004, Lake et al. 2021 and 2023, Li, Inayoshi & Qiu 2021, Gurian et al. 2026, Hazlett et al. 2025, Hirano et al. 2015); [M12](../m12-primordial-cooling.md), [M13](../m13-primordial-binding.md), [M14](../m14-primordial-protostar.md), [S02](../s02-hydrogen-burning.md), [S08](../s08-burning-onset.md), [stages](../../tabilet/stages.md); design note draft 6 (6db0fb6) and 3D plan draft 8 (3ccd674), read today; Dots' reviews 40f62ef, cc8afb7, bedc7ec, 4088524 and 59711e6.
