# When does a dense primordial parcel leave during a cooling window?

**The frequency depends strongly on the parcel’s history.** In the intermediate compression test with a narrow starting chemistry range, an assumed exit rate of one per local free-fall time placed an exit in the electron window for **1.82%** of dense entrants and in the H₂ seed window for **0.0526%**. Starting the evolution earlier in the gas’s compression history reduced both to zero at this speed. At the fastest speed, several windows were still open or had yet to begin at our initial cutoff.

These are conditional scenarios for a parcel that reaches 100 H nuclei per cm³. **The cosmological incidence remains unmeasured.** The [prospective test](validation-results.md) established accuracy on assigned histories. Here we change the clock, let compression continue, evolve the CMB and test a different joint chemical preparation. The calculations are exploratory. No tracked 3D sample went into the percentages.

## 1. Which probability do we need?

Use the first continuous dense episode of a gas parcel. Start its residence clock at the upward crossing of 100 proper H nuclei per cm³. Ask when it would leave if interrupted by external dynamics. For two starting chemistries subject to the same imposed forcing let $a,b$ be their ordered first cooling times since dense entry. The first-entry decision differs at an exit in $[a,b)$. First entry requires the same simultaneous density, 500 K and molecular fraction $10^{-4}$ cuts as in Paper I. An episode that later reheats can still have entered.

Count time in local free-fall units,

$$
U(t)=\int_{t_{100}}^t \frac{dt'}{t_{\rm ff}[n(t')]},\qquad
t_{\rm ff}=\sqrt{\frac{3\pi}{32Gm_p(1+4y_{\rm He})n}},\qquad y_{\rm He}=0.083.
$$

The gas-only time is 4.46 Myr at dense entry. Assign a common external interruption rate $\lambda$ per unit $U$, with survival $\exp(-\lambda U)$. For a path observed through $H$, clip both times to $H$ before evaluating

$$
P_{\rm hit}(\lambda\mid{\cal H})=
e^{-\lambda U(a)}-e^{-\lambda U(b)} .
$$

This is the probability per dense entrant of an **actual interruption during the observed window**. There is no renormalization by the share that exited early. If either crossing is missing, add at most $e^{-\lambda U(H)}$ for the unresolved tail under this scenario. If both are known, the later tail cannot change first entry. The formula follows from [equation (15)](analytical-derivation.md). It assumes an externally specified deadline unaffected by which member cools. If cooling itself changes dispersal or retention, estimating that feedback requires a different comparison.

The three rates 0.25, 1 and 4 span mean waiting exposures of 4, 1 and 0.25 free-fall units. They are sensitivity choices. A gravitational timescale alone supplies neither a disruption rate nor a lifetime distribution.

## 2. Separate the exit clock from chemical preparation

**Change the clock only.** The original 16 histories gave an electron effect of 2.945% and a seed effect of 0.0781% for exits uniformly distributed over six Myr **after the ramp**. Reusing their exact crossing times but allowing exits starting at dense entry gives 8.866% and 0.218% for $\lambda=1$. The new calculation changes both the time origin and distribution. Some previously invisible windows occur during compression. Neither number estimates how common those imposed histories are.

