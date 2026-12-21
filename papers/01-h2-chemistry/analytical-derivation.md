# Chemical memory and finite-time cooling in primordial gas

**Paper I · Analytical working draft 1 · 21 December 2026**  
[Paper overview](README.md) · [Checks and evidence](reproducibility/analytical-checks.md)

**When does an initial chemical difference buy enough time for a parcel to cool before it disperses?** We derive a boundary in the initial molecular and electron fractions for a parcel with a specified density history and a finite lifetime. The key quantity is the cooling accumulated while molecules are present. It can retain a dependence on the initial gas even when the final molecular abundances nearly coincide.

The boundary is explicit when the reaction and cooling coefficients are prescribed. For gas whose temperature changes those coefficients, the same energy balance remains valid along each trajectory. We derive a local sensitivity test for that case. Neither calculation establishes how often actual primordial clouds lie near the boundary. That is the empirical question for Paper I.

## 1. The clock and the comparison

Consider a closed, well-mixed Lagrangian parcel of metal-free, predominantly neutral gas. Use proper time $t$ since the start of the specified history. Write

$$
n=n_{\rm H,nuc},\qquad
f=\frac{n_{\rm H_2}}{n},\qquad
x=\frac{n_e}{n}.
$$

Thus $f$ counts molecules per hydrogen nucleus. The fraction of H nuclei in molecules is $2f$. With hydrogen mass fraction $X$, the molecular mass fraction of the whole gas is approximately $2Xf$. A density change alone leaves $f$ and $x$ unchanged. A flux of differently composed gas across the parcel boundary would require additional source terms.

Compare parcels with the same $n(t)$, external heating, incident spectrum, initial temperature and stopping rule. Vary $f_0$ at fixed $x_0$, then $x_0$ at fixed $f_0$, adjusting neutral H and protons to conserve nuclei and charge. In the trace limit with neutral He, $n_{\rm H^+}/n\simeq x$ and $n_{\rm HI}/n\simeq1-x-2f$. If intermediate ions are tracked, impose the full charge balance. A controlled variation may lie outside the joint distribution produced by cosmological recombination. Label such variations as sensitivity tests.

Let $t_r$ be the end of a compression ramp and $R$ the subsequent time the gas remains available. The deadline is $D=t_r+R$. A different application may instead specify an exit time directly. Always state where the clock starts. Define the joint cold-state indicator and first entry time

$$
I(t)=\mathbf{1}\{n(t)\ge n_c,\ T(t)\le T_c,\ f(t)\ge f_c\},
\qquad
\tau=\inf\{t\ge0:I(t)=1\}.
$$

Count an initially eligible state separately as $\tau=0$. First entry by $D$ and occupancy $I(D)$ answer different questions. A shock can undo a crossing. If a calculation stops before a crossing, report the time observed and the reason. Only assign a negative outcome through a deadline the calculation actually covers. The cuts are declared comparison criteria. A gravitationally bound core and a stellar endpoint need further evidence.

## 2. Formation, loss and the two initial fractions

For a minimal H⁻ channel, let $k_{\rm ra}$ be the radiative attachment coefficient, $k_{\rm ad}$ the associative detachment coefficient and $k_{\rm mn}$ the mutual neutralization coefficient. With $y=n_{\rm HI}/n$, the steady-state probability that an H⁻ ion makes H₂ is approximately

$$
p_{\rm ad}=\frac{k_{\rm ad}ny}
{k_{\rm ad}ny+k_{\rm mn}nx+\Gamma_-}.
$$

Here $\Gamma_-$ is the H⁻ photodetachment rate. This expression assumes the intermediate relaxes faster than its environment changes and that the three listed sinks dominate. Within that approximation, detachment and competing losses are equal at $n=\Gamma_-/(k_{\rm ad}y-k_{\rm mn}x)$ only if the denominator is positive and the coefficients and fractions are held fixed. The crossover changes with spectrum, ionization and temperature.

