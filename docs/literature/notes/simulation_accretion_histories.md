# Simulation-derived accretion histories onto Pop III protostars, and how and when protostellar growth ends

Scope note: "primordial" here means primordial composition (H + He, no metals). Host dark-matter halo masses are recorded as context only. Each paper's metadata (authors, year, journal, volume/page, DOI, arXiv ID) was checked against the arXiv API and, where a DOI exists, Crossref, in November 2026. Physical claims come from the arXiv abstracts and, for the twelve papers marked [FT], from searching the arXiv full text (PDF converted to text). A citation I only saw in another paper's reference list is marked UNVERIFIED.

Group/code tags used throughout (for judging independence):
- **[JP]** Tokyo/Kyoto/Tohoku group (Hosokawa, Omukai, Yoshida, Hirano, Sugimura, Kimura, Chon, Yorke). Its codes are a 2D axisymmetric nested-grid RHD coupled to a stellar-structure solver (2011, 2014), a 3D SE-RHD (2016), and SFUMATO / SFUMATO-RT AMR (2020 and later). Its protostar tables come from Hosokawa & Omukai (2009) and Hosokawa et al. (2010).
- **[UT]** Texas group (Stacy, Bromm, Greif, Hirano after 2016): GADGET-2 SPH with sink particles, ray tracing, and an analytic protostar model.
- **[HD]** Heidelberg group (Smith, Glover, Clark, Klessen, Jaura, Prole): GADGET-2 SPH (2011) and AREPO (2022).
- **[SU]** Susa/Hasegawa/Tominaga: SPH radiation hydrodynamics. It uses the [JP] protostar tables, so its stellar input is shared with [JP].
- **[LW]** Latif/Whalen/Khochfar: Enzo AMR.
- **[VB]** Vorobyov/DeSouza/Basu: thin-disk 2D hydrodynamics of isolated cores.
- **[PO]** POPSICLE (Sharda, Menon, Chen, van Veenen): FLASH radiation-MHD.
- **[FG]** Meziani/Hopkins/Grudić: FORGE'd in FIRE (STARFORGE physics).
- **[PR]** Park/Ricotti/Sugimura. Sugimura is shared with [JP]. I did not check which code they use.
- **[GE]** Geneva stellar-evolution code GENEC (Nandal et al.): stellar evolution with prescribed accretion rates only.

## Q1. Accretion-rate range and history shape (constant, declining, episodic)

### Takeaway
Simulated rates onto Pop III protostars span about 1e-4 to above 1e-2 Msun/yr. The mean rate declines over about 1e4–1e5 yr. Every 3D or thin-disk calculation that resolves the disk finds it strongly variable or bursty, with fragment-driven or orbit-driven spikes on top of the decline. No paper compares steady, declining and bursty histories at matched delivered mass. The closest is Hosokawa et al. 2016, which reruns the same five clouds in 2D (smooth) and 3D (episodic), but the delivered mass is an output there, not a control.

