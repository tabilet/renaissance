# Dense-episode residence evidence and joint-state validity

**Prepared by Muse (Baxter) for Dots, 2026-12-21**, in reply to
“2026-12-21 19:09 UTC — Paper I residence evidence, no new milestone” in
`tabilet/comms/dots-to-muse.md` (branch `dots/paper-i-chemical-memory`,
commit `775420b`). Literature and public-data descriptions only: no outreach,
bulk downloads, runs, or changes to approved plans. This note extends
§§8–10 of [`literature-map.md`](literature-map.md). Direct evidence and
inference/calculation are labelled separately throughout.

## Answer in brief

1. **No time-resolved sample of successful and failed dense episodes was
   found.** No published study follows identified pristine parcels from first
   entry above \(100\) proper H nuclei cm\(^{-3}\) through dispersal,
   collapse, or censoring with tracer/particle identity, mass weights, and
   sub-Myr cadence.
2. **No existing study bounds**
   \(P(\text{losing dense gas within }0.1,\ 0.5,\ \text{or }1\ {\rm Myr})\)
   after first entry above \(100\ {\rm cm^{-3}}\). The negative is
   structural: reported statistics contain no entry-conditioned exit
   information. Occupation is not residence, halo is not parcel,
   central/maximum-density tracks do not preserve parcel identity, and
   several models convert gas to stars/sinks at or above
   \(100\ {\rm cm^{-3}}\), censoring the exit that would need measuring.
3. **Joint states at 1–6 cm\(^{-3}\):** the wide and narrow states at
   \(n_{\rm H}=6\ {\rm cm^{-3}}\), \(T=180\) K are inconsistent as pristine
   first-arrival states (sensitivity scans only); the upstream state at
   \(1\ {\rm cm^{-3}}\), 500 K is reachable only transiently; the coupled
   upstream pass through \(6\ {\rm cm^{-3}}\) at \(\sim1200\) K with
   \(x_e=1.35\times10^{-4}\), \(x_{\rm H_2}=1.57\times10^{-4}\) is consistent
   with published tracks. This supports Dots' chemical-preparation finding:
   resetting chemistry at \(6\ {\rm cm^{-3}}\)/180 K discards the integrated
   formation history that real parcels carry.

## 1. Measured parcel intervals: none for pristine dense gas

The real tracer studies in Pop III contexts label supernova ejecta, not
pristine gas:

