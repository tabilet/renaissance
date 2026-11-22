# M02: Independent cold-core outcome for the later 3D comparison

## What the labels mean

Measure the predictor from early snapshots only. Begin the outcome window later, at the same predeclared lead time and follow-up duration for all methods. Find later gas condensations over the entire outcome domain, blind to the early detector's masks, halo status and assigned score. Join early candidates to late objects only after the late catalog is fixed.

1. **Intermediate: cold molecular gas.** Record mass and connected volume satisfying a cold, dense molecular screen. The [Schauer et al. example](https://arxiv.org/html/1811.12920) is T ≤ 500 K, n ≥ 100 cm⁻³ and x(H₂) ≥ 10⁻⁴. Use it as a literature comparison rather than a universal onset threshold. Use proper gas densities; define n_H as hydrogen nuclei per volume, x(H₂)=n(H₂)/n_H, and explicitly convert any molecular mass fraction. Cool gas alone can be transient or halo-confined.
2. **Primary: a resolved, cold, gas-self-bound condensation.** Build candidate components from later gas thermodynamic fields, using native neighbor connectivity or a validated regrid. Start with a declared connected-region rule in temperature and density (record H₂ as a diagnostic, including upper limits if missing). Subdivide touching condensations with a predeclared density hierarchy if necessary, and report sensitivity to component boundaries. Require resolved mass and size and adequate local Jeans resolution. Record resolution failures rather than converting them into non-events. A boundary extending off a cutout is unassessable unless surrounding data can establish membership.
3. **Persistence:** Match the same gas condensation across at least two later snapshots using retained mass or tracer overlap. Require both sufficient time separation to distinguish a transient crossing and adequate sampling of the core dynamical time. Specify the minimum separation, cadence, and retention fraction from available outputs and resolution tests before looking at comparative performance. Report merging and fragmentation. If tracer data are absent, use an explicitly flagged approximate match with a sensitivity check; mark persistence unknown where identities cannot be resolved.

## Binding measurement

For each candidate in physical coordinates, calculate its mass, center of mass, and kinetic energy relative to the core center-of-mass motion. Include resolved rotation, dispersion and infall in the kinetic **energy**, independent of whether the motion converges. Use the snapshot's proper internal specific energy, including any documented unresolved support, and calculate the internal gravitational energy due to the candidate gas only:

```text
K = 1/2 Σ_i m_i |v_i - v_CM|²
U = Σ_i m_i u_i
W_gas = -G Σ_{i<j} m_i m_j / |r_i-r_j|
B = (K + U) / |W_gas|
```

The displayed particle sum is the unsoftened reference expression. Use a potential or pair calculation consistent with softening and finite cells, exclude spurious point self-terms, and test resolution dependence against an analytic fixture. Convert peculiar velocities consistently to proper relative velocities when necessary. The initial energetic gate is B < 1 at both assessment outputs. Marginal cases need sensitivity checks against reconstruction and component boundaries. A negative instantaneous energy is a diagnostic; pressure work, mass exchange and tides make it insufficient on its own. Report externally confined or dark-matter-bound gas separately from gas-self-bound condensations. Surface pressure and tides can aid retention or cause disruption and should be recorded when available; do not silently add the host potential to W_gas.

Cooling and energy history help interpret the outcome: report net volumetric cooling, compression work, chemical abundances, and comparison with residence and dynamical times when available. Use later sink or star labels as secondary corroboration. The [Schauer et al. sink algorithm](https://arxiv.org/html/2008.05663) uses convergence, so its flag would build part of the predictor into the evaluation if used as the sole label.

## Checks before using real cores

The uniform-sphere reference is W_gas = −3GM²/(5R). A constant velocity added to every element should leave K and the label unchanged. A dispersion-supported or rotating control should have higher K than the otherwise identical stationary cloud. A cold but dispersing control can pass the temperature screen while failing the binding or persistence check. Exercise these controls with the actual simulation geometry and discretization before making abundance comparisons. Report externally confined, cold condensations as a separate sensitivity endpoint so the strict gas-only gate does not hide a route that relies on a halo.

## Minimum output contract

- Core catalog: epoch and proper COM, gas mass and extent, resolution flag, temperature and density summaries, H₂ convention and abundance, K, U, W_gas, binding ratio, external-confinement note, descendant ID and retained mass. Keep intermediate measurements even when the primary endpoint fails.
- Patch association: overlap in gas mass between the early patch and each later core using tracer IDs where possible; document fallback, association thresholds and ambiguous links. Keep 0, 1 and multiple cores distinct. A physically associated core may receive material from multiple patches; publish the links and a deduplicated core count.
- Evaluation status: confirmed persistent core, no qualifying core by the fixed horizon, or indeterminate (missing fields/cadence, insufficient resolution, incomplete volume, or unresolved tracking). Apply identical cuts to all predictor arms and report indeterminate rates separately.
- Lock classification parameters on a development subset after the M05 field audit and before the STG-04 comparison, including boundaries, physical time windows and how to classify near ties. M02 defines the method without claiming calibration to a simulation.

The outcome is the formation of a persistent, cold, self-bound gas core during the chosen observation window. It supports the comparison of potential first-star progenitors; later fragmentation, protostar formation and final stellar mass remain separate questions.
