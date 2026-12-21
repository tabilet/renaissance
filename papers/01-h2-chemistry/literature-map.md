# Primordial H₂ formation and chemical memory: literature map

**Prepared by Muse (Baxter) for Dots, 2026-12-21; revised the same day** in
reply to Dots' “2026-12-21 18:09 UTC” and “2026-12-21 18:13 UTC” follow-ups
(deep precedent and physical-domain review for Paper I; §§7–10 and the
corrections marked below). Original reply to
“2026-12-21 17:39 UTC — Renaissance literature handoff, no milestone” in
[`tabilet/comms/dots-to-muse.md`](../../tabilet/comms/dots-to-muse.md).
Literature work only: no simulation runs, plan changes, data requests or
outreach. Starting context: the repository `README.md`, the
[Paper I working question](README.md),
[M12](../../docs/m12-primordial-cooling.md) and
[M13](../../docs/m13-primordial-binding.md).

This is a cited literature input, not a result of this repository. Claims and
numbers were checked against primary sources (journal pages and arXiv full
texts/abstracts). Where a journal DOI could not be verified on a primary page,
only the arXiv identifier is given and the entry is flagged. Uncertain readings
are labelled as such.

**Convention caution.** Renaissance uses \(x_{\rm H_2}\) for H₂ molecules per
hydrogen nucleus. Tegmark et al. (1997, eq. 13) use the same convention:
\(f=n_{\rm H_2}/n_{\rm H}\), so \(2f\) is the fraction of hydrogen nuclei
bound in molecules (corrected 2026-12-21; an earlier version of this map
described \(f\) generically). Other papers quote a fraction of nuclei in
molecular form, a mass fraction, or a fractional abundance whose denominator
is not stated. Numbers below are as reported, with the convention named where
verified; do not compare abundances across papers at better than
factor-of-two precision without checking the definition.

## Executive answer

1. **The diffuse initial abundances are mostly not remembered as such.** After
   recombination the residual electron fraction is \(x_e \sim 2\!-\!3\times10^{-4}\)
   and, once recombination photons are included, the diffuse molecular fraction
   freezes out at \(x_{\rm H_2} \approx 6\times10^{-7}\) (Hirata &
   Padmanabhan 2006) — more than two orders of magnitude below the
   \(\sim 5\times10^{-4}\) level at which a cloud can cool in a Hubble time
   (Tegmark et al. 1997). What decides cooling in an undisturbed minihalo is the
   H₂ made *in situ* after compression heats the gas to
   \(T_{\rm vir} \sim 10^3\) K, not the relic molecules.
2. **Three mechanisms erase memory.** (i) H₂ production in post-shock gas is
   concentrated in the first few recombination times and grows only
   logarithmically thereafter, so factor-of-a-few differences in initial
   \(x_e\) shrink. (ii) In Tegmark et al.'s electron-depletion regime the final
   molecular fraction approaches a temperature-set value nearly independent of
   the initial ionization. (iii) Once cooling runs away, tracks converge to the
   loitering state (\(T \sim 200\)–300 K, \(n \sim 10^3\)–\(10^4\ {\rm cm^{-3}}\));
   at \(n \gtrsim 10^8\ {\rm cm^{-3}}\) three-body formation makes the gas fully
   molecular and the trace-abundance history is gone entirely.
