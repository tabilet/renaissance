# Can initial chemistry change which parcels cool in time?

[Paper I](README.md) · [Derivation](analytical-derivation.md) · [Draft numerical inputs](reproducibility/m12-extension.json)

**Proposed numerical experiment · draft 1.** Extend the [M12 parcel model](../../docs/m12-primordial-cooling.md) in a separate calculation. No result, approved milestone, run authorization or change to the archive is implied.

## 1. What would the theory have to predict?

Take two parcels through the same compression. Change only the initial number of H₂ molecules per H nucleus, $f_0$, holding the initial electron fraction $x_0$ fixed. **Can we predict the interval of interruption times for which exactly one parcel has cooled, including which parcel wins?** Repeat for $x_0$ at fixed $f_0$. Ask how much the H₂ answer changes across electron levels. Temperature must respond freely in the calculation that judges the prediction.

The [archived pair](reproducibility/analytical-checks.md) separates first entries by 0.572207 Myr even though both parcels finish cold. It varies electrons alone and has already been inspected. Exclude the entire archive from the score. [Muse’s review, §§7–10](https://github.com/tabilet/renaissance/blob/3db4fc73c3db0625075c44b7c29995e7174435d5/papers/01-h2-chemistry/literature-map.md) identifies precedents for both individual interventions and finds no directly usable distribution of dense-parcel lifetimes in its search. The contribution to test is a joint, quantitative prediction with independent deadlines. Priority remains open.

Separate three possible findings.

1. **Chemistry.** A difference in $f$ can shrink while a temperature difference survives. Measure each term in the energy balance.
2. **Prediction.** A timing shift in coupled integrations can be real even if the prescribed-coefficient approximation gets its sign or time window wrong. Score the forecast independently.
3. **Relevance.** Even a well predicted shift may lie wholly before or after the permitted exits. Report the effect under each declared interruption scenario. Inferring a halo fraction would require further data.

## 2. Matched histories and interventions

Use [M12’s rates and units](../../experiments/m12/cooling.py) at [the design base](https://github.com/tabilet/renaissance/tree/fb1eb5aa63787ae24836b57d417701e52f8973fb). Set $t=0$ at the start of compression. For ramp length $t_r$ impose

$$
n(t)=n_0\exp\!\left[\ln(n_1/n_0)\min(t/t_r,1)\right],\qquad
0\le t\le H=t_r+6\ {\rm Myr}.
$$

| Input | Proposed values |
| --- | --- |
| Proper H nuclei per cm³ | $n_0=6$, $n_1=120$ or $360$ |
| Ramp length | 0.8, 3.2 or 6.4 Myr, crossed with both final densities |
| Gas and radiation | $T_0=180$ K, fixed $z=20$, signed H₂ exchange against the CMB and Compton exchange, no imposed stellar field in the main arm |
| Reference state | $x_*=2\times10^{-4}$, $f_*=2\times10^{-6}$, both per H nucleus |
| $x_0/x_*$ | 0.1, **0.5, 1, 2**, 5 |
| $f_0/f_*$ | 0.1, **0.3, 1, 3**, 10 |

The two endpoints put one hold just above the density cut and the other well above it. At the larger compression even the adiabatic endpoint $180(360/6)^{2/3}$ is below 4,000 K. The six histories sample different exposures without using a fitted crossing time. The bold inner square is the primary comparison. Outer levels test extrapolation. All combinations are imposed sensitivity tests. Even the inner square has no assigned cosmological frequency.

In each cell set $x_{\rm HII}=x$, $y=x_{\rm HI}=1-x-2f$ with neutral helium and M12’s fixed heat capacity. Recompute the neutral share after each intervention. Use the same forcing, rate tables, starting temperature and deadline law within every pair. Keep mutual neutralization on. The fully coupled target evolves $x,f,T$, including the state dependence of H⁻ branching, electron loss, collider density and cooling. No supplied temperature track enters this target.

Run each of the following proposed arms separately on the same grid. Always start from the main settings.

| Arm | Single modification | Purpose |
| --- | --- | --- |
| Main | None | Primary decision |
| Pulse | Add 700 K at $t_r+1.5$ Myr, with $x,f$ continuous | Can first entry and persistence separate? |
| Loss | Unshielded constant molecular destruction $d=10^{-14}$ s⁻¹, zero H⁻ detachment | Test survival weighting $G$ with a specified loss |
| Attachment, two arms | Multiply radiative attachment by 0.8 or 1.2 in **both** formation and the electron sink | Sensitivity to production |
| Exchange, two arms | Multiply the signed H₂ cooling term by 0.8 or 1.2, with Compton unchanged | Sensitivity to emissivity |

The four rate changes are diagnostic brackets chosen for this draft. They carry no probability or laboratory error interpretation. Compare each answer to main and flag any sign or decision change. A pulse prescribes heat only. The loss arm isolates destruction of existing molecules. Neither represents a complete radiation or shock model.

**Cost in trajectories.** The first decision needs 6 × 9 = 54 coupled trajectories including six references. Completing the main grid adds 96. The six other arms add 900. The full design has 42 references and 1,008 other grid cells, plus 48 local derivative checks (§5), giving 1,098 coupled trajectories per resolution, excluding verification fixtures. Two resolutions give 2,196. A deadline reads a trajectory prefix. It costs no extra evolution and supplies no independent replicate. The primary block and derivative checks can be implemented first. Keep all stress results separate even if they are more striking.

## 3. Predict before opening the paired solutions

**Information allowed.** For each arm and forcing history compute one coupled reference at $(x_*,f_*)$. From this one path prescribe the following coefficients for every initial state in that block. Use seconds in all rate integrals and convert once at the reporting boundary. With a star denoting evaluation on the reference path, take

$$
a_*=-\dot x_*/x_*^2,\quad
b_*=\dot f_{\rm form,*}/x_*,\quad d_*=k_{\rm LW,thin},\quad
q_*=-P_{\rm Compton,*},\quad
\ell_*=P_{\rm H_2,net,*}/f_* .
$$

Here the starred fractions in the ratios are instantaneous. Read the source terms directly from the rate law. $P$ is signed loss per H nucleus per second. Apply arm multipliers before taking ratios. Add the weighted pulse once, outside $q_*$. Require positive denominators and complete, valid reference coverage. A missing reference leaves the entire forecast block unresolved.

**One explicit approximation.** The primary $a_*$ absorbs M12’s extra electron sink into a prescribed coefficient. The integral solution still holds for this function of time. Also report the literal recombination-only version $a_*=\alpha(T_*)n$ with everything else identical. This measures the change in transfer error from dropping that sink in the forecast. Do not switch predictors after scoring. The primary forecast buys one coupled calibration trajectory per history. It tests transfer to new initial chemistries under that forcing. It cannot claim prediction from density alone or transfer to a new history without a reference.

Use (2), (6) and (7) to predict $x,f,T$ continuously. For efficient quadrature accumulate $A,G(t,0),F$, the weighted heat input, $K(t,0)=\int_0^t W(s)G(s,0)\,ds$, and $J=\int_0^t W(s)F(s)\,ds$. Check against the reversed integral in the worked cases. For every deadline use density and the two signed inequalities in (7). Report the seed boundary (8) only when its positive denominators are resolved. For zero, tiny or negative coefficients use the inequalities directly, retaining upper bounds and impossible or unconstrained cuts. Locate first entry from the entire predicted path. A terminal seed threshold alone cannot supply it.

- With common coefficients and positive $K$, increasing the seed at fixed $x_0$ lowers the predicted temperature by (9) and raises $f$ by $G\Delta f_0$. In the loss arm test for a residual heat difference after direct seed survival declines. In the main arm $G=1$. A shrinking **relative** abundance contrast there does not establish destruction of initial H₂.
- At each tabulated deadline, sort the five seeds at each fixed electron level. Save the predicted pass set, limiting cut and boundary. From coupled results report every adjacent change of occupancy, all-pass/all-fail cases and any reversal. Treat passes forced by the known reference as verification only. For a single rising transition compare the predicted boundary with the bracket (last fail, first pass]. A reversal contradicts a monotone lower-bound description in that cell. Never impose monotonicity or search for extra seeds after seeing a transition.
- For the no-sensitivity comparator give every cell its reference history. Also forecast after replacing only $f_0$ or only $x_0$ by its reference value. These controls have the same access to the reference. The effective-loss reference replay is a verification check and earns no predictive credit.

**Separation of work.** After review and separate authorization, first seal the design, solver revision and expanded cell IDs. Use archived and manufactured cases only for development. Next write and hash the reference coefficients, all forecasts, comparison forecasts, derivative predictions, masks and scoring rules at both resolutions. Only then expose coupled nonreference cells or finite-difference perturbations to the scorer. The [input file](reproducibility/m12-extension.json) specifies independent arm overrides. Expand each grid axis by Cartesian product, multiply the two initial fractions by their respective factors, and translate the pulse offset to absolute time by adding the ramp length. Local checks use the reference times the exponential of the indicated offset on just one fraction. Retain failed predictions. Never substitute a target’s later rates into its forecast. If an implementation repair requires reopening predictions, preserve both versions and label the affected comparison exploratory.

## 4. Define cooling, persistence and an exit

Use the M12 joint indicator

$$
I(t)={\bf1}\{n\ge100\ {\rm cm}^{-3},\quad T\le500\ {\rm K},\quad f\ge10^{-4}\}.
$$

Record every entry and exit from $t=0$, including pre-hold entries. Set $\tau$ to first entry. At $D=t_r+R$ score separately

- **First entry** $E(D)={\bf1}\{\tau\le D\}$, the primary endpoint.
- **Occupancy** $I(D)$, even if there was an earlier exit.
- **Persistence** $P(D)=1$ if the parcel has been continuously eligible throughout $[D-0.25\ {\rm Myr},D]$ and this interval lies within the observed path. Otherwise assign zero for a known failure or insufficient elapsed time, and unknown for missing data. Also give the first completion time of such a spell, the longest uninterrupted duration and whether the first spell lasted to $D$.

The 0.25 Myr duration is a common diagnostic duration chosen for comparison. It has no status as a collapse time. Treat impulses as right-continuous. Preserve both sides for audit. A cut attained only in a left limit at the jump does not count. A completed path with no entry through $H$ supplies zero first-entry labels on this support and a right-censored time. Never turn it into an event at $H$.

**Three common deadline laws.** Let $u=R/(6\ {\rm Myr})$ on $[0,1]$. Use densities in $u$ of $1$ (primary), $2(1-u)$ (early exits) and $2u$ (late exits). The corresponding survival functions inside the hold are $1-u,(1-u)^2,1-u^2$. Extend by one before and zero after the hold. The laws are fixed independently of all cooling times. Tabulate point labels at $R=0,0.1,0.5,1.5,3,6$ Myr in addition to integrating the continuous laws. The imposed hold clock starts at $t_r$. Total exposure above 100 includes the preceding ramp from $t_{100}=t_r\ln(100/n_0)/\ln(n_1/n_0)$. Report that duration too.

For a high-minus-low pair the signed first-entry effect is
$S(\tau_{\rm hi})-S(\tau_{\rm lo})$ by (15). A positive value means that some deadlines favor the high member. Intersect the interval in (14) with the hold. Two pre-hold crossings can have different times and exactly zero effect here. Integrate the actual unions of intervals for occupancy and persistence. Split at both members’ changes and integrate by differences of the chosen CDF. Check the first-entry result both ways. Report signed and absolute effects separately so opposite gains cannot cancel. These scenario probabilities describe a common exogenous interruption. Feedback of cooling on the lifetime falls outside this design.

## 5. Checks that can fail independently

**Algebra and code.** Reproduce the [two worked limits and derivative](reproducibility/analytical-checks.md), sign of adiabatic work, zero formation, pure exponential loss, a zero cooling kernel and a negative kernel. Require agreement with unrounded exact state and integral values to $10^{-7}$ relative with absolute floors of $10^{-10}$ in fractions and $10^{-5}$ K in temperature. Check a pulse that interrupts a cold interval, an entry exactly at a deadline, two pre-hold entries, only one finite crossing, and a truncated path. For equal exposure $U=\int n\,dt$, compare the 0.8 and 3.2 Myr ramps at fixed $n_1$, setting the longer ramp’s hold to zero and the shorter hold to the difference of the ramp exposures divided by $n_1$. With $a=\alpha n,b=k n,d=0$ and constant $\alpha,k$, (4) with the exposure substitution must give equal $x,f$. Repeat by reading the same prefixes in the coupled grid. Thermal feedback is free to break that equality.

**Archive regression.** Recover M12 baseline and fewer-electrons first entries to $10^{-5}$ Myr, short-residence classification, the late-shock exit and the strong-shock domain stop using the [original settings](../../experiments/m12/run.py). Keep the archived rate law and outputs intact. Verify the effective reference replay against each coupled reference using the event tolerance below and the exact checks’ state tolerances at the union of accepted step endpoints and both sides of every impulse. If a verification check fails, stop interpretation and diagnose it before scoring.

**Local response.** On each main reference integrate the two tangent columns in (13) with the initial vectors from §5 of the derivation. Use the Jacobian of the coupled rates on each smooth branch. For the $T=300$ K associative-detachment switch, locate the crossing, use one-sided rates and update each column by
$\mathbf s^+=\mathbf s^-+(\mathbf g^+-\mathbf g^-)\,s_T^-/\dot T^-$
for a transverse switch in chronological order. This accounts for changes in switch time. At fixed ramp breaks and additive pulses the columns are continuous. Mark grazing or ambiguous switches unresolved.

Predict $d\tau/d\ln f_0$ and $d\tau/d\ln x_0$ only for an isolated transverse first entry. A density-limited smooth crossing has zero initial-chemistry derivative. Compare to independent coupled solves at log offsets $\pm0.02,\pm0.01$ on one axis at a time, eight per history. Use central differences divided by twice the log offset. Require the same active cut, same switch sequence through entry and no unresolved competing roots. Otherwise report a finite contrast only. Require both the difference between the two slopes and the finer slope’s error against (13) to be at most the larger of 5% of the absolute tangent and 0.002 Myr per log unit. Propagate event brackets and resolution drift through the differences. Classify straddling results as unresolved. A failed local test blocks interpretation by that derivative. It cannot be repaired by a successful finite-pair score.

**Numerical evidence.** Use segmented Radau with dense output. Compare $(\mathrm{rtol},\mathrm{max\ step/Myr})=(2\times10^{-9},0.05)$ and $(2\times10^{-10},0.025)$ with [M12’s scaled absolute tolerances](../../experiments/m12/cooling.py) in its state order. Split at ramp end, impulses and rate-law switches, restarting on the outgoing branch. Refine reference interpolation and forecast quadrature with the dynamics. Independently integrate the two heat ledgers from dense states. Check M12’s signed relative energy residual to $10^{-6}$ and (12) to $10^{-6}$ of the largest absolute weighted ledger term or 1 K, whichever scale is larger. Save the three signed contributions of (12) separately at the reporting deadlines. These diagnose feedback after scoring.

Find roots of each cut separately on every accepted segment, including interior extrema of dense interpolants and the exact density crossing. Isolate roots to $10^{-8}$ Myr, partition the path and test endpoints and interiors. Check one-sided states at discontinuities. Unresolved tangencies or ordering, different entry/exit counts, changed active cuts or event drift above $10^{-5}$ Myr make affected labels uncertain. Sampling plots more finely is no substitute for resolving events. Retain the envelope of both resolutions’ brackets in all scores.

Stop on a solver failure, negative abundances, $y<0$, loss of trace validity ($x$ or $f$ above 0.02), $T$ reaching 10 or 4,000 K, or $n>10^4$ cm⁻³. Retain earlier verified intervals. Apply the same validity window to predictions. Log the H⁻ equilibration time against local compression, chemical and thermal times, flagging a ratio above 0.1 to any finite evolution time ($|v/\dot v|$ for $v=n,x,f,T$ on smooth segments). Report these cases separately as limits of the steady-intermediate interpretation. A domain stop is never a warm classification.

## 6. Decide what the experiment shows

**Primary contrast.** Within each history compare the two extreme **inner** seed levels at each of the three inner electron levels. Reverse the roles for electrons. This gives 18 paired contrasts per axis. Each primary contrast excludes the reference as a target. Give equal weight to the three contrasts in each history and then to the six histories. Compute the interaction as the high-electron seed effect minus the low-electron seed effect within each history. Report its forecast and coupled value. Shared cells and common forcing preclude treating the 36 contrasts as independent draws.

For the primary uniform deadline let $c(u)=E_{\rm hi}(D)-E_{\rm lo}(D)$ in the coupled target and $\hat c$ its forecast. Define

$$
M=\left\langle\int_0^1 |c(u)|\,du\right\rangle,\qquad
L=\left\langle\int_0^1 |\hat c(u)-c(u)|\,du\right\rangle.
$$

Here brackets denote the weighting above. $M$ is both the share of deadlines affected and the loss of predicting no change. $L$ charges one for a missed or invented difference and two for a reversed direction. Thus a correctly sized interval in the wrong location can fail. Show per-history results, worst error, missed and spurious intervals, reversal mass, signed effects, individual crossing errors where both enter, and the full censored counts. Compare individual labels too, since both members could be wrong in the same way.

**Scorer fixture.** Suppose only the high member has entered for $1\le R<2$ Myr, and the forecast puts the same difference at $2\le R<3$ Myr. Under uniform exits both predict the same signed effect of $1/6$, yet the loss is $2/6$. A forecast with the correct interval but reversed direction also loses $2/6$. The exact forecast loses zero. Verify these values before reading any targets.

**Proposed decision limits.** Judge the axes separately. One percentage point of uniform deadline mass corresponds to 0.06 Myr of the six-Myr window. This is a proposed reporting scale for this experiment. The 25% improvement requirement asks the forecast to remove at least a quarter of the no-change error. Neither choice is an observational constraint.

1. Call an effect **resolved at the chosen scale** if $M\ge0.01$ and at least two histories have a within-history mean of at least 0.01. If the upper bound on $M$ is below 0.01, report a small average with its bound and the largest individual exception. If the mean qualifies but only one history qualifies, report a localized effect.
2. For a resolved effect, call the forecast **predictive on this grid** only if $L\le0.01$ and $L\le0.75M$. Otherwise report failure of quantitative transfer when a limit is demonstrably missed. A vanishing signal earns no forecast success. An electron-only success leaves the seed hypothesis unsupported at this scale.
3. Integrate uncertainty over the disputed intervals, including the unobserved remainder after any stop. For each uncertain binary label allow both values, respecting already established first entries. Take minimum and maximum possible contributions to $M$ and $L$ on each partition and sum with the original weights. Require the same conclusion across these conservative bounds, using $L_{\max}\le0.75M_{\min}$ for success and $L_{\min}>0.75M_{\max}$ for a definite relative failure. Otherwise mark the decision **inconclusive**. Publish covered and unknown deadline mass. No deleting or replacing cells.
4. Repeat descriptively for early and late exits, occupancy, persistence, outer levels and other arms. For the outer comparison use the outer extremes at each of the five opposite levels. Show the full five-by-five response surfaces and the inner contrasts for every arm. None of these can rescue a failed primary comparison.

## 7. Evidence to keep and the next scientific decision

Keep an immutable input table, code and environment revisions, reference histories, sealed predictions and their checksums, target histories and a separate score table. Key records by arm, density endpoint, ramp, both exact input levels, perturbation and resolution. Include units, validity horizon and reason, rate switches, heat ledgers, entry and exit brackets, active cuts, boundary brackets and unresolved mass. Keep dwell and deadline laws explicit in the score keys.

The main figure should overlay forecast and coupled disagreement intervals on a common hold-time axis, with color indicating which member cools first. A second panel should show first entry, occupancy and continuous persistence across the pulse. A table should show both axes, interactions, all six history scores and rate sensitivity, including nulls.

A positive result would justify testing the forecast on **independently prepared joint states and histories**. Require matched $n,T,x,f$, radiation and prior ionization records, and separately measured parcel identities, threshold entries, exits and censoring before assigning physical weights. Compare available time with local dynamical and cosmic clocks. Pre-ionized or HD-sensitive gas requires an expanded network. A small or failed seed result should be reported with its domain and upper bounds even if the electron result is strong.

This experiment ends at a thermal criterion. It cannot establish gravitational retention, star formation or a UV history. [M22 Step 0](README.md) retains its own starting conditions, rate controls and release criteria. No M22 result is needed to define or score this test.
