# Rule-S: a star-formation rule for the threshold-free count model

**Status: draft 2, 2026-12-17, matched to design note draft 4 (e6b6c6b); draft 1 was af3cc28. A note for Peter's reading: not a plan, not a milestone and not a result.** Nothing was computed for it. Rule-S is a proposed *assumption* that turns counted collapse sites into stars and UV light; under the [AGENTS.md](../../AGENTS.md) rule that cores, protostars and sustained hydrogen-burning stars stay distinct claims, every rule-S output is conditional on it. Building any part would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision.

It sits on top of two drafts: the count design note, draft 4 (`docs/drafts/threshold-free-count-model-design.md` at e6b6c6b on `claude/threshold-free-count-design`, revised after Dots' draft-3 review c595df6), and the STG-04 3D run plan, draft 5 (`docs/drafts/stg04-3d-minimal-run-plan.md` at cfe449f on `claude/stg04-3d-minimal`, review 27ee66f; draft 6 is in progress and was not read for this note). Where this note depends on those drafts, it says so (§5).

**Labels.** *Result* means a number this repository computed, with the report named. *Imported* means a published input the project would take as given. *Fitted* means a number rule-S would calibrate. *Assumption* means a choice rule-S makes that no calculation here supports. *Inference* means my reasoning, not a published or measured result. Literature claims come from the repository's own reports ([literature check](../literature/first-stars-vs-halo-models.md), [M21](../m21-supply-clock.md), the design note) unless a source is listed as opened today.

## Short answer

- **Why a star rule is needed at all.** Halo models count first stars by applying a critical halo mass for H₂ cooling to a halo population, and that threshold is a statistical quantity with real, unexplained spread. Our count model replaces the threshold with a collapse rule, but its first deliverable is a count of *sites* where gas reaches persistent collapse, not of stars. Nothing in this project has yet carried a site to a star: M14 left the core-to-protostar step unresolved and [S08](../s08-burning-onset.md) computed no burning onset. So counting stars and their UV light needs an explicit rule. Halo models need one too; they attach it to the threshold. Rule-S attaches it to the collapse event.
- **What rule-S is.** Five steps: a site event by M13's release test (S1); growth of the star from a seed on the computed gas supply until the supply ends or the star's own UV stops it (S2); a single fragmentation number calibrated from published 3D simulations (S3); UV output and lifetime from published metal-free stellar models (S4); and Lyman–Werner (LW) feedback of that UV on later collapse (S5).
- **Why it is favoured for an end-to-end result.** It adds no halo threshold at the star step; it reuses the collapse and supply physics this project already computed and tested; it leaves one number for the project to fit; and each step has its own test and a stated way to fail. Its end products are Pop III site and star counts per redshift and an LW background, to roughly z = 15.
- **Three corrections to the chat version.** (1) "One fitted number" is true only for numbers the project would fit; S2's feedback stop, S4's stellar models and S1's star probability are *imported or assumed*, not computed (§3). (2) S2 has a gap: no calculation here maps a site's state at collapse onto the protostellar supply that M20 measures (§2, S2). (3) The count to z = 15 will be incomplete, because M12–M13 have no atomic cooling and published simulations find Pop III moving into atomic-cooling haloes as LW light builds (§3.3).

## 1. Why a star rule is needed

### 1.1 Halo models and their known issues

Halo models place the first stars at about z = 25–30 in H₂-cooled minihaloes of 10⁵ to a few × 10⁶ M☉, delayed by baryon–dark matter streaming and LW light, and count them by applying a critical halo mass to a halo mass function ([literature check](../literature/first-stars-vs-halo-models.md)). Halo models do not assume spherical haloes: their thresholds come from 3D simulations of real-shaped haloes. Their issues, as the reviewed literature states them:

1. **The threshold has real spread, and the reported spreads are different statistics.** (a) Kulkarni, Visbal & Bryan 2021 fit a critical mass where cold dense gas occupation crosses a set fraction, P(cold | M, z, J_LW, v_bc); the 25–75% crossing spread is about 0.2–0.3 dex. (b) O'Shea & Norman 2007 report collapse masses of 1.5–7 × 10⁵ M☉, a factor of about 4.7, which they tie to assembly history; Dots' draft-4 3D review pointed out that this is a *sample range across redshifts*, not a fivefold spread at fixed redshift. (c) Skinner & Wise 2020 find the masses of haloes hosting stars at a given time span more than an order of magnitude, from merger heating, accretion and LW light. The fivefold figure is a spread in the halo mass needed for cooling, not in stellar mass.
2. **The spread is tied to how gas arrives, and that is disputed.** Yoshida et al. 2003 find fast accretion and mergers heat the gas and delay cooling; O'Shea & Norman 2007 find slowly assembled haloes cool at lower mass; Lenoble, Commerçon & Rosdahl 2024 find about 7 × 10⁵ M☉ with history and accretion rate playing a minor role. A single threshold cannot represent the first view; the disagreement is open.
3. **The threshold is calibrated together with the star rule.** Hazlett et al. 2025 ([§3.2.1](https://arxiv.org/html/2510.11629v1#S3.SS2.SSS1)) modify Kulkarni et al.'s fit (×2.25 at z = 20, slope reduced by 0.8) and add 0.4 dex scatter because the unmodified threshold with scatter gave too many low-mass Pop III haloes against the AEOS simulation. So in practice the threshold absorbs whatever the star rule and the simulation disagree on, and crossing a cooling criterion alone does not guarantee a star.
4. **Small boxes cannot give the large-scale counts.** Barkana & Loeb 2004 show that small periodic boxes undercount early haloes by up to an order of magnitude at z = 20, and streaming is coherent over a few comoving Mpc, so a 1 Mpc/h box sees one streaming value (3D plan draft 5, "Where this run fits"; Peter, 13:07 UTC). Extended Press–Schechter trees give the large scale, but *inference from the design note §1.1*: none of the tree tests read so far reach 10⁵–10⁶ M☉ at z = 20–30.
5. **Gas can collapse where a halo catalogue does not look.** Supersonically induced gas objects (SIGOs) form with little or no dark matter, and their gas can be dense and cold enough to form stars (Chiou et al. 2019, 2021); Lake et al. 2021 and 2023 give their abundance and simulated counts. A model that only scans haloes above a threshold misses them by construction.

Halo models answer *how stars form where haloes exist*. They do not answer *how many form at a given epoch* without a preset threshold calibrated per model.

### 1.2 Why our model still needs a star rule

The count design (draft 4) predicts a conditional **site-event rate**: pristine gas reservoirs per comoving volume and redshift interval that reach E3, persistent collapse, with no minimum halo mass for cooling. Peter's framing (16:52 UTC): gas may collapse in haloes, near them, or before a halo is bound, and the model "does not pre-assume such a threshold"; any threshold and its spread should come *out* of the model. The halo still partly controls where gas flows, but it is not the only reason stars form.

The design note itself says a site rate "cannot establish star counts without multiplicity and delay" (§3.4) and that LW feedback needs "a causal emissivity history" which "this project has not computed" (§3.1 step 5, §5.9). The project's own chain stops short of a star:

- **M13** gives persistent collapse in a one-zone model, up to n_H = 10⁴ cm⁻³ [result, [M13](../m13-primordial-binding.md)].
- **M14** left the physical M13-to-protostar transition unresolved [result, [stages](../../tabilet/stages.md)].
- **M17, M19, M20** start from imposed clouds at n_H = 10⁴ cm⁻³ and reach hydrostatic seeds of 0.0088–0.065 M☉, then a no-feedback supply onto a 10 AU sink [result, [M21](../m21-supply-clock.md)].
- **S08** computed no burning onset on any M20 history; S02's onset at 42.5 M☉ comes from one imposed quarter-rate track [result, [S08](../s08-burning-onset.md), [S02](../s02-hydrogen-burning.md)].

So the step from site to star, and from star to UV, must be an assumption for now. Rule-S makes that assumption explicit, small and testable, instead of folding it into a threshold.

## 2. Rule-S, step by step

Each step gives the rule, what it rests on, how it can be tested and what would falsify it.

### S1. Site: a star-forming site is an E3 event by release test

**Rule.** A branch becomes a star-forming site at its first E3 event, the first success of the release test (design note draft 4, §2.2): the gas meets M13's cold cuts (n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴), has negative gas-only energy and contracts continuously for an accumulated ∫dt/t_ff ≥ 0.25 *after the supply and every external force are switched off*. Cooling alone (E1) and retention under continued supply (E2) do not count.

**How M13 actually runs the release** [checked in the code today]. In [experiments/m13/dynamics.py](../../experiments/m13/dynamics.py) the external terms, a surface pressure and a harmonic host force −(inertia fraction)·M·ω²·R, are active only while `t < release_myr` (line 138), and supply only while `t < supply_stop_myr` (line 139). After release both forces are absent, not frozen. [experiments/m13/diagnostics.py](../../experiments/m13/diagnostics.py) (`_unforced`, line 63–64) accepts a row toward persistence only when `external_active` is false and supply is zero. The M13 report states the same rule ("After inflow and external forces are off …"). M13's release is a matched intervention inside one integration, not a copy of a saved state.

**The design note now matches.** Draft 3 froze the host potential at release, which leaves its force −∇Φ acting; Dots' draft-3 review (finding 1, c595df6) flagged this. Draft 4 (§2.2) switches off the host force, external pressure, mass supply with the momentum and energy it carries, and any imposed support such as a streaming effective pressure. It keeps the gas state at release, including its internal motions, and its own gravity, cooling and chemistry. The frozen host profile is stored for bookkeeping only, and a release that keeps the host force is a separately labelled control (static confining host), never E3. The one difference in form: M13 releases inside one integration, while draft 4 integrates a copy of the branch's state from each candidate time. The physics after release is the same. S1 uses draft 4's test unchanged, including its first-event rules: candidates from the first E2 sample on a fixed grid (proposed 0.05 Myr), scanning stopped at the first success, the event timed at the release time of the earliest success, a success after an earlier censored candidate treated as an upper bound, and persistence to a later endpoint kept as a separate sensitivity.

**Assumption added by rule-S.** Each E3 site forms at least one star, with probability p_star, after a delay t_d. The default proposal is p_star = 1 and t_d from S2's growth clock. *This is an assumption*: no calculation here shows that an E3 core makes a star (M14), and E3 sits at n_H ≤ 10⁴ cm⁻³, many orders of magnitude below a protostar.

**Test.** (a) Keep M13's controls as regression tests: confinement controls must still fail after release, and the focused-supply case must still pass (it crossed the persistence criterion at about 4.92 Myr after cutoff). (b) Compare S1's site masses and timing with the hosts of Pop III stars in star-resolving simulations, using their own star-formation criterion and matched cuts (Hazlett et al. 2025 for AEOS and Renaissance; Kulkarni et al. 2021 for occupation, with their thermal and density cuts reproduced first, as design note §3.3 requires).
**Falsified if** a substantial fraction of gas that passes a matched release-style criterion in such simulations forms no star within the bin, or stars form in gas that fails it; then p_star ≠ 1 must be fitted, adding a second number. *Inference:* the planned 3D run cannot test S1, because it has no star formation and defers E3 (3D plan draft 5, scope; design note §4).

### S2. Mass: growth from a seed on the computed supply, until supply ends or UV stops it

**Rule.** The star grows from a seed by taking in the gas supply after collapse. Growth stops at whichever comes first: the supply ends, or the star's own UV radiation halts accretion, a criterion depending on stellar mass and accretion rate.

**What it rests on.**
- **Seed** [result, M20/M21]: 18 distinct seeds of 0.0088–0.065 M☉, close in scale to the 5 × 10⁻³ M☉ core of Omukai & Nishi 1998 and the roughly 0.01 M☉ protostar of Yoshida et al. 2008. M21 records whether each was the first uninterrupted confirmation as unverified (its C1b). S2 uses the seed as a starting scale; how much it affects final mass is untested.
- **Supply** [result, no feedback]: supply ends 18.6 kyr (`n1e5`) to 4.75 Myr (`warmer_incoming_gas`) after sink creation; mean rates over the first 100 M☉ gained through the 10 AU sink, 0.093–10.4 M☉/yr; sink mass after 1,000 yr, 95–36,308 M☉. M21's own *inference* puts these means about 10 to 1,100 times an extrapolation of Omukai & Nishi's core-rate estimate, and 9 to 1,000 times Yoshida et al. 2006's 0.001–0.01 M☉/yr. These are one sink, no disk, no feedback, uniform starting clouds, and the 10-year masses are unconverged at 3 of 4 checked points.
- **Feedback stop** [imported]: in Hosokawa et al. 2011, UV evaporates the disk at 43 M☉ about 0.1 Myr after the protostar forms; Hirano et al. 2014 stop growth once the rate falls below 10⁻⁴ M☉/yr; Sugimura et al. 2023 follow growth for about 10⁵ yr until feedback suppresses it. Each uses its own criterion.

**Gap that rule-S must close.** E3 is defined at n_H ≤ 10⁴ cm⁻³ on the branch's own supply (design note Rule A). M20's supply is measured at a 10 AU sink inside an *imposed* cloud. No calculation maps the branch's state at E3 onto an M20-type cloud, and M20 runs cost too much per history (11 runs budgeted at about 143 single-core hours). Three options, none tested:
- **S2a, lookup on the M20 grid:** interpolate the supply history from the 19 seeded grid entries by cloud mass, density, temperature, infall speed and host. Coverage is one chosen grid, a descriptive contrast, not a sensitivity map (M21's own words).
- **S2b, imported scaling:** Hirano et al. 2015's stellar mass against cloud-scale infall rate. Dots' count-design review restricted that scaling to the H₂ branch, and it already includes their feedback, so S2b replaces S2's growth step rather than feeding it.
- **S2c, a reduced protostellar supply:** a new one-zone or self-similar accretion closure driven by Rule A's state at E3. This would be new physics with its own validation.

**Assumption.** Supply that reaches the 10 AU scale reaches the star or its disk; Kimura et al. 2021 find early accretion onto the star an order of magnitude below the supply onto the disk, so S2 likely overstates early rates [inference from M21's discussion].

**Test.** (a) With feedback switched off, S2a must reproduce M21's sink masses at the grid points it interpolates between (a known-answer test), and a held-out grid entry. (b) With feedback on, compare the final-mass against infall-rate relation with Hirano et al. 2014 and 2015 at matched surfaces.
**Falsified if** S2's masses at matched infall rates fall outside the published spread, or show no correlation with infall rate where Hirano et al. 2014 find that rates "largely determine the final stellar masses". Either result means the supply map or the stop criterion is wrong, not that the star rule is untestable.

### S3. Fragmentation: the one fitted number

**Rule.** A disk may split the mass into several stars. Rule-S fits a single fragmentation parameter f_frag from published 3D simulations, since a 1D model cannot compute it.

**Define what it does, to avoid counting feedback twice.** Sugimura et al. 2023 find that the total stellar mass "increases with the cloud-scale accretion rate", is "consistent with our previous single-star formation simulations", and that "individual masses are lower due to mass sharing". So f_frag should *split* S2's total among N stars, leaving the total set by S2's supply and feedback, rather than reduce the total. Greif et al. 2012 find that about half the secondary protostars migrate inward and merge and "only every third protostar survives"; Prole et al. 2022 find more sinks starve the most massive one while the total stays the same with resolution [all quoted in M21].

**Test.** Fit f_frag on one set of published simulations and score on another held-out set (for example fit on Sugimura et al. 2023, score multiplicity and the largest-star fraction on Greif et al. 2012 or Hirano, Sakai & Umeda 2026), freezing the comparison rule first, as AGENTS.md requires.
**Falsified if** multiplicity varies with inflow more than a constant allows. Hirano, Sakai & Umeda 2026 already report halo-to-halo scatter large enough to reject a single universal Pop III IMF per halo, so a constant f_frag may fail; the fallback is f_frag as a function of S2's accretion rate, which adds fitted numbers and must be stated.

### S4. UV output and lifetime: published metal-free stellar models

**Rule.** Each star's ionizing and LW photon rates and lifetime come from published zero-metallicity stellar models, by mass.

**What it rests on** [imported, opened today]: Schaerer 2002 ([arXiv](https://arxiv.org/abs/astro-ph/0110697)) uses Geneva tracks from 1 to 500 M☉ without mass loss (and 80–1,000 M☉ with strong mass loss) and tabulates zero-age main-sequence luminosity, effective temperature and photon rates Q(H), Q(He⁰), Q(He⁺) and Q(LW) per mass (Table 3). I did not confirm a lifetime table in the part I read; lifetimes may need another source.

**Assumption.** Zero-age main-sequence values apply from the star's birth. That ignores the accreting phase: Hosokawa, Yorke & Omukai 2010 ([arXiv](https://arxiv.org/pdf/1005.2827.pdf), opened today; mostly not primordial) find accreting protostars swell to 30–400 R☉ with "low effective temperature and low UV luminosity", and above "several 10⁻³ M☉ yr⁻¹ the protostar never contracts to the ZAMS". M20's no-feedback rates are far above that, though that paper's statement is mostly about non-primordial disk accretion. STG-05's tentative direction already names this delay ([stages](../../tabilet/stages.md)). The project's own tracks cannot replace the tables yet: S06 validated the MESA setup only partly at the quarter rate, and S08 stopped at 3.95 M☉ [results].

**Test.** (a) Compare the tables with S-lane MESA output where both exist (S02's quarter-rate track). (b) Size the accreting-phase delay against the redshift bin, about 13 Myr for Δz = 1 at z = 20 (design note §2.6 estimate); Hosokawa et al. 2011 end growth at about 0.1 Myr.
**Falsified if** the delay or the low-UV phase is comparable to the bin or to the stellar lifetime for the masses S2 predicts, or if rates near 10 M☉/yr keep stars bloated for their whole growth; then S4 needs accreting-star emission, which the project does not have.

### S5. Feedback: LW light from these stars delays later collapse

**Rule.** Sum S4's LW output over S2–S3's stars with their birth times and lifetimes into J_LW(z), iterate it to self-consistency, and feed it back into Rule A's collapse calculation through M12's H₂ photodissociation and H⁻ photodetachment terms (design note §3.1 step 5 and §2.4 item 3).

**What it rests on** [result, [M12](../m12-primordial-cooling.md)]. M12 implements H₂ loss at k_LW f_sh x_H₂ with a declared shielding length. In a matched pair, an unshielded LW rate of 3 × 10⁻¹³ s⁻¹ removes the thermal pass, and assumed 1 or 30 pc shielding columns recover it; M12 says those lengths bracket an assumption, not a critical field. M13 runs with LW off.

**Test.** (a) With an imposed J_LW, Rule A's occupation crossing must move with J_LW the way Kulkarni et al. 2021 find (critical mass steepening up to (1+z)^−5.7), after their cuts are reproduced. (b) The J_LW iteration must converge and be insensitive to time step.
**Falsified if** Rule A's shift with J_LW disagrees with simulations beyond their scatter, which would point at M12's shielding closure. Streaming must enter once only (design note §1.2).

**Out of S5's scope.** Ionizing photoheating, X-rays, supernovae and metal enrichment. These belong to STG-05. Enriched branches leave the risk set (design note §3.2), so enrichment must at least be tracked as a censoring flag; rule-S does not compute it.

## 3. Why rule-S is favoured for an end-to-end, measurable result

### 3.1 Against the alternatives

| Star rule | Halo threshold at star step? | What it reuses from this project | Numbers we fit | Main weakness |
|---|---|---|---|---|
| Halo threshold plus fixed efficiency (stellar mass ∝ halo gas mass) | yes | none | efficiency, and in practice the threshold (Hazlett et al.) | reintroduces exactly what our model removes |
| One fixed stellar mass, or a sampled IMF, per site | no | sites (E3) only | IMF parameters | ignores supply; contradicts Hirano et al. 2014's rate dependence |
| Hirano et al. 2015 mass from infall rate (S2b alone) | no | site state, if mapped | none | H₂ branch only; mass, not an emission history |
| **Rule-S** | **no** | E3 sites, Rule A supply, M20 supply side, M12 LW terms | **f_frag** | S2's supply map is missing; S4 ignores accreting phase |

Rule-S is favoured for four reasons:

1. **No threshold enters anywhere.** The site comes from inflow and cooling (S1), the mass from the supply (S2), and feedback acts through chemistry (S5). Any effective threshold, with its spread and redshift dependence, is an *output* that can be compared with Kulkarni et al. and Hazlett et al.
2. **It reuses tested physics.** M12–M13's cooling and release test, M20's measured supply side and M21's audited numbers are already built and checked within their reduced-model scope.
3. **It has one number for us to fit,** with an honest caveat: the feedback stop (S2), the stellar tables (S4) and the star probability (S1) are imported or assumed. They are published or explicit, not tuned to make the counts agree, and each can be swapped for a better input without refitting the others.
4. **Each step fails separately.** §2 gives a test and a falsifier per step, so a wrong count can be traced to a step instead of being absorbed by one tuned threshold.

### 3.2 What it produces

Per redshift interval and region (δ_L, v_bc): the site-event rate (design note §3.1), stars per site and their masses, the Pop III star formation rate density, J_LW(z), and the ionizing photon production rate before escape. All are conditional on rule-S.

### 3.3 Where it reaches, and what it can be checked against

- **Redshift reach.** M12–M13 have no atomic cooling, so such branches are censored (design note §5.8). MEGATRON (Storck et al. 2025) finds that as LW builds, Pop III formation moves to 10⁷–10⁸ M☉ atomic-cooling haloes by z ≈ 20, and most Pop III stars by number form there. So a count "to z ≈ 15" is incomplete. Rule-S must report the censored fraction per interval and stop the claimed count where censoring dominates; *inference:* that may be well above z = 15.
- **Against simulations** (the strongest checks): Pop III counts and host masses in AEOS and Renaissance through Hazlett et al. 2025, MEGATRON, and Kulkarni et al.'s occupation, each with matched definitions.
- **Against observations** (weak at these redshifts): EDGES' 78 MHz trough is rejected by SARAS 3 at 95.3% confidence; Bevins et al. 2022 turn SARAS 3 into weak limits near z = 20; HERA's heating limit applies at z = 10.4; JWST has no confirmed Pop III star (Venditti et al. 2026). *Inference:* these constrain averaged quantities that halo models with tuned efficiency already fit, so they test rule-S weakly; spatial patterns tied to streaming may test it better (literature check, item 5).
- **Galaxies at z ≈ 3** need metals, Pop II, atomic cooling and reionization: a full galaxy model, out of reach for rule-S.

## 4. What is assumption and what is result

| Element | Status | Source |
|---|---|---|
| E3 definition and release test | result (reduced model); the test for tree branches is a design, not yet built | M13; design note draft 4 §2.2 |
| p_star = 1, delay from S2 | assumption | this note |
| Seed scale 0.0088–0.065 M☉ | result, first-confirmation unverified | M20/M21 |
| Supply rates and ends, no feedback | result for 19 imposed clouds | M20/M21 |
| Map from E3 state to protostellar supply | missing | this note, S2a–S2c |
| Feedback stop criterion | imported | Hosokawa et al. 2011, Hirano et al. 2014, Sugimura et al. 2023 |
| f_frag | fitted | Greif 2012, Prole 2022, Sugimura 2023, Hirano 2026 |
| UV rates by mass | imported, ZAMS | Schaerer 2002 |
| Lifetimes | imported, source not yet confirmed | to check |
| LW chemistry | result (reduced model), shielding assumed | M12 |
| Ionizing, X-ray, metal feedback | outside rule-S | STG-05 |

## 5. Fit with the existing drafts

- **Count design note, draft 4.** No conflict. Its release test (§2.2) is the one S1 uses, and its pre-cooling initial states (§2.3) give every branch, including those that never cool, a state before E1, which S1's occupation and hazard comparisons need. Rule-S would need three additions there, for a later draft: (1) §3.4 "From sites to stars" would become a second deliverable defined by rule-S, while the first deliverable stays the site rate. (2) §3.1 step 5's causal emissivity history would come from rule-S S2–S4 instead of an unspecified literature input. (3) §5.9 and §5.11 would name rule-S's imported inputs and its cost. Draft 4 holds LW at its release-time value during an irradiated release and at zero for the M13 regression; S5 follows that. Nothing in rule-S changes the event ladder, the mass ledger, the initialization, the denominators or the narrowed novelty claim.
- **3D plan, draft 5.** No change. The run has no star formation, no feedback and no LW light, and it tests E1, E2 and inflow prediction only; it tests no rule-S step. The split stays: the 3D run for cooling, retention and inflow prediction, the M13 release test for persistent collapse.
- **The three distinctions Dots asked for still hold:** gas content is not inflow (S2 uses supply, not a gas fraction); cooling is not persistent collapse (S1 uses E3, not E1); and the mass distribution at collapse is not collapse probability at a mass (S1's comparison uses occupation over all hosts and hazard over the risk set).
- **Novelty stays narrow.** Li, Inayoshi & Qiu 2021 already couple EPS trees to one-zone gas collapse; Gurian et al. 2026 chain one-zone models from halo to protostar; Hazlett et al. 2025 calibrate a threshold model with a star rule; Hirano et al. 2015 and Hirano, Sakai & Umeda 2026 already map inflow onto stellar mass. What rule-S would add is attaching a star rule to threshold-free, release-tested sites. That is a statement about the sample reviewed, not a priority claim.

## 6. Open items

1. Release definition: resolved in design note draft 4 (§2.2); kept here only as a dependency.
2. The map from a site's state at E3 to the protostellar supply (S2a, S2b or S2c), and its validation.
3. Which feedback stop criterion to import, since the three published ones differ.
4. A lifetime source for metal-free stars, and the accreting-phase UV delay.
5. Whether f_frag can be a constant, given Hirano, Sakai & Umeda 2026.
6. The atomic-cooling censoring fraction, and the redshift where the count stops.
7. Cost per history of S2 with feedback, unmeasured.
8. Any build is new milestone work for Peter's approval.

## Sources

Opened today (2026-12-17): [M13 dynamics.py](../../experiments/m13/dynamics.py) and [diagnostics.py](../../experiments/m13/diagnostics.py); [Schaerer 2002](https://arxiv.org/abs/astro-ph/0110697) (abstract and full text up to Table 3, via [ar5iv](https://ar5iv.arxiv.org/html/astro-ph/0110697)); [Hosokawa, Yorke & Omukai 2010](https://arxiv.org/pdf/1005.2827.pdf) (abstract; author line inferred from the text).

Taken from the repository's reports without reopening the papers: [literature check](../literature/first-stars-vs-halo-models.md) (Yoshida et al. 2003, O'Shea & Norman 2007, Skinner & Wise 2020, Chiou et al. 2019 and 2021, Lenoble et al. 2024, Storck et al. 2025, Hirano, Sakai & Umeda 2026, Singh et al. 2022, Bevins et al. 2022, HERA 2023, Venditti et al. 2026); [M21](../m21-supply-clock.md) and its [precedents.json](../../experiments/m21/precedents.json) (Omukai & Nishi 1998, Yoshida et al. 2006 and 2008, Hosokawa et al. 2011, Hirano et al. 2014, Greif et al. 2012, Prole et al. 2022, Sugimura et al. 2023, Kimura et al. 2021); the count design note draft 4 (Barkana & Loeb 2004, Kulkarni, Visbal & Bryan 2021, Lake et al. 2021 and 2023, Li, Inayoshi & Qiu 2021, Gurian et al. 2026, Hazlett et al. 2025, Hirano et al. 2015); [M12](../m12-primordial-cooling.md), [M13](../m13-primordial-binding.md), [S02](../s02-hydrogen-burning.md), [S08](../s08-burning-onset.md), [stages](../../tabilet/stages.md); Dots' reviews c595df6 and 27ee66f.
