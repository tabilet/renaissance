# M10: Filaments inside sheets and knots inside filaments

**Research question.** On common spatial support, does a flow-based method recover independently labeled filaments or compact knots that a spherical density screen misses? At matched boundaries, do those extra *true* detections have unusually high density contrast? This milestone uses controlled synthetic scenes. It does not estimate the number of primordial structures or predict whether any candidate feeds a star.

## What the nesting labels mean

A sheet has a coherent plane and strongest proper contraction normal to it. A sheet-fed filament has additional in-plane convergence toward a spine. A filament-fed knot adds convergence along the spine toward a compact region. These are hypotheses about gas motion: a thin feature in a projection, a local velocity-gradient eigenvalue, or an overdensity alone does not establish persistent feeding. The physical diagnostics should be measured in the rest frame of the corresponding pattern, with Hubble expansion accounted for when interpreting proper contraction. An independent filament or compact knot may have no parent. A child assigned to the wrong parent counts as a false association even if its geometry is detected.

The flow directions are measured separately. Given the sheet normal n and the spine tangent t projected into the sheet, use the in-sheet cross-spine direction m perpendicular to both. Measure inward mass flux on opposing faces in each direction: −∫ρ (u − u_face)·n_out dA, with the proper physical velocity u and the velocity of the aperture face. Report sheet-normal supply, in-sheet feeding toward the spine, and axial feeding toward a knot. Subtracting the frame's drift does not remove general shear or inflow from only one side. Opposing inward signs are an initial conservative control; a real one-sided supply or curved spine might require different criteria. A separate [affine face test](../experiments/m10/feeding-control.json) shows that rotating the sheet and shifting its bulk velocity leave these channel assignments unchanged. Uniform along-spine throughflow has one inward and one outward face and is rejected.

