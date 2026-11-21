# Early Research on Primordial Gas Pancakes

## Three questions the literature answers

1. **How does inflow make a sheet?** Gravity can compress a three-dimensional region first along one principal axis. In the Zel’dovich approximation this produces a pancake, a two-dimensional sheet. The approximation starts with pressureless matter. In a gas the compressive flow can form shocks, and pressure and cooling determine the subsequent structure.
2. **Can a shocked primordial sheet cool?** Yes, in suitable models. A strong shock can temporarily increase ionization. As the gas cools and recombines, surviving free electrons catalyze H₂ through H⁻; molecular line emission can then cool the compressed layer. HD can contribute in some cases. Weak, short-lived, or externally irradiated flows need not follow the same track.
3. **Can the sheet make a star?** Analytical and numerical models show a route from a cooling layer to in-plane fragmentation, filaments, and compact bound cores. This establishes physical plausibility under those model conditions. It leaves open the frequency of this route in standard ΛCDM and whether an early, low-contrast feeding patch can be identified before the sheet or core appears.

## Reading list

| Work | Direct relevance | Limit for this project |
|---|---|---|
| [Hirasawa (1969), Formation of Protogalaxies and Molecular Processes in Hydrogen Gas](https://doi.org/10.1143/PTP.42.523) | Early calculation of gas-phase H₂ formation via H⁻ and molecular cooling in contracting primordial gas. | Chemistry and contraction, not a sheet census. |
| [Zel’dovich (1970), Gravitational Instability](https://www.giss.nasa.gov/staff/mway/cluster/zeldovich.pdf) | Gives the pressureless kinematic origin of a sheet from one-axis collapse. | Supplies geometry, not shock chemistry or a gas fragmentation scale. |
| [Doroshkevich, Shandarin & Saar (1978), Spatial Structure of Protoclusters and the Formation of Galaxies](https://academic.oup.com/mnras/article/184/3/643/1061340) | Early gas-dynamical pancake calculation with shocks and fragmentation. | The target is galaxy/protocluster scales, not the first stellar cores. |
| [Shapiro & Kang (1987), Hydrogen Molecules and the Radiative Cooling of Pregalactic Shocks II](https://astronomia.unam.mx/journals/rmxaa/article/view/1987rmxaa..14...58s) | Computes molecular formation, recombination, and cooling behind shocks in primordial gas. | Shock models quantify local thermochemistry rather than the abundance of sheets. |
| [Susa et al. (1998), The Thermal Evolution of the Postshock Layer in Pregalactic Clouds](https://doi.org/10.1143/PTP.100.63) | Follows non-equilibrium postshock chemistry and cooling, suitable as a benchmark for an idealized layer. | Postshock conditions are prescribed. |
| [Nishi et al. (1998), Thermal and Dynamical Evolution of Primordial Gas Clouds](https://arxiv.org/abs/astro-ph/9812136) | The closest historical analogue: planar compression and shocks, H₂ cooling, fragmentation into filaments, and subsequent core formation. | Their illustrative shock-temperature condition and fragmentation scales are model-dependent. |
| [Uehara & Inutsuka (2000), Does Deuterium Enable the Formation of Primordial Brown Dwarfs?](https://pubmed.ncbi.nlm.nih.gov/10688760/) | Examines H₂ and HD chemistry in a shocked sheet and the evolution of a gravitational fragment. | The fragment evolution is idealized; it does not establish the frequency of the channel. |
| [Hirano, Sullivan & Bromm (2018), First Star Formation in Ultra-light Particle Dark Matter Cosmology](https://arxiv.org/html/1706.00435#S3) | Figure 1 compares a compact CDM minihalo to a filament and a sheet in runs with suppressed small-scale matter power and matched initial phases. | The modified runs use different refinement and no subsequent wave dynamics. Their initial matter-spectrum changes differ from smoothing only the neutral gas while holding ΛCDM dark matter fixed. |

## Implications for M01 and M03

See the [M03 geometry and physics handoff](m03-inflow-pancake.md) for the matched comparison and later simulation measurements.

Use the classic pancake as a geometric comparison, not as a preferred outcome. Contrast one-axis and compact inflow at matched initial gas density, scale, and net inward flux. Follow the sheet’s lifetime, surface density, temperature, H₂ abundance, and cooling time relative to retention and compression; test whether a later gravitationally bound gas core forms. Include through-flow and sheet cases that remain core-free.

Keep three lengths distinct: the upstream neutral-gas Jeans or thermal-history filtering scale, the thickness of the cooling sheet, and the spacing of fragments in the sheet plane. In an idealized thin layer the in-plane gravitational scale depends on its sound speed and surface density. That makes it a separate observable from the initial pressure-smoothing scale. The gas-spectrum comparison uses the Bi–Davidsen quadratic pressure transfer as a baseline and retains the standard ΛCDM matter spectrum. No altered dark-matter model is required for the primary project.

No simulation data were requested or acquired for this note.