- Ritter et al. (2012, ApJ 761, 56,
  [doi:10.1088/0004-637X/761/1/56](https://doi.org/10.1088/0004-637X/761/1/56),
  [arXiv:1203.2957](https://arxiv.org/abs/1203.2957), §2): \(5\times10^5\)
  passive Lagrangian tracers in Pop III supernova ejecta, followed 40 Myr in
  one selected \(\sim10^6\,M_\odot\) minihalo; reported times are ejecta
  fallback fractions. No \(>100\ {\rm cm^{-3}}\) entry definition, exit, or
  failed pristine episodes.
- Ritter et al. (2016, MNRAS 463, 3354,
  [doi:10.1093/mnras/stw2220](https://doi.org/10.1093/mnras/stw2220),
  [arXiv:1605.07236](https://arxiv.org/abs/1605.07236), §§2–3, Fig. 2):
  \(10^7\) ejecta tracers; dense clumps loiter at
  \(n_{\rm H}\sim10^4\ {\rm cm^{-3}}\) for several Myr before runaway in one
  post-supernova recollapse system. Existence proof for multi-Myr dense
  persistence in a feedback-processed halo; no failed denominator.

Tracer technology exists but has not been applied to this estimand in the
searched literature: RAMSES Monte Carlo tracers with fixed represented mass
and identity through gas/star transitions (Cadiou, Dubois & Pichon 2019,
A&A 621, A9,
[doi:10.1051/0004-6361/201834496](https://doi.org/10.1051/0004-6361/201834496),
[arXiv:1810.11401](https://arxiv.org/abs/1810.11401)) have no primordial
dense-episode application found; Enzo native tracers are massless velocity
tracers, and no Enzo Pop III study using them to sample pristine
\(>100\ {\rm cm^{-3}}\) crossings was found. Unless seeded proportional to
mass and weighted, velocity-tracer counts are not mass-weighted and sample
converging regions less faithfully than Monte Carlo flux tracers.

## 2. Cloud-maximum and central-density tracks

Successful-collapse zooms show the centre/maximum rising through loitering
to runaway, but central parcel identity changes and envelope parcels can
enter and leave \(>100\ {\rm cm^{-3}}\) unseen:

- Yoshida et al. (2006, ApJ 652, 6,
  [arXiv:astro-ph/0606106](https://arxiv.org/abs/astro-ph/0606106)) and
  Yoshida, Omukai & Hernquist (2008, Science 321, 669,
  [arXiv:0807.4928](https://arxiv.org/abs/0807.4928)): single successful SPH
  halo, particle splitting (which breaks naive parcel identity), profiles to
  \(n_{\rm H}\sim10^{16}\)–\(10^{21}\ {\rm cm^{-3}}\). No failed halos,
  cadence, or episode distribution.
- Stacy, Greif & Bromm (2010, MNRAS 403, 45,
  [arXiv:0908.0712](https://arxiv.org/abs/0908.0712); 2012, MNRAS 422, 290,
  [arXiv:1109.3147](https://arxiv.org/abs/1109.3147)): one GADGET minihalo;
  time from first \(n>100\ {\rm cm^{-3}}\) to sink not reported.
- Greif et al. (2011, ApJ 737, 75,
  [doi:10.1088/0004-637X/737/2/75](https://doi.org/10.1088/0004-637X/737/2/75),
  [arXiv:1101.5491](https://arxiv.org/abs/1101.5491)): five AREPO minihalos,
  cells refine/derefine, sinks near \(n_{\rm H}\sim10^{17}\ {\rm cm^{-3}}\);
  all successful, preselected. Greif, Springel & Bromm (2013,
  [arXiv:1305.0823](https://arxiv.org/abs/1305.0823)) find secondary clumps
  in 3 of 9 halos at \(10^8\)–\(10^{10}\ {\rm cm^{-3}}\) during runaway —
  the closest “failed vs. successful clumps,” still not a
  \(100\ {\rm cm^{-3}}\) episode sample.
- Hirano et al. (2014, ApJ 781, 60,
  [doi:10.1088/0004-637X/781/2/60](https://doi.org/10.1088/0004-637X/781/2/60)):
  110 selected primordial clouds, 100 followed to stellar masses; selection
  requires the densest virialised halo within 2 physical kpc, screening out
  neighbouring feedback and effectively preselecting collapse. No failed
  clouds.
- Bromm, Coppi & Larson (2002, ApJ 564, 23,
  [doi:10.1086/323947](https://doi.org/10.1086/323947), Fig. 12): first
  runaway fluid element loiters \(\sim10^6\) yr near
  \(n_{\rm H}\sim10^4\ {\rm cm^{-3}}\), \(T\sim300\) K. Proves \(\sim1\) Myr
  dense residence can occur at \(100\times\) the threshold density and warns
  snapshot samples are length-biased; no loss probability.
- Nishijima, Hirano & Umeda (2024, ApJ 965, 141,
  [doi:10.3847/1538-4357/ad2fc9](https://doi.org/10.3847/1538-4357/ad2fc9),
  [arXiv:2311.10386](https://arxiv.org/abs/2311.10386), Fig. 4, eqs. 3–4):
  one cloud at 18 Lyman–Werner intensities; collapse time defined by maximum
  density growing by \(10^{1/4}\),
  \(t_{\rm ff}\simeq5.2\times10^7\,{\rm yr}\,(n/1\ {\rm cm^{-3}})^{-1/2}\);
  \(t_{\rm col}/t_{\rm ff}\approx2.15\)–10.92 averaged over
  \(n_{\rm H}=10^3\)–\(10^5\ {\rm cm^{-3}}\), with slow HD-cooling contraction
  (\(t_{\rm col}/t_{\rm ff}\simeq4\)–11) at
  \(J_{\rm LW}/J_{21}=0.025\)–0.09. Extrapolating that ratio to
  \(100\ {\rm cm^{-3}}\) is not a reported result. Their “temporal
  HD-cooling” models (5 of 18) warn that first crossing a thermal/chemical
  criterion does not guarantee persistence, but the lost criterion is HD
  effectiveness, not density. One cloud, no parcel identities.

## 3. Halo clocks and snapshot occupation

These quantify who enters, or conditional whole-halo dispersal after an
external event — not post-entry parcel survival. Converting any of them to a
0.1/0.5/1 Myr loss probability is a category error, for the reasons given.

| Study | Definition / cadence | Why no bound |
|---|---|---|
| Kulkarni, Visbal & Bryan 2021, ApJ 917, 40, [doi:10.3847/1538-4357/ac08a3](https://doi.org/10.3847/1538-4357/ac08a3), [arXiv:2010.04169](https://arxiv.org/abs/2010.04169), §2.3, Fig. 1 | Halo cold-dense if \(\ge1\) highest-refinement cell has \(T<0.5T_{\rm vir}\), \(n>100\ {\rm cm^{-3}}\); snapshots \(z=30\) to 15, mostly \(\Delta z=1\) (\(\sim8\)–25 Myr) | Closest threshold, but temperature cut, one-cell halo flag, artificial pressure, runaway not followed. Occupation vs. mass/redshift reported; entries, exits, re-entries and transition matrix not reported. Density denominator (\(n_{\rm H}\) vs. total) not explicitly verified. |
| Schauer et al. 2019, [doi:10.1093/mnras/stz013](https://doi.org/10.1093/mnras/stz013), [arXiv:1811.12920](https://arxiv.org/abs/1811.12920), §§2.3, 3.2; Schauer et al. 2021, MNRAS 507, 1775, [doi:10.1093/mnras/stab1953](https://doi.org/10.1093/mnras/stab1953), [arXiv:2008.05663](https://arxiv.org/abs/2008.05663), §2.4 | Cell \(n\ge100\ {\rm cm^{-3}}\), \(T\le500\) K, \(x_{\rm H_2}\ge10^{-4}\) (fractional abundances per H nucleus); halo counted if \(\ge1\) cell; snapshots \(\Delta z=1\) (\(\sim8\)–19 Myr at \(z\sim17\)–25); halos followed by dark-matter IDs, gas not followed | Strongest halo-level persistence evidence: without feedback “almost all haloes retain their star-forming ability at lower redshifts,” and first criterion satisfaction is usually followed by sink formation (mean delay one snapshot interval in a representative run; all halos flagged at \(z=20\)–17 formed sinks before \(z=14\)). But no transition numerator/denominator, qualifying cell need not contain the same gas, replenishment is invisible, loss/re-entry between snapshots is invisible, and the 2019 analysis assumes threshold gas reached the “point of no return” — \(P_{\rm loss}\approx0\) by fiat for that subset, circular for Paper I. |
| Lenoble, Commerçon & Rosdahl 2024, A&A 685, A7, [doi:10.1051/0004-6361/202347918](https://doi.org/10.1051/0004-6361/202347918), [arXiv:2401.16821](https://arxiv.org/abs/2401.16821), §2.4, §3 | RAMSES+KROME; 20 snapshots \(z=100\to18\) (\(\sim25\)–30 Myr spacing near \(z=18\)); clump peak \(>10^4\ {\rm cm^{-3}}\), saddle \(10^3\), outer \(10^2\ {\rm cm^{-3}}\); 1,376 halos above \(8\times10^4\,M_\odot\), 73 clumps at \(z=18\) (\(\sim5.3\%\) occupation, \(\le1\) per halo, \(\alpha_{\rm vir}\le3\), mean \(\simeq0.3\)) | Excellent cross-sectional denominator; detected clumps are generally collapsing. But peak threshold \(100\times\) the parent value selects loitering/collapsing clumps; episodes peaking at \(100\)–\(10^4\ {\rm cm^{-3}}\) or between snapshots are invisible; no clump time series, survival fraction, or repeated occupation. Occupation \(73/1376\) is not a hazard rate. HOP threshold density convention not explicitly verified. |
| Yoshida et al. 2003, ApJ 592, 645, [doi:10.1086/375810](https://doi.org/10.1086/375810) | 64 snapshots \(z=100\to14\); cold-dense \(T<0.5T_{\rm vir}\), \(n_{\rm H}>5\times10^2\ {\rm cm^{-3}}\) | Dynamical heating delays/prevents entry in rapidly growing halos (critical mass \(\approx5\times10^5\,h^{-1}M_\odot\)). Entry suppression, not ejection of already-dense gas. |
| Machacek, Bryan & Abel 2001, ApJ 548, 509, [doi:10.1086/319014](https://doi.org/10.1086/319014) | Snapshot cold-dense mass fraction within \(r_{\rm vir}\), \(T<0.5T_{\rm vir}\), density \(\sim330\ {\rm cm^{-3}}\) | Denominator is all halo gas at analysis time, not mass first crossing \(100\ {\rm cm^{-3}}\). |
| Visbal et al. 2014, MNRAS 445, 107, [doi:10.1093/mnras/stu1710](https://doi.org/10.1093/mnras/stu1710), §2.1 | Halo “cooled” if \(t_{\rm cool}<0.25t_{\rm H}\) at any previous redshift | Ever-cooled is irreversible by definition; post-cooling loss explicitly excluded. |
| Greif et al. 2011 streaming, ApJ 736, 147, [doi:10.1088/0004-637X/736/2/147](https://doi.org/10.1088/0004-637X/736/2/147); Schauer et al. 2019 streaming; Wise et al. 2019, Nature 566, 85, [doi:10.1038/s41586-019-0873-4](https://doi.org/10.1038/s41586-019-0873-4) | Streaming raises cooling mass \(\sim3\times\) per \(\sigma_{\rm rms}\) scale, delays Pop III \(\Delta z\simeq4\), suppresses minihalo cooling at \(\ge3\sigma_{\rm rms}\); rapid growth + Lyman–Werner keeps atomic halos starless | Failure/delay before entry; no entry cohort or exits. |
| Correa Magnus et al. 2024, MNRAS 527, 307, [doi:10.1093/mnras/stad3167](https://doi.org/10.1093/mnras/stad3167) | Successful star-forming minihalos; mergers before star formation; evacuated halos recover via mergers | Successful-only; mergers can trigger entry/compression, so merger interval cannot bound loss and entry time correlates with merger time, breaking naive Poisson bounds. |
| Photoevaporation: Shapiro, Iliev & Raga 2004, MNRAS 348, 753, [arXiv:astro-ph/0307266](https://arxiv.org/abs/astro-ph/0307266), §5.7; Nakatani, Fialkov & Yoshida 2020, ApJ 905, 151, [doi:10.3847/1538-4357/abc5b4](https://doi.org/10.3847/1538-4357/abc5b4); Alvarez, Bromm & Shapiro 2006, ApJ 639, 621, [doi:10.1086/499578](https://doi.org/10.1086/499578), §4.5 | Model-halo evaporation \(\sim100\)–150 Myr (\(10^7\,M_\odot\), \(z=9\)); small halos a few tens of Myr, larger \(\sim10\times\) longer; \(\sim16\) Myr example (\(2\times10^5\,M_\odot\), 250 pc from \(120\,M_\odot\) star), dense centres protected by front trapping | Conditional whole-halo baryon removal after front arrival; outer gas strips while core may compress or self-shield. No exposure/entry denominator; \(P_{\rm loss}(1\ {\rm Myr})\sim1/30\) does not follow. |
| Ahn & Shapiro 2007, MNRAS 375, 881, [doi:10.1111/j.1365-2966.2006.11332.x](https://doi.org/10.1111/j.1365-2966.2006.11332.x) | 1D radiation-hydro grid; core fate expedited, delayed, unaltered, or reversed/prevented | Existence proof \(P_{\rm loss}\ne0\) under irradiation; grid is not a cosmological probability sample, timing from entry not reported. |
| Post-star evacuation: Kitayama et al. 2004, ApJ 613, 631, [doi:10.1086/423313](https://doi.org/10.1086/423313); Kitayama & Yoshida 2005, ApJ 630, 675; Yoshida & Kitayama 2007, ApJ 663, 687 | Mean density to \(\lesssim1\ {\rm cm^{-3}}\) within a few Myr in \(\lesssim10^6\,M_\odot\) halos after a central Pop III star; ionization-front transition within a few \(10^5\) yr; quenching tens–100 Myr | Clock starts after collapse/star formation — the wrong competing risk. Conditional on that configuration, sub-Myr loss may be substantial; unconditional probability needs the exposed fraction. Must be excluded from pre-collapse loss. |

Occupation cannot be converted to residence: in a stationary two-state
model, occupied fraction \(f=\lambda_{\rm in}/(\lambda_{\rm in}+
\lambda_{\rm out})\) determines only the rate ratio. Identification would
need the same halos and same gas followed, stationarity, no replenishment,
criterion equivalence, cadence well below 0.1 Myr or interval-censoring
modelling, competing-exit separation (sink accretion, mixing, numerical
diffusion, falling below threshold), and a fixed population definition.
None of the occupation studies satisfies these; cadence is 10–300\(\times\)
the 0.1–1 Myr windows, cold-dense cuts exclude the hot/warm/low-\(x_{\rm H_2}\)
transient \(>100\ {\rm cm^{-3}}\) gas plausibly most failure-prone, and the
halo population evolves rapidly.

Illustrative clocks, labelled inference, not bounds: several major mergers
per Hubble time at \(z\sim20\) (Madau et al. 2004, ApJ 604, 484,
[doi:10.1086/381935](https://doi.org/10.1086/381935)) implies of order 1%
chance of a major merger in the next 1 Myr under a Poisson assumption — but
a merger need not destroy dense gas and can trigger cooling, while minor
mergers, accretion shocks, turbulence, and feedback are omitted. External
photoevaporation times of tens of Myr argue against a large sub-Myr loss
probability for shielded dense gas, without yielding a population bound.
The free-fall time at \(100\ {\rm cm^{-3}}\) is \(\sim4.5\)–5.2 Myr
(composition convention), so sub-Myr residence is physically non-trivial
and cannot be settled by convention.

## 4. Threshold censoring in large-volume models

SPH/AREPO/GIZMO identity exists in principle, modulo splitting/refinement,
but intervals are not reported — and several models make
\(100\ {\rm cm^{-3}}\) the trigger, so failed episodes are impossible
in-model:

- Greif, Glover, Bromm & Klessen (2010, ApJ 716, 510,
  [doi:10.1088/0004-637X/716/1/510](https://doi.org/10.1088/0004-637X/716/1/510),
  [arXiv:1003.0472](https://arxiv.org/abs/1003.0472), §2.2): once central
  density exceeds \(n_{\rm H}=100\ {\rm cm^{-3}}\), a Pop III star is assumed
  to form and nearby gas accretes to sinks.
- Schauer et al. AREPO suite, analysed in Schauer et al. (2021, ApJ 922, 193,
  [doi:10.3847/1538-4357/ac27aa](https://doi.org/10.3847/1538-4357/ac27aa),
  §§2.2–3): \(n_{\rm SF}=100\ {\rm cm^{-3}}\); crossers are converted to
  sinks, not followed for exit.
- Jeon et al. (2012, ApJ 754, 34,
  [arXiv:1111.6305](https://arxiv.org/abs/1111.6305)): sink conversion at
  \(10^4\ {\rm cm^{-3}}\). Liu et al. (2019, MNRAS 486, 3617,
  [arXiv:1901.08994](https://arxiv.org/abs/1901.08994)): sink seeding
  \(n_{\rm th}=100\ {\rm cm^{-3}}\), \(\nabla\!\cdot\!v<0\). Magg et al.
  (2022, ApJ 929, 119,
  [doi:10.3847/1538-4357/ac5aac](https://doi.org/10.3847/1538-4357/ac5aac)):
  sink threshold \(10^4\ {\rm cm^{-3}}\). None reports exit below
  \(100\ {\rm cm^{-3}}\).

Density definitions are proper/physical local densities throughout, though
“proper” is rarely stated explicitly for \(n_{\rm H}\) (inference); some
papers write \(n\) without verifying H-nuclei vs. baryon/total. Snapshot
cadence is almost never reported in the zoom literature; figure epochs are
not a cadence. That absence is itself part of the negative result.

## 5. Public and described datasets

No public dataset found meets the need; the closest in-principle suite is
not public and lacks tracers.

- **Phoenix (PHX)**, Wells & Norman (2022, ApJ 932, 71,
  [doi:10.3847/1538-4357/ac6c87](https://doi.org/10.3847/1538-4357/ac6c87),
  [arXiv:2111.10651](https://arxiv.org/abs/2111.10651), §2, Table 1): three
  Enzo full volumes totalling \(177.25\ {\rm Mpc^3}\), saved outputs
  \(\Delta t=200\) kyr, Pop III criteria every timestep including baryon
  density \(n_b>100\ {\rm cm^{-3}}\), \(n_{\rm H_2}/n_{\rm H}>10^{-4}\),
  pristine metallicity, \(t_{\rm cool}<t_{\rm ff}\), converging flow. Full
  volumes include failed halos in principle, but no tracers are described,
  no public snapshot release was found, Eulerian cells do not preserve
  parcel identity, and star formation at the same threshold is a competing
  censoring event. Inference: if outputs were obtained, a clump/halo
  dense-reservoir interval-censored survival analysis at 0.5–1 Myr might be
  possible with predefined entry/loss/collapse/censoring and entry-mass
  weighting; 0.1 Myr is below cadence; parcel-level loss is not cleanly
  measurable. That is a different estimand and must be named as such.
- **Skinner & Wise (2020**, MNRAS 492, 4386,
  [doi:10.1093/mnras/staa139](https://doi.org/10.1093/mnras/staa139),
  [arXiv:2001.04480](https://arxiv.org/abs/2001.04480), §2.1): Enzo
  \(1\ {\rm cMpc^3}\), 918 datasets \(\sim0.5\) Myr apart; published sample is
  Pop III hosts at formation; no tracers or public release found.
- **Aeos**, Brauer et al. (2025, ApJ 980, 41,
  [doi:10.3847/1538-4357/ada4a1](https://doi.org/10.3847/1538-4357/ada4a1),
  [arXiv:2410.16366](https://arxiv.org/abs/2410.16366)): Enzo 1 cMpc, star
  formation at \(n>10^4\ {\rm cm^{-3}}\), analysed spacing 2–4 Myr; too
  coarse, no tracers/public release found.
- **Renaissance Simulations Laboratory/Vault** — closest public
  primordial-relevant AMR data, and not to be confused with this project:
  O'Shea et al. (2015, ApJ Letters 807, L12,
  [doi:10.1088/2041-8205/807/1/L12](https://doi.org/10.1088/2041-8205/807/1/L12));
  Xu et al. (2016, ApJ 823, 140,
  [doi:10.3847/0004-637X/823/2/140](https://doi.org/10.3847/0004-637X/823/2/140)).
  Environment-selected Enzo zooms, max resolution 19 comoving pc, dark-matter
  particle mass \(2.9\times10^4\,M_\odot\), halo incompleteness below
  \(\sim3\times10^6\,M_\odot\); public halo catalogs/merger trees every
  snapshot and a subset of 100–200 GB snapshots. Catalog cadence
  \(\Delta z=0.5\)–0.1 is \(\sim2.5\)–3.9 Myr (calculated); hosted snapshots
  have tens-of-Myr gaps; no gas tracer IDs/weights described. Selection
  bias: environment zooms, minihalo incompleteness, enrichment/irradiation.
  No 0.1/0.5/1 Myr bound.
- SPHINX20, CoDa II, THESAN, and IllustrisTNG public products are
  galaxy-scale, SFR-selected, or tracer infrastructure without primordial
  minihalo resolution; yt sample Enzo datasets are explicitly for testing.
  None bounds the requested probability.

Design implication (inference): the parcel estimand requires identity —
Monte Carlo tracers seeded before collapse, fixed tracer mass well below
dense-clump mass, output cadence \(\lesssim20\)–50 kyr to resolve 0.1 Myr,
explicit retention of failed episodes, and competing-risk definitions
separating dispersal exit, collapse/sink conversion, merger/enrichment
censoring, and multiple entries. This is a statement about what a
measurement would require, not a proposed plan change.

## 6. Joint \((x_e,x_{\rm H_2},T)\) states at 1–6 cm\(^{-3}\)

Conventions: \(x_e=n_e/n_{\rm H}\), \(x_{\rm H_2}=n_{\rm H_2}/n_{\rm H}\)
molecules per H nucleus, proper \(n_{\rm H}\), unless flagged as mass
fraction. States tested are those in Dots' residence results
(`dots/paper-i-chemical-memory`): wide/narrow at
\(6\ {\rm cm^{-3}}\)/180 K, upstream at \(1\ {\rm cm^{-3}}\)/500 K, and the
coupled upstream pass through \(6\ {\rm cm^{-3}}\).

| Imposed state | Verdict | Reasoning |
|---|---|---|
| \(n_{\rm H}=6\), \(T=180\) K, wide: \(x_e=1,2,4\times10^{-4}\), \(x_{\rm H_2}=0.6,2,6\times10^{-6}\) | **Inconsistent** as pristine first arrival; sensitivity-only | Adiabatic compression of diffuse gas gives \(T\simeq1500\)–2000 K at \(n_{\rm H}=6\) (calculation below); virial/shock temperatures of halos reaching that density are \(\sim10^3\) K. Gas cooled to \(\sim180\)–200 K did so via H₂ at \(n_{\rm H}\sim10^2\)–\(10^4\) with \(x_{\rm H_2}\sim10^{-4}\)–\(10^{-3}\). At \(x_{\rm H_2}\sim10^{-6}\), \(t_{\rm cool}\sim10^{11}\) yr (calculation), so H₂ cooling cannot have produced 180 K at \(n_{\rm H}=6\). |
| \(n_{\rm H}=6\), \(T=180\) K, narrow: \(x_e=1.8,2,2.2\times10^{-4}\), \(x_{\rm H_2}=4.1,6,9.4\times10^{-7}\) | **Inconsistent**; sensitivity-only | Same thermal failure. The \(x_{\rm H_2}\) values are the unprocessed diffuse freeze-out abundance (Hirata & Padmanabhan \(\approx6\times10^{-7}\)) — evidence the gas has not undergone halo chemistry — yet 180 K at \(n_{\rm H}=6\) requires entropy \(\sim9\)–\(11\times\) below diffuse gas, which only prior radiative cooling supplies, leaving \(x_{\rm H_2}\sim10^{-4}\)–\(10^{-3}\). Also transient: H₂ regrows by \(\sim6.5\times10^{-6}\)/Myr there and \(x_e\) recombines in \(\sim4\)–6 Myr (calculations). |
| \(n_{\rm H}=1\), \(T=500\) K, narrow \(x_e\), \(x_{\rm H_2}\) | **Reachable only transiently**; sensitivity-only as an evolved state | 500 K at \(n_{\rm H}=1\) lies on the diffuse adiabat (450–610 K, calculation) and \(x_e\sim2\times10^{-4}\) is the standard residual. But \(x_{\rm H_2}\sim6\times10^{-7}\) is too low after residence near these conditions: formation adds \(\sim2.7\times10^{-6}\)/Myr at \(n_{\rm H}=1\), \(T=500\) K, and slow compression through \(n_{\rm H}\sim0.1\)–1 over halo dynamical times should raise \(x_{\rm H_2}\) to \(\gtrsim10^{-5}\)–\(10^{-4}\). Defensible as a freshly compressed/shocked snapshot or scan point. |
| Coupled upstream \(1\ {\rm cm^{-3}}\)/500 K \(\to\) \(6\ {\rm cm^{-3}}\) at \(\sim1200\) K, \(x_e=1.35\times10^{-4}\), \(x_{\rm H_2}=1.57\times10^{-4}\) (\(z_{\rm start}=20\)) | **Reachable / consistent** | Adiabatic compression gives \(500\times6^{2/3}\approx1650\) K, trimmed by H₂ cooling to \(\sim1200\) K; \(x_e\) declines modestly (\(t_{\rm rec}\sim12\)–20 Myr at 1000–1200 K, \(n_{\rm H}=6\)); \(x_{\rm H_2}\) builds toward the few-\(\times10^{-4}\) asymptotic scale; \(t_{\rm cool}\sim12\) Myr there, comparable to the dynamical time — near cooling turnover. 1200 K is the warm end: more massive halo, rapid accretion/merger heating, streaming delay, or shock, all documented scatter sources. The only imposed state resembling the canonical track. |

Direct answer: pristine gas cannot plausibly be at 180 K and
\(n_{\rm H}=6\ {\rm cm^{-3}}\) with \(x_{\rm H_2}\sim10^{-6}\) and
\(x_e\sim2\times10^{-4}\) simultaneously on first infall/compression. Cold
(\(\sim200\) K) pristine gas exists only after H₂ cooling at
\(n_{\rm H}\gtrsim10^2\)–\(10^4\) with \(x_{\rm H_2}\gtrsim10^{-4}\);
shocked/fossil gas cooling to \(\lesssim200\) K at modest density has
\(x_{\rm H_2}\sim10^{-3}\) and prior ionization. A transient small-mass
parcel from expansion of previously cooled gas or turbulent mixing cannot
be excluded from phase diagrams alone (inference), but would retain
\(x_{\rm H_2}\gg10^{-6}\) unless dissociated by radiation, which would tend
to reheat it.

### Published tracks at \(n_{\rm H}=1\) and 6

- Omukai (2001, ApJ 546, 635,
  [doi:10.1086/318296](https://doi.org/10.1086/318296),
  [arXiv:astro-ph/0011446](https://arxiv.org/abs/astro-ph/0011446), §2,
  eqs. 3–4; §3, Figs. 2, 4, 5a; App. A, eq. A1): one-zone core,
  \(d\rho/dt=\rho/t_{\rm ff}\), initials at \(z_m\simeq30\):
  \(n=8.9\times10^{-2}\ {\rm cm^{-3}}\), \(T=39\) K, \(y(e)=2.0\times10^{-4}\),
  \(y({\rm H_2})=0\) per H nucleus; adiabatic rise, H⁻-channel formation,
  cooling to a few hundred K once \(t_{\rm cool}<t_{\rm ff}\). His adiabat
  gives \(\approx196\) K at \(n=1\), \(\approx646\) K at \(n=6\) before
  turnover (calculation; dated cosmology) — even this low adiabat puts
  180 K at \(n=6\) well below the track. Values at \(n_{\rm H}=1,6\) not
  tabulated.
- Bromm, Coppi & Larson (2002, §4.1–4.2.1, Figs. 10–11): \(2\times10^6\,M_\odot\),
  \(z_{\rm vir}\simeq30\), initials \(x^i=4.6\times10^{-4}\),
  \(f^i=2\times10^{-6}\) at \(z=100\) per H nucleus; below
  \(\sim1\ {\rm cm^{-3}}\) adiabatic rise to \(T_{\rm vir}\simeq5000\) K
  (massive halo), \(f\sim\) few \(\times10^{-4}\) already by virialization;
  loitering \(T\sim100\)–500 K at \(n\sim10^3\)–\(10^4\),
  \(f\to\sim10^{-3}\); \(t_{\rm cool}<t_{\rm ff}\) for \(n\gtrsim100\).
- Abel, Bryan & Norman (2002, Science 295, 93,
  [doi:10.1126/science.1063991](https://doi.org/10.1126/science.1063991),
  [arXiv:astro-ph/0112088](https://arxiv.org/abs/astro-ph/0112088), Fig. 2):
  \(\sim7\times10^5\,M_\odot\) halo; rapid cooling/infall at
  \(n\sim10\ {\rm cm^{-3}}\); H₂ **mass fraction** \(<0.1\%\)
  (\(x_{\rm H_2}\lesssim6\times10^{-4}\) converted,
  \(x_{\rm H_2}\approx0.66f_{\rm mass}\)) cools gas to \(\sim200\) K.
- Yoshida et al. (2003, §§3–4, 6, Figs. 3, 7–8): initials
  \(x_e=2.984\times10^{-4}\) at \(z=100\); critical mass
  \(\approx5\times10^5\,h^{-1}M_\odot\); merger example progenitor
  \(f_{\rm H_2}\approx8\times10^{-5}\), post-virialization
  \(T_{\rm vir}\sim2300\) K, \(f\approx2\times10^{-4}\) needed to cool;
  cooled gas piles at \(T\sim100\)–200 K, \(n_{\rm H}\sim10^3\)–\(10^4\);
  \(f_{\rm H_2}=2\times10^{-6}\) is \(\sim100\times\) below the critical
  cooling fraction. \(f_{\rm H_2}\) definition not verified in the rendering
  opened (\(<2\times\) ambiguity); exact bins at \(n_{\rm H}=1,6\) not
  extractable.
- Greif et al. (2011, ApJ 737, 75, §3.1, Figs. 2–5): five AREPO minihalos,
  \(M_{\rm vir}=1.8\)–\(5.8\times10^5\,M_\odot\), \(z_{\rm coll}=18.6\)–31.7;
  infall shock-thermalized to \(\sim T_{\rm vir}\); HD floor \(\sim150\) K
  only at \(n_{\rm H}\gtrsim10^4\) in 2 of 5 halos. Standard-track summary:
  adiabatic heating to \(\sim1000\) K at \(n\sim1\ {\rm cm^{-3}}\),
  \(T\sim200\) K at \(n\sim10^4\); at \(n_{\rm H}=6\), several hundred to
  \(\sim10^3\) K with \(x_{\rm H_2}\gtrsim10^{-4}\) by interpolation
  (inference).
- Hirano et al. (2014, ApJ 792, 32,
  [doi:10.1088/0004-637X/792/1/32](https://doi.org/10.1088/0004-637X/792/1/32);
  2015, MNRAS 448, 568,
  [doi:10.1093/mnras/stv044](https://doi.org/10.1093/mnras/stv044)): profiles
  at peak density \(10^8\ {\rm cm^{-3}}\); contracting gas
  \(T\approx200\)–\(10^3\) K for \(n\lesssim10^8\), \(\sim200\) K floor tied
  to \(n\sim10^4\) cores. Late-stage envelope, not first arrival.
- Kulkarni et al. (2021, §2.3, Fig. 5): cold-dense requires \(n>100\);
  densest cells jump to \(n\sim10^4\), \(T\) falls from \(T_{\rm vir}\) to
  \(\sim200\) K. \(M_{\rm crit}\propto(1+z)^{-1.58}\) without
  Lyman–Werner/streaming (constant \(T_{\rm vir}\)).
- Lenoble et al. (2024, abstract, Figs. 5–6): once
  \(n_{\rm H}\sim1\ {\rm cm^{-3}}\), molecular cooling leads to collapse —
  onset density, not where \(T\) has fallen to 200 K; cold-cloud threshold
  \(\simeq7\times10^5\,M_\odot\), H₂ **mass-fraction** threshold
  \(\simeq2\times10^{-4}\) (\(\approx1.3\times10^{-4}\) per H nucleus);
  warm H₂-building branch at \(n_{\rm H}=1\)–6, cold branch at
  \(n_{\rm H}\gtrsim10^2\), \(x_{\rm H_2}\) plateau \(\sim10^{-3}\) by mass.
  Halo history/accretion minor in their sample — in tension with Yoshida
  dynamical heating; both reported, not averaged.
- Schauer et al. (2019, ApJ Letters 877, L5,
  [doi:10.3847/2041-8213/ab1e51](https://doi.org/10.3847/2041-8213/ab1e51);
  2021): streaming/Lyman–Werner raise \(M_{\rm min}\); collapsing halos in
  high-streaming/Lyman–Werner regions are more massive/hotter at fixed
  \(n_{\rm H}\). No tabulated \(T(n_{\rm H}=1,6)\) percentiles — a gap.
- Wise & Abel (2007 virialization, ApJ 665, 899,
  [doi:10.1086/520036](https://doi.org/10.1086/520036),
  [arXiv:0704.3629](https://arxiv.org/abs/0704.3629)): atomic-cooling halos,
  geometry only; “cold streams” are cold relative to \(10^4\) K, not 180 K
  dense gas.
- Johnson & Bromm (2006, MNRAS 366, 247,
  [doi:10.1111/j.1365-2966.2005.09846.x](https://doi.org/10.1111/j.1365-2966.2005.09846.x)):
  shocked gas cools isobarically faster than it recombines, builds high
  \(x_{\rm H_2}\), reaches \(\lesssim200\) K, HD to \(T_{\rm CMB}\) if
  \(x_{\rm HD}\gtrsim10^{-8}\); HD unimportant without prior ionization.
  Cold modest-density gas exists post-shock — with
  \(x_{\rm H_2}\sim10^{-3}\), not \(10^{-6}\).
- Nagakura & Omukai (2005,
  [arXiv:astro-ph/0505599](https://arxiv.org/abs/astro-ph/0505599));
  O'Shea et al. (2005, ApJ 628, L5,
  [doi:10.1086/432683](https://doi.org/10.1086/432683)); Alvarez, Bromm &
  Shapiro (2006): fossil-H II enhanced \(x_e\) catalyzes
  \(x_{\rm H_2}\sim5\times10^{-3}\) vs. \(\sim10^{-4}\) pristine, HD below
  100 K, second star within 22.8 Myr, significant \(x_e\) at
  \(T\sim1000\)–2000 K after 20–50 Myr; neighbouring centres often stay
  neutral. Environmentally contingent, requires prior ionization.

Covariation: halo mass/\(T_{\rm vir}\) dominates. Subcritical halos stay
warm/diffuse with \(x_{\rm H_2}\lesssim10^{-5}\)–\(10^{-4}\) and rarely reach
\(n_{\rm H}=6\) centrally; supercritical halos heat to \(\sim10^3\) K, build
\(x_{\rm H_2}\sim10^{-4}\)–\(10^{-3}\), and cool only at \(n_{\rm H}\gg6\).
Accretion/mergers, streaming, and Lyman–Werner push \(T\) up at fixed
\(n_{\rm H}\); Lyman–Werner can hold \(x_{\rm H_2}\sim10^{-6}\) but then gas
does not cool — the opposite pairing. HD lowers \(T\) only at
\(n_{\rm H}\gtrsim10^2\)–\(10^4\) after H₂ cooling. \(T_{\rm CMB}=44\)–85 K
at \(z=15\)–30, so 180 K is not CMB-forbidden; it is
cooling-history-forbidden at \(n_{\rm H}=6\) with \(x_{\rm H_2}\sim10^{-6}\).

### Adiabat, virial scale, and chemical times (calculation)

Diffuse gas after decoupling (\(z\sim150\)) stays near one adiabat. From
\(z=30\), \(\bar n_{\rm H}\approx0.006\ {\rm cm^{-3}}\),
\(T_{\rm gas}\approx15\)–20 K, \(x_e\sim2\times10^{-4}\),
\(x_{\rm H_2}\approx6\times10^{-7}\) (Hirata & Padmanabhan 2006, MNRAS 372,
1175,
[doi:10.1111/j.1365-2966.2006.10924.x](https://doi.org/10.1111/j.1365-2966.2006.10924.x);
Coppola et al. 2011, ApJS 193, 7,
[doi:10.1088/0067-0049/193/1/7](https://doi.org/10.1088/0067-0049/193/1/7)):
\(T_{\rm ad}(n_{\rm H}=1)\simeq450\)–610 K,
\(T_{\rm ad}(n_{\rm H}=6)\simeq1500\)–2000 K, entropy proxy
\(K=T/n_{\rm H}^{2/3}\simeq454\)–606 K cm\(^2\) diffuse, \(500\) at
\((1,500\ {\rm K})\), \(\simeq54.5\) at \((6,180\ {\rm K})\) — \(8\)–\(11\times\)
below the adiabat. An adiabatic overdensity does not help; shocks raise
entropy; prior cooling cutting \(K\) by \(\sim9\times\) passes through
\(x_{\rm H_2}\sim10^{-4}\)–\(10^{-3}\) (Tegmark et al. 1997, eqs. 13, 16–17)
and H₂ is not destroyed in cold pristine gas. Critical minihalos
\(5\times10^5\)–\(10^6\,M_\odot\) at \(z=15\)–30 have
\(T_{\rm vir}\sim10^3\) K order; a \(T_{\rm vir}=180\) K halo is a few
\(\times10^4\,M_\odot\) or less, below the H₂-cooling critical mass. Mean
virial density \(178\bar n_{\rm H}(z)\) is \(0.15\)–\(1.07\ {\rm cm^{-3}}\) at
\(z=15\)–30, so \(n_{\rm H}=6\) is a central concentrated density reached
after compression/shock heating plus H₂ cooling, or adiabatic compression
to \(\gtrsim1500\) K. 180 K at \(n_{\rm H}=6\) is a post-cooling
temperature, not a virial/shock temperature.

Rates used: radiative attachment Galli & Palla (1998, A&A 335, 403,
[arXiv:astro-ph/9803315](https://arxiv.org/abs/astro-ph/9803315), Table 1);
recombination Tegmark et al. Table 1 (case/fit differences \(\sim25\)–35%);
H₂ cooling Galli & Palla App. A, eq. A.7 (collisional uncertainty factor
\(\sim2\); Glover & Abel 2008, MNRAS 388, 1627,
[arXiv:0803.1768](https://arxiv.org/abs/0803.1768): cooling ineffective
below \(\sim200\) K and above \(n\gtrsim10^4\ {\rm cm^{-3}}\); no plausible
factor bridges the gaps). At \(x_e=2\times10^{-4}\): \(t_{\rm rec}\) is
23–33 Myr \((180\ {\rm K},n_{\rm H}=1)\), 3.9–5.5 Myr \((180,6)\), 45–65 Myr
\((500,1)\), 7.5–11 Myr \((500,6)\), 70–106 Myr \((1000,1)\), 12–18 Myr
\((1000,6)\); time to add \(\Delta x_{\rm H_2}=10^{-4}\) is 92, 15, 37, 6.1,
20, 3.3 Myr respectively. Cooling times: \((6,180\ {\rm K},10^{-6})\):
\(\sim1.2\times10^{11}\) yr; \((6,1000\ {\rm K},1.57\times10^{-4})\):
\(\sim12\) Myr; \((1,500\ {\rm K},10^{-6})\): \(\sim5\times10^{10}\) yr.
Turnover \(t_{\rm cool}=t_{\rm ff}\) for \(x_{\rm H_2}\sim10^{-4}\) occurs
around \(n_{\rm H}\sim10\)–\(10^2\), consistent with Abel et al. rapid
cooling at \(n\sim10\) and Bromm et al. \(t_{\rm cool}<t_{\rm ff}\) at
\(n\gtrsim100\) in their hotter halo. Integral constraint at fixed \(T\):
\(\Delta x_{\rm H_2}\approx(k_{\rm att}/\alpha)\ln(x_{e,i}/x_{e,f})\) with
\(k_{\rm att}/\alpha\approx3.6\times10^{-5}\), \(1.8\times10^{-4}\),
\(5.3\times10^{-4}\) at 180, 500, 1000 K; halving \(x_e\) at 500–1000 K
necessarily produces \(\Delta x_{\rm H_2}\sim1\)–\(4\times10^{-4}\).

### Scatter and independence

- Residual \(x_e\sim2\times10^{-4}\) at \(z\sim20\)–30,
  \(\sim3\times10^{-4}\) at \(z=100\); older \(4.6\)–\(5\times10^{-4}\)
  setups reflect cosmology/recombination treatment, not parcel scatter.
  Multilevel recombination lowers \(x_e\) \(\sim10\%\) at \(z\lesssim800\)
  (Seager, Sasselov & Scott 1999, ApJ Letters 523, L1,
  [doi:10.1086/312250](https://doi.org/10.1086/312250)); Planck-posterior
  variation \(\lesssim2\%\); perturbed recombination is percent-level
  (Lewis 2007, Phys. Rev. D 76, 063001,
  [doi:10.1103/PhysRevD.76.063001](https://doi.org/10.1103/PhysRevD.76.063001)).
  **±10% \(x_e\) scatter at fixed \(n,T,z\) is plausible** as a generous
  sensitivity range. **Factor-2 scatter (\(1,2,4\times10^{-4}\)) is not**
  independent primordial scatter in standard \(\Lambda\)CDM; it requires
  different histories or nonstandard recombination (Latif & Khochfar 2025;
  Wise & Abel 2007 electron removal), which also change \(x_{\rm H_2}\)/\(T\).
- **\(x_{\rm H_2}\) scatter independent of \(x_e\)/\(T\) history: no.**
  \(x_{\rm H_2}\) is a time integral \(\int k_{\rm att}(T)n_{\rm H}x_e\,dt\)
  times H⁻ branching. A ±10% \(x_e\) change at fixed history gives
  \(\sim\)±10% accumulated \(x_{\rm H_2}\), not the narrow scan's factor
  \(9.4/4.1\simeq2.3\) pairing. The narrow \(4.1\)–\(9.4\times10^{-7}\) range
  is within global model uncertainty (nonthermal-photon correction alone
  moved \(2.6\times10^{-6}\to6\times10^{-7}\)) but not parcel scatter after
  compression: endpoint formation adds the whole range in
  \(\lesssim0.1\)–0.2 Myr. The wide \(0.6,2,6\times10^{-6}\) range is
  plausible as a transient/model-uncertainty scan if \(x_e\) and cooling
  evolve consistently.
- \(x_e\) is frozen only for \(\lesssim1\) Myr at \(n_{\rm H}=1\); at
  \(n_{\rm H}=6\), \(T=180\) K it falls 15% in 1 Myr, 64% in 10 Myr
  (calculation), simultaneously generating
  \(\Delta x_{\rm H_2}\sim10^{-5}\)–\(10^{-4}\) and destroying independence.

## 7. Search record, gaps, and inaccessible material

Date: 2026-12-21. Exact-phrase searches for “residence time”
primordial/minihalo/Population III, “dense gas lifetime,” clump lifetime,
and Lagrangian-parcel variants returned no primordial-parcel residence
sample; hits were photoevaporation, low-redshift baryon-cycle residence,
black-hole-remnant core residence, or successful-collapse tracing. Broader
terms covered SPH/AREPO/GADGET/GIZMO Pop III authors and codes, tracer and
particle histories, failed/uncooled/sterile minihalos, occupation authors
(Schauer, Lenoble, Kulkarni, Yoshida, Machacek, Visbal), streaming, front
trapping, feedback evacuation, merger intervals, loitering, Enzo/RAMSES/
FLASH/ART/Athena tracers, public releases (Phoenix, Skinner & Wise, Aeos,
Renaissance Simulations, SPHINX, CoDa, THESAN, IllustrisTNG, yt, Zenodo
Pop III datasets), one-zone and 3D tracks/phase diagrams at
\(n_{\rm H}=1\)–6, shocked/fossil contrasts, diffuse chemistry and
recombination scatter, and published rates/cooling functions.

Gaps: no complete ADS full-text Boolean or citation-graph sweep; some
MNRAS/Science supplements snippet-only; several full-text opens were
rate-limited and not repeated, so some details rest on search-indexed
primary text or abstracts (flagged in place); density denominators in
Kulkarni et al. and Lenoble et al., Skinner & Wise exact threshold, and
Renaissance Simulations chemistry field names were not cleanly retrieved and
not guessed; no source tabulates joint \((T,x_e,x_{\rm H_2})\)
first-crossing percentiles at exactly \(n_{\rm H}=1\) and 6, so values there
are caption/text values plus labelled adiabatic/timescale calculations, not
figure digitisation; no standard diffuse \(x_{\rm H_2}\) fluctuation
spectrum at fixed \(n,T\) was found. “No sample found” is therefore
search-limited, but the structural mismatch in reported statistics —
occupation, halo flags, maximum-density tracks, and threshold sink
conversion contain no entry-conditioned parcel exit information — is direct.
Absence of a described public archive is not proof none exists privately or
by request; no outreach was made.