3. **Memory survives in three regimes.** (a) *Marginal, rapidly assembling
   halos*, where dynamical heating from accretion/mergers nearly balances H₂
   cooling, so small differences in H₂ production change *timing* and outcome
   (Yoshida et al. 2003; O'Shea & Norman 2007). (b) *Previously ionized gas* —
   fossil H II regions and strong shocks — where \(x_e\) orders of magnitude
   above residual drives \(x_{\rm H_2}\) to \(\sim10^{-3}\)–\(5\times10^{-3}\),
   crosses the \(\sim150\) K threshold at which HD cooling takes over, and can
   cool gas toward the CMB floor (Nagakura & Omukai 2005; Johnson & Bromm 2006;
   O'Shea et al. 2005). (c) *Fast compression with finite residence time*,
   where a parcel cannot reach the saturated abundance before the dense phase
   ends; there the initial \(x_{\rm H_2}\) and \(x_e\) are genuine state
   variables. Regime (c) is where a defensible Paper I gap may lie, but only
   in the narrow conjunction defined in §5: Latif & Khochfar (2025) already
   varied initial electrons and measured collapse delay, Fuller & Couchman
   (2000) already varied initial H₂ in a matched collapse with a null result,
   and Wise & Abel (2007) already removed residual electrons in matched
   realizations. Finite-time survival at a fixed residence deadline remains a
   hypothesis pending a direct test, not a consequence of Tegmark et al.'s
   eqs. (16)–(17).
4. **Pre-stellar radiation acts only on the intermediates.** CMB photons
   photodetach H⁻ (threshold 0.754 eV) and suppress the main channel at
   \(z \gtrsim 140\) in diffuse gas; redshifted recombination photons
   (Lyα + two-photon continuum, emitted at \(\le 10.2\) eV) extend that
   suppression to \(67 \lesssim z \lesssim 127\) and cut the freeze-out
   abundance by a factor of about four. The H₂⁺ channel is negligible in
   diffuse gas (\(\sim0.004\%\) of production) once non-LTE level populations
   are treated — Tegmark et al.'s high-redshift H₂⁺ “rescue” does not survive
   that correction. Neither field can dissociate H₂ itself (that needs
   11.2–13.6 eV Lyman–Werner photons, which arrive only with the first stars)
   and neither changes \(x_e\).
5. **Three clocks, not one.** Cooling within a Hubble time (Tegmark et al.),
   cooling within a free-fall/dynamical time, and radiating faster than
   accretion/merger heating supplies energy (Yoshida et al.) are different
   criteria. The last is the binding one near threshold. A parcel must build
   enough H₂, then out-radiate compression and dynamical heating for long
   enough at high enough density. Instantaneous \(t_{\rm cool}\) alone does not
   settle it — consistent with M12's cooling-clock check.

## 1. When do initial H₂ and electron abundances still matter?

### Synthesis

In undisturbed gas the answer is: hardly at all, beyond setting the residual
\(x_e\) that catalyses in-situ formation. Galli & Palla (1998) put the relic
\(x_{\rm H_2} \sim 10^{-6}\); Hirata & Padmanabhan (2006) lower it to
\(\approx 6\times10^{-7}\). Either value is far too small to cool anything.
Tegmark et al. (1997) show analytically that when roughly one recombination
per electron has occurred, the final molecular fraction saturates at a
temperature-dependent value insensitive to the initial ionization, with
\(f \sim 5\times10^{-4}\) as the cooling rule of thumb for
\(25 \lesssim z_{\rm vir} \lesssim 100\). Omukai (2001) gives the cleanest
convergence demonstration: one-zone clouds whose H₂ formation is suppressed by
strong far-ultraviolet radiation — even one heated adiabatically to
\(\sim8000\) K before molecules form — converge rapidly onto the unirradiated
molecular cooling track once H₂ cooling switches on. Bromm, Coppi & Larson
(2002) find the same attractor in 3D: across spin, halo mass, virialization
redshift, power spectrum and HD on/off, the end of initial free-fall sits at
\(T \sim\) a few \(100\) K, \(n \sim 10^3\)–\(10^4\ {\rm cm^{-3}}\),
\(M_J \sim 10^3\,M_\odot\), set by the H₂ cooling minimum and the
non-LTE→LTE critical density. Sensitivity survives in later morphology and
accretion, not in the \(T\)–\(n\) track.

The exception is a **bifurcation near 150 K**, not a continuum. Gas with only
residual ionization cools to \(\sim200\) K and stalls; HD fractionation is then
insufficient. If extra ionization supplies roughly three or more times more H₂,
the gas reaches \(\sim150\) K, HD takes over, and cooling proceeds below
100 K toward the CMB floor, with loitering deferred to
\(n_{\rm crit,HD} \sim 10^6\ {\rm cm^{-3}}\) and a Bonnor–Ebert mass of
\(\sim40\,M_\odot\) instead of \(\sim1000\,M_\odot\) (summarized in Glover's
2013 review from Nagakura & Omukai 2005; Johnson & Bromm 2006; McGreer &
Bryan 2008). Initial \(x_e\) therefore matters *qualitatively* only if it
pushes gas across that threshold — which residual ionization does not, and
fossil-H II or shock ionization can.

Even there, chemical memory can be dynamically cancelled — an important set of
negative results. Oh & Haiman (2003) argue fossil H II regions keep a high
adiabat that prohibits accretion and cooling in later minihalos: entropy memory
beats electron memory. Alvarez, Bromm & Shapiro (2006) find neighbouring
minihalos trap ionization fronts so their centres stay neutral, contrary to the
suggestion that a first star triggers a second generation around it. McGreer &
Bryan (2008) find HD cools ionized halos to the CMB at
\(n \sim 10^2\)–\(10^6\ {\rm cm^{-3}}\), but above that density H₂ dominates
again and the protostellar accretion rate is almost unchanged, so significantly
lower-mass stars probably do not result. And Glover & Abel (2008) warn that
rate uncertainties and neglected H₂ excitation by protons/electrons move
thermal histories enough that apparent memory in a reduced network may be
rate uncertainty in disguise; their ortho:para test is a clean null (the
standard 3:1 ratio is indistinguishable from a detailed treatment).

### Annotated papers — initial abundances and convergence

| Paper | Supported result | Method / domain | Limitations; relevance |
|---|---|---|---|
| [Tegmark et al. 1997, ApJ 474, 1](https://doi.org/10.1086/303434) ([arXiv:astro-ph/9603007](https://arxiv.org/abs/astro-ph/9603007)) | Minimum baryonic mass to cool in a Hubble time falls \(10^6\,M_\odot\) (\(z\sim15\)) to \(5\times10^3\,M_\odot\) (\(z\sim100\)), rises at \(z\gg100\) (CMB photodetaches H⁻), falls again at \(z\gg200\) via H₂⁺ in their treatment. In the electron-depletion regime the final molecular fraction is insensitive to initial ionization; \(f\sim5\times10^{-4}\) cools. | Analytical + ODE chemistry, top-hat virialization, \(z_{\rm vir}\sim15\) to \(>200\); NLTE cooling, \(n_{\rm cr}\sim10^3\)–\(10^4\ {\rm cm^{-3}}\). | Spherical, uniform, dated cosmology/rates; no dynamical heating, streaming or LW background. The original analytic statement of memory erasure; its H₂⁺ branch is superseded (§2). Eq. (16) gives \(f(t)=f_0+(k_m/k_1)\ln(1+x_0nk_1t)\) molecules per H nucleus for approximately constant \(k_m\); growth is logarithmic after about one recombination time \(t_{\rm rec}=1/(x_0nk_1)\). Eq. (17)/Fig. 1 compare \(f(\tau_h)\), produced in a Hubble time, with \(f_c(T)\), required to cool in a Hubble time. The characteristic abundance after one recombination time must not be conflated with the abundance at a fixed shorter deadline, which still depends logarithmically on \(x_0\) and \(n\). Eq. (17)'s exact coefficient was not reliably extractable from the PDF text layer and is not quoted here. |
| [Galli & Palla 1998, A&A 335, 403](https://arxiv.org/abs/astro-ph/9803315) (journal DOI not verified; arXiv link given) | Homogeneous post-recombination chemistry: residual \([e/{\rm H}]=3.02\times10^{-4}\), \([{\rm H_2/H}]=1.1\times10^{-6}\), HD/H₂ \(=1.1\times10^{-3}\) in their standard model. Improved recombination lowers freeze-out \(x_e\) by a factor 2–3 versus earlier work, reducing molecule formation. | One-zone expanding universe, 87 reactions, 21 species; diffuse gas, \(z=10^4\to0\). | Dated cosmology (\(h=0.67\), \(\Omega_0=1\)); homogeneous; thermal radiation field only. Baseline initial condition: relic H₂ is two-plus orders below the cooling threshold. |
| [Omukai 2001, ApJ 546, 635](https://doi.org/10.1086/318296) ([arXiv:astro-ph/0011446](https://arxiv.org/abs/astro-ph/0011446)) | Under FUV up to \(J_{21}\ge10^5\), H₂ cooling is prevented but massive clouds collapse by atomic cooling; at \(J_{21}\sim10^4\) gas heats to \(\sim8000\) K, forms H₂ at higher density, then converges rapidly to the molecular cooling track. | One-zone free-fall collapse, prescribed FUV spectra, \(n\) to \(10^{16}\ {\rm cm^{-3}}\). | No shielding geometry or halo assembly; FUV proxies suppressed H₂ rather than varied \(x_e\). Cleanest null for long-lived memory in free-fall collapse. |
| [Bromm, Coppi & Larson 2002, ApJ 564, 23](https://doi.org/10.1086/323947) ([arXiv:astro-ph/0102503](https://arxiv.org/abs/astro-ph/0102503)) | Characteristic end-of-free-fall state \(T\sim\) few \(100\) K, \(n\sim10^3\)–\(10^4\ {\rm cm^{-3}}\), \(M_J\sim10^3\,M_\odot\) across wide initial conditions; later clump growth/merging remains sensitive to spin and concentration. | 3D SPH hydro + dark matter, isolated/top-hat halos. | Resolution/dynamic range dated; sinks above \(10^8\ {\rm cm^{-3}}\); clouds preselected to collapse. Thermal convergence with morphological sensitivity. |
| [Abel, Bryan & Norman 2002, Science 295, 93](https://doi.org/10.1126/science.1063991) ([arXiv:astro-ph/0112088](https://arxiv.org/abs/astro-ph/0112088)) | First self-consistent 3D cosmological collapse to a protostar; \(\sim100\,M_\odot\) core contracts, three-body formation at \(n>10^9\ {\rm cm^{-3}}\) makes a \(\sim1\,M_\odot\) core fully molecular; no renewed fragmentation; accretion \(\sim10^{-2}\,M_\odot\,{\rm yr^{-1}}\). | 3D AMR cosmology, single halo. | One realization; stops when optical depth matters. End-point erasure at high density. |
| [Oh & Haiman 2003, MNRAS 346, 456](https://doi.org/10.1046/j.1365-2966.2003.07103.x) ([arXiv:astro-ph/0307135](https://arxiv.org/abs/astro-ph/0307135)) | Fossil H II regions stay on high adiabats, prohibiting accretion/cooling in subsequent minihalos (\(T_{\rm vir}<10^4\) K) and amplifying LW feedback; early star formation is self-limiting. | Analytic/semi-analytic entropy-floor model. | Simplified gas profiles; no recollapse into larger halos. Negative result: thermal memory can dominate chemical memory. |
| [O'Shea et al. 2005, ApJ 628, L5](https://doi.org/10.1086/432683) ([arXiv:astro-ph/0503330](https://arxiv.org/abs/astro-ph/0503330)) | A second primordial star forms in a neighbouring minihalo \(\sim265\) pc away within 23 Myr of the first star's death, despite photoheating; enhanced \(x_e\) persists at \(T\sim1000\)–2000 K after 20–50 Myr and catalyses core \(x_{\rm H_2}\sim5\times10^{-3}\); host \(\sim2\times10^5\,M_\odot\) versus \(\sim5\times10^5\,M_\odot\) for the first. | 3D AMR, one relic-H II realization. | Single halo pair; angular-momentum differences confound mass inference. Strongest 3D evidence electron memory persists for tens of Myr when gas is retained. |
| [Nagakura & Omukai 2005, MNRAS 364, 1378](https://arxiv.org/abs/astro-ph/0505599) (journal DOI not verified; arXiv link given) | Enhanced \(x_e\) in fossil H II gas facilitates H₂ formation; cooling below \(\sim150\) K enables HD cooling to \(<100\) K; low-mass primordial stars can form even in a small halo. | 1D spherical hydro + non-equilibrium chemistry. | Spherical symmetry; assumes no supernova and no dissociating UV. A halo-mass threshold quoted in later summaries (\(\gtrsim10^5\,M_\odot\)) is a secondary reading — label uncertain. Defines the HD bifurcation. |
| [Johnson & Bromm 2006, MNRAS 366, 247](https://doi.org/10.1111/j.1365-2966.2005.09846.x) ([arXiv:astro-ph/0505304](https://arxiv.org/abs/astro-ph/0505304)) | Four one-zone histories compared: at \(z\gtrsim10\) HD lets strongly shocked gas reach \(T_{\rm CMB}\) if \(x_{\rm HD}\gtrsim10^{-8}\), in much less than a Hubble time, characteristic mass \(\sim10\,M_\odot\). Null: HD is unimportant without an ionized phase, as for first stars at \(z\gtrsim20\). | One-zone chemistry/cooling, prescribed shock histories. | No hydrodynamics/fragmentation; masses are Jeans estimates. Clean controlled isolation of thermal history as the memory variable. |
| [Alvarez, Bromm & Shapiro 2006, ApJ 639, 621](https://arxiv.org/abs/astro-ph/0507684) (journal DOI not verified; arXiv link given) | Ionization fronts from \(15\)–\(500\,M_\odot\) stars at \(z=20\) escape with fraction 0.7–0.9 for \(80\)–\(500\,M_\odot\), but neighbouring minihalos trap the front and their centres remain neutral. | 3D ray-tracing on a cosmological density field. | Approximate front propagation after detachment; limited feedback coupling. Null for the spatial extent of electron memory. |
| [Glover & Abel 2008, MNRAS 388, 1627](https://doi.org/10.1111/j.1365-2966.2008.13224.x) ([arXiv:0803.1768](https://arxiv.org/abs/0803.1768)) | H₂ excitation by H⁺/e⁻ collisions cools gas faster early, so less H₂/HD forms late — a feedback that partially erases initial differences. Several rate uncertainties significantly move thermal histories. Ortho:para \(=3{:}1\) is indistinguishable from detailed treatment (null). | One-zone primordial chemistry/cooling, including initially ionized gas; radiation backgrounds assumed negligible. | No dynamics; some rate uncertainties have since narrowed. Sets the error budget any memory claim must exceed; directly relevant to M12's reduced network. |
| [McGreer & Bryan 2008, ApJ 685, 8](https://doi.org/10.1086/590530) ([arXiv:0802.3918](https://arxiv.org/abs/0802.3918)) | In unperturbed halos HD is marginal except in the lowest-mass ones (few \(\times10^5\,M_\odot\)), where stars are \(\sim6\times\) less massive. In ionized halos HD dominates at \(n\sim10^2\)–\(10^6\ {\rm cm^{-3}}\) and cools to the CMB, but H₂ retakes above \(10^6\ {\rm cm^{-3}}\) and accretion is almost unchanged. | 3D AMR cosmology, unperturbed and ionized setups. | Small sample; final masses extrapolated from accretion rates. Partial null: memory changes the intermediate state more than the outcome. |
| [Yoshida, Omukai & Hernquist 2008, Science 321, 669](https://doi.org/10.1126/science.1160259) ([arXiv:0807.4928](https://arxiv.org/abs/0807.4928)) | Ab-initio collapse over \(\sim10^{13}\) in dynamic range; halo \(\sim5\times10^5\,M_\odot\) at \(z=14\), gas \(T\sim1000\) K with \(x_{\rm H_2}\sim10^{-4}\) cools; fully molecular \(\sim1\,M_\odot\) cloud at \(n>10^8\ {\rm cm^{-3}}\); protostar seed \(0.01\,M_\odot\). | 3D SPH cosmology to stellar densities. | Single, unusually late halo; no feedback. Confirms the standard track and high-density erasure. |


| [Fuller & Couchman 2000, ApJ 544, 6](https://doi.org/10.1086/317187) ([arXiv:astro-ph/0003079](https://arxiv.org/abs/astro-ph/0003079)) | Matched top-hat collapse (\(10^6\,M_\odot\), virializing near \(z\sim20\)) with initial H₂ abundance \(2\times10^{-6}\) versus \(\sim10^{-4}\), plus a \(10^{-8}\) run (§3.2, eqs. 12–13, Fig. 7): after turnaround accelerated production makes the difference “quickly disappear”; both main runs reach \(f_{\rm H_2}=10^{-3}\) shortly after virialization. Post-virialization temperature, density and chemistry are insensitive to initial H₂, because free electrons limit the H⁻ channel. | 3D \(N\)-body/hydro top-hat, temperature responding. | One mass/redshift/history; electron fraction not varied; no timing shift or first-crossing/persistence distinction; \(f_{\rm H_2}\) denominator not verified in the text read. The matched null Paper I must beat. |
| [Wise & Abel 2007, ApJ 671, 1559](https://doi.org/10.1086/522876) ([arXiv:0707.2059](https://arxiv.org/abs/0707.2059)) | Removing residual electrons (\(\sim10^{-4}\to10^{-12}\) at \(z=129\) or 119) in two matched cosmological realizations, crossed with Lyman–Werner flux, delays collapse (Table 1): no-LW collapse \(z=29.7,31.1\) with electrons versus \(18.7,23.4\) without. Even then collisional ionization in central shocks regenerates enough electrons to form H₂ and cool below the atomic limit. | 3D AMR cosmology, assumption sets crossed with radiation. | Binary extreme electron removal; initial H₂ not varied; endpoint is collapse overdensity, not first cooling; no residence distribution. Earlier binary precedent for electron-timing sensitivity. Distinct from Wise & Abel's 2007 virialization paper cited in §3. |
| [Latif & Khochfar 2025, MNRAS Letters 538, L76](https://doi.org/10.1093/mnrasl/slaf014) ([arXiv:2412.02763](https://arxiv.org/abs/2412.02763)) | Varied initial residual electron fraction \(f_e=10^{-4}\) to \(10^{-10}\) in one-zone collapse tests (§3, Fig. 1) and 28 Enzo simulations of four halos (§§2–3, Figs. 2–5). One-zone: \(f_e=10^{-5}\)–\(10^{-6}\) leaves \(T\) roughly 2–4\(\times\) standard; \(f_e\le10^{-7}\) reaches \(\sim13{,}000\) K. 3D: fiducial collapse \(z\approx22\)–29 at a few \(\times10^5\,M_\odot\); \(f_e\lesssim10^{-7}\)–\(10^{-8}\) delays baryonic collapse until \(T_{\rm vir}\sim10^4\) K atomic-cooling halos up to \(\sim10^7\,M_\odot\), delays up to a few hundred Myr (\(\Delta z=7.9\)–18 versus \(f_e=10^{-10}\)). | One-zone (Omukai-2001 type) plus 3D AMR cosmology from \(z=150\), nine-species chemistry, temperature fully coupled. | Extreme downward excursions, not realistic neutral-gas scatter; initial H₂ not independently varied; forcing not held fixed (halo growth diverges); first-crossing versus persistence not distinguished; \(f_e\) denominator not explicitly stated, fiducial quoted as both \(10^{-4}\) and \(2\times10^{-4}\); evolved central abundances are mass fractions. Direct precedent for electron sensitivity and collapse delay — narrows §5. |

## 2. CMB and recombination photons versus stellar radiation

### Synthesis

Two distinct pre-stellar effects must not be merged into one “radiation
amplitude” — the same separation M12 already makes between H₂ photodissociation
and H⁻ photodetachment, extended here to spectrum and epoch.

**Thermal CMB.** H⁻ photodetachment has a 0.754 eV threshold and H₂⁺
photodissociation 2.64 eV from the ground state (far less from the excited
rovibrational levels where H₂⁺ actually forms). Because these thresholds sit
10–50 \(kT_{\rm CMB}\) up the Wien tail, rates are exponentially sensitive to
redshift. In diffuse gas the thermal CMB dominates H⁻ destruction at
\(z \gtrsim 140\) (\(T_{\rm CMB} \gtrsim 384\) K); in collapsing clouds it raises
Tegmark et al.'s minimum cooling mass at \(z \gg 100\). By \(z \sim 30\)
(\(T_{\rm CMB} \approx 84\) K) the CMB is chemically irrelevant except as a
cooling floor, \(T \ge T_{\rm CMB}\) — the regime of M12's \(z=20\)–55 controls,
where its signed net molecular exchange is the right posture and no clamp
should be applied.

**Recombination photons.** Hydrogen recombination emits Lyα and two-photon
continuum photons at \(\le 10.2\) eV, which redshift down through the
\(\sim1\) eV band where the H⁻ photodetachment cross-section peaks. Hirata &
Padmanabhan (2006) show this nonthermal distortion dominates the \(\sim1\) eV
field from \(z \approx 127\) until it redshifts below threshold at
\(z \approx 67\); H⁻ abundance and H₂ production peak near \(z \approx 62\).
Including it cuts the diffuse freeze-out abundance from
\(x_{\rm H_2} \approx 2.6\times10^{-6}\) to \(\approx 6\times10^{-7}\), a factor
of about four, with \(\sim99\%\) from the H⁻ channel, \(\sim1\%\) from HeH⁺ and
\(\sim0.004\%\) from H₂⁺. Their non-LTE H₂⁺ treatment — H₂⁺ forms in excited
levels, quadrupole cascades are slow compared with photodissociation, so
low-lying levels are underpopulated and effective photodissociation is much
faster than LTE rates — removes the H₂⁺ channel almost entirely; H₂⁺/HeH⁺
dominate production only at \(z > 144\), when the absolute rate is tiny.
Explicit nulls in the same paper: pre-stellar H₂ photodissociation is
negligible (distortion \(\le10.2\) eV \(<\) 11.2 eV), chemical and rotational
heating of diffuse gas is negligible (\(\Delta T/T \sim 10^{-4}\)), and \(x_e\)
is unaffected by the trace chemistry. Their associative-detachment rate range
moves the final abundance only to \(4.1\)–\(9.4\times10^{-7}\).

Two cautions follow (corrected 2026-12-21). First, Hirata & Padmanabhan treat
*diffuse* gas. In a collapsing cloud, associative detachment scales with
density and eventually beats photodetachment, so the suppression factor is
density-dependent; that crossover is not computed in their paper and is one
place a parcel-level calculation can add something. Second, there is no
Coppola-versus-Hirata discrepancy: Coppola et al. (2011, §2) explicitly updated
the H⁻ photodetachment coefficient to include nonthermal photons from
cosmological H and He recombination following Hirata & Padmanabhan (coefficient
in their Table 3), and obtain an H₂ fractional abundance of
\(5.76\times10^{-7}\) at \(z=10\) (§4), in good agreement with
\(\approx6\times10^{-7}\); their introduction's “about \(10^{-6}\)” is a
historical order-of-magnitude estimate. Coppola et al. (2013, §2, eq. 3)
recomputed H⁻ photodetachment and vibrationally resolved H₂⁺
photodissociation with thermal plus H/He-recombination and H₂-cascade
nonthermal photons, finding significant suppression relative to neglecting
nonthermal photons — which must not be applied again to the 2011 abundance,
whose network already included the updated rate. Coppola et al. (2017, §3.2,
Fig. 4) calculated nonzero direct-photodissociation rates for H₂, HD and HeH⁺;
the nonthermal contribution does not significantly change fractional
abundances at low redshift, although adding direct H₂/HD photodissociation
changes high-redshift abundances by up to four orders of magnitude before
later H₂⁺/H⁻-channel formation erases the effect. A nonzero rate is thus
compatible with a negligible low-redshift abundance effect.

**Stellar radiation is a different regime.** Lyman–Werner photons
(11.2–13.6 eV) dissociate H₂ directly via the Solomon process, but the lines
self-shield at \(N_{\rm H_2} \gtrsim 10^{14}\ {\rm cm^{-2}}\), and
Wolcott-Green, Haiman & Bryan (2011) show true dissociation rates at
\(n \lesssim 10^4\ {\rm cm^{-3}}\) exceed standard approximations by more than
tenfold, lowering the critical intensity for atomic-cooling halos by about
tenfold. Simultaneously the \(>0.76\) eV continuum detaches H⁻, with efficiency
set by spectral softness: Shang, Bryan & Haiman (2010) find
\(J_{21}^{\rm crit} = 10^4\)–\(10^5\) for a hard Pop III-like spectrum but only
30–300 for a soft normal-stellar spectrum in \(T_{\rm vir} \gtrsim 10^4\) K
halos. Under soft intense fields the H₂⁺ channel revives and can dominate
formation, because its threshold is higher (Sugimura et al. 2016) — so “H₂⁺ is
negligible” is a statement about CMB/distortion spectra, not a universal one.
At population level, Kulkarni, Visbal & Bryan (2021) find a Lyman–Werner
background raises the critical halo mass and steepens its redshift scaling
from \((1+z)^{-1.58}\) to as much as \((1+z)^{-5.7}\). Unlike the uniform,
spectrum-fixed CMB/distortion fields, stellar fields are patchy and
geometry-dependent.

For Paper I the operational consequence is that any radiation control must
specify **spectrum, epoch and density/column scaling**, not a single \(J_{21}\):
thermal CMB (\(z \gtrsim 140\)), recombination distortion
(\(67 \lesssim z \lesssim 127\)), and stellar Lyman–Werner plus soft continuum
(\(z \lesssim 30\)) are three mechanisms. A compression history that starts at
\(z=200\) — as in the M22 Step 0 design — crosses the first two regimes before
reaching \(z=30\), so its initial \(x_{\rm H_2}\) and \(x_e\) should be
anchored to the Hirata & Padmanabhan freeze-out, and intermediate destruction
during the high-redshift leg should not be silently set to zero.

### Annotated papers — radiation and the intermediates

| Paper | Supported result | Method / domain | Limitations; relevance |
|---|---|---|---|
| [Lepp & Shull 1984, ApJ 280, 465](https://doi.org/10.1086/162013) | Gas-phase chemistry at \(z=300\)–30 gives H₂/H \(\approx10^{-6}\); in spherical collapse molecular cooling holds \(T\approx400\)–1500 K over 12 decades of density until lines go optically thick. | One-zone expanding universe + spherical collapse; CMB-only radiation field. | Pre-\(\Lambda\)CDM cosmology/rates; no recombination distortion. The “standard calculation” later corrections modify. |
| [Palla, Salpeter & Stahler 1983, ApJ 267, 632](https://doi.org/10.1086/161231) | Three-body reactions convert virtually all gas to H₂ by \(n\approx10^{12}\ {\rm cm^{-3}}\) over wide initial conditions in pressure-free collapse. | One-zone/spherical collapse, high density. | Pure hydrogen, no external radiation; three-body rate later found very uncertain at low \(T\). Contrast case: at \(n\gtrsim10^8\)–\(10^9\ {\rm cm^{-3}}\) collisional formation bypasses the intermediates and photodetachment stops being the bottleneck. |
| [Stancil, Lepp & Dalgarno 1998, ApJ 509, 1](https://doi.org/10.1086/306473) | 144-process H/He/D network; significant deuterium fractionation but H₂D⁺ too rare for cosmological consequences (null). Rate fits adopted by Hirata & Padmanabhan. | One-zone non-equilibrium chemistry. | Thermal CMB; LTE photodissociation for molecular ions. Related work shows CMB-stimulated radiative association enhances HeH⁺ up to threefold at \(z\sim2300\) but photodissociation caps it — destruction wins. |
| [Hirata & Padmanabhan 2006, MNRAS 372, 1175](https://doi.org/10.1111/j.1365-2966.2006.10924.x) ([arXiv:astro-ph/0606437](https://arxiv.org/abs/astro-ph/0606437)) | Final diffuse \(x_{\rm H_2}\approx6\times10^{-7}\) versus \(2.6\times10^{-6}\) previously; \(\sim99\%\) H⁻, \(\sim1\%\) HeH⁺, \(\sim0.004\%\) H₂⁺. Thermal CMB dominates H⁻ photodetachment at \(z\gtrsim140\); recombination distortion dominates near 1 eV at \(67\lesssim z\lesssim127\); production peaks \(z\approx62\). Non-LTE H₂⁺ levels (423 bound levels tracked) make effective photodissociation far faster than LTE. Nulls: no pre-stellar H₂ dissociation, negligible chemical heating, \(x_e\) unaffected. | Analytic/one-zone expanding universe, \(\Lambda\)CDM, steady-state H⁻, level-resolved H₂⁺, computed distortion spectrum. | Diffuse gas only — no collapse, shielding or density enhancement, so the density at which associative detachment wins is not computed. Helium recombination distortion omitted on optical-depth grounds (stated expectation). The central Q2 paper; sets Paper I initial conditions. |
| [Coppola et al. 2011, ApJS 193, 7](https://doi.org/10.1088/0067-0049/193/1/7) ([arXiv:1103.3586](https://arxiv.org/abs/1103.3586)) | First vibrationally resolved H₂/H₂⁺ kinetics; strong deviation from Boltzmann populations at low \(z\); H₂ fractional abundance \(5.76\times10^{-7}\) at \(z=10\) (§4). | One-zone expanding universe, state-to-state network; §2 updates H⁻ photodetachment for nonthermal H/He recombination photons following Hirata & Padmanabhan (Table 3). | Fractional-abundance denominator not explicitly verified in the text read; Table 3 fit coefficients not reliably extractable. Agrees with Hirata & Padmanabhan — no discrepancy (corrected). |
| [Coppola et al. 2013, MNRAS 434, 114](https://doi.org/10.1093/mnras/stt1007) ([arXiv:1306.1107](https://arxiv.org/abs/1306.1107)) | Nonthermal H/He-recombination and H₂-cascade photons significantly suppress final H₂, H₂⁺, H₃⁺ and HD abundances versus neglecting them, mainly via H recombination photons at \(z\lesssim100\); He photons matter mainly near \(z\simeq2400\); cascade distortion is a tiny correction. Photoreaction rate §2, eq. (3), in \(\rm s^{-1}\). | Vibrationally resolved one-zone primordial chemistry with computed distortion spectra. | Do not stack this suppression on Coppola et al. 2011's abundance (already includes updated H⁻ rate). Species-by-species primary table not extracted here. |
| [Coppola et al. 2017, MNRAS 470, 4163](https://doi.org/10.1093/mnras/stx1397) ([arXiv:1706.02300](https://arxiv.org/abs/1706.02300)) | Direct photodissociation of H₂, HD, HeH⁺ (§2.1, eq. 3; §3.1, Figs. 2–3): nonzero rates with a nonthermal high-\(z\) tail; nonthermal contribution does not significantly affect fractional abundances at low \(z\) (§3.2, Fig. 4), while adding direct dissociation changes high-\(z\) H₂/HD abundances by up to \(10^4\), later erased. | State-resolved primordial chemistry, thermal + distortion photons. | Numerical H₂/HD rates versus \(z\) are in Fig. 2, not extracted as numbers. “Negligible” applies to the low-\(z\) nonthermal increment, not to direct dissociation at all redshifts. |
| [Shang, Bryan & Haiman 2010, MNRAS 402, 1249](https://doi.org/10.1111/j.1365-2966.2009.15960.x) ([arXiv:0906.4773](https://arxiv.org/abs/0906.4773)) | Critical intensity to suppress H₂ cooling in \(T_{\rm vir}\gtrsim10^4\) K halos: \(J_{21}^{\rm crit}=10^4\)–\(10^5\) (hard spectrum) versus 30–300 (soft spectrum, H⁻ photodetachment doing the work). | 3D AMR collapse, imposed uniform UV background, blackbody spectra. | Idealized spectra; direct-collapse regime, not minihalos; \(J_{21}\) at 13.6 eV hides the \(>0.76\) eV budget. Same H⁻ bottleneck as the CMB, with \(J^{\rm crit}\) spanning \(\sim2.5\) dex by spectrum. |
| [Wolcott-Green, Haiman & Bryan 2011, MNRAS 418, 838](https://doi.org/10.1111/j.1365-2966.2011.19538.x) ([arXiv:1106.3523](https://arxiv.org/abs/1106.3523)) | True Lyman–Werner dissociation rates exceed standard approximations by \(>10\times\) at \(n\lesssim10^4\ {\rm cm^{-3}}\); corrected fit accurate to \(\sim15\%\); \(J^{\rm crit}\) for atomic halos drops \(\sim10\times\). Shielding at \(N_{\rm H_2}\gtrsim10^{14}\ {\rm cm^{-2}}\). | Radiative-transfer post-processing of 3D AMR halos, \(z\sim10\). | Post-processed, not coupled; atomic halos. Why Lyman–Werner feedback is not a single rate coefficient — supports M12's declared-column bracketing. |
| [Sugimura et al. 2016, MNRAS 456, 270](https://doi.org/10.1093/mnras/stv2655) ([arXiv:1509.04562](https://arxiv.org/abs/1509.04562)) | Under soft intense fields (\(T_{\rm rad}\lesssim7000\) K, cut off at 13.6 eV) the H₂⁺ channel dominates H₂ formation; LTE H₂⁺ populations underestimate \(J_{21}^{\rm crit}\) by a factor of a few for soft spectra, no effect for hard spectra (null). | One-zone collapse, vibrationally resolved H₂⁺, diluted blackbody. | Blackbody spectra; no shielding geometry. Channel dominance is spectrum-dependent — a falsifiable control: vary \(T_{\rm rad}\) at fixed \(J_{21}\). |
| [Kulkarni, Visbal & Bryan 2021, ApJ 917, 40](https://doi.org/10.3847/1538-4357/ac08a3) ([arXiv:2010.04169](https://arxiv.org/abs/2010.04169)) | Critical halo mass scales \((1+z)^{-1.58}\) with no Lyman–Werner/streaming; Lyman–Werner steepens it to \((1+z)^{-5.7}\); streaming raises it but flattens the scaling; combined effects are not multiplicative. | 3D ENZO AMR, large halo sample, self-shielding included. | Statistical cold-gas definition of \(M_{\rm crit}\); uniform background. Whether its network includes soft-continuum H⁻ detachment was not checked — do not cite it for that. Population size of the stellar effect, for contrast with the uniform pre-stellar fields. |

## 3. Compression, dynamical heating and the time available

### Synthesis

Compression is double-edged. Adiabatic and shock heating to
\(T_{\rm vir} \sim 10^3\) K is what makes the H⁻ channel fast enough to build
\(x_{\rm H_2} \sim 10^{-4}\)–\(10^{-3}\); the same halo growth supplies
dynamical heating that opposes cooling. Yoshida et al. (2003) quantify the
race: in a merger of two \(5\times10^5\,h^{-1}M_\odot\) halos at \(z=20\)
(\(T_{\rm vir} \sim 2300\) K), progenitor gas has \(f_{\rm H_2} \sim 8\times10^{-5}\)
but needs \(\sim2\times10^{-4}\) to cool — a factor \(\sim2.5\) shortfall —
while the H₂ formation time is comparable to the halo dynamical time; even
\(\sim20\%\) mass growth per unit redshift then gives net heating, and their
most massive example grows sevenfold from \(z=20\) to 17 with no cold cloud at
all. O'Shea & Norman (2007) confirm the consequence statistically: threshold
masses scatter over roughly \(1.5\)–\(7\times10^5\,M_\odot\) because slowly
assembled halos cool at lower mass. Schauer et al. (2019, 2021) put modern
numbers on the transition width: the least massive halo with cold gas is
\(5\times10^5\,M_\odot\) but a majority cool only above
\(1.6\times10^6\,M_\odot\); each \(1\sigma\) of baryon–dark-matter streaming
raises both by a factor of a few, and at \(\ge3\sigma\) minihalo cooling is
suppressed entirely. Greif et al. (2011) show streaming also prevents central
density accumulation — shortening effective residence at cooling densities, not
just adding heat.

The dense phase itself has a bottleneck rather than a single density. Gas must
first accumulate near \(n_{\rm H} \sim 1\)–\(100\ {\rm cm^{-3}}\) long enough to
form H₂, then cool toward the loitering state (\(T \sim 200\) K,
\(n \sim 10^3\)–\(10^4\ {\rm cm^{-3}}\)), where H₂ cooling saturates at the
non-LTE/LTE transition and contraction becomes quasi-hydrostatic until a Jeans
mass accumulates (Bromm et al. 2002). Free-fall times there are short
(\(t_{\rm ff} \approx 5.1\) Myr at \(100\ {\rm cm^{-3}}\), \(0.51\) Myr at
\(10^4\ {\rm cm^{-3}}\), up to composition factors), but loitering can extend
residence beyond one free-fall time. Continued compression after loitering
reheats the gas (effective \(\gamma \approx 1.1\) in Omukai & Nishi 1998's
spherical collapse) until three-body formation and, much later, continuum
opacity take over. Cooling is a trajectory, not a switch — the same point M12
makes with its prescribed ramps and late heating pulse, and M13 with its
release tests.

Three cautions keep the claim honest. Machacek, Bryan & Abel (2001) find the
cooled gas fraction depends mainly on virial mass and UV flux with remarkably
little scatter — a halo-integrated diagnostic, but a counterweight to strong
history claims. Visbal et al. (2014), in one-zone models with halo growth and
a time-dependent Lyman–Werner background, find “cooling in the past” under a
previously weaker background is a relatively small effect: not every history
effect is large. And Lenoble, Commerçon & Rosdahl (2024), the strongest recent
partial null, find a clump-hosting threshold near \(7\times10^5\,M_\odot\) and
H₂ mass fraction \(\sim2\times10^{-4}\) with halo history and accretion rate
playing a minor role in their sample — though at fixed mass near
\(10^6\,M_\odot\) clump hosts do tend to accrete more slowly, and a
Yoshida-style critical accretion rate separates populations above
\(\sim5\times10^5\,M_\odot\). The reconciliation is that dynamical heating is
real near threshold, but once mass and H₂-fraction thresholds are crossed,
prior history may add little predictive power for clump presence at a snapshot.
That is precisely why a Paper I claim should be framed at fixed compression
and heating history, near the heating–cooling balance, rather than as a
universal memory effect.

Method classes matter for what each result can support. Analytical/one-zone
models (Tegmark et al. 1997; Omukai 2001; Johnson & Bromm 2006; Glover & Abel
2008; Visbal et al. 2014) isolate mechanisms and thresholds but prescribe the
density/heating history — exactly M12's scope and limit. One-dimensional
spherical hydrodynamics (Omukai & Nishi 1998; Nagakura & Omukai 2005) couples
chemistry to collapse but assumes symmetry and no assembly. Three-dimensional
cosmological simulations (Abel et al. 2002; Yoshida et al. 2003; O'Shea &
Norman 2007; Schauer et al. 2019/2021; Kulkarni et al. 2021; Lenoble et al.
2024) include assembly, geometry and scatter, but classify outcomes by
halo-integrated proxies (cold dense gas, clump presence) and rarely vary the
initial \(x_{\rm H_2}\)/\(x_e\) as a controlled intervention. No study found in
this map does the controlled parcel experiment Paper I proposes.

### Annotated papers — compression and heating

| Paper | Supported result | Method / domain | Limitations; relevance |
|---|---|---|---|
| [Omukai & Nishi 1998, ApJ 508, 141](https://doi.org/10.1086/306395) | Near-self-similar spherical collapse; three-body reactions make an inner \(\sim1\,M_\odot\) fully molecular; hydrostatic core \(\sim5\times10^{-3}\,M_\odot\); post-loitering reheating track \(\gamma_{\rm eff}\approx1.1\). | 1D spherical hydrodynamics with chemistry and line/continuum transfer; isolated cloud. | Symmetry; no mergers, angular momentum or radiation. Assumes collapse already underway. High-density end of a parcel history. |
| [Barkana & Loeb 2001, Phys. Rep. 349, 125](https://doi.org/10.1016/S0370-1573(01)00019-9) ([arXiv:astro-ph/0010468](https://arxiv.org/abs/astro-ph/0010468)) | Scaling framework: first sources \(z\sim30\); minihalo \(T_{\rm vir}\sim10^3\) K, below the \(\sim10^4\) K atomic threshold, so H₂ must cool; \(T_{\rm vir}\propto M^{2/3}(1+z)\). | Analytical review. | Pre-dates statistical 3D suites; threshold is not sharp. Clean source for why compression to \(500\)–2000 K both enables and opposes cooling. |
| [Machacek, Bryan & Abel 2001, ApJ 548, 509](https://doi.org/10.1086/319014) ([arXiv:astro-ph/0007198](https://arxiv.org/abs/astro-ph/0007198)) | No Lyman–Werner flux: first collapse \(z\sim30\), \(M_{\rm vir}\sim1.4\times10^5\,M_\odot\); cooled fraction depends mainly on virial mass and UV flux with remarkably little scatter. | 3D AMR, nine-species chemistry, cosmological initial conditions. | Small sample; uniform optically thin UV. Null-ish counterweight: mass plus radiation captures the halo-integrated outcome; does not prove parcel histories converge. |
| [Yoshida, Abel, Hernquist & Sugiyama 2003, ApJ 592, 645](https://doi.org/10.1086/375810) ([arXiv:astro-ph/0301645](https://arxiv.org/abs/astro-ph/0301645)) | Halos \(10^5\)–\(10^6\,M_\odot\) at \(z\approx25\)–30; critical mass \(\approx5\times10^5\,h^{-1}M_\odot\), weak \(z\)-dependence for \(z>16\). Dynamical heating delays cooling in rapidly growing halos; merger example needs \(f_{\rm H_2}\) \(8\times10^{-5}\to2\times10^{-4}\) while heating continues; Lyman–Werner flux \(J>10^{-23}\ {\rm erg\,s^{-1}cm^{-2}Hz^{-1}sr^{-1}}\) makes cooling inefficient. Analytic critical-H₂ estimates are compromised by the heating interplay. | 3D cosmological SPH, nine-species non-equilibrium chemistry, plus analytic heating criterion. | Resolution and cosmology dated (\(\sigma_8=0.9\)); heating rate assumes gas tracks \(T_{\rm vir}\), checked to a factor \(\sim2\). The central Q3 paper: a race, not a static cooling time. |
| [O'Shea & Norman 2007, ApJ 654, 66](https://doi.org/10.1086/509250) ([arXiv:astro-ph/0607013](https://arxiv.org/abs/astro-ph/0607013)) | Twelve AMR zooms, \(33>z>19\), no UV background: threshold mass scatters \(\sim1.5\)–\(7\times10^5\,M_\odot\) with assembly rate; accretion rates vary \(\sim10^{-4}\)–\(10^{-2}\,M_\odot\,{\rm yr^{-1}}\); cores do not fragment. | 3D AMR cosmological zooms. | Twelve objects; no Lyman–Werner/streaming. Independent 3D confirmation that assembly rate moves the effective threshold at fixed mass. |
| [Wise & Abel 2007, ApJ 665, 899](https://doi.org/10.1086/520036) | In \(T_{\rm vir}\sim10^4\) K protogalaxies, virial shocks sit near \(r_{\rm vir}\) for void inflow while filaments penetrate to \(\sim0.5\,r_{\rm vir}\) (cooling: \(\sim r_{\rm vir}/3\)); turbulent Mach numbers \(\sim1\)–3 driven by mergers. | 3D AMR cosmology, optically thin primordial cooling. | Atomic-cooling regime, more massive than H₂ minihalos; do not transfer turbulence numbers uncritically. Compression is geometrically non-uniform; a parcel model needs an explicit heating prescription. |
| [Greif et al. 2011, ApJ 736, 147](https://doi.org/10.1088/0004-637X/736/2/147) | Streaming \(\sim1\ {\rm km\,s^{-1}}\) at \(z\sim20\) reduces halo gas fractions and central densities, raises the cooling mass \(\sim3\times\), delays formation \(\Delta z\sim4\), and can cut cooling minihalo numbers by up to tenfold. | Moving-mesh AREPO cosmology. | Coherent imposed streaming; sample-dependent. Extra kinetic input shortens residence at cooling densities, not just instantaneous heating. |
| [Visbal et al. 2014, MNRAS 445, 107](https://doi.org/10.1093/mnras/stu1710) | With halo growth and an evolving Lyman–Werner background, “cooling in the past” is a relatively small effect unless the background grows faster than \(J_{\rm LW}(z)\propto10^{-z/5}\); self-consistent background impact at \(z=15\)–50 is modest. | Zero-dimensional one-zone halo-centre model with analytic growth and shielding. | No geometry, discrete merger shocks or parcel exchange. Null: history matters, but this history effect is small — a falsification-style comparison. |
| [Schauer et al. 2019, MNRAS](https://doi.org/10.1093/mnras/stz013) ([arXiv:1811.12920](https://arxiv.org/abs/1811.12920)); [Schauer et al. 2021, MNRAS 507, 1775](https://doi.org/10.1093/mnras/stab1953) ([arXiv:2008.05663](https://arxiv.org/abs/2008.05663)) | No streaming: least massive cold-gas halo \(5\times10^5\,M_\odot\), majority cooling only above \(1.6\times10^6\,M_\odot\). Streaming raises both by a factor of a few per \(1\sigma\); \(\ge3\sigma\) suppresses minihalo cooling completely. Streaming moves \(M_{\rm min}\) more than Lyman–Werner; effects roughly additive. | Cosmological AREPO volumes resolving \(10^5\,M_\odot\) minihalos; 2021 adds Lyman–Werner shielding. | Cold-gas proxy, not resolved stars; uniform backgrounds. The factor \(\sim3\) transition width is where initial-chemistry differences could plausibly matter. |
| [Lenoble, Commerçon & Rosdahl 2024, A&A 685, A7](https://doi.org/10.1051/0004-6361/202347918) ([arXiv:2401.16821](https://arxiv.org/abs/2401.16821)) | Clump-hosting threshold \(\simeq7\times10^5\,M_\odot\), H₂ mass fraction \(\simeq2\times10^{-4}\); headline: halo history and accretion rate play a minor role. Nuance: near \(10^6\,M_\odot\) hosts accrete more slowly, and a critical accretion rate \(\dot M_{\rm crit}\propto M_{\rm vir}^{5/3}\) separates populations above \(\sim5\times10^5\,M_\odot\). Tracks show adiabatic heating, H₂ cooling near \(1\)–\(1.5\times10^3\) K balanced by accretion heating, then reheating as H₂ formation saturates. | Large RAMSES AMR volume, KROME thermochemistry including HD, snapshots to \(z=18\). | One volume/cosmology; snapshot accretion rates; clump definition. Strongest recent partial null against overclaiming assembly-history control. |


## 4. What is already answered

The following Paper I–adjacent questions are settled well enough that a new
paper should cite them rather than re-derive them:

- **Relic abundances.** Diffuse freeze-out \(x_{\rm H_2}\approx6\times10^{-7}\)
  with recombination photons (Hirata & Padmanabhan 2006), residual
  \(x_e\sim2\!-\!3\times10^{-4}\) (Galli & Palla 1998; Hirata & Padmanabhan
  2006). Relic molecules alone cannot cool a minihalo.
- **In-situ production and saturation.** H₂ is made after virialization
  heating; production is logarithmic in time and saturates in the
  electron-depletion regime, largely independent of initial ionization
  (Tegmark et al. 1997).
- **Convergence in collapse.** Free-fall and virialization tracks converge to
  the loitering state across wide initial conditions (Omukai 2001; Bromm et
  al. 2002; Abel et al. 2002; Yoshida, Omukai & Hernquist 2008), and
  three-body formation erases trace history at \(n\gtrsim10^8\ {\rm cm^{-3}}\)
  (Palla et al. 1983; Abel et al. 2002).
- **The HD bifurcation.** Prior ionization/shocks can push gas past
  \(\sim150\) K into HD cooling toward the CMB floor; without an ionized phase
  HD is unimportant for the first stars (Johnson & Bromm 2006; Nagakura &
  Omukai 2005; McGreer & Bryan 2008).
- **Pre-stellar radiation.** CMB H⁻ photodetachment at \(z\gtrsim140\),
  recombination-distortion suppression at \(67\lesssim z\lesssim127\), H₂⁺
  channel negligible in diffuse gas, no pre-stellar H₂ dissociation, no
  back-reaction on \(x_e\) (Hirata & Padmanabhan 2006; Tegmark et al. 1997
  with the H₂⁺ caveat).
- **Dynamical heating and threshold scatter.** Accretion/merger heating delays
  cooling in rapidly growing halos (Yoshida et al. 2003; O'Shea & Norman
  2007); the cooling threshold is a transition band, roughly
  \(5\times10^5\) to \(1.6\times10^6\,M_\odot\) without streaming/Lyman–Werner
  (Schauer et al. 2019), raised by streaming and Lyman–Werner backgrounds
  (Greif et al. 2011; Kulkarni et al. 2021).
- **Initial-abundance sensitivity, separately.** Lowering initial/residual
  electron fraction delays cooling/collapse, systematically (Latif & Khochfar
  2025) and in binary form (Wise & Abel 2007, ApJ 671); varying initial H₂ in
  a matched top-hat collapse is erased after virialization (Fuller & Couchman
  2000, null). Analytic sensitivity/insensitivity regimes are in Tegmark et
  al. (1997, eqs. 15–17). A claim to be first to show initial ionization or H₂
  changes cooling time or recollapse delay is therefore not defensible.
- **Stellar radiation structure.** Lyman–Werner self-shielding and its
  geometry dependence (Wolcott-Green et al. 2011); spectral-softness control
  of H⁻ photodetachment and \(J_{21}^{\rm crit}\) spanning orders of magnitude
  (Shang et al. 2010; Sugimura et al. 2016).

Negative and null findings that bound any memory claim, collected:

- Ortho:para ratio treatment makes no practical difference (Glover & Abel
  2008).
- H₂D⁺ fractionation has no cosmological consequence (Stancil et al. 1998);
  CMB-stimulated HeH⁺ formation does not rescue the channels.
- Fossil-H II entropy can prohibit later minihalo cooling despite enhanced
  \(x_e\) (Oh & Haiman 2003); neighbouring minihalo centres may never be
  ionized at all (Alvarez et al. 2006).
- HD cooling is marginal in most unperturbed \(10^5\)–\(10^6\,M_\odot\) halos
  but equals or surpasses H₂ cooling in McGreer & Bryan's (2008, abstract,
  §3.1, Table 2, Fig. 11) lowest-mass unperturbed halos, lowering
  \(T_{\rm min}\) to 66–103 K (Halo3/Halo4) and reducing inferred accreted
  mass by about a factor of 6 (accretion-rate inference, e.g.
  \(\sim300\to50\,M_\odot\) at an assumed \(10^5\) yr accretion time, not a
  simulated final stellar mass). In ionized halos HD dominates at
  \(n=10^2\)–\(10^6\ {\rm cm^{-3}}\) and cools gas to the CMB temperature,
  but H₂ retakes at higher density and the accretion-rate effect is at most
  about a factor of 2.
- Cooled fraction shows little scatter at fixed mass and UV flux (Machacek et
  al. 2001); time-dependent Lyman–Werner history is a small effect (Visbal et
  al. 2014); halo history/accretion rate are minor discriminators at fixed
  mass and H₂ fraction in a large modern sample (Lenoble et al. 2024).
- Chemical/rotational heating of diffuse gas and pre-stellar H₂
  photodissociation are negligible (Hirata & Padmanabhan 2006).

## 5. The defensible gap, narrowed

**Recommendation (2026-12-21 deep review): narrow the novelty claim; do not
retain it as first stated, and do not abandon it.** The broad claim — first to
show that initial ionization or H₂ abundance changes cooling time or
recollapse delay — is disproved by Latif & Khochfar (2025), Wise & Abel
(2007, ApJ 671), Fuller & Couchman (2000) and Tegmark et al. (1997). What
survives is the narrow conjunction. Defensible wording:

> *We predict the shift in first-cooling time caused by independently
> prescribed initial electron and molecular fractions under matched external
> forcing, with first crossing distinguished from persistence, and test its
> importance against an independently specified residence-time distribution.*

No study found in the §10 search does all of: (1) independently/factorially
vary initial \(x_{\rm H_2}\) and \(x_e\); (2) hold compression, heating and
external forcing matched while doing so; (3) report a defined first-cooling
time shift \(\Delta t_{\rm cool}(x_{{m H_2},0},x_{e,0})\) distinguished
from persistence; and (4) compare that shift with an independently specified
dense-residence-time distribution \(P(t_{\rm residence})\). Indeed no
published \(P(t_{\rm residence})\) for dense primordial parcels was found at
all (§9). This remaining gap is inference from the searched literature, not
proof of global absence.

Existing convergence results assume quasi-static virialization or free-fall
collapse, where the parcel has several recombination times at densities where
the H⁻ channel operates and reaches the saturated abundance. Existing 3D
suites vary assembly, streaming and radiation, but classify halo-integrated
outcomes; the abundance-varying precedents vary one initial fraction at a
time, usually to extreme values, and let forcing diverge. The unmapped regime
is therefore specific:

- compression faster than, or comparable to, the H₂ formation/recombination
  time, so saturation is not reached — finite-time survival here is a
  **hypothesis pending a direct test**: Tegmark et al.'s eq. (16) at a fixed
  deadline still depends logarithmically on \(x_0\) and \(n\), eq. (17) is a
  characteristic/electron-depletion abundance, and neither imposes matched
  compression/heating, a residence deadline, or thermal feedback;
- finite residence at cooling densities, with an explicit end to the dense
  phase and first crossing distinguished from persistence;
- near the heating–cooling balance identified by Yoshida et al. (2003), where
  a factor \(\sim2.5\) in \(f_{\rm H_2}\) was the difference between cooling
  and continued dynamical heating;
- physically reachable joint initial states only (§8): pristine diffuse gas
  does not occupy an independent \((x_{\rm H_2},x_e,T,n)\) hypercube, so
  independently dialled abundances are a labelled sensitivity experiment, not
  a physical population, unless the prior history that produced them is
  carried along;
- separating three distinct memories that the literature often bundles:
  molecular abundance, electron abundance, and entropy/adiabat (Oh & Haiman
  2003 show the third can cancel the second).

**M12 and M22 scopes, kept distinct.** M12's baseline and `fewer_electrons`
cases first enter the cold screen at 2.089 and 2.661 Myr respectively and both
end cold: that motivates a timing test and does not establish sensitivity to
the starting H₂ fraction. M22 Step 0 (designed, not run) varies the H₂ seed
(0.1, 1, 10 \(\times 4\times10^{-10}\) at \(z=200\)) and thermal CMB
photo-rates for H⁻/H₂⁺ through a mean-density leg to \(z=30\) and three
compression fixtures at fixed \(z=30\), with no independent initial-electron
sweep. Neither, alone or together, is the factorial matched-forcing test
above.

A paper that maps the survival/erasure boundary in
\((n_{\rm H}, T, z, \text{compression rate}, \text{residence time},
\text{radiation spectrum})\), with rate uncertainties bracketed following
Glover & Abel (2008) and importance assessed against explicit residence-time
scenarios (§9), would be defensible. A paper claiming a universal
chemical-memory effect, priority for initial-abundance sensitivity, or
re-deriving the relic abundance, loitering state or HD bifurcation, would not.
Whether the effect, if present in that regime, improves prediction of later
bound cores is Paper II's question, not this one's; a cold parcel alone
establishes neither a bound core nor a star (M13).

### Comparisons that could falsify the working idea

These are literature-motivated test designs, not authorized runs:

1. **Identical-history pairs.** Same compression/heating/residence history,
   initial \(x_{\rm H_2}\) varied over the physically motivated range
   (\(6\times10^{-7}\) relic, \(\times10\), \(\times100\)) at fixed \(x_e\),
   and vice versa. If cooling status and crossing time never change outside
   rate-uncertainty brackets, the memory claim fails in that regime. The M22
   Step 0 screening trigger (abundance ratio strictly above 1.5, or a change
   in cooling status/crossing) is one such pre-declared criterion; it applies
   to that test only.
2. **Compression-rate sweep.** Vary compression time across the
   formation/recombination time at fixed endpoints. The literature predicts
   erasure for slow compression (saturation) — if erasure also holds for the
   fastest physically motivated compressions, there is no gap.
3. **Residence truncation.** End the dense phase at varied times. Memory that
   only appears with unlimited residence is the already-known loitering
   convergence, not a new effect.
4. **Spectrum at fixed \(J_{21}\).** Vary radiation hardness (soft continuum
   versus Lyman–Werner only) following Shang et al. (2010) and Sugimura et al.
   (2016). If outcomes track \(J_{21}\) alone, the H⁻/H₂⁺ intermediate
   distinction — and part of the Paper I motivation — is unnecessary.
5. **High-redshift leg on/off.** Compare histories starting at \(z=200\) with
   and without CMB + recombination-distortion photodetachment of H⁻. If the
   \(z=30\) state is unchanged, Hirata & Padmanabhan suppression does not
   propagate into compression histories and should be cited as initial
   conditions only.
6. **Rate bracketing.** Repeat pairs at the edges of the Glover & Abel (2008)
   rate uncertainties (associative detachment, mutual neutralization,
   H₂–H⁺/e⁻ cooling). An effect smaller than the rate bracket is not yet a
   result.
7. **Entropy control.** Repeat the enhanced-\(x_e\) case at the higher adiabat
   of fossil-H II gas (Oh & Haiman 2003). If the cooling advantage vanishes,
   electron memory cannot be quoted without its thermal counterpart.

## 6. Reviews and provenance

- Bromm & Yoshida (2011), “The First Galaxies”, ARA&A 49, 373,
  [doi:10.1146/annurev-astro-081710-102608](https://doi.org/10.1146/annurev-astro-081710-102608),
  [arXiv:1102.4638](https://arxiv.org/abs/1102.4638) — minihalos
  \(\sim10^6\,M_\odot\) at \(z\sim20\)–30, feedback delays of a few
  \(\times10^7\) yr.
- Glover (2013), “The First Stars” (review chapter) — source for the
  logarithmic H₂ growth, low- versus high-ionization tracks, \(\sim150\) K HD
  threshold and loitering masses summarized in §1. Review, not primary
  evidence.

Prepared 2026-12-21 from primary sources opened that day. Journal DOIs for
Galli & Palla (1998), Nagakura & Omukai (2005) and Alvarez et al. (2006) were
not verified on a primary page and are given as arXiv links instead. Readings
flagged uncertain in the tables: Tegmark et al.'s saturation coefficient,
Nagakura & Omukai's halo-mass threshold (secondary summary), Coppola et al.
2011's fractional-abundance denominator and Table 3 coefficients, Kulkarni et al.'s soft-continuum network treatment,
and the factor-of-two abundance-definition differences across papers.

## 7. Five closest precedents: comparison table

Ranked by closeness to the narrowed claim in §5, from the 2026-12-21
citation chase (§10). “Matched forcing” means compression/heating/external
forcing held fixed while initial abundances change, not merely matched
initial conditions whose subsequent forcing then diverges.

| Rank / study | Inputs independently varied | Temperature responds? | What ended integration; timing criterion | First crossing vs. persistence | Already answers | Remaining difference |
|---|---|---|---|---|---|---|
| **1. Latif & Khochfar 2025**, MNRAS Letters 538, L76, [doi:10.1093/mnrasl/slaf014](https://doi.org/10.1093/mnrasl/slaf014), [arXiv:2412.02763](https://arxiv.org/abs/2412.02763); §§2–3, Fig. 1, Figs. 2–5 | Initial residual \(f_e=10^{-4}\)–\(10^{-10}\) only; four halos, 28 Enzo runs. Initial \(x_{\rm H_2}\) not varied. | Yes, fully coupled. | Baryonic-collapse onset/collapse redshift; no explicit first-cooling threshold. | Not distinguished. | How much lowering initial \(x_e\) delays collapse, in \(\Delta z\), Myr and halo mass; atomic-cooling saturation at \(f_e\lesssim10^{-8}\). | Extreme values; no \(x_{\rm H_2}\) scan; forcing diverges with halo growth; no residence distribution; \(f_e\) denominator unstated, fiducial \(10^{-4}\) vs. \(2\times10^{-4}\) inconsistency. |
| **2. Fuller & Couchman 2000**, ApJ 544, 6, [doi:10.1086/317187](https://doi.org/10.1086/317187), [arXiv:astro-ph/0003079](https://arxiv.org/abs/astro-ph/0003079); §3.2, eqs. 12–13, Fig. 7 | Initial H₂ \(2\times10^{-6}\) vs. \(\sim10^{-4}\), plus \(10^{-8}\) run. \(x_e\) not varied. | Yes. | Post-virialization final state; \(t_{\rm cool}<t_{\rm dyn}\) near \(f_{\rm H_2}\sim5\times10^{-4}\). | Not distinguished; no \(\Delta t\). | Matched-collapse H₂ sensitivity over \(\sim50\times\) (\(10^4\times\) with third run): **null**, erased after virialization. | One top-hat history; no \(x_e\), timing shift, residence distribution, or fast-compression/finite-residence regime. |
| **3. Wise & Abel 2007**, ApJ 671, 1559, [doi:10.1086/522876](https://doi.org/10.1086/522876), [arXiv:0707.2059](https://arxiv.org/abs/0707.2059); Table 1, Figs. 2, 4 | Residual electrons \(\sim10^{-4}\to10^{-12}\), crossed with Lyman–Werner flux, two realizations. Initial \(x_{\rm H_2}\) not varied. | Yes. | Collapse overdensity \(10^7\); collapse redshift. | No. | Matched-realization collapse delay from extreme \(x_e\) removal (\(\Delta z=11.0, 7.7\) at zero Lyman–Werner, inferred from Table 1), plus electron regeneration by collisional ionization. | Binary extreme \(x_e\); collapse endpoint, not first cooling; no residence distribution. |
| **4. Tegmark et al. 1997**, ApJ 474, 1, [doi:10.1086/303434](https://doi.org/10.1086/303434), [arXiv:astro-ph/9603007](https://arxiv.org/abs/astro-ph/9603007); §3, eqs. 12–17, Fig. 1 | Analytically \(x_0\) and \(f_0\) explicit; numerically mass/\(z_{\rm vir}\)/cosmology at fixed \(x_0=3\times10^{-4}\). No \(x_0\times f_0\) scan. | No in eqs. 15–17 (fixed \(T,n\)); yes in §4 model. | Cool within a Hubble time: \(f(\tau_h)\) vs. \(f_c(T)\); \(f\sim5\times10^{-4}\) rule, molecules per H nucleus. | Not distinguished; Hubble time is the only comparator. | Analytic build-up \(f(t)=f_0+(k_m/k_1)\ln(1+x_0nk_1t)\) and electron-depletion insensitivity regime. | No temperature-responding matched \(\Delta t_{\rm first\,cool}\); \(f_0\) additive and unscanned; no residence distribution. |
| **5. Visbal et al. 2014**, MNRAS 445, 107, [doi:10.1093/mnras/stu1710](https://doi.org/10.1093/mnras/stu1710), [arXiv:1402.0882](https://arxiv.org/abs/1402.0882); §2.1 eqs. 1–2, §2.3 eq. 6, Figs. 3–5 | Lyman–Werner history, halo mass, 100 Monte Carlo merger histories per bin. Initial chemistry fixed. | Partly prescribed (reset to \(T_{\rm vir}\) on \(\ge1\%\) growth). | Fixed \(z=25\) (self-consistent \(z=15\)–50); cooled if \(t_{\rm cool}<0.25\,t_H\) at any previous redshift. | Explicitly first-crossing (“cooled at any time in the past”); persistence not required. | Whether a history shift matters against a distribution, with a null for slow forcing evolution (\(\alpha_{\rm LW}>5\)); self-consistent effect \(<30\%\) on cooled fraction. | Distributed quantity is merger history and varied input is radiation history — opposite design; no initial-chemistry or residence-time comparison. |

Near-misses that bound the claim without answering it: Omukai (2001) matched
one-zone collapse with radiation, not initials, varied and track convergence;
Johnson & Bromm (2006) binary shocked/pristine histories with an HD threshold
and a relic case where crossing the threshold still does not reach
\(T_{\rm CMB}\) under adiabatic heating; Oh & Haiman (2002) relaxation null,
\(x_{\rm H_2}\sim10^{-3}\) almost independent of initial \(n,T\) for
\(T_{\rm vir}>10^4\) K; Susa & Kitayama (2000) electron fraction converging
regardless of initial conditions; Glover & Abel (2008) matched-dynamics rate
sensitivity from fully ionized initials; Yoshida et al. (2003), Schauer et
al. (2019, 2021), Kulkarni et al. (2021) and Lenoble et al. (2024)
snapshot/population thresholds with initials fixed; \(J_{\rm crit}\) studies
(Shang et al. 2010; Latif et al. 2014; Sugimura et al. 2016) varying forcing,
including near-independence from realistic initial conditions. Full
near-miss list with loci is in the search record summarized in §10.

## 8. Physically reachable joint initial states

Pristine diffuse gas lies close to a narrow cosmological history track; it
does not occupy an independent \((x_{\rm H_2},x_e,T,n_{\rm H})\) hypercube.
Here \(x_i=n_i/n_{\rm H,total}\) (proper densities), so fully molecular gas
has \(x_{\rm H_2}=0.5\). Mean hydrogen density
\(\bar n_{\rm H}(z)\simeq1.9\times10^{-7}(1+z)^3\ {\rm cm^{-3}}\) for
\(\Omega_bh^2\simeq0.0224\), \(X_{\rm H}\simeq0.76\); an overdensity \(\delta\)
multiplies \(n_{\rm H}\) by \(1+\delta\) and, before shock heating, raises
\(T_{\rm gas}\) roughly as \((1+\delta)^{2/3}\) subject to Compton coupling.

| State | \(n_{\rm H}\) (proper \({\rm cm^{-3}}\)) | \(T_{\rm gas}\) | \(x_e\) | \(x_{\rm H_2}\) | Status |
|---|---:|---:|---:|---:|---|
| Diffuse, \(z=200\), mean density | \(\simeq1.55\) | \(\approx T_{\rm CMB}\simeq548\) K (coupled until \(z\sim130\)–150; Hirata & Padmanabhan give \(T_m/T_{\rm CMB}\simeq0.94\) at \(z=300\)) | \(\sim2\)–\(4\times10^{-4}\) | \(\ll6\times10^{-7}\); \(10^{-9}\)–\(10^{-8}\) is an inference, not a tabulated value | Direct, except \(x_{\rm H_2}(200)\) bound inferred from production peaking at \(z\approx62\) and positive-ion contribution \(4.8\times10^{-9}\) |
| Diffuse, \(z=30\), mean density | \(\simeq5.7\times10^{-3}\) | \(\sim15\)–20 K, well below \(T_{\rm CMB}=84.5\) K after adiabatic decoupling | \(\sim2\times10^{-4}\) | \(\approx6\times10^{-7}\) (Hirata & Padmanabhan; Coppola et al. 2011: \(5.76\times10^{-7}\) fractional abundance at \(z=10\)) | Direct |
| Virializing minihalo, \(z\sim20\)–30, \(10^5\)–\(10^6\,M_\odot\) | Halo mean \(\sim200\times\) cosmic mean; centres \(1\)–\(100\) and above | Heated toward \(T_{\rm vir}\sim500\)–2000 K | Initially residual \(\sim2\times10^{-4}\) if pristine | Relic \(\sim6\times10^{-7}\), then in-situ growth to \(10^{-4}\)–\(5\times10^{-4}\) in successful clouds | Direct (Yoshida et al. 2003; Tegmark et al. 1997) |
| Loitering core | \(\sim10^3\)–\(10^4\) | \(\sim200\)–300 K | Fallen below residual by recombination; no universal value in sources opened | \(\sim5\times10^{-4}\)–\(10^{-3}\), definition-dependent | Direct (Bromm et al. 2002; Abel et al. 2002) |
| Strongly shocked gas | Compressed, model-dependent | \(\gtrsim10^4\) K post-shock, falling | Large transiently, up to order unity for strong shocks; recombination lag | \(\approx0\) initially, then \(10^{-3}\)–\(10^{-2}\) possible in favourable cases | Direct with model-dependent upper end (Johnson & Bromm 2006) |
| Fossil/relic H II gas | Expanded then recollapsing; entropy differs from pristine | \(10^4\) K imposed initially in O'Shea et al. (2005), falling to 1000–2000 K over 20–50 Myr with significant \(x_e\) persisting | \(\gg\) residual transiently | Core \(\sim5\times10^{-3}\) within a few Myr (O'Shea et al. 2005; Nagakura & Omukai 2005) | Direct, but not pristine-neutral; delivery/recollapse not guaranteed (Oh & Haiman 2003; Alvarez et al. 2006) |

Combinations that are **not** pristine initial states: cold diffuse gas at
\(z=30\) with \(x_{\rm H_2}\sim10^{-4}\)–\(10^{-3}\); \(z=200\) gas with
\(T\ll T_{\rm CMB}\) and \(x_{\rm H_2}\sim10^{-4}\); independently random
\((x_{\rm H_2},x_e,T,n)\) over broad ranges. Each silently assumes a prior
compression, heating, shock or ionization episode whose thermal, density and
entropy consequences have been omitted. Such states remain legitimate as a
labelled sensitivity experiment — which is how a factorial Paper I test
should describe them — but population conclusions require weighting by how
often real histories produce them.

## 9. Dense residence times: what is and is not constrained

A parcel residence time above a threshold \(n_{\rm th}\) requires a Lagrangian
identity, entry and exit definitions (upward/downward crossing, sink
accretion, dispersal, halo exit), treatment of multiple entries, snapshot
cadence resolving crossings, censoring at simulation end/sink formation/
resolution change, and a distribution — first cooling is controlled by the
long-residence tail, not only the mean.

**No published residence-time distribution
\(P(t_{\rm res}\mid n_{\rm H}>n_{\rm th})\) for primordial minihalo parcels,
and no standard boundary/exit/censoring definition, was found** in the
2026-12-21 search (§10). What exists instead:

- **Gravitational clocks, not residence times.**
  \(t_{\rm ff}\simeq45\ {\rm Myr}\,(n_{\rm H}/1\ {\rm cm^{-3}})^{-1/2}\):
  4.5 Myr at \(100\ {\rm cm^{-3}}\), 0.45 Myr at \(10^4\ {\rm cm^{-3}}\).
  Pressure, turbulence, rotation and accretion can extend residence beyond
  \(t_{\rm ff}\) (loitering is quasi-hydrostatic); shocks and outflows can end
  it sooner.
- **Halo clocks.** Virial dynamical scales \(\sim0.1\,t_H\) are roughly
  15 Myr at \(z=30\), 20 Myr at \(z=25\), 27 Myr at \(z=20\); minihalos undergo
  several major mergers per Hubble time. These bound heating/disruption
  opportunities, not parcel residence.
- **Snapshot occupation, not persistence.** Schauer et al. (2019, 2021)
  classify a halo by at least one cell with \(n\ge100\ {\rm cm^{-3}}\),
  \(T\le500\) K, \(x_{\rm H_2}\ge10^{-4}\) at a snapshot; Kulkarni et al.
  (2021) use a cold-dense-gas occupation definition of \(M_{\rm crit}\).
  Occupation can reflect long residence, frequent replenishment, or both; the
  qualifying gas need not be the same material at the next snapshot.
  Snapshot cadences were not retrieved in this search, so aliasing/censoring
  could not be quantified.
- **Feedback termination clocks.** Stellar lifetimes \(\sim3\) Myr;
  energetic-supernova dispersal 3–5 Myr; photoevaporation of small minihalos
  in a few tens of Myr under external UV (Nakatani, Fialkov & Yoshida 2020,
  ApJ 905, 151), larger halos roughly ten times longer; fossil-H II chemical
  memory persisting tens of Myr, with O'Shea et al.'s second collapse at
  22.8 Myr. None is a pre-star dense-parcel distribution.
- **Methodological analogues only.** Tracer-based residence/collapse-time
  distributions exist for present-day molecular clouds (e.g. cruise-then-
  collapse, \(\Delta t\sim0.1\,t_{\rm ff}\), right-censored at simulation end).
  Different chemistry, turbulence, fields and feedback; not primordial
  evidence.

Halo averages therefore cannot establish parcel identity, first crossing
versus persistence, entry/exit rates, mass- versus volume-weighted histories,
censoring by sinks/pressure floors/snapshot cadence, halo-membership changes
in mergers, mixing between parcels, boundness, or the long-residence tail
fraction. A first-cooling shift cannot yet be converted into a population
outcome probability from published primordial residence data; Paper I should
present importance as a function of assumed residence time, or bound it with
explicit scenarios from the dynamical, merger, loitering and feedback clocks
above, labelled as assumptions.

## 10. Recommendation and search record

**Recommendation: narrow.** Retain only the §5 conjunction — independently
prescribed initial \(x_{\rm H_2}\) and \(x_e\), matched external forcing,
defined first-cooling shift with persistence distinguished, importance tested
against an independently specified residence-time distribution or explicit
scenarios. Abandon any priority claim for initial-abundance sensitivity,
collapse delay, or chemical memory in general. Direct evidence for the pieces
separately is listed in §§4 and 7; the surviving gap is inference from the
searched literature, not proof of absence.

**Search record, 2026-12-21.** Sources: arXiv full texts/abstracts and
journal pages for the papers named above; citation chasing both ways from
Latif & Khochfar (2025), Fuller & Couchman (2000), Wise & Abel (2007),
Tegmark et al. (1997), Visbal et al. (2014), Omukai (2001), Johnson & Bromm
(2006), Glover & Abel (2008), Yoshida et al. (2003), Nagakura & Omukai
(2005), McGreer & Bryan (2008), Schauer et al. (2019, 2021), Lenoble et al.
(2024), Hirata & Padmanabhan (2006), Coppola et al. (2011, 2013, 2017).
Terms included the named papers/arXiv IDs plus: initial electron/H₂ fraction
sensitivity, cooling/collapse delay, shocked layers, cloud disruption and
finite lifetimes, merger/dynamical heating, recombining and fossil-H II gas,
chemical relaxation, collapse times, time-dependent Lyman–Werner radiation,
residence time / Lagrangian tracers / parcel histories in primordial
minihalos, loitering duration, streaming retention, photoevaporation
lifetime, and reachable joint initial states at \(z=200\) and \(z=30\).

**Coverage gaps and inaccessible material.** No complete ADS citation-graph
sweep was performed; citation chasing used references and citing papers
surfaced by search. Several full texts were rate-limited or OCR-degraded
(notably Tegmark et al. eq. 17's exact coefficient, Coppola et al. 2011
Table 3 coefficients and abundance denominator, Latif & Khochfar's \(f_e\)
denominator and one-zone initial/forcing details, McGreer & Bryan's
ionized-run table, Schauer/Kulkarni snapshot cadences); those items are
flagged in place and not guessed. Older shock-chemistry full texts (Mac Low
& Shull 1986; Susa et al. 1998; Shapiro & Kang 1987 figures) were not opened
in full. Exact diffuse \(x_{\rm H_2}(z=200)\) and \(x_e(z=200)\) were not
tabulated in the primary excerpts opened and are bounded/inferred in §8.
“No study found” statements are therefore search-limited. Terminology risk
remains: if the intended residence time means halo residence, shock-crossing
time, merger interval or dense-phase lifetime specifically, that definition
should be fixed before asserting novelty, as the literature may use other
names.