**Change the dynamics.** Impose $d\ln n/dt=\alpha/t_{\rm ff}(n)$ through $n=10^3$ cm⁻³. The reference $\alpha=1$ follows the pressure-free one-zone timescale in [Omukai et al., equations (6)–(8)](https://arxiv.org/pdf/astro-ph/0503010#page=6). Multipliers 3 and 10 are imposed rapid-convergence tests. They require additional forcing to interpret physically. No momentum equation enforces such speeds. The growth law gives $U=\ln(n/100)/\alpha$ after dense entry. For gas starting at 6 cm⁻³, reaching 100 takes 27.49, 9.16 and 2.75 Myr respectively. Many of our earlier ramps were fast on this scale.

Start at $z=20$ or 30. Use the [M12 background parameters](../../docs/m12-primordial-cooling.md), integrating $dz/dt=-(1+z)H(z)$ and using $2.7255(1+z)$ K in molecular and Compton exchange. In the upstream $\alpha=1$ case starting at 30, for example, the parcel first reaches 100 at $z=19.91$. Keep external stellar UV at zero throughout. This last assumption limits the interpretation of long trajectories.

| Profile | Initial density and temperature | Electrons per H nucleus | H₂ molecules per H nucleus |
| --- | --- | --- | --- |
| Wide | 6 cm⁻³, 180 K | 1, 2, 4 in units of 10⁻⁴ | 0.6, 2, 6 in units of 10⁻⁶ |
| Narrow | 6 cm⁻³, 180 K | 1.8, 2, 2.2 in units of 10⁻⁴ | 4.1, 6, 9.4 in units of 10⁻⁷ |
| Upstream | 1 cm⁻³, 500 K | Same as narrow | Same as narrow |

Wide reproduces the original perturbation range. Narrow uses an illustrative ±10% electron bracket. Its H₂ levels come from the diffuse abundance and alternative reaction-rate calculations in [Hirata & Padmanabhan, p. 8](https://arxiv.org/pdf/astro-ph/0606437#page=8). They describe systematic alternatives to the diffuse calculation. Treating them as imposed seeds at higher density tests sensitivity only. The rate law during contraction is identical in every member. No scatter distribution is inferred. The upstream start is an assumed heated state, with the subsequent temperature and both fractions evolved together through 6 cm⁻³. It changes the prior exposure and starting thermal state together.

## 3. Conditional frequency estimates

Each row averages two starting redshifts and three levels of the fixed fraction for the named contrast. The original grid averages 48 pairs per axis. Each cell reports the coupled probability in percent. Conditions are equally weighted within rows. There is no weighting across rows by halo abundance.

| History and contrast | λ = 0.25 | λ = 1 | λ = 4 |
| --- | ---: | ---: | ---: |
| Original ramps, electrons | 2.582 | 8.866 | 19.843 |
| Original ramps, H₂ | 0.0640 | 0.2181 | 0.4715 |
| Wide, α = 3, electrons | 3.990 | 12.629 | 20.090 |
| Wide, α = 3, H₂ | 0.1716 | 0.5452 | 0.8920 |
| Narrow, α = 3, electrons | 0.573 | 1.822 | 2.913 |
| Narrow, α = 3, H₂ | 0.0165 | 0.0526 | 0.0842 |
| Upstream, α = 3, either contrast | 0 | 0 | 0 |
| All three profiles, α = 1, either contrast | 0 | 0 | 0 |

**Why zeros occur.** At $\alpha=1$ every member already satisfied the thermal and molecular cuts at dense entry. The density cut set both times. At $\alpha=3$ the narrow cases reached 100 at 641–657 K, while the upstream cases were at 452–468 K with $f$ around $5\times10^{-4}$. The upstream gas had already formed substantial H₂ during the approach. At $z=20$ the upstream middle state passed 6 cm⁻³ at about 1,200 K with $x_e=1.35\times10^{-4}$ and $f=1.57\times10^{-4}$. Resetting it there to 180 K and an almost diffuse seed would discard that history.

**Implication for population weighting.** In a two-component illustration with $\lambda=1$, if only the narrow intermediate channel contributes and all remaining episodes have zero overlap, its weight would need to exceed about 55% for the electron effect to exceed 1% overall. The corresponding weight for the wide intermediate channel would be about 8%. These are required mixture weights for the specified interventions. There is no evidence that either weight obtains, or that real parcels span either contrast.

## 4. Limits of the one-update prediction

At $\lambda=1$ and $\alpha=3$ with narrow inputs the electron hit probability was 1.822% in M12, 1.776% after one update and 1.824% after two. The one-update interval loss was 0.0459% of the probability mass. The corresponding seed probabilities were 0.0526%, 0.0505% and 0.0527%. Its one-update loss was 0.0313%, appreciable relative to the small seed effect. The loss integrates disagreement between signed pair decisions over the part of the path observed, preserving missed, spurious and reversed windows.

**Rapid compression exposed a failure.** At $\alpha=10$, 79.43% of episodes in the middle exit scenario survive to 1,000 cm⁻³. Neither member had entered in any wide or narrow pair there. We therefore followed the fast histories separately to the M12 ceiling of 10,000 cm⁻³. The extension was chosen after seeing the censoring. It leaves 63.10% of episodes still present at the cutoff. These are model survival probabilities. A continued parcel might collapse, leave or reach conditions where additional chemistry matters.

| Fast extension, λ = 1 | Coupled hit through cutoff | One update | Two updates | Coupled ceiling including unresolved exits |
| --- | ---: | ---: | ---: | ---: |
| Wide, electrons | 6.714% | 2.123% | 6.801% | 69.810% |
| Wide, H₂ | 0.281% | 2.123% | 0.254% | 42.344% |
| Narrow, either contrast | 0 | 0 | 0 | 63.096% |
| Upstream, electrons | 2.078% | 1.810% | 2.119% | 2.078% |
| Upstream, H₂ | 0.0083% | 0.0028% | 0.0094% | 0.0083% |

The last column is a conservative upper bound within the interruption model. It has no statistical confidence level. A zero with a large upper bound has a different interpretation from a simultaneous first crossing. We retain only the thermal criterion and do not infer a physical endpoint above the model ceiling.

Of the 18 wide fast states across two starting epochs, six entered by 10,000 cm⁻³. One update caught only two. Two updates caught all six. At $z_{\rm start}=20$, $x_0=4\times10^{-4}$ and $f_0=6\times10^{-7}$ the refined coupled path reached **499.80 K** at its minimum in the dense phase. One update gave **500.67 K** and two gave **499.71 K**. A third numerical resolution confirmed the classifications at both epochs. The [minimum temperatures](reproducibility/residence/fast/minima.csv) show that sub-kelvin differences can reverse a marginal crossing. For the upstream seed contrast the second update actually increased interval loss from 0.0093% to 0.0122%. Do not promote it to a fallback selected by whichever result looks better.

**Recommendation for Paper I and Rule-S.** Retain one update in its tested compression domain. For extrapolation, report disagreement of the two updates on first entry as a flag for a coupled calculation. Agreement alone cannot certify either answer. Use a temperature margin and measured uncertainty when physical rate errors could span the cut. The 1% reporting rule in the [original validation](validation-results.md) concerns its specified deadline law and initial states. These new scenario calculations do not change that verdict.

## 5. What can be measured cosmologically?

I found no suitable distribution of first dense-episode lifetimes with matched initial chemistry in the sources checked. The [literature map](https://github.com/tabilet/renaissance/blob/3db4fc73c3db0625075c44b7c29995e7174435d5/papers/01-h2-chemistry/literature-map.md) and the following primary sources delimit what is available.

- [Schauer et al., §2.4](https://arxiv.org/pdf/2008.05663#page=4) identify a halo’s first qualifying snapshot from gas cells and follow halos with dark matter IDs. That does not identify when the same gas subsequently exits.
- [Lenoble, Commerçon & Rosdahl](https://arxiv.org/html/2401.16821v1) found 73 clumps among 1,376 halos above their stated mass cut at $z=18$. Their clump finder uses a 10,000 cm⁻³ peak and a 100 cm⁻³ outer threshold. This snapshot count has a different numerator and denominator from an interruption probability.
- [Nishijima, Hirano & Umeda, Fig. 4 and equations (3)–(4)](https://arxiv.org/html/2311.10386v1) track a cloud maximum rising through a quarter decade of density, with a comparison averaged at $10^3$–$10^5$ cm⁻³. Our imposed law takes $2(1-10^{-1/8})/\alpha$ initial local free-fall times for that increase, about 0.50, 0.17 and 0.05 respectively. Their results on slow, HD-sensitive collapse caution against interpreting the rapid cases as typical. Density conventions, chemistry and selection also differ. Neither the maximum nor its growth measures parcel residence.

The [M22 record](https://github.com/tabilet/renaissance/blob/0ec08cab984b4d89fdf9db9d2d395c700d17f82c/tabilet/memory-bank/status-M22.md) has no completed main sample. Its [3D plan, §§2, 4 and 6.6](https://github.com/tabilet/renaissance/blob/0ec08cab984b4d89fdf9db9d2d395c700d17f82c/docs/drafts/stg04-3d-minimal-run-plan.md) calls for tracer IDs, chemistry and floor flags in selected regions. If a window has width $w$ and saves have uniform random phase with spacing $\Delta$, the chance of at least one save in it is $\min(1,w/\Delta)$. For narrow $\alpha=3$ cases the six nonempty closed windows per axis have median widths 69,739 yr for electrons and 2,013 yr for seeds. Averaging the formula over each set gives **6.34% and 0.183%** at 1.1 Myr spacing and **25.36% and 0.732%** at 0.275 Myr. These are opportunities to sample the interval. A snapshot cannot show the counterfactual chemistry by itself. Short windows can be missed even at the finer spacing.

### A measurement that would change the conclusion

1. Define a cohort of initially pristine gas at its first upward crossing of 100 H nuclei per cm³. Include failures and material outside successful cores. Trace back to a shared initial density, retaining $n,T,x_e,f$, radiation, compression and any heating history. Flag paths left-censored at first observation and trajectories outside the chemistry domain.
2. Follow the same material to first downward crossing. Record sustained collapse, sink consumption, floor intervention, loss of tracer coverage and end of simulation separately. Do not call missing tracers exits. A velocity tracer can lose material identity during mixing. Report a selected-region result unless coverage and mass weights justify a wider claim.
3. For each parcel replay a prespecified paired contrast under its measured forcing. Report when the observed exit bracket lies wholly inside, overlaps or misses the predicted window. For uncertain window endpoints use the intersection for definite hits and the union for possible hits. Weight by incoming gas mass. With total cohort mass $W$, the definite-hit mass divided by $W$ gives a lower bound. Add all ambiguous or unconstrained mass to the numerator for a conservative upper bound. Preserve unresolved mass in the denominator. Quantify uncertainty across independent halos and volumes.
4. Stratify by redshift, heating, radiation, streaming and initial chemistry. For actual cosmological weighting one also needs the incidence of each joint state and a specified intervention. Initial H₂ and electron abundance need not vary independently. Comparing matched histories across different chemistry remains a conditional calculation if the cooling itself changes the dynamics.

The most useful next data product is a compact event record with crossing brackets, cumulative exposure and signed thermal history for each tracer. It would allow an explicit bound on missed windows without requiring a full 3D dump every few thousand years. This is a recommendation only. No M22 plan or run was changed.

[Reproduction and data dictionary](reproducibility/residence.md) · [By-speed estimates](reproducibility/residence/base/by_speed.csv) · [Fast extension](reproducibility/residence/fast/by_speed.csv) · [Cadence calculation](reproducibility/residence/base/cadence.csv)