This study uses [M09's matched-aperture and full-density controls](m09-linear-boundaries.md). Broadly related work includes the multiscale density and flow tracers in [Cautun et al., NEXUS](https://arxiv.org/abs/1209.2043) and velocity-shear classification in [Hoffman et al.](https://arxiv.org/abs/1201.3367). Neither method establishes whether a particular primordial gas patch forms a star. Some simulations show a filament-mediated route in suppressed-small-scale-power models, for example [Gao & Theuns](https://arxiv.org/abs/0709.2165); that result under different initial power does not establish the frequency of this pathway in standard ΛCDM.

## What can actually raise the contrast?

For a moving mass element with no mass exchange, continuity gives

```text
d ln(1 + δ) / d ln a = 3 − tr(G)/H
```

where G is the proper velocity gradient including the Hubble term. Additional contracting axes can accelerate density gain if they increase **total** compression and the material resides long enough. Axis count alone has no such guarantee. In an [exact imposed affine-flow control](../experiments/m10/continuity-control.json), a single axis gains contrast Δ≈0.45 from initially uniform gas, and strengthening compression in a second and then third direction raises it to 0.99 and 1.62 over the same Δln a=0.25. A pure one-axis flow with the *same trace* as the last case gives exactly the same Δ=1.62 and the same volume change, while producing a different shape. All four conserve enclosed material mass. Hubble expansion can also allow the contrast to rise while the physical parcel volume still increases.

The affine control is kinematic and follows the same gas parcel. The blinded aperture comparison measures contrast in geometric windows. Its density field and flow are synthetic prescriptions, not the outcome of real gas dynamics, and the analysis keeps those two types of measurement separate.

## Blinded benchmark

The development set covers nine prescribed families; three independently reserved seeds per family make 27 held-out scenes. These include sheets without children, deliberately nested structures, independent filaments and knots, projected crossings of physically separate filaments, shear, throughflow, passive density peaks and transient convergence. Noise, orientation, widths and pattern translation vary between realizations; the model sees only fields, coordinates and times. The three synthetic epochs use supplied velocities interpreted as proper, without an added Hubble term. Adding an isotropic Hubble term to peculiar input is tested separately. Moving-centre tracks are Eulerian pattern persistence, not material gas tracks.

The flow detector combines smoothed strain, oriented two-sided mass flux and temporal persistence, then merges same-geometry overlaps across scales. At each epoch a nesting edge must pass geometric overlap and the added-axis test in the translating parent frame: in-sheet cross-spine feeding for a filament and along-spine feeding for a knot. Its reported sensitivity checks vary face widths and compare moving and fixed frames. Analytic fixture labels are held back from the detector.

Use the same sampled volume and comparable scales for a spherical density-peak baseline. The sphere radii match the Gaussian filters' per-axis second moment to the nearest cell. Freeze settings and source hashes before the holdout. Count unique matches one-to-one at IoU ≥ 0.25; score geometric rank and true parent edges separately. Use the truth object's equal-volume spherical contrast to compare high contrast across methods, both as a top-decile local percentile and as an absolute Δ≥1 flag. Neither is a collapse label. A periodic density-derived tide score is exploratory in this nonperiodic synthetic setting. The M09 full-volume density null remains a separate exact control: imposing independent velocity fields here deliberately violates the null's common-source assumptions.

A gain over spherical density peaks tests the combined **shape and flow** method. It does not establish a gain over every density method, or isolate the information contributed by velocity alone. A later comparison needs a similarly flexible density-only shape method and a physical tidal field on qualified data.

## Result and handoff

### The extra information was in the flow, not a larger object count

| Method | True objects found (of 24) | Extra detections | Correct parent links (of 6) | False parent links | Mean matched IoU |
|---|---:|---:|---:|---:|---:|
| Oriented geometry + persistent flow | 24 | 0 | 6 | 0 | 0.570 |
| Spherical density peaks | 24 | 67 | 6 | 55 | 0.451 |
| Spherical peaks of the density-derived tidal proxy | 24 | 68 | 6 | 56 | 0.451 |

All three methods found the **same** 6 labeled sheets, 12 filaments (including the physically separated tracks seen as crossings in projection), and 6 compact knots. All 24 lie in the top decile of matched spherical density contrast and have mean spherical Δ≥1 on their truth apertures, consistent with how these fixtures were prescribed. The flow method therefore found **no additional true high-contrast structures** on this first holdout. It rejected the extra candidates made by the density-only screens. These counts use the frozen thresholds, aperture families and labels: the benchmark asks for persistent kinematic structures, so some density-only extras are genuine density peaks that do not have the designated flow.

The detector assigned all 24 correct contraction-axis counts. For the three true sheet–filament links, both in-sheet cross-spine faces fed inward at all three epochs; the three filament–knot links met the corresponding along-spine test. It reported no knots or false links in the projected-crossing cases, and no candidates in the 12 shear, throughflow, passive-peak and transient scenes. These deliberately constrained flows and known synthetic labels do not test whether a knot is gravitationally bound or can fragment. The [disclosed-scene resolution diagnostic](../experiments/m10/resolution-control.json) reproduced the nested and projected-crossing detections, both nested links, and the passive-peak rejection at 32³, 40³ and 48³ without retuning. This is a limited resolution check, not a convergence claim for real turbulent gas.

Keep the three directional fluxes as separate measurements. Before drawing a physical conclusion, the test needs gas with more diverse histories, a density morphology comparator with comparable shape freedom, and independent evidence for cooling and binding. The holdout already tells us what it cannot distinguish: these high-contrast fixtures gave no additional recall for the flow method, and no inference about how nature populates the hierarchy.

M11 will address a separate question: whether cooling, self-gravity, instability growth and retention plausibly lead to a cold, gas-self-bound core. Finite widths, mass supply, shock and cooling times and residence matter. Stage 3 separates cooling, binding, protostars and sustained hydrogen burning (M12–M15). The Stage 4 simulation data gate remains in place (M16).
