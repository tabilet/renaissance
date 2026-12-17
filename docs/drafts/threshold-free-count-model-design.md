# Design note: a first-star count model with no preset halo threshold

**Status: design note, 2026-12-17, for Peter's reading. Not a plan, not a milestone and not a result.** Nothing here was computed: no model ran for this note. Building any part of it would be new work under the requested-change procedure in [milestone.md](../../tabilet/memory-bank/milestone.md), for Peter's decision. Literature claims come from papers opened on 2026-12-17, mostly abstracts and the sections named; anything marked *inference* is mine and not a published or measured result.

**Aim (Peter, 2026-12-17).** Halo models count the first stars by applying one threshold halo mass for H₂ cooling to a halo mass function. Peter's model "does not pre-assume such a threshold" (13:16 UTC): whether and when gas collapses follows from inflow and cooling, and the model should say how many first stars form at each epoch, so it "covers both cosmological models but also reliably on star formation scales" (13:24 UTC).

**Short answer.** Published theory supplies most of the large-scale pieces: halo mass accretion histories from extended Press–Schechter (EPS) merger trees, and streaming as three separate effects (fewer haloes, less gas per halo, harder cooling). What no paper I read supplies is the step Peter's model rests on: a collapse rule that takes a *gas* inflow history and returns whether and when the gas cools, with no threshold mass. Every semi-analytic first-star model I found applies a fitted critical mass instead, sometimes with an added random scatter. This project's M12–M13 one-zone physics is the natural base for that rule, but it needs a time-dependent supply, a growing host, Lyman–Werner (LW) light and a faster run time. The link would be a Monte Carlo over merger-tree branches in regions of given density and streaming. The 3D run can check two things: that the rule, fed a host's measured inflow, predicts when that host's gas cools, and that gas inflow is not simply dark matter inflow times the baryon fraction.

## 1. Large scale: what existing theory provides

The large-scale layer has to say, for a region of given large-scale density and streaming speed, how often each inflow history occurs at each redshift. Published work gives this for dark matter halo mass, and only indirectly for gas.

### 1.1 Dark matter accretion histories

