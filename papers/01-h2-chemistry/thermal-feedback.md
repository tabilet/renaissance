# Thermal feedback in the Paper I cooling criterion

[Original derivation](analytical-derivation.md) · [Primary experiment](primary-results.md) · [Reproduction](reproducibility/feedback.md)

**Result on the existing grid.** Restoring the temperature response reduced the electron interval error from 94.90% to 1.72% of deadlines. Updating the coefficients once reduced it to 0.041%. See [the full comparison](#4-what-changes-on-the-existing-grid).

**Scope.** This development calculation revises the prescription for the cooling power in equations (5)–(9). It uses the same reference parcels and the same initial states as the original experiment. We had already examined those outcomes when choosing the correction. The original prediction remains the benchmark.

## 1. The missing response

A larger electron fraction can accelerate molecular formation. If the gas then cools faster, each molecule may radiate less. Freezing the loss per molecule at the reference value keeps charging the colder parcel for emission appropriate to warmer gas. Conversely, a warmer parcel can radiate more than the reference allows. Equation (12) showed that these effects could be comparable to the direct molecular contribution. Its decomposition used the two final solutions and cannot supply a prediction on its own.

Use the [original variables](analytical-derivation.md) and divide thermal powers by the constant heat capacity per H nucleus $C$. Write $L=\ell/C$ for signed net H₂ cooling per unit molecular fraction, $Q=q/C$ for the signed remaining temperature source, and $k=\beta\,d\ln n/dt$. Thus

$$
\dot T=kT+Q-fL(T,n,y),\qquad y=1-x-2f.
$$

Here $k$ has units of inverse time and $Q,L$ have units of K per time. Keep the CMB subtraction in $L$. Let a subscript $r$ denote the reference trajectory at the same time and density, and set

$$
L_r=L(T_r,n,y_r),\qquad
s_r=\left.\frac{\partial L}{\partial T}\right|_{T_r,n,y_r}.
$$

Hold the rates $a_r,b_r,d_r$ and $Q_r$ fixed for the first calculation. The initial state and these rates give $x$ and $f$ by (2). Replace $L$ by $L_r+s_r(T-T_r)$. **Retain the predicted $f$ multiplying the slope.** This keeps the term $(f-f_r)s_r(T-T_r)$ that a simultaneous first-order expansion in both variables would discard. With $\theta=T-T_r$,

$$
\dot\theta=(k-fs_r)\theta-L_r(f-f_r). \tag{16}
$$

For the first pass this is an exact subtraction within the affine approximation. Both parcels share the imposed compression and temperature pulses. Define $w=(n/n_0)^{-\beta}$ and

$$
R_f(t,u)=\exp\!\left[-\int_u^t f(v)s_r(v)\,dv\right].
$$

Then

$$
\boxed{w(t)\theta(t)=R_f(t,0)\theta(0)
-\int_0^t R_f(t,u)\,w(u)L_r(u)[f(u)-f_r(u)]\,du.} \tag{17}
$$

The first factor in the integral describes how much of the earlier **temperature difference** remains. Molecular survival $G$ acts on the abundance before this weighting. Even at $G=1$, heat differences can decay. For $s_r>0$ the local relaxation time is $1/(fs_r)$, distinct from the time to cool through a specified temperature. Compression still multiplies a proper temperature difference by $1/w$. If the slope is negative, the exponential may amplify deviations. No damping assumption should be imposed in that case.

**Checks.** Setting $s_r=0$ recovers the original thermal difference at common rates. At constant density with fixed $L_r,s_r,f,f_r$ and equal initial temperatures,

$$
\theta(t)=-L_r(f-f_r)\frac{1-e^{-fs_rt}}{fs_r}.
$$

The continuous limit of the quotient is $t$. A positive constant slope bounds this response for $f>0$. A prescribed reference need not have constant temperature for (17) to hold.

## 2. How the seed threshold changes

At a given $x_0$, equation (2) still gives $f=G(t,0)f_0+F$. Equation (17) puts the same seed **inside the exponential**. An additive seed coefficient $K$ independent of $f_0$ is generally lost. For first-pass chemistry, differentiation with respect to the seed gives

$$
\frac{\partial T(D)}{\partial f_0}
=-\frac{1}{w(D)}\int_0^D R_f(D,u)\,w(u)\,G(u,0)
\left[L_r(u)+s_r(u)\theta(u)\right]du . \tag{18}
$$

This assumes $T_0$ fixed. If the bracket is nonnegative throughout the tested family, increasing the seed cannot raise $T(D)$ on this pass. Where the integral is strictly positive, the temperature is strictly decreasing in the seed. Equation (9) is recovered at zero slope.

For a given deadline first check density, then impose the unchanged molecular inequality (7). On the remaining supported interval of seeds, test $T(D;f_0)-T_c$ at the ends. If monotonicity holds and the signs bracket zero, bisection gives the thermal boundary. All-pass, all-fail and unresolved cases need no invented root. If monotonicity fails, use the passing set directly. A first-entry time still requires following all three cuts in time. Here we evaluate the original three seed levels and do not insert any new seed cases. For refreshed chemistry the coefficients themselves depend on the seed and (18) no longer gives the whole derivative.

## 3. A finite correction when temperature also changes formation

For a previously predicted path $j$, evaluate $a_j,b_j,L_j,s_j,Q_j$ from that path. As in the primary forecast, $a_j$ includes mutual neutralization, $b_j$ includes H⁻ branching and $Q_j$ is minus Compton loss divided by $C$. Hold these functions of time fixed over one correction. Compute $x_{j+1},f_{j+1}$ from the original initial fractions by (2). With $R_{j+1}$ defined as above using $f_{j+1}s_j$,

$$
w(t)T_{j+1}(t)=R_{j+1}(t,0)T_0+
\int_0^t R_{j+1}(t,u)w(u)
\left[Q_j-f_{j+1}(L_j-s_j T_j)\right](u)\,du. \tag{19}
$$

This is a sequence of prescribed-coefficient problems. Each path restarts at the same time and initial conditions. The first use of (19) with $j$ equal to the common reference is equivalent to (17). The second and third uses each update chemistry, collider abundance, Compton exchange and the thermal expansion point together. They cannot identify a single rate as the cause of any further improvement. No perturbed coupled trajectory enters any coefficient. If these updates converge to a self-consistent solution under the same switches, it satisfies the original coupled equations. A fixed number of updates has no such guarantee.

**Limits.** A first-pass curvature diagnostic follows from Taylor’s theorem. At fixed $y_r$, the unmodeled power has magnitude at most $\tfrac12 \sup|L_{TT}|\,|\theta|^2$ on the segment joining the two temperatures, provided the fit is smooth there. For a bound on the temperature error against a nonlinear solution with **the same prescribed** $f,Q,y_r$, use that nonlinear solution’s deviation from $T_r$ in this remainder. Multiply by $f$, propagate through $w(u)R_f(t,u)/w(t)$ and integrate. Substituting a predicted deviation gives a diagnostic only. This bound excludes chemistry errors. Near a marginal crossing even a small temperature error can shift the inferred entry time appreciably, as in (13).

The analytical correction introduces no fitted rate, timescale or floor. The implementation integrates the equivalent differential equations and checks the unsplined heat and abundance balances. Repeated numerical passes can cost more than solving the coupled problem directly. The purpose here is to identify which feedback a useful analytical criterion needs.

## 4. What changes on the existing grid?

**Local response.** At the reference, write $p=\ln x_0$ or $\ln f_0$ and $u_p=\partial f/\partial p$ at prescribed chemical rates. With no destruction, $u_{\ln f_0}=f_0$ and $u_{\ln x_0}(t)=\int_0^t b_r(v)x_r(v)^2/x_0\,dv$. At a transverse thermal crossing,

$$
\frac{d\tau}{dp}=
\frac{\int_0^\tau R_{f_r}(\tau,u)w(u)L_r(u)u_p(u)\,du}
{w(\tau)\dot T_r(\tau)}. \tag{20}
$$

All six references have $\dot T_r<0$ at entry. Equation (20) gives a direct comparison with the original approximation by replacing $R$ with one. Across the six references the integrated response $\int_0^\tau f_rs_r\,dt$ ranges from 3.22 to 5.94. Thus the weight on an impulse at the start in the **weighted** temperature variable falls to roughly 0.26–4.0% at entry. Molecules that remain present keep supplying a source at later times. This impulse weight is not the fraction of the seed that survives.

[Independent quadrature](reproducibility/feedback/kernel.json) moved all 12 derivative estimates closer to the coupled sensitivities. All 12 still overestimated the magnitude. The 0.8 Myr ramp to 120 H nuclei per cm³ illustrates both findings. Entries are Myr per unit natural logarithm.

| Initial fraction | Frozen power | Thermal response | Coupled tangent |
| --- | ---: | ---: | ---: |
| Electrons | −2.08709 | −0.45450 | −0.37792 |
| H₂ | −0.042194 | −0.006266 | −0.004606 |

**Finite changes.** Use the [original 18 contrasts per axis](numerical-experiment.md) and the uniform interruption law. The coupled electron effect is 4.35972% of deadlines, the seed effect 0.12801%. The predicted share measures the signed change in first-entry labels. The loss $L$ counts the mass of incorrectly located differences and charges twice for reversing direction. Both columns for each axis are expressed as percentages of the same deadline support.

| Prescription | Electron share | Electron loss | Seed share | Seed loss |
| --- | ---: | ---: | ---: | ---: |
| Frozen reference power | 99.25682% | 94.89710% | 0.39716% | 0.44285% |
| Thermal response only | 6.03406% | 1.71732% | 0.24431% | 0.27474% |
| One coefficient update | 4.36105% | 0.04072% | 0.13253% | 0.02755% |
| Two coefficient updates | 4.36123% | 0.00234% | 0.12797% | 0.00158% |

Thermal response alone restores all the missed entries and avoids the out-of-domain overcooling. It still misses the 1% electron loss limit. **One coefficient update is the simplest tested version that meets both original electron error limits on these data.** The second update reduces interval error further, even though its average electron share is slightly farther from the coupled average. The seed signal remains below the predefined 1% effect scale. Neither update earns a seed detection under that rule.

The [individual entry times](reproducibility/feedback/cells.csv) provide a separate check. All 48 non-reference predictions on each corrected pass entered before the end of the calculation. The following errors include entries during compression even when no exit in the hold could distinguish them.

| Prescription | Mean absolute entry error | Largest absolute entry error |
| --- | ---: | ---: |
| Thermal response only | 51,069 yr | 209,034 yr |
| One coefficient update | 1,441 yr | 7,275 yr |
| Two coefficient updates | 98 yr | 255 yr |

For the fast ramp to 120 at the middle seed, the coupled electron pair disagreed between 0.65383 and 1.18916 Myr after compression. The first thermal pass placed this interval at 0.65911–1.38806 Myr. One update moved it to 0.65469–1.18845 Myr. This example shows how a large late-edge error can survive the first correction.

**Checks.** Both resolutions covered every original grid point. Corrected first-entry times shifted by less than $1.8\times10^{-9}$ Myr between resolutions. The largest scaled balance residual was below $3\times10^{-11}$. Recomputing the frozen comparison reproduced the original scores. Direct interval intersection from the saved fine event times independently gave the same rounded losses. The [score file](reproducibility/feedback/comparison.json) retains the resolution envelopes. This agreement checks numerical implementation within M12. It does not constrain uncertainty in the physical rates.

## 5. Recommendation for Paper I

Keep (17) as the physical explanation and (19) with **one update** as the candidate for a future independent test. Retain the two-update result as a convergence diagnostic. The comparison used six reference solutions per resolution and evaluated only the original inner grid. Both the forcing histories and the target results had been examined previously. The design identifies a useful correction on this development set. There is no new validation on unseen gas histories, no independent evidence for the residence laws and no claim about the prevalence of this effect in halos.
