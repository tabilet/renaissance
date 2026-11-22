# S01: Benchmarking a metal-free accreting seed

**Question.** Can the project reproduce a published stellar-structure track well enough to use its interior for a sustained hydrogen-burning diagnostic? The public figure benchmark and reduced checks are reproducible. The full accreting stellar-structure reproduction is unresolved; S02 remains blocked on qualification of an interior model.

## Reference and scope

Use the metal-free, nonrotating, spherical reference in [Omukai & Palla (2003), §§2–3.1](https://arxiv.org/pdf/astro-ph/0302345), starting at 0.01 solar masses and accreting at 4.41 × 10⁻³ solar masses per year. Keep the quarter-rate case (1.1025 × 10⁻³) separate as a holdout. Both are constant-supply experiments. The M13 envelope and the M14 reduced collapse cases provide no calibrated stellar seed entropy, accretion rate, or redshift. The clock here starts at the adopted reference seed, not at cosmic time zero.

The reference specifies an imposed entropy profile, s/R = −13.05 + 7.488(m/0.01 solar masses)² as a function of enclosed mass, and its entropy zero point. The fiducial seed starts near 10⁵ K centrally. Its surface conditions depend on whether the shock is optically thin or embedded in an optically thick radiative precursor, using the formulation of [Stahler, Palla & Salpeter (1986)](https://adsabs.harvard.edu/pdf/1986ApJ...302..590S). The authors use a low-temperature metal-free opacity table with hydrogen fraction 0.72, and an OPAL high-temperature table with X = 0.70. One should record the actual microphysics input and outer boundary rather than substituting a present-day composition or an arbitrary accretion heat fraction.

The public [arXiv source](https://arxiv.org/src/astro-ph/0302345) provides the paper and figure vectors. It does not contain native stellar evolution tables or model profiles. The checked local environment has no configured stellar structure engine qualified for these boundary conditions. The paper and its predecessor give substantial equations and inputs; reproducing the original numerical implementation still requires reconstructing the EOS/opacity joins, energy transport, accretion boundary and interior profiles, then demonstrating that the result survives changes in resolution. A fixed-mass metal-poor stellar track or a tuned one-zone radius can provide a comparison, not a reproduction of the accreting benchmark.

## Recovering the published track

The version-pinned [vector PDF](https://arxiv.org/pdf/astro-ph/0302345v1) supplies Figure 1 hydrostatic core radii and Figure 4 interior luminosities, each on calibrated logarithmic axes. No PDF or figure image is redistributed. The extractor uses the curve centerlines and a local uncertainty estimate from stroke width, axis calibration and slope. Radius and luminosity are sampled at specified masses only where plotted; there is no luminosity extrapolation below 1 solar mass. The Figure 7 photosphere radius is a different variable and is not substituted for the core radius.

Two source inconsistencies matter. The Figure 1 caption reverses the relative order of the outer early tracks compared with their in-panel labels and the stated early-radius scaling. The dashed fiducial track and the plotted quarter-rate branch identify the two cases. The paragraph introducing Figure 4 calls its lower panel twice the fiducial rate, while both its in-panel label and caption identify it as fiducial. As an additional verification, Figure 5's labeled interior luminosity-to-mass curves multiplied by mass agree with the corresponding Figure 4 curves to about 1% or better at the checked masses between 20 and 100 solar masses. This is a consistency check between figures in the same paper, not independent physical validation.

Figure 3 describes central versus off-centre conditions on the fiducial track; its presentation does not supply a machine-readable time-resolved fuel/energy table. The Figure 1 markers denote the reference calculation's onset of the CN cycle. They are not used as S02 labels for sustained central hydrogen burning.

## Numerical checks and what they establish

The frozen comparison plan uses an external early-phase radius relation originally derived by Stahler and colleagues, with the normalization quoted in [Hosokawa, Yorke & Omukai (2010), Eq. 16](https://doi.org/10.1088/0004-637X/721/1/478): 26 solar radii times (M/M_sun)^0.27 times (Mdot/0.001 solar masses per year)^0.41. It is applied without fitting either figure track. The early screen is a maximum absolute residual of 0.10 dex. The quarter-rate value at 5 solar masses is a separately tagged transition challenge, because the reference text places its luminosity-wave rise near 4 solar masses. The scaling tests a limited adiabatic-radius relation already expected by the literature; it predicts neither the interior luminosity, the complete swelling and contraction track, nor ignition.

The benchmark table also computes an elapsed time (M−M_seed)/Mdot and separates it from the instantaneous accretion time M/Mdot. It uses the reference R and L_internal to compute the characteristic thermal time GM²/(R L_internal) and the mechanical power scale GM Mdot/R. Their ratio relation t_KH/t_acc = (GM Mdot/R)/L_internal is an algebraic consistency check. It is not an independently solved energy budget and does not determine the escaping shock luminosity or heat deposited in the star.

An independent n = 3/2 Lane–Emden control validates a simple hydrostatic force balance and estimates dynamical versus growth times from the printed seed mass and central temperature. The idealized vacuum polytrope satisfies its virial identity at about 2 × 10⁻¹⁰ fractional residual, and the dynamical-to-accretion time ratio is a few times 10⁻⁴ in the ideal gas end members. This supports the usefulness of the quasi-hydrostatic assumption for a seed; the toy sphere fails the actual seed entropy-gradient and accretion-boundary requirements. Its radius and mechanical power are not fiducial-track estimates.

## Results and gate

| Quantity | Fiducial | Quarter-rate holdout |
|---|---:|---:|
| Radius at 1 solar mass from the plotted core track | 46.34 solar radii | 26.70 solar radii |
| Largest early scaling residual in the declared screen | 0.0211 dex (about 5%) | 0.0058 dex (about 1.3%) |
| First sampled interval bracketing t_KH/t_acc = 1 | 10–15 solar masses | 5–8 solar masses |
| CN-cycle onset marker read from Figure 1 | about 79 solar masses | about 40 solar masses |

The unfitted radius relation passes the limited early screen in both cases. It slightly underpredicts the quarter-rate plotted radius at the separate 5-solar-mass challenge (about 9%). The reference interior luminosity rises sharply: at the fiducial rate it is about 2 solar luminosities at 5 solar masses and 2,272 at 8; in the quarter-rate case it rises from about 0.42 at 3 solar masses to about 84 at 4 and 534 at 5. The lower rate therefore has its thermal transition at lower stellar mass in this comparison, even though the lower-rate star takes longer to reach a given mass. The sampled time-scale crossing intervals are deliberately brackets, not interpolated transition measurements or ignition criteria. The 40 and 79 solar mass markers describe the paper's own CN-cycle onset examples, not the project's sustained-burning estimates.

![Published radius curves, unfitted early scaling and a diagnostic based on the published luminosities](../experiments/s01/benchmark.png)

**Disposition: reference benchmark qualified; stellar-structure model unqualified.** We can recover the target curves, perform an unfitted early-radius check, and verify the reference time-scale ordering. No independent model here produces the fiducial interior luminosity or resolves the stellar response through the contraction and burning phases. Leave S02 blocked rather than turning the paper's CN markers or a temperature threshold into new calculations. The next substantive S01 step is to configure or reconstruct a documented accreting metal-free stellar model with an explicit thermal boundary, save interior and nuclear histories, and match the fiducial plus held-out case. Compare physical and numerical uncertainties before declaring the gate passed.