- **EPS conditional mass functions and merger rates.** [Lacey & Cole 1993](https://ui.adsabs.harvard.edu/abs/1993MNRAS.262..627L/abstract) extend Press–Schechter to merger rates, conditional mass functions and formation times. In [paper II](https://arxiv.org/abs/astro-ph/9402069) the mass function fits N-body haloes to typically under 30% over a 1,000-fold mass range, and merger rates and formation times also agree. This is the basis of every Monte Carlo tree below.
- **Mean history, analytic.** [Neistein, van den Bosch & Dekel 2006](https://ar5iv.labs.arxiv.org/html/astro-ph/0605045) give an ordinary differential equation for the *mean* main-progenitor mass in the EPS variable ω = δ_c/D(z), dM/dω = −√(2/π) M / √(S(M/q) − S(M)), with q = 2.2 fitted to Monte Carlo trees; it gives no scatter. [Correa et al. 2015](https://www.arxiv.org/abs/1409.5228v2) derive M(z) = M₀(1+z)^{a f(M₀)} e^{−f(M₀) z} from EPS and linear growth, exponential in redshift at high z, with f set only by the power spectrum. Both give a typical history, not a distribution.
- **Distributions of histories, by Monte Carlo trees.** [Parkinson, Cole & Helly 2008](https://arxiv.org/abs/0708.1382v3) modify the Cole et al. 2000 EPS algorithm and calibrate it to the Millennium simulation's conditional mass functions. [Jiang & van den Bosch 2014](https://ar5iv.arxiv.org/html/1311.5225) compare EPS tree algorithms with N-body trees: Parkinson et al. match the median accretion history and its scatter best, and spherical-collapse EPS trees assemble haloes too late. Their tests cover host masses of about 10¹¹ to 10¹⁵ h⁻¹ M☉ at low redshift, and the N-body benchmarks themselves differ by 0.1–0.2 dex.
- **Large-scale environment.** [Barkana & Loeb 2004](https://arxiv.org/abs/astro-ph/0310338) show that region-to-region variation in halo abundance at high redshift is large and that small periodic boxes underestimate counts by up to an order of magnitude at z = 20. [Fialkov et al. 2012](https://arxiv.org/pdf/1110.2111) compute halo abundance in 3 Mpc patches with a hybrid of Sheth–Tormen and EPS, which is the patch-based structure this design reuses.

*Inference:* none of the tree tests I read reach 10⁵–10⁶ M☉ haloes at z = 20–30, so how well EPS trees describe minihalo accretion histories there is not established by these sources.

### 1.2 How streaming enters

- **Three separate effects.** [Fialkov et al. 2012](https://arxiv.org/pdf/1110.2111): streaming suppresses halo abundance, suppresses the gas in each halo, and raises the minimum cooling mass. The streaming speed in each 3 Mpc patch follows a Maxwell–Boltzmann distribution with σ ≈ 30 km/s at recombination, falling as (1+z). Their cooling threshold is a circular velocity V_cool² = V_cool,0² + (α v_bc)², with V_cool,0 = 3.7 km/s and α = 4.0 fitted to seven simulated haloes. They find 68% of star formation at z = 20 in 35% of the volume.
- **Gas fraction.** [Naoz, Yoshida & Gnedin 2013](https://arxiv.org/pdf/1207.5515) measure the gas fraction of haloes with streaming and fit f_g = f_b,0 [1 + (2^γ − 1)(M_c/M)^β]^(−1/γ). At z ≈ 15 the characteristic mass M_c rises from about 1.7 × 10⁴ M☉ with no streaming to 7 × 10⁴ at 1σ and about 3 × 10⁶ M☉ at 3.4σ, and linear-theory filtering with streaming matches it. This is a gas *content* at a given time, not a gas inflow rate.
- **Critical mass with streaming and LW.** [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169) define the critical mass as the halo mass at which half the haloes hold gas with T < 0.5 T_vir and n > 100 cm⁻³, and fit it in z, J_LW and v_bc. The spread between the masses where 25% and 75% of haloes have such gas is about 0.2–0.3 dex.

### 1.3 Semi-analytic first-star models

- **Feathers et al. 2023** ([arXiv 2306.07371](https://arxiv.org/pdf/2306.07371)): Lacey–Cole EPS trees, Kulkarni et al.'s critical mass with LW and streaming, plus a log-normal scatter of 0.15 dex added by hand; smooth-growth models underestimate Pop III formation under strong LW feedback.
- **Mebane, Mirocha & Furlanetto 2018** ([arXiv 1710.02528](https://ar5iv.arxiv.org/html/1710.02528)): no trees; mean histories by abundance matching, with a Tegmark et al. H₂ criterion and then an LW-dependent minimum mass, and J_LW computed self-consistently.
- **A-SLOTH** ([Hartwig et al. 2022](https://export.arxiv.org/abs/2206.00223)): public code on EPS or N-body trees, calibrated to six observables.
- **Visbal et al. 2020** ([arXiv 2001.11118](https://arxiv.org/abs/2001.11118)): N-body trees with 3D LW, ionization and metal fields.
- **Zeus21 with Pop III** ([arXiv 2407.18294](https://arxiv.org/abs/2407.18294v2)): a fully analytic effective model of the 21-cm signal with LW and streaming suppression and the velocity acoustic oscillations, about 10% from simulations and at least 1,000 times faster.
- **Nebrin, Giri & Mellema 2023** ([arXiv 2303.08024](https://arxiv.org/pdf/2303.08024)): a critical mass from first principles, set where the cooling time is below η free-fall times, with η between 1 and about 36 standing in for how much time a halo has to cool. Merger heating enters only through that range, not through each halo's accretion.

**What is missing.** Every model above decides collapse with a critical mass or a critical temperature, fitted to simulations or set by a cooling-time ratio, and treats halo-to-halo spread as fixed or random. None takes a halo's gas inflow history and returns its collapse time. That collapse rule is what Peter's model adds.

## 2. Small scale: a collapse rule from the 1D physics

**What the rule does.** Given a gas inflow history (gas mass rate, its temperature, speed and H₂ and electron fractions over time), a host potential that grows with time, the LW intensity J_LW(t) and the streaming speed, it returns either a collapse time or "no collapse by z_end", plus the state handed on. "Collapse" needs a stated definition. M13's cold, bound and persistent core (n_H ≥ 100 cm⁻³, T ≤ 500 K, x_H₂ ≥ 10⁻⁴, held for 0.25 local free-fall times) is close to Kulkarni et al.'s cold dense gas (T < 0.5 T_vir, n > 100 cm⁻³), so the two can be compared directly.

**Which project physics to use.** M17–M20 start from a uniform cloud already at n_H = 10⁴ cm⁻³ and infalling, and their runs are long: M19 and M20 ran against a 48-hour wall limit, and M20's plan budgeted about 143 single-core hours for 11 runs. They cannot be run per history, and they start after the decision the count needs. M12 cooling and M13 binding, a one-zone sphere with cooling, chemistry, self-gravity, a host term and a supply term on the cosmic clock, cover exactly the stage from diffuse gas to a cold bound core at n_H ≤ 10⁴ cm⁻³. That stage sets the timing. *Inference:* the local free-fall time at 10⁴ cm⁻³ is about 0.45 Myr, against about 100 Myr of cosmic time at z = 25, and M20's supply histories end within 18.6 kyr to 4.75 Myr of sink creation. So for counting, the time spent after M13's endpoint changes the collapse time by at most a few percent, and M17–M20 matter for what forms, not when.

**Two rules, one checking the other.**

- **Rule A, the one-zone integration.** M13's sphere, driven by the history. It is the reference.
- **Rule B, a timescale surrogate.** Collapse when the H₂ cooling time stays shorter than both the heating time from accretion and a multiple of the free-fall time, each computed from the history. This is Nebrin et al.'s criterion with η replaced by the history's own heating, and it is fast enough for millions of tree branches. It is accepted only where it matches Rule A on a frozen test set.

**What the current code would need** (from [experiments/m13/dynamics.py](../../experiments/m13/dynamics.py) and the M12 network):

1. **A time-dependent supply.** M13 takes one constant rate with a stop time. It would need a tabulated gas rate and incoming temperature, speed, x_H₂ and x_e over time.
2. **A growing host.** M13's host is a fixed harmonic well. It would need an NFW potential whose mass and concentration follow the branch's history; M19 already has a static NFW in the Lagrangian code. Accretion heating then comes from the work done on incoming gas, which M13's closure already books when gas enters at a given speed.
3. **LW light.** M13 runs with photodissociation and H⁻ detachment off. M12's network has both, so J_LW(t) and a shielding choice would be passed through.
4. **Streaming.** A spherical one-zone model cannot hold a gas–dark matter offset. Streaming would enter as imposed terms: a lower gas supply (Naoz et al. 2013), an effective extra support of order v_bc², and an offset that weakens the host's pull on the gas. These are imposed choices, and the 3D run is where one of them is checked (§3).
5. **The domain.** M12–M13 are valid from about 10 to 4,000 K and n_H ≤ 10⁴ cm⁻³, with no atomic cooling. A branch whose gas would exceed 4,000 K, as in atomic-cooling haloes, leaves the domain. It must be reported as censored, not as no collapse.
6. **Speed and checks.** M13 uses SciPy's solve_ivp. Its run time per history has not been measured. A known-answer test would require the new supply path, set to M13's constant cases, to reproduce M13's recorded results.

The handoff to the fine scale already exists for five cases: M13's end states feed M20 through [experiments/m14/envelopes.json](../../experiments/m14/envelopes.json). For counting, that handoff is optional; for what each site forms it would need an emulator over M20-type runs, which is not designed here.

## 3. The link: counts over cosmic time, and what the 3D run must check

**How the pieces combine.** For each region of a few comoving Mpc, with large-scale overdensity δ_L and one streaming speed v_bc:

1. Draw merger trees for the region's haloes at a late redshift, conditioned on δ_L, with a mass floor well below any mass where collapse occurs. The floor is a resolution limit, and the results must be shown not to depend on it.
2. For each branch, turn the dark matter history into a gas inflow history: the gas rate as f_g(M, z, v_bc) times the dark matter rate, the incoming gas at about the virial speed, and its chemistry from the background.
3. Apply the collapse rule to each branch. The first collapse in a branch's history marks one first-star site; later collapses there are not "first" and are left out.
4. Count sites per redshift interval, then average over δ_L (Gaussian) and v_bc (Maxwell–Boltzmann). As Fialkov et al. do, treat the two fields as independent, which they report changes results by up to about 4% at z = 60.
5. Compute J_LW(z) from the sites so far and iterate until it is self-consistent, as Mebane et al. and Feathers et al. do. This needs an LW output per site. Since S08 computed no burning onset, it would be an imposed literature input, for example a stellar mass from Hirano et al. 2015's relation M ≈ 264 M☉ (Ṁ_vir / 10⁻³ M☉/yr)^0.7.

**What it would output.** The number density of first-star sites against redshift, its region-to-region spread with streaming, and, as a by-product, the halo mass at collapse. That last one gives the model's own "effective threshold" and its spread, which can be compared with Kulkarni et al.'s critical mass and 0.2–0.3 dex spread, and with the factor of 5 or more in [the literature check](../literature/first-stars-vs-halo-models.md). If the spread comes out of the histories rather than being added, that is the advantage Peter is after. It is a site count, not a star count: how many stars each site forms is a separate question (M11; Hirano, Sakai & Umeda 2026 find large halo-to-halo differences).

**What the minimal 3D run would need to check** (plan draft 3, `docs/drafts/stg04-3d-minimal-run-plan.md` on branch `claude/stg04-3d-minimal`, under Dots' review):

- **V1, the rule against real collapse.** For each tracked host, feed its measured gas inflow history (shell fluxes at full dumps, tracer density and temperature between them) and its dark matter mass history into the rule, and compare the predicted collapse time with the dump where its gas first cools. This needs the rule frozen before any main-run dump is opened, as the repo's rules require, and built on the T2 development run only. The dump spacing (full dumps at z = 22 to 15, tracer dumps about every 4.5 Myr) sets the timing precision.
- **V2, gas inflow against dark matter inflow.** Step 2 above assumes gas follows dark matter scaled by a gas fraction. The plan's η = Ṁ_gas / ((Ω_b/Ω_c) Ṁ_DM) measures exactly that. If η varies a lot at fixed halo mass and accretion rate, the large-scale layer needs a distribution of η, which no paper I read gives.
- **V3, inflow beyond halo properties.** This is the plan's primary contrast P1. If inflow adds nothing beyond halo mass and assembly, Rule B reduces to a halo-history rule, which would still remove the preset threshold but not show that gas flow matters.

*Inference on what the run cannot check:* one 1 Mpc/h box at one streaming speed (1σ) gives one point in v_bc; the plan's floor is 10 assessable hosts, so V1 would have few cases; and it has no LW light, so the J_LW dependence goes untested. A second streaming speed or a no-streaming control would be a separate run for Peter's decision.

## 4. Open problems and honest limits

1. **Gas inflow statistics are not published theory.** EPS gives dark matter histories; gas histories come from dark matter times a gas fraction measured as content, not inflow. That is an assumption the 3D run tests at one streaming speed only. *Inference:* the largest risk to the design.
2. **EPS trees at minihalo scales.** The tree tests I read cover 10¹¹–10¹⁵ h⁻¹ M☉ at low redshift. Their accuracy for 10⁵–10⁶ M☉ at z = 20–30 needs its own check, for example against published N-body trees.
3. **Streaming in a 1D rule.** Spherical physics cannot represent the gas–dark matter offset, so streaming enters through imposed terms. The rule is only as good as those terms, and the 3D run checks them at one speed.
4. **Collapse without a halo.** Gas objects formed by streaming (SIGOs) can cool and collapse outside haloes ([Lake et al. 2023](https://arxiv.org/abs/2208.05987v1)), but I found no published abundance for them. A tree-based layer cannot count them; they would need a separate statistic, which is not designed here.
5. **No atomic cooling.** M12–M13 stop at 4,000 K. Branches that reach atomic-cooling temperatures are censored, so the model covers the earliest minihalo era only. MEGATRON (in the literature check) moves most Pop III formation to atomic-cooling haloes by z ≈ 20 under LW light.
6. **LW feedback needs a star.** Self-consistent J_LW needs light per site, which this project has not computed (S08). Any value used would be an imposed literature input.
7. **The collapse definition.** Removing the halo threshold moves the choice into the collapse criterion (density, temperature, persistence). Results must be shown across M13's 0.25, 0.5 and 1 free-fall exposures, as M13 already does.
8. **It may find little.** Lenoble et al. 2024 find assembly history and accretion rate play a minor role. If so, the model's counts would track a halo model's, which is a valid result, not a failure of the design.
9. **Cost.** M13's run time per history is unmeasured, and Rule B is untested. Whether counts need millions of branches per region is unknown.
10. **Scope.** The repo's boundaries cover reduced physics calculations; an analytic counting layer is not a cosmological simulation. Any build is still new milestone work that needs Peter's approval.

## Sources

Opened 2026-12-17; abstracts and the sections named above. Papers cited only through the [literature check](../literature/first-stars-vs-halo-models.md) (O'Shea & Norman 2007, Yoshida et al. 2003, Skinner & Wise 2020, Lenoble et al. 2024, MEGATRON, Hirano, Sakai & Umeda 2026) were not reopened for this note.

- [Lacey & Cole 1993](https://ui.adsabs.harvard.edu/abs/1993MNRAS.262..627L/abstract) and [paper II](https://arxiv.org/abs/astro-ph/9402069), EPS merger rates and their N-body test
- [Barkana & Loeb 2004](https://arxiv.org/abs/astro-ph/0310338), large-scale fluctuations in early halo counts
- [Neistein, van den Bosch & Dekel 2006](https://ar5iv.labs.arxiv.org/html/astro-ph/0605045), mean main-progenitor history
- [Parkinson, Cole & Helly 2008](https://arxiv.org/abs/0708.1382v3), merger tree algorithm
- [Fialkov et al. 2012](https://arxiv.org/pdf/1110.2111), semi-analytic first stars with streaming
- [Naoz, Yoshida & Gnedin 2013](https://arxiv.org/pdf/1207.5515), gas fraction with streaming
- [Jiang & van den Bosch 2014](https://ar5iv.arxiv.org/html/1311.5225), tests of merger tree algorithms
- [Correa et al. 2015](https://www.arxiv.org/abs/1409.5228v2), analytic accretion history
- [Hirano et al. 2015](https://ar5iv.labs.arxiv.org/html/1501.01630), 1,540 clouds, stellar mass against infall rate
- [Mebane, Mirocha & Furlanetto 2018](https://ar5iv.arxiv.org/html/1710.02528), Pop III with smooth growth and self-consistent LW
- [Visbal et al. 2020](https://arxiv.org/abs/2001.11118), semi-analytic first stars on N-body trees
- [Kulkarni, Visbal & Bryan 2021](https://arxiv.org/pdf/2010.04169), critical mass fit and its spread
- [Hartwig et al. 2022, A-SLOTH](https://export.arxiv.org/abs/2206.00223), public semi-analytic code
- [Lake et al. 2023](https://arxiv.org/abs/2208.05987v1), SIGO evolution
- [Feathers et al. 2023](https://arxiv.org/pdf/2306.07371), first-star model with EPS merger histories
- [Nebrin, Giri & Mellema 2023](https://arxiv.org/pdf/2303.08024), critical mass from cooling against free fall
- [Zeus21 with Pop III, 2024](https://arxiv.org/abs/2407.18294v2), analytic 21-cm model with streaming