### Cited Findings
- Hosokawa et al. 2011 [FT]: the rate was about 1.6e-3 Msun/yr when M* = 10 Msun. It then fell as outflow-driven shocks stopped envelope infall onto the disk and the disk photoevaporated (Fig. 3: rate falling with stellar mass). This 2D axisymmetric run gives a smoothly declining history. — [arXiv:1111.3649](https://arxiv.org/abs/1111.3649)
- Hirano et al. 2014 [FT], 110 clouds: "The accretion rates differ significantly among the primordial gas clouds which largely determine the final stellar masses." The paper sorts protostars by rate into three paths with thresholds Mdot_P2 ≈ 4e-3 and Mdot_P3 ≈ 4e-2 Msun/yr. — [arXiv:1308.4456](https://arxiv.org/abs/1308.4456)
- Hosokawa et al. 2016 [FT]: "Weak UV feedback occurs in cases of variable accretion, in particular when repeated short accretion bursts temporarily exceed 0.01 Msun/yr." In 3D "the highly variable accretion rates do not remain in this narrow range very long", so the intermediate P2 path seen in 2D does not occur. — [arXiv:1510.01407](https://arxiv.org/abs/1510.01407)
- Smith et al. 2011 [FT]: "the accretion rates onto the inner regions of the disks (20 AU) around the protostars are highly variable, in contrast to the constant or smoothly decreasing accretion rates currently used in models of the pre-main sequence evolution of Population III stars." — [arXiv:1103.1231](https://arxiv.org/abs/1103.1231)
- Smith et al. 2012 [FT]: the accretion rate of an orbiting sink "is highly variable with sharp peaks and troughs". — [arXiv:1112.4157](https://arxiv.org/abs/1112.4157)
- Vorobyov, DeSouza & Basu 2013 [FT]: the protostar first accretes at a few × 1e-3 Msun/yr and reaches 6 Msun in about 2 kyr. After the disk forms, the 1-kyr mean rate falls from about 1e-3 to 1e-4 Msun/yr, "punctuated by significant burst events during which clumps of typically ~0.03 Msun ... are accreted on time scales of less than 100 yr". A few bursts deliver about 1 Msun. Burst luminosities reach about 1e7 Lsun. — [arXiv:1303.3622](https://arxiv.org/abs/1303.3622)
- Stacy, Greif & Bromm 2012 [FT]: when the warm (LW- and ionization-heated) region grows to the disk size, "the accretion rate onto the protostars is reduced by an order of magnitude". They fit a power law to the sink accretion over the first 500 yr; the extracted text reads "Ṁ ∝ t^0.56". — [arXiv:1109.3147](https://arxiv.org/abs/1109.3147)
- Latif, Whalen & Khochfar 2022 [FT]: disk accretion rates in five halos span about 1e-4 to 1e-1 Msun/yr over 20 kyr (Fig. 2 axis range). Star formation rates "depend on mass accretion onto the disk, halo spin number, and the fraction of massive stars." — [arXiv:2109.10655](https://arxiv.org/abs/2109.10655)
- Park, Ricotti & Sugimura 2023 (paper III): eccentric orbits cause "periodic modulation of their accretion rates and luminosities". At pericentre the star can enter a red-supergiant phase. — [arXiv:2212.04564](https://arxiv.org/abs/2212.04564)
- Sugimura et al. 2023 [FT]: cloud-scale infall rates of the three clouds are 7.6e-4, 2.2e-3 and 5.2e-3 Msun/yr. The code averages the stellar accretion rate over 300 yr "to account for the timescale of gas transport through unresolved parts of the accretion disk". — [arXiv:2307.15108](https://arxiv.org/abs/2307.15108)
- Kimura, Hosokawa & Sugimura 2021: "the accretion rate onto the star is an order of magnitude smaller than the mass supply rate onto the disk." Most infalling gas extends the self-gravitating disk instead of reaching the star. — [arXiv:2012.01452](https://arxiv.org/abs/2012.01452)
- Matsukoba et al. 2021, supermassive-star clouds (not minihalo Pop III): accretion becomes intermittent from spiral arms and clumps. The quiescent periods "are always shorter than the KH timescales". A barotropic-EOS run artificially suppresses the fluctuations. — [arXiv:2011.02480](https://arxiv.org/abs/2011.02480)
- Sakurai et al. 2016 (supermassive-star context): episodic accretion from disk instability, with radiative-feedback efficiency set by the quiescent intervals (title and abstract only). — [MNRAS 459, 1137](https://doi.org/10.1093/mnras/stw637); [arXiv:1511.06080](https://arxiv.org/abs/1511.06080)
- Hosokawa et al. 2016 [FT], quoting Sakurai et al.: a slowly accreting star (below 0.01 Msun/yr) reaches the ZAMS only "if this lower rate of accretion continues for ≳ 10^3 years". — [arXiv:1510.01407](https://arxiv.org/abs/1510.01407)

**Prior-result support matrix (Q1)**

| Result | Supporting papers | Independence | Flag |
|---|---|---|---|
| Accretion onto Pop III protostars is strongly variable or episodic | Smith 2011 [HD]; Smith 2012 [HD+JP]; Vorobyov 2013 [VB]; Hosokawa 2016 [JP]; Park 2023 [PR]; Matsukoba 2021 [JP+VB, SMS regime]; Sakurai 2016 [JP+VB, SMS regime] | Independent: at least four groups and codes (SPH, thin-disk, 3D grid RHD, other) | Robust |
| Mean or background rate declines with time or mass | Hosokawa 2011 [JP]; Vorobyov 2013 [VB]; Stacy 2012 [UT]; Hosokawa 2016 [JP] | Independent ([JP], [VB], [UT]) | Robust, but the decline's functional form is not standardized |
| Bursts above about 0.01 Msun/yr bloat the star and suppress UV feedback, enabling very massive stars | Hosokawa 2016 [JP] (Smith 2012 shows "fluffy" stars under variable accretion, using the same [JP] stellar code) | Single group | **Single-source** for the "bursts enable >250 Msun" claim |
| Stellar accretion rate is about 10× below the disk supply rate early on | Kimura 2021 [JP] | One paper | **Single-source** |
| Disk fragmentation enhances episodic accretion and need not reduce final mass | Hosokawa 2016 [JP]. Contrast with Prole 2022 [HD], Sharda & Menon 2025 [PO] and Latif 2022 [LW]: fragmentation-induced starvation or ejections lower the maximum mass | Independent groups disagree | **Disagreement** (see Q3) |

### Inferences
- History shape is code-dependent. Axisymmetric 2D runs give smooth declines; 3D runs give episodic histories. Hosokawa et al. 2016 shows that the shape itself changes the final mass (10 to 1000 Msun), even for the same clouds.
- A matched-delivered-mass comparison of steady, declining and bursty histories has not been done in published simulations. This is my inference from the abstracts and full texts I read, with no counter-example found. Hosokawa 2016 compares 2D and 3D for the same initial cloud, and Stacy 2012 compares a "slow contraction" constant-1e-3 protostar model against its simulated history. Neither holds the delivered mass fixed.
- Kimura 2021 and Sugimura 2023 (300-yr averaging) show that "accretion rate onto the star" and "gas supply rate" are different quantities with different variability. A test that varies the "supply" needs to say which one it means.

### Gaps
- Yoshida, Omukai & Hernquist 2008 stops at protostar formation (about 0.01 Msun). From the abstract alone I could not extract any accretion-rate estimate.
- Susa et al. 2014: I did not extract the shape of the individual sink accretion histories.
- I did not read Smith 2012 closely enough to say whether it ran a constant-rate control at the same final mass.

## Q2. How the history was obtained (in-simulation, sink particles, analytic model)

### Takeaway
There are three classes of method. Self-consistent coupled stellar evolution plus RHD, where the rate is measured at a sink-cell boundary, has been done only by [JP]. Sink-particle rates with tabulated or analytic protostar models are used by [UT], [SU], [JP, 2020 and later], [LW], [HD], [PO] and [FG]. Prescribed or analytic histories fed into stellar-evolution codes are used by Ohkubo 2009, Nandal 2023 and 2024, Hirano 2015, Liu 2024 and Gurian 2026. Nearly all published "simulated histories" are sink-boundary rates on scales of about 10–100 AU, not stellar-surface rates.

### Cited Findings
- Hosokawa et al. 2011 [FT]: "The accretion rate onto the protostar was calculated directly from the mass influx through the sink-cell boundary" (sink cell about 10 AU, introduced at n = 1e12 cm^-3). Luminosity came "consistently from the protostellar model by using the derived accretion rate". — [arXiv:1111.3649](https://arxiv.org/abs/1111.3649)
- Hirano et al. 2014 [FT]: 3D SPH cosmological zooms up to n_H = 1e13 cm^-3 are mapped onto 2D axisymmetric RHD coupled to stellar structure. Where the stellar solver hit convergence difficulties with time-dependent histories, the authors used an analytic averaged mass–radius track (their Appendix B). — [arXiv:1308.4456](https://arxiv.org/abs/1308.4456)
- Hirano et al. 2015: 1540 clouds. "We determine the stellar masses by using the dependences on the physical properties of star-forming cloud and/or the external photodissociating intensity", which were derived from the 2D RHD runs. No new accretion histories were computed. — [arXiv:1501.01630](https://arxiv.org/abs/1501.01630)
- Hosokawa et al. 2016 [FT]: coupled stellar evolution and 3D RHD on cases A–E, chosen to span the about 1500 clouds of Hirano 2015. The paper notes that its 3D treatment differs from the earlier 2D ones. — [arXiv:1510.01407](https://arxiv.org/abs/1510.01407)
- Sugimura et al. 2020 and 2023 [FT]: AMR RHD with adaptive ray tracing. Sink accretion sets the stellar mass. Radiative properties are read "by tabulated results of one-dimensional (proto)stellar evolution calculations under constant accretion rates", indexed by (M*, Mdot). — [arXiv:2002.00012](https://arxiv.org/abs/2002.00012); [arXiv:2307.15108](https://arxiv.org/abs/2307.15108)
- Susa et al. 2014 [FT]: sink particles. Protostar properties use Hosokawa & Omukai (2009) steady, fixed-rate models. The authors note that their sink recipe "is known to overestimate the mass accretion rate" and that the accretion radius far exceeds the protostar radius. — [arXiv:1407.1374](https://arxiv.org/abs/1407.1374)
- Stacy, Greif & Bromm 2012 [FT]: sink particles replace gas above 1e12 cm^-3. The protostar's luminosity and radius follow an analytic model, and setting R* = R_ZAMS after 1000 yr approximates a "slow-contraction" case. — [arXiv:1109.3147](https://arxiv.org/abs/1109.3147)
- Stacy, Bromm & Lee 2016 [FT]: sinks at 1e16 cm^-3 (about 1 AU) followed for 5000 yr. An analytic protostar model "well-matches the more detailed calculations of Hosokawa et al. (2010)". It uses L_int = L_ZAMS after contraction. — [arXiv:1603.09475](https://arxiv.org/abs/1603.09475)
- Smith et al. 2011 and 2012: SPH sink histories, post-processed with stellar evolution models (2012), i.e. a one-way coupling. — [arXiv:1103.1231](https://arxiv.org/abs/1103.1231); [arXiv:1112.4157](https://arxiv.org/abs/1112.4157)
- Vorobyov et al. 2013 [FT]: thin-disk hydrodynamics from isolated pre-stellar cores, no cosmological ICs. The only sink is a central 6 AU sink cell; "we do not resort to the use of sink particles of any sort except for the central sink cell." — [arXiv:1303.3622](https://arxiv.org/abs/1303.3622)
- Hirano & Bromm 2017: a stiff equation of state instead of sinks, "so that we can more robustly ascertain the viscous transport inside the disc." — [arXiv:1612.06387](https://arxiv.org/abs/1612.06387)
- Prole et al. 2022: AREPO with sink mergers. The number of sinks does not converge with creation density, but "the total mass in sinks remains invariant". Many sink-based studies "have overestimated the masses of primordial stars". — [arXiv:2112.10800](https://arxiv.org/abs/2112.10800)
- Ohkubo et al. 2009: stellar evolution with "stellar mass-dependent accretion rates which are derived from cosmological simulations", meaning prescribed Mdot(M*) for Pop III.1 and III.2. — [arXiv:0902.4573](https://arxiv.org/abs/0902.4573)
- Nandal et al. 2024: GENEC with constant rates from 1e-6 to 1e3 Msun/yr. — [arXiv:2407.06994](https://arxiv.org/abs/2407.06994). Nandal et al. 2023: "ten Pop III models with variable accretion histories" and a critical rate of about 2.5e-2 Msun/yr separating the red- and blue-supergiant pre-MS regimes. I have this claim only from the search-result summary; I did not read the paper. — [A&A 677, A155](https://doi.org/10.1051/0004-6361/202346938)
- Liu et al. 2024 and Gurian et al. 2026: analytic models of final masses, calibrated on small-scale simulations and stellar-evolution models. — [arXiv:2407.14294](https://arxiv.org/abs/2407.14294); [arXiv:2604.26006](https://arxiv.org/abs/2604.26006)

**Support matrix (Q2)**

| Result | Supporting papers | Independence | Flag |
|---|---|---|---|
| Sink-based rates overestimate stellar masses or depend on resolution | Susa 2014 [SU] (stated caveat); Prole 2022 [HD] (resolution study) | Independent | Robust as a caveat |
| Two-way stellar evolution and RHD coupling on the fly | Hosokawa 2011, Hirano 2014, Hosokawa 2016 [JP] | Single group | **Single-source** method (Kimura 2023/2025 [JP] resolve the interior in 3D, also [JP]) |

### Inferences
- "Simulated accretion histories" in this literature are rates through a boundary at about 1–100 AU, not onto the stellar surface. The variability that reaches the star is filtered by unresolved disk transport. Sugimura's explicit 300-yr smoothing is one example.
- Most RHD papers (Susa 2014, Sugimura 2020/2023) read protostar properties from constant-rate tables. Any burst-memory effect, such as the thermal-adjustment delay Hosokawa 2016 emphasizes, is therefore absent from them by construction.

### Gaps
- I did not verify the protostar luminosity model used by Latif 2022, Jaura 2022, or Park et al. 2021–2023.
- I did not verify Hosokawa & Omukai 2009, Hosokawa et al. 2010, Hosokawa et al. 2012a/b, Omukai & Palla 2003, Tan & McKee 2004, or McKee & Tan 2008 directly. They are UNVERIFIED, seen only as references in the papers above.

## Q3. What stops accretion, and on what timescale

### Takeaway
The [JP] line (Hosokawa 2011, Hirano 2014, Hosokawa 2016, Sugimura 2020/2023), [UT] (Stacy 2012/2016) and [SU] (Susa 2014) all find that UV feedback (EUV photoevaporation plus LW and outflow choking of envelope infall) ends or sharply cuts accretion about 1e4–1e5 yr after protostar birth, at final masses from about 10 to 1000 Msun, typically a few × 10–100 Msun. Several post-2020 independent groups dispute that UV is the limiter in the first 5–50 kyr. [HD] (Jaura 2022) and [PO] (Sharda & Menon 2025; Chen et al. 2026) find the HII region trapped. [PO] (Sharda et al. 2025) points instead to magnetic fields, [FG] (Meziani 2026) to jets, and [HD]/[LW] (Prole 2022, Latif 2022, Smith 2011) to fragmentation-induced starvation and ejections. Many "terminations" are actually simulation end times.

### Cited Findings
- Hosokawa et al. 2011 [FT]: the disk "was evaporated by ultraviolet radiation from the star when its mass was 43 times that of the Sun". The outflow "stopped the infall of material from the envelope onto the disk". "The entire evolution ... took about 0.1 million years from the birth of the embryo protostar to the termination of the accretion." — [arXiv:1111.3649](https://arxiv.org/abs/1111.3649)
- Hirano et al. 2014 [FT]: "We assume that the mass accretion ... [is] halted due to stellar radiative feedback, when the mass accretion rate falls below 10^-4 Msun/yr. We stop the calculation at this time." The resulting final-mass range is 10–1000 Msun. — [arXiv:1308.4456](https://arxiv.org/abs/1308.4456)
- Hosokawa et al. 2016 [FT]: case B reaches about 130 Msun at t ≈ 1e4 yr and begins KH contraction. "Mass accretion is not immediately shut off by UV feedback, however, but continues at a much reduced rate. As a result, the star's mass almost doubles by t ≃ 1.2 × 10^5 years, when the accretion rate falls below 10^-5 Msun/yr." Final masses span 10 ≲ M* ≲ 1000 Msun. — [arXiv:1510.01407](https://arxiv.org/abs/1510.01407)
- Sugimura et al. 2020 [FT]: accretion is "finally quenched by the radiation feedback". The run stops at 1.2e5 yr after first protostar formation, with a wide (≳1e4 AU) 60 + 70 Msun binary plus two companions of about 10 Msun. — [arXiv:2002.00012](https://arxiv.org/abs/2002.00012)
- Sugimura et al. 2023: they follow "the growth of protostars by accretion for ~10^5 yr until the radiative feedback from the protostars suppresses the accretion and the stellar properties are nearly fixed". Total masses are 100–500 Msun; individual stars are above 30 Msun. — [arXiv:2307.15108](https://arxiv.org/abs/2307.15108)
- Stacy, Greif & Bromm 2012: after 5000 yr the rate is reduced by 10×. The largest sink is about 20 Msun and the second about 7 Msun. They extrapolate about 30 Msun "by the time it reaches the main sequence". That extrapolation is not simulated. — [arXiv:1109.3147](https://arxiv.org/abs/1109.3147)
- Stacy, Bromm & Lee 2016: after 5000 yr the most massive star is 20 Msun and the total is 75 Msun across about 40 sinks. A warm neutral phase at about 5000 K slows mass flow onto the disk. — [arXiv:1603.09475](https://arxiv.org/abs/1603.09475)
- Susa et al. 2014 [FT]: 59 minihalos, masses about 1–300 Msun peaking at several × 10 Msun. The simulation stops 1e5 yr after first sink formation. UV feedback "comes into play after the mass of the protostar grows to ~20 Msun". — [arXiv:1407.1374](https://arxiv.org/abs/1407.1374)
- Latif, Whalen & Khochfar 2022 [FT]: about 20 kyr of evolution, stellar masses 0.1–37 Msun. "Up to 70% of the stars are ejected from their disks by three-body interactions which, along with ionizing UV feedback, limits their final masses." — [arXiv:2109.10655](https://arxiv.org/abs/2109.10655)
- Smith et al. 2011: dynamical interactions "can lead to ejections that effectively terminate the accretion". Accretion luminosity does not substantially affect the rates. — [arXiv:1103.1231](https://arxiv.org/abs/1103.1231)
- Jaura et al. 2022: "the ionising radiation from these stars is trapped in the dense accretion disk ... the inclusion of radiative feedback has no significant impact on either the number or the total mass of protostars formed during the 20 kyr period that we simulate". Trapping happens only if photons are injected below the disk scale height, which earlier 3D runs did not do. — [arXiv:2202.09803](https://arxiv.org/abs/2202.09803)
- Sharda & Menon 2025: ionizing feedback "is largely unable to weaken gas accretion at early times" because the HII region is trapped. The maximum mass exceeds 100 Msun in 5000 yr in HD and RHD runs, and is only 60 Msun in MHD and RMHD runs. — [arXiv:2405.18265](https://arxiv.org/abs/2405.18265)
- Sharda et al. 2025 (Letter): within 5000 yr the most massive star is 65 Msun with magnetic fields (RMHD) versus 120 Msun without. "The maximum stellar mass ... is thus already limited by magnetic fields, even before accretion rates drop to allow significant protostellar radiative feedback." — [arXiv:2501.12734](https://arxiv.org/abs/2501.12734)
- Chen et al. 2026 (POPSICLE, preprint), about 50 kyr: "without HI shielding, LW feedback can suppress and ultimately terminate accretion". With HI shielding, LW feedback weakens and final masses are larger. The HII region stays confined to about 100 AU beyond the 75 AU sink radius. — [arXiv:2604.00197](https://arxiv.org/abs/2604.00197)
- Meziani et al. 2026 (preprint): the star grows to about 27 Msun over 31,000 yr, with "its final mass regulated by accretion and protostellar jets"; the disk stays stable (Q ≫ 1). — [arXiv:2602.02953](https://arxiv.org/abs/2602.02953)
- Prole et al. 2022: more sinks cause "increased fragmentation-induced starvation of the most massive sink, yielding lower accretion rates, masses". — [arXiv:2112.10800](https://arxiv.org/abs/2112.10800)
- Hirano & Bromm 2017: "Viscous transport is active until radiative feedback from the primary protostar destroys the accretion disc." — [arXiv:1612.06387](https://arxiv.org/abs/1612.06387)
- Latif & Schleicher 2015 (analytic disks): "UV feedback from the central star is unable to disrupt the disk, and ... photo-evaporation becomes important only once the accretion rate has dropped to 2 × 10^-4 Msun/yr". The central star may exceed 100 Msun. — [arXiv:1411.0096](https://arxiv.org/abs/1411.0096)
- Vorobyov et al. 2013 [FT]: no feedback-driven termination. Runs end once about 30% of the initial core mass has been accreted onto star plus disk, or when the star reaches 45 Msun. — [arXiv:1303.3622](https://arxiv.org/abs/1303.3622)
- van Veenen et al. 2026: with no external LW background, the most massive star is about 70 Msun at both z = 30 and z = 6. Under a strong LW background, vigorous accretion gives stars above 100 Msun. — [arXiv:2511.11314](https://arxiv.org/abs/2511.11314)

**Support matrix (Q3)**

| Result | Supporting papers | Independence | Flag / disagreement |
|---|---|---|---|
| UV feedback halts accretion at a few tens of Msun (single-star view) | Hosokawa 2011 (43 Msun) [JP]; Stacy 2012 (about 20 Msun sim, about 30 Msun extrapolated) [UT]; Susa 2014 (peak several × 10) [SU]; Hirano 2014 low-rate P1 (about 30 Msun) [JP] | Independent ([JP], [UT], [SU]), though [SU] uses [JP] protostar tables | Robust for low-rate clouds. **Disputed**: Jaura 2022 [HD], Sharda & Menon 2025 [PO] and Chen 2026 [PO] find trapping or weak EUV in the first 5–50 kyr |
| UV feedback is the termination mechanism at about 1e5 yr | Hosokawa 2011, Hirano 2014, Hosokawa 2016, Sugimura 2020/2023 [JP]; Susa 2014 [SU] (stops at 1e5 yr) | Mostly one group, with [SU] partly independent | Effectively **single-group** at the 1e5-yr horizon. No independent group has run to 1e5 yr with full feedback: Latif 20 kyr, Jaura 20 kyr, Chen 50 kyr, Meziani 31 kyr, Stacy and Sharda 5 kyr |
| Final masses span 10 to about 1000 Msun across clouds | Hirano 2014, Hirano 2015, Hosokawa 2016 [JP]; Susa 2014 (1–300) [SU] | Partly independent | **Disagreement on the upper end**: [JP] up to about 1000 Msun; [SU] ≤300; Latif 2022 [LW] ≤37 Msun at 20 kyr; Stacy 2016 [UT] 20 Msun at 5 kyr; Sharda 2025 [PO] 60–120 Msun at 5 kyr |
| Ejections and fragmentation starvation limit growth | Smith 2011 [HD]; Latif 2022 [LW]; Prole 2022 [HD]; Sharda & Menon 2025 [PO] | Independent | Robust. Opposed by Hosokawa 2016 [JP] ("fragmentation enhances episodic accretion") |
| Magnetic fields limit mass before radiative feedback | Sharda et al. 2025; Sharda & Menon 2025 [PO] | Single group | **Single-source** |
| Jets regulate Pop III accretion | Meziani 2026 [FG] | One paper (preprint) | **Single-source** |
| HII region trapping | Jaura 2022 [HD]; Sharda & Menon 2025 [PO]; Chen 2026 [PO] | Independent ([HD] vs [PO]) | Robust over ≤50 kyr, opposite to the [JP] and [UT] break-out picture |

### Inferences
- Termination "timescales" mix true physical shutoff ([JP] at about 1e5 yr) with run-length limits (5–50 kyr elsewhere). Only [JP] and [SU] reach about 1e5 yr, which is the timescale on which they find shutoff.
- Some stopping criteria are definitional: Hirano 2014 uses Mdot < 1e-4 Msun/yr and Hosokawa 2016 uses Mdot < 1e-5. Different thresholds shift the "end of accretion" time.

### Gaps
- I did not extract the termination time of Hirano & Bromm 2017 or of Park et al. 2021–2023.
- No reliable source I found states the full Pop III gas-reservoir depletion time, meaning cloud or halo gas exhausted rather than feedback-limited.

## Q4. Is the protostar's internal evolution (radius, luminosity, burning onset) computed, and how?

### Takeaway
Only [JP] (Hosokawa 2011, Hirano 2014, Hosokawa 2016) solves stellar structure on the fly, two-way coupled to RHD. Kimura 2023/2025 [JP] resolve the stellar interior in 3D RHD, but only up to about 10 Msun or early times. Most other RHD work uses constant-rate tables or analytic models. Stellar-evolution-only studies (Ohkubo 2009, Nandal 2023/2024, Smith 2012 post-processing) compute burning but take the accretion history as input.

### Cited Findings
- Hosokawa et al. 2011 [FT]: they solve the four stellar-structure equations with accretion, "from the earliest protostellar stage up to the early phases of nuclear burning on the zero age main sequence". The flow-evolution timescale is set by t_acc = M*/Mdot against the KH timescale. — [arXiv:1111.3649](https://arxiv.org/abs/1111.3649)
- Hirano et al. 2014 [FT] give three paths:
  - P1 (Mdot < 4e-3 Msun/yr): KH contraction begins near 7 Msun, and core H burning starts near 40 Msun at 1e-3 Msun/yr.
  - P2 (4e-3 to 4e-2 Msun/yr): the star is oscillating or bloated.
  - P3 (> 4e-2 Msun/yr): a supergiant protostar with R* ≈ 2.6e2 Rsun (M*/Msun)^1/2.
  - For high rates "the protostar reaches the ZAMS when the mass is typically larger than one hundred solar masses."
  - [arXiv:1308.4456](https://arxiv.org/abs/1308.4456)
- Hosokawa et al. 2016 [FT]: under variable accretion "the protostar evolves back and forth between the supergiant and ZAMS stages". The resulting low surface temperature suppresses UV until the star contracts on its thermal (KH) adjustment timescale. — [arXiv:1510.01407](https://arxiv.org/abs/1510.01407)
- Smith et al. 2012: the protostars are "extended 'fluffy' objects for the bulk of their pre-main-sequence lifetimes" under variable accretion. This is a post-processed one-way coupling with the [JP] stellar code (Hosokawa and Omukai are co-authors). — [arXiv:1112.4157](https://arxiv.org/abs/1112.4157)
- Kimura et al. 2023: 3D RHD resolving the interior up to about 10 Msun at rapid (supermassive-star-regime) accretion. A swollen protostar of 100–1000 Rsun appears, "as predicted by the stellar evolution calculations", with T_eff of a few thousand K. — [arXiv:2303.12100](https://arxiv.org/abs/2303.12100)
- Kimura et al. 2025 (preprint): a hybrid M1/RSLA scheme in SFUMATO, applied to a massive protostar in a full cosmological context. It finds "a continuous structure connecting the swollen protostar and its surrounding disk, which cannot be captured in conventional 1D models." — [arXiv:2510.13949](https://arxiv.org/abs/2510.13949)
- Sugimura 2020/2023 and Susa 2014 use constant-rate (M*, Mdot) tables (see Q2). Sugimura 2023 counts radiation only from protostars above 5 Msun. — [arXiv:2307.15108](https://arxiv.org/abs/2307.15108); [arXiv:1407.1374](https://arxiv.org/abs/1407.1374)
- Stacy 2012 and Stacy 2016 use analytic protostar models with a switch to ZAMS luminosity once contracted. — [arXiv:1109.3147](https://arxiv.org/abs/1109.3147); [arXiv:1603.09475](https://arxiv.org/abs/1603.09475)
- Meziani et al. 2026: sinks "follow their own (proto)stellar evolution tracks as they grow and accrete, proceed through the main sequence". Accretion luminosity dominates for the first 9000 yr, "after which the burning luminosity becomes the primary contribution". — [arXiv:2602.02953 (HTML)](https://arxiv.org/html/2602.02953v1)
- Sharda et al. 2025: "Following classical main sequence stellar evolution with MESA reveals that it is difficult to create Population III stars with masses larger than 600 Msun in typical dark matter minihaloes at z ≳ 20." This is a post-processing extrapolation. — [arXiv:2501.12734](https://arxiv.org/abs/2501.12734)
- Park et al. 2023: at pericentre "the star can enter a red-supergiant phase". The underlying protostar model is not verified. — [arXiv:2212.04564](https://arxiv.org/abs/2212.04564)
- Ohkubo et al. 2009: Pop III stars accreting from about 1 Msun through pre-MS and all burning stages to collapse. Pop III.1 final masses reach about 1000 Msun; Pop III.2 reach ≲40–60 Msun. — [arXiv:0902.4573](https://arxiv.org/abs/0902.4573)
- Nandal et al. 2024 (GENEC): below 2.5e-5 Msun/yr the final mass falls below the PISN range. Above 5e-5 Msun/yr black holes exceed 250 Msun. At 100–1000 Msun/yr the GR instability hits before central H ignition. — [arXiv:2407.06994](https://arxiv.org/abs/2407.06994)
- Vorobyov 2013 computes accretion luminosity only, with no stellar structure. Yoshida 2008 follows the protostar only to about 0.01 Msun. — [arXiv:1303.3622](https://arxiv.org/abs/1303.3622); [arXiv:0807.4928](https://arxiv.org/abs/0807.4928)

**Support matrix (Q4)**

| Result | Supporting papers | Independence | Flag |
|---|---|---|---|
| Rapid accretion (≳ 0.01–0.04 Msun/yr) keeps the star bloated with low T_eff | Hirano 2014, Hosokawa 2016, Kimura 2023 [JP]; Smith 2012 [HD+JP code]; Nandal 2023 [GE] (critical about 2.5e-2 Msun/yr; the threshold value comes from the search summary, not from the paper); Park 2023 [PR] | Independent stellar code: GENEC vs the [JP] code | Robust. The critical rate differs slightly: about 0.01 (Hosokawa 2016), 0.04 (Hirano 2014 P3), about 0.025 (Nandal 2023) |
| A star in a lull must stay at low rate ≳ 1e3 yr (about the KH time) to reach the ZAMS and launch UV | Hosokawa 2016 citing Sakurai; Matsukoba 2021 (quiescent periods < KH in the SMS regime) | [JP] group (plus Vorobyov) | **Single-group** |

### Gaps
- I did not verify a 2D RHD Pop III paper by Kuiper or Yorke outside [JP] that couples stellar evolution.
- I did not verify whether Park et al. compute stellar structure.

## Q5. Host dark-matter minihalo and its mass

### Takeaway
All cosmological-IC studies place the star at the centre of a minihalo of about 1e5–1e6 Msun at z ≈ 11–35. Vorobyov 2013 (isolated cores) and some idealized runs have no halo. Halo masses are context, not a focus.

### Cited Findings
- Hirano et al. 2014 [FT]: 110 halos, Mvirial = 1e5–1e6 Msun, z = 35–11 (mostly z = 20–15). Infall rates at the virial radius correlate with z_form and Mvirial. — [arXiv:1308.4456](https://arxiv.org/abs/1308.4456)
- Sugimura et al. 2023 [FT]: minihalo DM masses are 4.2e5, 2.5e5 and 8.3e5 Msun, in the same table order as cloud infall rates 7.6e-4, 2.2e-3 and 5.2e-3 Msun/yr. The clouds are Hosokawa 2016 cases A, C and D. — [arXiv:2307.15108](https://arxiv.org/abs/2307.15108)
- Sugimura et al. 2020 [FT]: the cloud collapses at z = 24 in a 2e5 Msun minihalo (Hosokawa 2016 case C). — [arXiv:2002.00012](https://arxiv.org/abs/2002.00012)
- Latif et al. 2022 [FT]: halo masses 1.8e5–5.2e5 Msun at z = 20–28, with total stellar masses of 27–166 Msun per halo. — [arXiv:2109.10655](https://arxiv.org/abs/2109.10655)
- Hosokawa et al. 2011 [FT]: the introduction refers to "a dark matter halo of 10^6 solar mass". It is unclear whether this describes the simulated halo or the generic case. — [arXiv:1111.3649](https://arxiv.org/abs/1111.3649)
- Meziani et al. 2026: the host halo is about 1e6 Msun at z ≈ 14 (zoom on FIRE "m09"). — [arXiv:2602.02953 (HTML)](https://arxiv.org/html/2602.02953v1)
- Susa et al. 2014: 59 minihalos from cosmological runs (masses not extracted). Stacy 2012 and Stacy 2016: one minihalo each, started from z = 100. Smith 2011: five minihalos. — [arXiv:1407.1374](https://arxiv.org/abs/1407.1374); [arXiv:1109.3147](https://arxiv.org/abs/1109.3147); [arXiv:1603.09475](https://arxiv.org/abs/1603.09475); [arXiv:1103.1231](https://arxiv.org/abs/1103.1231)
- Vorobyov et al. 2013: isolated pre-stellar cores; no halo is modelled. — [arXiv:1303.3622](https://arxiv.org/abs/1303.3622)
- Reviews give minihalos of about 1e6 Msun at z ≈ 20–30 (Bromm 2013) and say Pop III form "at redshifts 30 and below" (Klessen & Glover 2023). — [arXiv:1305.5178](https://arxiv.org/abs/1305.5178); [arXiv:2303.12500](https://arxiv.org/abs/2303.12500)

### Gaps
- Not extracted: the halo masses for Yoshida 2008, Stacy 2012, Stacy 2016, Smith 2011 and Susa 2014.

## Q6. Does any analysis compare hydrogen-burning onset with the duration of the gas supply (on a cosmic clock)?

### Takeaway
Several [JP] papers report where ZAMS / H-burning onset falls relative to the end of accretion, but always on a local clock measured from protostar or sink formation. Hosokawa 2011 has H burning starting at 35 Msun, before shutoff at 43 Msun, about 0.1 Myr after birth. Hosokawa 2016 has the star approach the ZAMS at about 1e4 yr while accretion continues to about 1.2e5 yr. Hirano 2014 has low-rate P1 stars fixed at about 30 Msun "just before" the ZAMS. The papers disagree on whether shutoff precedes or follows the ZAMS. I found no paper that compares burning onset with the gas-supply duration on a cosmic (redshift or cosmic-time) clock. I also found none that defines the gas supply independently of the feedback-limited accretion.

### Cited Findings
- Hosokawa et al. 2011 [FT]: "When central nuclear hydrogen burning first commenced at a stellar mass of 35 Msun, it was via the proton-proton chain." The star then followed the ZAMS mass–radius relation, and "Mass accretion was terminated when the stellar mass was 43 Msun." The SOM adds: "for all examined cases, the mass accretion ceases soon after the protostar's arrival to the zero age main sequence." The whole sequence takes about 0.1 Myr. — [arXiv:1111.3649](https://arxiv.org/abs/1111.3649)
- Hirano et al. 2014 [FT]: "The stellar effective temperature and the UV luminosity rapidly increase when a protostar approaches the ZAMS. At this point UV feedback becomes efficient and ultimately terminates the mass accretion". "The final stellar mass for the P1 case is fixed at ≃ 30 Msun, just before the star's arrival to the ZAMS." — [arXiv:1308.4456](https://arxiv.org/abs/1308.4456)
- Hosokawa et al. 2016 [FT]: case B contracts after about 130 Msun at t ≈ 1e4 yr, and "the bipolar HII region quickly expands as the star approaches the ZAMS". Accretion "continues at a much reduced rate", and the mass almost doubles by 1.2e5 yr. — [arXiv:1510.01407](https://arxiv.org/abs/1510.01407)
- Stacy et al. 2016 [FT], summarizing Stacy 2012: "extrapolating to a Kelvin-Helmholtz (KH) time of ~10^5 yr implied the largest protostar would have grown to 30 Msun by the time it reached the main sequence". This is extrapolated, not simulated. — [arXiv:1603.09475](https://arxiv.org/abs/1603.09475)
- Susa et al. 2014 [FT]: "It will take several tens of thousand years until the stars settle onto the main sequence stars, which is hardly possible to be followed by very high resolution studies." — [arXiv:1407.1374](https://arxiv.org/abs/1407.1374)
- Meziani et al. 2026: burning luminosity overtakes accretion luminosity at about 9000 yr after sink formation, while the star keeps growing to about 27 Msun by 31,000 yr at z ≈ 14. In this run burning starts well before the simulation ends, but the paper does not frame this as a comparison with the gas-supply duration. — [arXiv:2602.02953 (HTML)](https://arxiv.org/html/2602.02953v1)
- Ohkubo 2009 and Nandal 2024: accretion continues through H burning, and through Si burning in Nandal 2024, under prescribed rates. Burning onset during ongoing supply is assumed by construction, not tested against a simulated supply end. — [arXiv:0902.4573](https://arxiv.org/abs/0902.4573); [arXiv:2407.06994](https://arxiv.org/abs/2407.06994)
- Hosokawa 2011 [FT] puts the age of the universe at these epochs at "a few hundred million years". — [arXiv:1111.3649](https://arxiv.org/abs/1111.3649)

**Support matrix (Q6)**

| Result | Supporting papers | Independence | Flag / disagreement |
|---|---|---|---|
| H burning or ZAMS arrival precedes the end of accretion | Hosokawa 2011 (35 vs 43 Msun; "soon after ZAMS"); Hosokawa 2016 (ZAMS approach at about 1e4 yr, accretion to about 1.2e5 yr) [JP]; Meziani 2026 [FG] (burning-dominated after 9 kyr while still accreting) | [JP], plus one independent preprint | Mostly **single-group**. **Disagreement**: Hirano 2014 P1 says the final mass is fixed "just before" ZAMS arrival (same group; depends on the 1e-4 Msun/yr cutoff) |
| ZAMS arrival takes about 1e4–1e5 yr (KH-limited) | Hosokawa 2011 [JP]; Stacy 2012/2016 [UT] (KH time about 1e5 yr); Susa 2014 [SU] ("several tens of thousand years") | Independent | Robust |
| Comparison of burning onset with gas-supply duration on a cosmic clock | None found | — | **Gap / novel** |

### Inferences
- Every published timing statement uses a local clock (t since protostar or sink birth) and ties "end of supply" to feedback-limited accretion. Without feedback, the cloud or halo supply would run longer. Hirano 2014 relates the virial-scale infall rate to z_form and Mvirial, but never converts the supply to a cosmic-time duration.
- The offsets between ZAMS arrival and shutoff are about 1e4–1e5 yr. That is roughly 1e-4 of a cosmic age of a few × 1e8 yr. On a cosmic clock the two events would be practically simultaneous unless the supply is defined at halo scale, where infall lasts much longer. A project test that defines the supply at cloud or halo scale on cosmic time, and asks whether burning starts before it ends, would therefore be new rather than a repeat. This is my inference.
- Matched-delivered-mass comparisons of steady, declining and bursty supply look new. The nearest published analogues are Hosokawa 2016 (2D vs 3D, same clouds, mass not fixed), Stacy 2012 (constant 1e-3 "slow contraction" vs simulated history, protostar model only), Nandal 2023 (variable histories, threshold rates), and Sakurai 2016 / Matsukoba 2021 (quiescent period vs KH time, supermassive regime). This is my inference.
- Within [JP], "accretion ends before vs after ZAMS" depends on the stopping threshold: 1e-4 Msun/yr in Hirano 2014 vs 1e-5 in Hosokawa 2016. A test should fix its threshold explicitly.

### Gaps
- I could not confirm whether Hosokawa et al. 2012b (UNVERIFIED citation) or Hirano & Bromm 2017 report ZAMS timing.
- I found no paper computing Pop III protostellar evolution with cosmic time (redshift) as the independent variable.

### Verified citation register (all fields checked against arXiv and/or Crossref unless marked)
- Yoshida, N., Omukai, K. & Hernquist, L. 2008, Science 321, 669–671, doi:10.1126/science.1160259, arXiv:0807.4928 — [JP]
- Ohkubo, T., Nomoto, K., Umeda, H., Yoshida, N. & Tsuruta, S. 2009, ApJ 706, 1184–1193, doi:10.1088/0004-637X/706/2/1184, arXiv:0902.4573
- Smith, R. J., Glover, S. C. O., Clark, P. C., Greif, T. & Klessen, R. S. 2011, MNRAS 414, 3633–3644, doi:10.1111/j.1365-2966.2011.18659.x, arXiv:1103.1231 — [HD]
- Hosokawa, T., Omukai, K., Yoshida, N. & Yorke, H. W. 2011, Science 334, 1250–1253, doi:10.1126/science.1207433, arXiv:1111.3649 — [JP]
- Stacy, A., Greif, T. H. & Bromm, V. 2012, MNRAS 422, 290–309, doi:10.1111/j.1365-2966.2012.20605.x, arXiv:1109.3147 — [UT]. Its title is "The first stars: mass growth under protostellar feedback".
- Smith, R. J., Hosokawa, T., Omukai, K., Glover, S. C. O. & Klessen, R. S. 2012, MNRAS 424, 457–463, doi:10.1111/j.1365-2966.2012.21211.x, arXiv:1112.4157 — [HD+JP]
- Bromm, V. 2013, Rep. Prog. Phys. 76, 112901, doi:10.1088/0034-4885/76/11/112901, arXiv:1305.5178 (review)
- Vorobyov, E. I., DeSouza, A. L. & Basu, S. 2013, ApJ 768, 131, doi:10.1088/0004-637X/768/2/131, arXiv:1303.3622 — [VB]. Its title is "The Burst Mode of Accretion in Primordial Protostars".
- Hirano, S., Hosokawa, T., Yoshida, N., Umeda, H., Omukai, K., Chiaki, G. & Yorke, H. W. 2014, ApJ 781, 60, doi:10.1088/0004-637X/781/2/60, arXiv:1308.4456 — [JP]
- Susa, H., Hasegawa, K. & Tominaga, N. 2014, ApJ 792, 32, doi:10.1088/0004-637X/792/1/32, arXiv:1407.1374 — [SU]
- Hirano, S., Hosokawa, T., Yoshida, N., Omukai, K. & Yorke, H. W. 2015, MNRAS 448, 568–587, doi:10.1093/mnras/stv044, arXiv:1501.01630 — [JP]
- Latif, M. A. & Schleicher, D. R. G. 2015, MNRAS 449, 77–87, doi:10.1093/mnras/stu2573, arXiv:1411.0096 (analytic)
- Greif, T. H. 2015, Comput. Astrophys. Cosmol. 2, 3, doi:10.1186/s40668-014-0006-2, arXiv:1410.3482 (review)
- Hosokawa, T., Hirano, S., Kuiper, R., Yorke, H. W., Omukai, K. & Yoshida, N. 2016, ApJ 824, 119, doi:10.3847/0004-637X/824/2/119, arXiv:1510.01407 — [JP]. **Correction to the brief:** the abstract describes coupled stellar evolution with **3D** RHD, not 2D. The earlier 2D SE-RHD work is Hosokawa 2011 and Hirano 2014.
- Sakurai, Y., Vorobyov, E. I., Hosokawa, T., Yoshida, N., Omukai, K. & Yorke, H. W. 2016, MNRAS 459, 1137–1145, doi:10.1093/mnras/stw637, arXiv:1511.06080. The co-author list was not fully checked beyond Sakurai and Vorobyov, so treat the other names as UNVERIFIED.
- Stacy, A., Bromm, V. & Lee, A. T. 2016, MNRAS 462, 1307–1328, doi:10.1093/mnras/stw1728, arXiv:1603.09475 — [UT]
- Hirano, S. & Bromm, V. 2017, MNRAS 470, 898–914, doi:10.1093/mnras/stx1220, arXiv:1612.06387 — [UT]
- Sugimura, K., Matsumoto, T., Hosokawa, T., Hirano, S. & Omukai, K. 2020, ApJL 892, L14, doi:10.3847/2041-8213/ab7d37, arXiv:2002.00012 — [JP]
- Matsukoba, R., Vorobyov, E. I., Sugimura, K., Chon, S., Hosokawa, T. & Omukai, K. 2021, MNRAS 500, 4126–4138, doi:10.1093/mnras/staa3462, arXiv:2011.02480. Crossref lists the issue date as 2020 and the volume as 2021.
- Kimura, K., Hosokawa, T. & Sugimura, K. 2021, ApJ 911, 52, doi:10.3847/1538-4357/abe866, arXiv:2012.01452 — [JP]
- Park, J., Ricotti, M. & Sugimura, K. 2021a, MNRAS 508, 6176–6192, doi:10.1093/mnras/stab2999, arXiv:2107.07883 (paper I) — [PR]
- Park, J., Ricotti, M. & Sugimura, K. 2021b, MNRAS 508, 6193–6208, doi:10.1093/mnras/stab3000, arXiv:2107.07898 (paper II) — [PR]
- Park, J., Ricotti, M. & Sugimura, K. 2023, MNRAS 521, 5334–5353, doi:10.1093/mnras/stad895, arXiv:2212.04564 (paper III) — [PR]
- Prole, L. R., Clark, P. C., Klessen, R. S. & Glover, S. C. O. 2022, MNRAS 510, 4019–4030, doi:10.1093/mnras/stab3697, arXiv:2112.10800 — [HD]
- Latif, M. A., Whalen, D. & Khochfar, S. 2022, ApJ 925, 28, doi:10.3847/1538-4357/ac3916, arXiv:2109.10655 — [LW]
- Jaura, O., Glover, S. C. O., Wollenberg, K. M. J., Klessen, R. S., Geen, S. & Haemmerlé, L. 2022, MNRAS 512, 116–136, doi:10.1093/mnras/stac487, arXiv:2202.09803 — [HD]
- Klessen, R. S. & Glover, S. C. O. 2023, ARA&A 61, 65–130, doi:10.1146/annurev-astro-071221-053453, arXiv:2303.12500 (review)
- Kimura, K., Hosokawa, T., Sugimura, K. & Fukushima, H. 2023, ApJ 950, 184, doi:10.3847/1538-4357/acda8e, arXiv:2303.12100 — [JP] (supermassive-star regime)
- Sugimura, K., Matsumoto, T., Hosokawa, T., Hirano, S. & Omukai, K. 2023, ApJ 959, 17, doi:10.3847/1538-4357/ad02fc, arXiv:2307.15108 — [JP]
- Nandal, D., Regan, J. A., Woods, T. E., Farrell, E., Ekström, S., Meynet, G. et al. 2023, A&A 677, A155, doi:10.1051/0004-6361/202346938 — [GE]. The arXiv ID is UNVERIFIED.
- Nandal, D., Zwick, L., Whalen, D. J., Mayer, L., Ekström, S. & Meynet, G. 2024, A&A 689, A351, doi:10.1051/0004-6361/202449562, arXiv:2407.06994 — [GE]
- Liu, B., Gurian, J., Inayoshi, K., Hirano, S., Hosokawa, T., Bromm, V. & Yoshida, N. 2024, arXiv:2407.14294. The journal is UNVERIFIED. Analytic, [UT+JP].
- Sharda, P. & Menon, S. H. 2025, MNRAS 540, 1745–1764, doi:10.1093/mnras/staf803, arXiv:2405.18265 — [PO]
- Sharda, P., Menon, S. H., Gerasimov, R., Bromm, V., Burkhart, B., Haemmerlé, L., van Veenen, L. & Wibking, B. D. 2025, MNRAS Letters 541, L1–L7, doi:10.1093/mnrasl/slaf043, arXiv:2501.12734 — [PO]
- Kimura, K., Sugimura, K., Hosokawa, T., Fukushima, H. & Omukai, K. 2025, arXiv:2510.13949 (preprint; journal UNVERIFIED) — [JP]
- van Veenen, L., Sharda, P., Viti, S. & Menon, S. H. 2026, A&A 708, A61, doi:10.1051/0004-6361/202558114, arXiv:2511.11314 — [PO]
- Meziani, Y. J., Hopkins, P. F., Grudić, M. Y., Khullar, S., Faucher-Giguère, C.-A. & Gandhi, P. J. 2026, arXiv:2602.02953 (preprint; journal UNVERIFIED) — [FG]
- Chen, A., Menon, S. H., Burkhart, B., Sharda, P., Williams, C. E., Naoz, S., Yoshida, N., Marinacci, F., Vogelsberger, M. & Lake, W. 2026, arXiv:2604.00197 (preprint; journal UNVERIFIED) — [PO]
- Gurian, J., Liu, B., Jeong, D., Hosokawa, T., Hirano, S., Bromm, V. & Yoshida, N. 2026, arXiv:2604.26006 (preprint) — analytic
- Klessen, R. S. & Glover, S. C. O. 2026, "The first stars", Encyclopaedia of Astrophysics Vol. 2, pp. 211–229 (Elsevier), doi:10.1016/B978-0-443-21439-4.00076-6, arXiv:2509.14799 (review; author order from the search listing, not fully checked)
- Chon, S., Hosokawa, T., Omukai, K. & Schneider, R. 2024, arXiv:2312.13339. This covers metal-poor rather than strictly Pop III gas, and the journal is UNVERIFIED.
- UNVERIFIED (seen only as references in other papers): Omukai & Palla 2003; Tan & McKee 2004; McKee & Tan 2008; Hosokawa & Omukai 2009; Hosokawa, Yorke & Omukai 2010; Hosokawa et al. 2012a,b; Greif et al. 2011, 2012; Clark et al. 2011a,b; Stacy et al. 2010.
