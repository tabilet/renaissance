# Rule-S from molecular formation to a first primordial birth

**Paper II working derivation · 21 December 2026.** Proposed extension to the [general prescription, §§2.2, 3.1 and 5](https://github.com/tabilet/renaissance/blob/47ad2a4ebd67a6b6c07a6d127b088a28540147ac/docs/drafts/rule-s-general.md). The [shared definitions](https://github.com/tabilet/renaissance/blob/ed57b806992cbf563fb78c64c5fe3707efd291f8/docs/drafts/threshold-free-count-model-design.md) and [six clocks](https://github.com/tabilet/renaissance/blob/47ad2a4ebd67a6b6c07a6d127b088a28540147ac/docs/drafts/rule-s-note.md) stand. This is a proposed physical calculation for the neutral, metal-free H₂ baseline. It changes no frozen comparison or simulation.

**When does earlier cooling make more stars?** Only a parcel that can also become self-gravitating can turn a cooling advantage into a site. Even then the gain in the eventual number of births can vanish if both histories survive long enough. We derive the effect on the date and the probability separately. The crucial missing measurement is how often a cloud is ready to bind before or during the time in which the two chemical histories disagree.

## 1. The revised gas record

Apply the rule to individual gas histories in each reservoir, before averaging over a population. Keep mass, density, velocities, angular momentum, energy, environment, radiation and the existing supply ledger. Extend the thermal and chemical part as follows.

| Quantity carried forward | Update on the available history | What it decides |
| --- | --- | --- |
| Surviving molecular production $F$ and surviving seed $G f_0$ | Form H₂ with the available electrons and subtract subsequent destruction from both contributions | Whether the abundance cut is met and how much depends on initial chemistry |
| Accumulated signed cooling $D$ and heating $H$ with thermal feedback | Evolve the emissivity at the changing temperature and retain compression and shocks | Whether the gas is cold at the same time as it is dense and molecular |
| Elapsed dense exposure $U$ and conditional **remaining** residence | Track the present uninterrupted dense episode and forecast its interruption jointly with dynamics | Whether the gas lasts until it can pass a release test |

The first two entries reconstruct state. They are not additional efficiencies multiplying a measured $f$ or $T$. Under a closed Markov model, identical complete states and identical future forcing have identical continuations. History matters here because it prepares the state, helps predict unresolved forcing and identifies the current episode. A fair comparison against a complete instantaneous state can give zero extra predictive value.

### Chemistry

Write $n$ for proper H nuclei per cm³, $x=n_e/n$ and $f=n_{\rm H_2}/n$. In [Paper I's reduced system](../01-h2-chemistry/analytical-derivation.md), on a prescribed coefficient path,

$$
\dot x=-a x^2,\quad x(t)=\frac{x_0}{1+x_0\int_{t_0}^t a\,ds},\qquad
\dot f=b x-d f .
$$

Here $b x$ is production per H nucleus per unit time and $d$ is destruction per molecule per unit time. Use the effective electron loss of the chosen network. The exact integrating factor on that path gives

$$
G(t,s)=\exp\left[-\int_s^t d(v)\,dv\right],\qquad
F(t)=\int_{t_0}^t G(t,s)b(s)x(s)\,ds,\qquad
f(t)=G(t,t_0) f_0+F(t). \tag{1}
$$

At fixed coefficients the log response to $f_0$ is $G f_0/f$ for $f>0$. The derivative with respect to $x_0$ is $\int G b [1+x_0\int_{t_0}^s a\,dv]^{-2}ds$. Thus losing sensitivity to the seed need not erase electron sensitivity. Recompute coefficients for a changing thermal path. The fixed-coefficient derivatives isolate direct contributions only.

Start at the earliest supported state. Do not reset the fractions at virialization or dense entry. For a perfectly mixed reservoir with a changing H inventory $N$, add

$$
\dot f_{\rm exchange}=
\sum_{\rm in}\frac{\dot N_i}{N}(f_i-f)
-\sum_{\rm out}\frac{\dot N_o}{N}(f_o-f)
$$

to the chemical right hand side, using positive flow magnitudes. This follows by differentiating $Nf$. Track transported molecules separately from local formation. Balance electrons and energy as well, with the same mass fluxes. Alternatively evolve tagged elements before mixing. Applying (1) to a closed parcel and then treating the same accretion as production would duplicate supply. Unresolved composition remains a model uncertainty.

### Thermal feedback

For the constant heat capacity per H nucleus used in Paper I let $w=(n/n_0)^{-2/3}$, $L$ be signed H₂ loss per unit molecular fraction and $Q$ the remaining signed heat source, each in K per unit time. Multiplying $\dot T=(2/3)T\,d\ln n/dt+Q-fL$ by $w$ gives

$$
D=\int_{t_0}^t w f L\,ds,\qquad
H=\int_{t_0}^t w Q\,ds+\sum_i w_i\Delta T_i,\qquad
w T=T_0+H-D. \tag{2}
$$

Use each heat impulse once. At fixed compression the thermal cut becomes $D-H\ge T_0-500\,{\rm K}\,w$. A parcel with a high current $f$ can still have radiated too little energy. Reheating can reverse the cut.

For small changes at fixed density history, write $L_T$ for the partial derivative at fixed collider state and $\delta L_{\rm other}$ for its remaining variation. With continuous sources the linear response is

$$
w(t)\delta T(t)=R(t,t_0)\delta T_0+
\int_{t_0}^t R(t,s) w(s)
[\delta Q-L\,\delta f-f\,\delta L_{\rm other}]\,ds,\qquad
R(t,s)=\exp\left[-\int_s^t f L_T\,dv\right]. \tag{3}
$$

Where $L_T>0$, cooling weakens the subsequent temperature response to earlier extra molecules. $R$ acts on perturbations, $G$ on molecules. Do not apply $R$ again to the realized loss in (2). Reintegrate the dynamics if pressure changes the density or the binding energy.

For paired forecasts use the [one-update approximation, eq. 19](../01-h2-chemistry/thermal-feedback.md) only with a reference generated from permitted inputs. Predict the perturbed path, then recompute chemistry, collider and thermal coefficients on that prediction and restart from the same initial state. Use a second update to diagnose sensitivity. Where a causal reference is unavailable use the coupled calculation or flag unsupported. The [fast test](../01-h2-chemistry/residence-results.md) found only two of six coupled crossings with one update. For a decisive marginal cut, a changed limiting cut or disagreement on crossing, require a coupled check on the same forecast forcing or propagate unresolved status. Agreement alone is no error bound. Keep approximation scores separate from any such checks.

### Residence

During the first continuous dense episode, starting at the upward crossing $t_{100}$, use

$$
U(t)=\int_{t_{100}}^t\frac{ds}{t_{\rm ff}(n(s))},\qquad
t_{\rm ff}=\sqrt{\frac{3\pi}{32 G_{\rm N}m_p(1+4y_{\rm He})n}},\quad y_{\rm He}=0.083.
$$

This dimensionless clock differs from the integrated density in Paper I's chemical example. For a path continuing from exposure $u_0$, define the probability of lasting through exposure $u$ given survival so far and the predicted continuing path. Under a conditional interruption hazard $\lambda$ per unit exposure,

$$
S_D(u\mid u_0)=\exp\left[-\int_{u_0}^{u}\lambda(v)\,dv\right]. \tag{4}
$$

Use a conditional survival distribution directly for discrete deadlines. The exit itself is future information. Model it from the prefix or simulate the joint gas dynamics. A resolved loss of density ends this episode. A new one starts a fresh exposure while inheriting the actual chemical and thermal state. A missing tracer or an observation cutoff censors the clock. Neither is a measured disruption. A left-censored start has unknown age. Do not restart the survival law for it without an age model.

## 2. From cooling to release and birth

For each allowed continuation, use (1) and (2) while evolving the mechanical state.

1. **E1.** Record the first simultaneous $n\ge100$, $T\le500$ K and $f\ge10^{-4}$, and preserve all subsequent cold intervals. The distinct 400 K 3D label stays separate. For a single smooth limiting guard $g=0$, a parameter $\theta$ shifts first entry by $dt_c/d\theta=-\partial_\theta g/\dot g$. For a temperature-limited crossing, $\delta t_c=-\delta T/\dot T$ from (3). If density sets the time on a fixed path the direct shift is zero. Recompute both paths for ties, grazing contacts, shocks or changes in which spell qualifies.
2. **E2.** At each candidate time require the live E1 cuts, negative gas-only energy and contraction. Use the new thermal energy in the energy test. A past E1 alone does not suffice. Record losses as well as entries.
3. **E3.** At each eligible time on the prescribed candidate grid release a copy with supply and external forces off. Continue its own chemistry, energy and contraction. Require uninterrupted cold, bound contraction from release through $\int dt/t_{\rm ff,copy}\ge0.25$ at zero external stellar UV for the baseline. This exposure starts from zero on the copy. Record the earliest successful **release** $r$ and its later confirmation separately. Keep scanning the live path after failed or censored copies. An unresolved earlier candidate leaves a set of possible dates, including no success if none was confirmed.
4. **E4 and E5.** Pass the site ID, release state and time to the conversion model. Keep a possible no-seed outcome. As in Rule-S's first implementation, identifying first birth with seed and assigning eventual conversion probability one are assumptions. Confirmation is inside the release-to-seed delay. Adding the confirmation time again would delay the predicted birth twice. Later births, end of growth and UV onset retain their own clocks.

Let $\mu_3(dr,ds)$ be the probability measure of the **first** successful release and its state on a branch, including survival to release. Its integral can be less than one. Let $K_*(a\mid r,s)$ be the conditional probability of first birth within age $a$ after this release, zero at negative ages, including conversion failures. For fully specified continuations the law of total probability gives

$$
P_*(\le t_h)=\int_{r\le t_h} K_*(t_h-r\mid r,s)\,\mu_3(dr,ds). \tag{5}
$$

Use the actual conditioning history or integrate latent histories jointly within each state. A pending site has already passed release and uses its residual conversion law. For a single episode with externally imposed interruption, the no-interruption path's successful release contributes with weight (4) through release only. If the paths already simulate disruption, count their outcomes directly. Never multiply by (4) twice. Post-release destruction belongs in $K_*$. Enrichment or domain exit with unknown outcome remains censored under the existing protocol. Bracket unknowns separately from known failures.

## 3. How large a birth effect can survive?

A solvable limit isolates the joint timing dependence. Consider one dense entrant and one site, persistent cold gas after E1, permanent mechanical readiness after exposure $B$, a continuous candidate clock, and a release that succeeds as soon as both conditions hold. $B$ is an imposed earliest time of negative energy and contraction, **not** an M13 measurement or a new Rule-S threshold. With cooling exposure $c$, the release exposure is $m=\max(c,B)$. For a prescribed density path write $t(m)$ for proper time. At a common horizon,

$$
p_*(c,B)=S_D(m\mid 0)\,K_*(t_h-t(m)). \tag{6}
$$

Here the delay law is shared. Let $a<b$ be earlier and later cooling exposures on that same path. With a common long-horizon conversion probability $q$,

$$
\Delta p_* = q\left[S_D(\max(a,B))-S_D(\max(b,B))\right]
= q\int_a^b {\bf1}_{B\le u}\,\lambda(u)S_D(u)\,du . \tag{7}
$$

Thus the overlap from Paper I is fully transmitted for $B\le a$ and $q=1$, partially transmitted for $a<B<b$, and erased for $B\ge b$. For random $B$ independent of interruption conditional on this path and pair, replace the indicator by $P(B\le u)$ inside the integral. For correlated readiness and disruption average the conditional expression over their joint model. For a narrow window the leading gain is $q\,P(B\le a)\lambda(a)S_D(a)(b-a)$ when the integrand is smooth. Both very early disruption and very long residence can suppress it.

A finite birth horizon adds a second effect. For a differentiable delay CDF with density $k_*$ and the assumptions of (6), differentiation gives

$$
-\frac{\partial p_*}{\partial c}=
{\bf1}_{c>B}S_D(c)
\left[\lambda(c)K_*(t_h-t(c))+
t_{\rm ff}(c)\,k_*(t_h-t(c))\right]. \tag{8}
$$

The first term saves releases from interruption. The second moves births across the observing date, even if nothing disrupts the gas. For a fixed lag use (6) with a step CDF. Combine (8) with $\delta c=\delta t_c/t_{\rm ff}(c)$ on the fixed density path and (1)–(3) to obtain the local stellar response to chemistry. When the seed formation delay is unchanged, a release advance $\Delta t>0$ moves that birth to higher redshift by approximately $(1+z)H_{\rm cos}(z)\Delta t$.

**Limits of the bound.** In (7) the effect is between zero and $q[S_D(a)-S_D(b)]$. This is not a general upper bound on star formation. Cooling can itself lower the thermal support, move $B$, change survival, supply or fragmentation, or prepare a different delay law. For $B>c$ the direct cooling derivative vanishes but a change in $B$ enters through the same derivative of (6) with respect to $m$. More generally at fixed exposure coordinate, for smooth changes,

$$
\delta p_*=-S_D(m)\,[\lambda(m)K_*+t_{\rm ff}(m)k_*]\,\delta m
-S_D(m)K_*\int_0^m \delta\lambda\,du
+S_D(m)\,[\delta K_*|_{\rm age}-k_*\,\delta t|_m] .
$$

Here $\delta t|_m$ is the shift of the time map at fixed exposure and $\delta K_*|_{\rm age}$ includes changes in conversion physics at fixed age. Use the full release scan and paired (5) for re-expansion, multiple spells, competing branches or feedback. The sign then needs evaluation.

## 4. Worked propagation with saved histories

[Muse's evidence review](https://github.com/tabilet/renaissance/blob/0e2d6e8f0f6784e5ec512f184b4f2f47cb5f5fcd/papers/01-h2-chemistry/residence-evidence.md) found no suitable entry-conditioned sample of successful **and** failed pristine episodes. A halo occupation fraction gives neither the number of dense episodes nor their subsequent exits. The review also questions pairing a cold 180 K parcel at 6 cm⁻³ with a diffuse molecular seed on first arrival. We therefore assign these starts no cosmological frequency. The absence of a suitable measurement in that search is not a proof that none exists.

**Carry the chemistry through compression first.** For the [upstream histories](../01-h2-chemistry/residence-results.md) starting at 1 cm⁻³ and 500 K, the same initial contrasts gave **zero direct timing and probability shifts** at both $\alpha=1$ and 3. By the time each path reached 100 cm⁻³ both other cuts were met. For example the middle upstream state starting at $z=20$ with $\alpha=3$ passed 6 cm⁻³ near 1,200 K with $f=1.57\times10^{-4}$. Resetting it there would discard the evolved state. Even the upstream start is an assumed transient. These zeros concern the cooling clock under shared mechanics. They cannot exclude an effect on binding or establish how common this preparation is.

**Sensitivity experiment.** The narrow scan instead starts at 6 cm⁻³, 180 K. Increase $x_0$ from $1.8\times10^{-4}$ to $2.2\times10^{-4}$, or $f_0$ from $4.1\times10^{-7}$ to $9.4\times10^{-7}$, one at a time. For each contrast use three fixed values of the other variable at each of two start redshifts (20 and 30), six equally weighted pairs. The same brackets are imposed upstream at 1 cm⁻³. Equal weights describe the experiment only.

Take $d\ln n/dt=\alpha/t_{\rm ff}$, $U=\ln(n/100)/\alpha$ after dense entry, with $n$ in cm⁻³. Use the coupled paths through 1,000 cm⁻³. All selected cold spells last to that cutoff. For $\alpha=3$ impose $\lambda=1$, $q=1$ and an eventual first birth per successful release. Choose $B=0,0.30,0.40$ to span readiness before, inside and after the electron window, after inspecting the histories. Table 1 uses (6)–(7) and a shared post-release delay. Advances compare uninterrupted paths. Differences are high minus low in probability **per dense entrant**, in percentage points.

| Table 1 · preparation | $B$ | Electron advance, kyr | Electron difference, pp | H₂ seed advance, kyr | H₂ seed difference, pp |
| --- | ---: | ---: | ---: | ---: | ---: |
| Upstream | all three | 0 | 0 | 0 | 0 |
| Narrow sensitivity | 0 | 69.74 | 1.8220 | 2.012 | 0.05257 |
| Narrow sensitivity | 0.30 | 50.85 | 1.3308 | 1.331 | 0.03487 |
| Narrow sensitivity | 0.40 | 0 | 0 | 0 | 0 |

At $B=0.30$ the narrow electron example moves from 72.751% to 74.082% under these assumptions. One update predicts a 1.3051 pp difference and two give 1.3322 pp. With an illustrative physical $q=0.5$ (unrelated to the scoring fallback) the coupled difference would halve to 0.6654 pp. With no interruption and $q=1$ the same 50.85 kyr advance gives **no additional eventual births**. For $\alpha=1$ both preparations give zero direct changes. We exclude $\alpha=10$ from this illustration because the histories at the same cutoff do not resolve entry. These are neither measured E3 successes nor predicted cosmic percentages.

[Table 1 data](reproducibility/transfer.csv) · [Reproduction and input provenance](reproducibility/README.md) · [Conditional calculation](reproducibility/transfer_demo.py)

## 5. From a site to a cosmological prediction

Use both routes in the [population design](https://github.com/tabilet/renaissance/blob/309c48e87a61aab668f483f15bfe58a9540165c0/docs/drafts/population-model-design.md). Evolve each joint realization of the reservoir histories and their surroundings. A parcel hit rate cannot be substituted for a host probability.

- **First birth.** On each draw take the earliest valid birth over unique sites in the host's ancestry, including pending sites. A prior birth in any parent precludes a new ancestry first. A merger can be a competing outcome for the main branch. Pending sites retain their IDs and clocks, and individual births remain countable once. Shared forcing generally precludes multiplying independent site survival probabilities.
- **Forecast.** For the common pristine, neutral risk set, compute $p=1-S_*(t+\Delta t)/S_*(t)$ on the same joint draws with inputs strictly before $t$, where $S_*$ denotes no first birth through its argument. Predict interval forcing and merger trees. Keep the existing merger, censoring, zero-survivor and unsupported-input rules. Residence survival in (4) is a different probability. Never turn the scoring fallback of 0.5 into a physical birth.
- **Emergent scale.** At fixed $z,J,v_{\rm bc}$ average the cumulative first-birth indicator over all eligible hosts in each mass bin, including those without sites. For $Y$ certain positives and $U_{\rm unk}$ unknowns among $N>0$, give $[Y/N,(Y+U_{\rm unk})/N]$. Where a unique, supported smooth crossing exists, $f_*(M_{50})=1/2$ implies $\delta\ln M_{50}=-\delta f_*/(\partial f_*/\partial\ln M)$. A positive response on a rising curve lowers the inferred scale. No universal mass cut is imposed. Do not infer a shift across a flat, missing or multiple crossing.
- **Counts and mass.** Over a proper-time bin $I$ of width $\Delta t$ and comoving volume $V$, the expected Pop III birth rate density is $(V\Delta t)^{-1}\mathbb E[\sum_j W_j{\bf1}_{t_j\in I}]$ over unique primordial stars with representation weights $W_j$. For the formed mass rate insert each star's mass inside the sum under a specified mass-attribution convention. To follow accretion in real time use the actual mass gained during $I$. For a first-site rate sum first successful releases instead. Keep the S-R complete-link hazard and loss ledger separate. A change in first-birth timing alone supplies neither multiplicity nor mass nor escaping light. Re-evolve feedback for each intervention before claiming a global change.

## 6. What could establish or refute a gain?

1. **Measure the joint distribution.** Start from an entry cohort with persistent material IDs and weights. Include failures. Bracket first entry, exit, reheating, energy and contraction transitions, track floor or sink intervention and unresolved coverage, and retain upstream $n,T,x,f$, chemical production and destruction, signed heat and losses. Estimate the fraction reaching mechanical readiness before and during each predicted cooling window, jointly with interruption. Keep exit brackets at 0.1, 0.5 and 1 Myr as diagnostics, with bounds for unknowns. A sink imposed at entry provides no measured residence. Use 3D data for E1/E2, and the reduced unforced copies for E3. Measure conversion and delays independently.
2. **Separate mechanisms.** On development families compare the current state summary with the propagated record on the same prefixes. At fixed forcing vary the molecular preparation, then compare frozen and updated thermal coefficients, then vary the conditional residence law. Repeat with coupled dynamics to expose shifts in binding. Report direct effects, interactions and unresolved cases. A null effect at fixed full state is a useful control. Prefer full state when available.
3. **Protect the prediction test.** Freeze any new model and uncertainty rules before fresh held-out families. Keep H unchanged. Apply the same extension in S0 (modelled supply), S1f (only gross inward gas flux measured) and S1 (also measured initial spin and residual dispersion). Do not leak measured future residence, transported composition or a reference trajectory into any arm. Compare against the previous summary separately from H versus S0 and S1f versus S0. Use the [existing validation protocol](https://github.com/tabilet/renaissance/blob/147ad561060b8b56a6af90856e40c48f8c7de1c4/docs/drafts/cosmological-validation-targets.md), including paired fallback exclusions. If the extension fails to improve held-out forecasts, retain these quantities as diagnostics. The scenario table cannot establish predictive gain.