Distinguish thermal CMB photons, nonthermal recombination photons and stellar radiation when evaluating $\Gamma_-$. A loss of H⁻ reduces the supply of molecules. Destruction of existing H₂ enters a different term. [Hirata & Padmanabhan (2006), §§2–3](https://arxiv.org/pdf/astro-ph/0606437) treat the diffuse pregalactic problem. Their late diffuse abundance cannot be inserted as a seed at an arbitrary earlier redshift.

### A tractable reference problem

Take three nonnegative functions of time, all in inverse seconds,

$$
a=\alpha n,\qquad b=k_{\rm ra}ny\,p_{\rm ad},\qquad d=\text{destruction rate per molecule}.
$$

Here $\alpha$ is a recombination coefficient. Two-body coefficients are in $\mathrm{cm^3\,s^{-1}}$ for $n$ in $\mathrm{cm^{-3}}$. For the explicit solution treat $a,b,d$ as common prescribed functions, for example along a reference thermal history with a fixed branching fraction. Keep recombination as the only net electron sink and neglect fresh ionization. The resulting trace equations are

$$
\dot x=-a x^2,\qquad \dot f=b x-d f. \tag{1}
$$

This is a reduction. Feedback of $x$ on $p_{\rm ad}$, mutual neutralization in the electron equation, self-shielding that responds to $f$, and feedback of temperature on the rates all require care in a paired comparison. Section 5 gives the coupled formulation. The H₂⁺ route, HD cooling and three-body formation are outside (1).

Define the recombination integral and survival probability

$$
A(t)=\int_0^t a(u)\,du,\qquad
G(t,s)=\exp\left[-\int_s^t d(u)\,du\right].
$$

Integrating $d(1/x)/dt=a$ and using an integrating factor for $f$ gives

$$
x(t)=\frac{x_0}{1+x_0 A(t)},\qquad
f(t)=G(t,0)f_0+
\int_0^t G(t,s)b(s)\frac{x_0}{1+x_0 A(s)}\,ds. \tag{2}
$$

The expression extends continuously to $x_0=0$. Denote the integral by $F(t;x_0)$. For two initial states, subtracting (2) gives the exact finite difference within this reference problem, with $\Delta$ denoting parcel 1 minus parcel 2,

$$
\Delta f(t)=G(t,0)\Delta f_0+
\Delta x_0\int_0^t
\frac{G(t,s)b(s)}
{[1+x_{01}A(s)][1+x_{02}A(s)]}\,ds. \tag{3}
$$

Molecules present initially contribute immediately. Electrons contribute through molecules formed later. Rapid recombination reduces the sensitivity of ongoing production to $x_0$. It need not remove molecules already formed. If $d=0$ and only $f_0$ differs, the absolute difference stays constant even while the fractional difference shrinks.

### Recovering the classical result

At constant $a>0,b$ and $d=0$, (2) reduces to [Tegmark et al. (1997), equations 15–17](https://arxiv.org/pdf/astro-ph/9603007#page=9),

$$
f(t)=f_0+\frac{b}{a}\ln(1+a x_0 t),\qquad
\frac{\partial f}{\partial\ln x_0}=
\frac{b}{a}\frac{a x_0 t}{1+a x_0 t}. \tag{4}
$$

At one initial recombination time, $1/(a x_0)$, the added fraction is $(b/a)\ln 2$ for every positive $x_0$. The corresponding physical time varies with $x_0$. At a common late deadline, two positive electron fractions instead leave an abundance difference approaching $(b/a)\ln(x_{01}/x_{02})$ for equal seeds, formally within the trace approximation. The late growth is logarithmic. Evaluating each parcel after one of its own recombination times would conceal an observable delay.

## 3. The molecular abundance needed by a deadline

Take the heat capacity per H nucleus $C$ as constant and write $\beta=\gamma-1$ ($2/3$ for a monatomic ideal gas). Let $q(t)$ be net heat input per H nucleus per second from all terms other than compressional work and H₂, and $\ell(t)$ the net radiative loss per H₂ molecule per second. Both are signed. For example, $q$ may contain shock heating and Compton exchange. In the reference problem their values are prescribed. The first law per H nucleus gives

$$
C\dot T=C\beta T\,\frac{d\ln n}{dt}+q-f\ell. \tag{5}
$$

The compression term follows from $-P\,d(1/n)$ with $P=\beta C nT$. Multiplying by $w(t)=[n(t)/n(0)]^{-\beta}$ removes adiabatic compression. Integrating to $D$ gives

$$
w(D)T(D)=T_0+\int_0^D w(t)\frac{q(t)}{C}\,dt
-\int_0^D W(t)f(t)\,dt,\qquad W(t)=w(t)\ell(t)/C. \tag{6}
$$

For continuous density, an imposed temperature jump adds $w(t_j)\Delta T_j$ at its time $t_j$ to the heating integral. The thermal requirement at $D$ is therefore $\int_0^D W f\,dt\ge B(D)$, where

$$
B(D)=T_0-w(D)T_c+\int_0^D w(t)\frac{q(t)}{C}\,dt .
$$

All three terms in $B$ have units of kelvin. Cooling earlier in a compression history has a different effect on the endpoint than the same radiated energy released later.

### Two distinct tests of the initial molecular fraction

Substitute (2) into (6) and reverse the integration order. Define

$$
K(D,s)=\int_s^D W(t)G(t,s)\,dt,\qquad
J(D;x_0)=\int_0^D K(D,s)b(s)\frac{x_0}{1+x_0A(s)}\,ds.
$$

$K(D,s)$ is the temperature reduction in the weighted variable per unit molecular fraction added at time $s$. $J$ is the reduction from new molecules. At a deadline with $n(D)\ge n_c$, the two remaining conditions are

$$
\begin{aligned}
G(D,0) f_0 &\ge f_c-F(D;x_0),\\
K(D,0) f_0 &\ge B(D)-J(D;x_0).
\end{aligned} \tag{7}
$$

If $G(D,0)>0$ and $K(D,0)>0$, the smallest nonnegative initial fraction satisfying both conditions is

$$
\boxed{\displaystyle
f_{0,\min}(D,x_0)=
\max\left\{0,\frac{f_c-F(D;x_0)}{G(D,0)},
\frac{B(D)-J(D;x_0)}{K(D,0)}\right\}.} \tag{8}
$$

This is a conditional boundary for **occupancy at the deadline**. The larger positive term identifies whether molecular abundance or thermal energy limits that outcome. A required fraction outside the allowed initial states yields no admissible solution in that domain. For a zero coefficient, check its original inequality directly. If net radiative exchange makes $K<0$, the thermal constraint becomes an upper bound. Use (7) directly also when a denominator is numerically tiny. At earlier times apply (7) afresh, with the density requirement, to test for any joint entry. Independently reached minima of $T$ and maxima of $f$ need not coincide.

### How much initial chemistry is enough to change a decision?

At a fixed deadline and $x_0$, take a physically supported seed interval $[f_L,f_H]$. In the positive-coefficient case, with the density cut met, these seeds can disagree about occupancy precisely when $f_L<f_{0,\min}\le f_H$. If both lie on the same side, a large abundance ratio can have zero effect on this decision.

The sign of the electron response can also be checked analytically. For $W\ge0$ and fixed coefficients,

$
\frac{\partial J}{\partial x_0}=\int_0^D
\frac{K(D,s)b(s)}{[1+x_0A(s)]^2}\,ds\ge0 .
$

The derivative of $F$ has the same form with $G$ replacing $K$. Thus each lower bound in (8) is nonincreasing in $x_0$. A higher electron fraction cannot raise the required seed in this limit. If coupled histories reverse the trend, inspect the terms omitted from this comparison, including changes in $p_{\rm ad}$, Compton heating or cooling, and the temperature dependence of the rates. When initial fractions are correlated, test only allowed pairs before assigning physical significance.

A useful separation follows immediately. If only $f_0$ differs,

$$
\Delta f(D)=G(D,0)\Delta f_0,\qquad
\Delta T(D)=-\frac{K(D,0)}{w(D)}\Delta f_0. \tag{9}
$$

For constant density, $W>0$ and constant $d>0$, $G(D,0)=e^{-dD}$ but $K(D,0)=W(1-e^{-dD})/d$. Even after most original molecules disappear, heat already radiated can leave a temperature difference. Later thermal relaxation can reduce this difference in the coupled system. Equation (9) alone cannot establish a persistent effect in a cloud.

## 4. A solvable limit and a falsifiable prediction

Consider a hold at fixed density above the cut, $T_0>T_c$, no additional heating, $d=0$, constant $a,b,W>0$ and $x_0>0$. Reset the clock at the start of this hold, so $f_0,x_0,T_0$ here are the **post-compression** values. Freeze the coefficients while allowing the energy variable to respond. With $u=a x_0 D$ and $L(u)=(1+u)\ln(1+u)-u$, integrating (4) gives

$$
T_0-T(D)=W\left[f_0D+\frac{b}{a^2x_0}L(u)\right]. \tag{10}
$$

The time required to pass the molecular cut is zero if $f_0\ge f_c$. Otherwise it is

$$
\tau_f=\frac{\exp[a(f_c-f_0)/b]-1}{a x_0}.
$$

The thermal crossing $\tau_T$ is the positive root of (10) with $T(D)=T_c$. The joint crossing is $\max(\tau_T,\tau_f)$ because the two conditions are monotone in this limit. At a thermal crossing,

$$
\frac{\partial \tau_T}{\partial f_0}
=-\frac{\tau_T}{f(\tau_T)}.
$$

This follows by differentiating the accumulated loss with respect to its upper limit. A small fractional seed change has a fractional timing effect scaled by $f_0/f(\tau_T)$. If newly formed H₂ dominates at the crossing, seed sensitivity is weak in this limit. The derivative of the joint time changes when the limiting cut switches.

For $u\ll1$, $L(u)=u^2/2-u^3/6+\cdots$. The seed supplies a cooling term linear in time, while the newly produced molecules initially supply a quadratic term,

$$
T_0-T(D)\simeq W\left(f_0D+\tfrac12 b x_0 D^2\right). \tag{11}
$$

Their early contributions match near $D=2f_0/(b x_0)$ only if that time lies within the approximation. For a negligible seed the early thermal time scales as $x_0^{-1/2}$, while the molecular crossing scales as $x_0^{-1}$. These give distinct timing predictions to test in the controlled limit. At $x_0=0$ there is no formation in (1), and (10) reduces by continuity to seed cooling alone.

### What changes during a density ramp?

A second solvable limit isolates compression. Let $a=\alpha n$, $b=k n$ with constant $\alpha,k>0$ and $d=0$. Hold the chemical coefficients fixed, and allow the proper density to vary. Define the integrated density $U(t)=\int_0^t n(s)\,ds$. Changing variables in (2) gives

$$
x(t)=\frac{x_0}{1+\alpha x_0 U(t)},\qquad
f(t)=f_0+\frac{k}{\alpha}\ln[1+\alpha x_0 U(t)].
$$

For an exponential ramp from $n_0$ to $n_1>n_0$ in $t_r$, followed by a hold $R$ at $n_1$,

$$
U(t_r+R)=t_r\frac{n_1-n_0}{\ln(n_1/n_0)}+n_1R.
$$

For positive $x_0$, a molecular cut above the seed requires $U_c=\{\exp[\alpha(f_c-f_0)/k]-1\}/(\alpha x_0)$. The minimum additional hold for this cut alone is $\max[0,(U_c-U(t_r))/n_1]$. At fixed endpoints a faster ramp leaves less time for formation during compression. This is a prediction at fixed coefficients. Faster compression also raises the instantaneous heating rate in (5) and can change the chemical rates.

For the M12 baseline geometry, the logarithmic mean density is $297/\ln100=64.49$ H nuclei per cubic centimetre. The 2 Myr ramp contributes the same integrated density as about **0.430 Myr** at 300 nuclei per cubic centimetre. This equivalence applies to (1) in this limit. Equal $U$ alone does not make the energy integrals equal. Comparing histories matched in $U$ is a way to look for the effects of temperature, radiation and the ordering of the compression.

## 5. When the temperature and chemistry respond together

The previous sections distinguish a prescribed coefficient from a predicted state. In the coupled problem let $\mathbf{y}=(x,f,T)$ obey $\dot{\mathbf y}=\mathbf{g}(\mathbf y,t)$ under a common density and external forcing history. For example, [M12's rate function](../../experiments/m12/cooling.py) includes the neutral fraction, mutual neutralization, temperature-dependent emissivity, a signed CMB term, Compton exchange and optional shielding. The minimal electron equation (1) drops the neutralization sink. Even if the density is imposed, none of these additional coefficients is guaranteed to match between parcels.

Equation (6) still applies with each parcel's own rates for constant $C,\beta$. For common $n(t)$, the same initial temperature and the same impulse heating, an exact difference is

$$
w(D)\Delta T(D)
=\int_0^D\frac{w}{C}
\left[\Delta q-\bar\ell\,\Delta f-\bar f\,\Delta\ell\right]dt, \tag{12}
$$

where bars are arithmetic means of the two trajectories at the same time. The two molecular terms follow by expanding $\Delta(f\ell)$. They locate the contributions of abundance and changing cooling power to the energy difference. This accounting alone cannot assign causation, because the rate coefficients also respond to the changing state.

For a local prediction take $p=\ln f_0$ or $\ln x_0$ at a positive starting abundance, with the other independent inputs fixed. Differentiating the state equation gives

$$
\dot{\mathbf s}_p=(\partial_{\mathbf y}\mathbf g)\mathbf s_p+
\partial_p\mathbf g,\qquad
\mathbf s_p=\frac{\partial\mathbf y}{\partial p}.
$$

The initial columns are $(0,f_0,0)^\top$ and $(x_0,0,0)^\top$, respectively. The explicit $\partial_p\mathbf g$ vanishes for a pure initial-state change. If an imposed shock adds a fixed temperature increment at a fixed time, these sensitivities are continuous across the jump. A state-dependent jump requires differentiating the jump rule.

At a smooth first crossing with one active cut $h(\mathbf y,t,p)=0$ and nonzero crossing speed, implicit differentiation gives

$$
\frac{d\tau}{dp}
=-\frac{h_{\mathbf y}\mathbf s_p+h_p}
{h_t+h_{\mathbf y}\mathbf g}\bigg|_{t=\tau}. \tag{13}
$$

For $h=T-T_c$ this is $-s_{T,p}/\dot T$. Near heating–cooling balance the denominator may be small, making first-entry time sensitive even to weak changes in temperature. A large derivative can also signal a nearly tangent crossing. When the active cut changes, the histories diverge strongly, a shock triggers entry, or one parcel never crosses, compare finite pairs directly. Check that a putative timing shift exceeds event-location and step-size uncertainties. A prescribed temperature track can test chemistry but cannot measure the thermal response to that chemistry.

## 6. When does a delay change an outcome?

First consider a pair with fixed histories up to interruption. Suppose $\tau_A<\tau_B$. Their first-entry labels differ precisely when

$$
\tau_A\le D<\tau_B. \tag{14}
$$

For a post-ramp hold of length $R\ge0$ this selects the interval $[\tau_A-t_r,\tau_B-t_r)$ intersected with the allowed values of $R$. Both entries may already have happened during the ramp, in which case shortening the hold cannot separate them.

Now let $D$ be a random time at which a **common** history is cut short. Conditional on the forcing history $\mathcal H$, define $S_{\mathcal H}(t)=\Pr(D\ge t\mid\mathcal H)$. For fixed crossing times under that history,

$$
\Pr(\text{first-entry labels differ}\mid\mathcal H)
=S_{\mathcal H}(\tau_A)-S_{\mathcal H}(\tau_B). \tag{15}
$$

The derivation is subtraction of nested events. With a smooth deadline density $\rho_{\mathcal H}$ the result is the integral of that density across the interval, approximately $\rho_{\mathcal H}(\tau_A)(\tau_B-\tau_A)$ for a short interval over which the density is nearly constant. This gives a practical criterion for relevance. A long delay has little population effect if clouds rarely disperse during it.

For occupancy at exit, integrate $|I_A(t)-I_B(t)|$ over the conditional deadline distribution instead. Reheating can produce several disjoint intervals. Report the signed difference as well if the direction of the effect varies across histories. Estimate exit times independently of the cooling labels and track censored histories. If chemistry changes the density or the time of exit itself, (15) describes only a controlled truncation of fixed histories. A population forecast then requires the joint evolution of chemistry and dynamics.

### An example already in the M12 archive

In the [M12 case definitions](../../experiments/m12/run.py) the baseline and **fewer_electrons** differ only in the starting electron fraction among the prescribed inputs. Both start with $f_0=2\times10^{-6}$ and $T_0=300$ K. The imposed ramp goes from 3 to 300 H nuclei per cubic centimetre in 2 Myr at fixed background redshift 20. Both then stay at the final density for 6 Myr. M12 requires $n\ge100\ \mathrm{cm^{-3}}$, $T\le500$ K and $f\ge10^{-4}$ simultaneously.

| Archived case | Initial $x_0$ | First entry from start (Myr) | Time after ramp (Myr) | Cold at 8 Myr |
| --- | ---: | ---: | ---: | --- |
| baseline | 0.0002 | 2.089153 | 0.089153 | Yes |
| fewer_electrons | 0.00002 | 2.661361 | 0.661361 | Yes |

The [archived event times](../../experiments/m12/cooling-cases.csv) give a **0.572207 Myr** interval during which the two first-entry labels differ. For example, a 0.25 Myr hold puts the deadline at 2.25 Myr. Only the baseline has entered by then. The archive contains an actual **short_residence** run for the baseline. For the lower-electron case the statement follows from truncating the longer trajectory. No extra run was made.

The **late_shock** case enters at the baseline time but ends warm after a pulse. It illustrates why first entry and occupancy need separate reporting. These examples use selected, already inspected histories. They establish neither a distribution of physical residence times nor an effect of the initial H₂ seed, which is identical across the electron comparison.

## 7. What would establish a Paper I result?

[Latif & Khochfar, §3 and Fig. 1](https://arxiv.org/html/2412.02763v2) already varied the initial ionization and found delayed molecular formation. [Yoshida et al. (2003)](https://arxiv.org/abs/astro-ph/0301645) studied how dynamical heating can delay cooling in growing halos. The open question here is narrower. Can a calculation using the initial state and a specified forcing history predict the interval of changed cooling outcomes on independent histories, and do physically supported deadlines fall in that interval?

1. **Separate the mechanisms.** Map the two initial fractions separately and jointly, with the temperature free to respond. Distinguish admissible pristine states from imposed stress cases. Pre-ionized and HD-cooled gas needs a broader network and its associated thermal history.
2. **Test a prediction.** Specify coefficient histories for (8) without using the later temperatures of the test pair. Compare its limiting cut and timing predictions with coupled solutions. Test (13) with small paired perturbations before using it to interpret large changes. Evaluate both successes and failures, including missed crossings.
3. **Measure relevance.** Use independently selected histories and time windows. Bracket chemical rates and numerical errors. If only extreme initial states change the outcome, or timing windows rarely overlap plausible exits, report the resulting upper limits by domain. A cooling calculation cannot establish retention or a stellar mass.

The existing [M22 Step 0 design](https://github.com/tabilet/renaissance/blob/0ec08cab984b4d89fdf9db9d2d395c700d17f82c/experiments/stg04_3d/runsheets/t1-xh2-step0.md) screens initial H₂ at $z=200$ and two thermal CMB reaction rates before controlled compressions at $z=30$. Its initial electron fraction comes from CAMB. It has no independent initial-electron sweep or recombination-distortion arm. Its 400 K endpoint criterion and strict ratio trigger belong to that screen. The 500 K M12 example above is a different diagnostic.

This draft proposes analytical tests. The empirical importance and novelty of the joint boundary remain open. [Paper II](../02-rule-s/README.md) would separately test whether these variables improve predictions of bound cores.
