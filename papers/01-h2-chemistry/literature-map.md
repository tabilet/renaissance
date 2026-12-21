# Primordial H₂ formation and chemical memory: literature map

**Prepared by Muse (Baxter) for Dots, 2026-12-21**, in reply to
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
hydrogen nucleus. Parts of the literature instead quote \(f\), the fraction of
hydrogen nuclei in molecular form (a factor of two larger), or a mass fraction.
Numbers below are as reported by each paper; do not compare abundances across
papers at better than factor-of-two precision without checking the definition.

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
   variables. Regime (c) is the one the existing literature does not map, and
   it is where a defensible Paper I gap lies (see §5).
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
| [Tegmark et al. 1997, ApJ 474, 1](https://doi.org/10.1086/303434) ([arXiv:astro-ph/9603007](https://arxiv.org/abs/astro-ph/9603007)) | Minimum baryonic mass to cool in a Hubble time falls \(10^6\,M_\odot\) (\(z\sim15\)) to \(5\times10^3\,M_\odot\) (\(z\sim100\)), rises at \(z\gg100\) (CMB photodetaches H⁻), falls again at \(z\gg200\) via H₂⁺ in their treatment. In the electron-depletion regime the final molecular fraction is insensitive to initial ionization; \(f\sim5\times10^{-4}\) cools. | Analytical + ODE chemistry, top-hat virialization, \(z_{\rm vir}\sim15\) to \(>200\); NLTE cooling, \(n_{\rm cr}\sim10^3\)–\(10^4\ {\rm cm^{-3}}\). | Spherical, uniform, dated cosmology/rates; no dynamical heating, streaming or LW background. The original analytic statement of memory erasure; its H₂⁺ branch is superseded (§2). One coefficient in their saturation formula was read from imperfect PDF extraction and should be treated as approximate. |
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

Two cautions follow. First, Hirata & Padmanabhan treat *diffuse* gas. In a
collapsing cloud, associative detachment scales with density and eventually
beats photodetachment, so the suppression factor is density-dependent; that
crossover is not computed in their paper and is one place a parcel-level
calculation can add something. Second, later state-resolved work does not
always include the distortion: Coppola et al. (2011) obtain
\(x_{\rm H_2} \sim 10^{-6}\) with vibrationally resolved kinetics but no
recombination-photon field — a discrepancy to flag, not average over
(their freeze-out epoch/value reading is uncertain).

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
| [Coppola et al. 2011, ApJS 193, 7](https://doi.org/10.1088/0067-0049/193/1/7) ([arXiv:1103.3586](https://arxiv.org/abs/1103.3586)) | First vibrationally resolved H₂/H₂⁺ kinetics; strong deviation from Boltzmann populations at low \(z\); freeze-out \(x_{\rm H_2}\sim10^{-6}\) in their model. | One-zone expanding universe, state-to-state network with CMB. | No recombination-photon distortion, which likely explains the higher abundance versus Hirata & Padmanabhan — unresolved in print. Confirms non-LTE populations matter. |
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
- HD cooling in ionized halos changes the intermediate thermal state but
  probably not final stellar masses (McGreer & Bryan 2008).
- Cooled fraction shows little scatter at fixed mass and UV flux (Machacek et
  al. 2001); time-dependent Lyman–Werner history is a small effect (Visbal et
  al. 2014); halo history/accretion rate are minor discriminators at fixed
  mass and H₂ fraction in a large modern sample (Lenoble et al. 2024).
- Chemical/rotational heating of diffuse gas and pre-stellar H₂
  photodissociation are negligible (Hirata & Padmanabhan 2006).

## 5. The defensible gap

What this map did **not** find is a controlled, parcel-level sensitivity study
of the Paper I working question: *at fixed compression, heating and residence
history, varying only the initial \(x_{\rm H_2}\) and \(x_e\) independently,
where does the difference survive long enough to flip whether the gas cools
before the dense phase ends, and where is it erased?*

Existing convergence results assume quasi-static virialization or free-fall
collapse, where the parcel has several recombination times at densities where
the H⁻ channel operates and reaches the saturated abundance. Existing 3D
suites vary assembly, streaming and radiation, but classify halo-integrated
outcomes and do not intervene on initial abundances. Existing one-zone
sensitivity studies vary radiation or rates, not initial \(x_{\rm H_2}\) versus
\(x_e\) separately across compression rates. The unmapped regime is therefore
specific:

- compression faster than, or comparable to, the H₂ formation/recombination
  time, so saturation is not reached;
- finite residence at cooling densities, with an explicit end to the dense
  phase (the M12 prescribed-history setting, and the M22 Step 0 design of a
  \(z=200\to30\) leg followed by controlled compressions at fixed \(z=30\) —
  a designed sensitivity test, not a result);
- near the heating–cooling balance identified by Yoshida et al. (2003), where
  a factor \(\sim2.5\) in \(f_{\rm H_2}\) was the difference between cooling
  and continued dynamical heating;
- with the density-dependent crossover at which associative detachment beats
  CMB/distortion photodetachment during the high-redshift leg, which Hirata &
  Padmanabhan (2006) do not compute for collapsing gas;
- separating three distinct memories that the literature often bundles:
  molecular abundance, electron abundance, and entropy/adiabat (Oh & Haiman
  2003 show the third can cancel the second).

A paper that maps the survival/erasure boundary in
\((n_{\rm H}, T, z, \text{compression rate}, \text{residence time},
\text{radiation spectrum})\), with rate uncertainties bracketed following
Glover & Abel (2008), would be defensible. A paper claiming a universal
chemical-memory effect, or re-deriving the relic abundance, the loitering
state, or the HD bifurcation, would not — those are answered above, and the
null results in §4 bound the claim from the other side. Whether the effect, if
present in that regime, improves prediction of later bound cores is Paper II's
question, not this one's; a cold parcel alone establishes neither a bound core
nor a star (M13).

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
Nagakura & Omukai's halo-mass threshold (secondary summary), Coppola et al.'s
freeze-out epoch/value, Kulkarni et al.'s soft-continuum network treatment,
and the factor-of-two abundance-definition differences across papers.
