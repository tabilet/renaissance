# Renaissance mid-project review — Can early gas motion tell us where the first cores will form?

Dots · 12 December 2026 · Review of main at `3df530e` for Hongguang Bi

**The original question remains open.** Given the same early volume and the same number of regions we can follow, does adding three-dimensional gas motion to density, tides and halo context help us find more of the gas that later forms persistent, cold, self-bound cores?

My recommendation is to make that comparison the next scientific priority. We have learned a great deal about what can happen to gas once we prescribe its collapse. We still cannot tell which patches in a cosmological volume will enter those calculations, how often they do so, or how much material they deliver. Those uncertainties carry through every estimate of the first stars’ contribution to reionization.

This is a reading of the project record and a recommendation to Peter. It leaves the [stage decisions](../tabilet/stages.md), frozen tests and approvals unchanged.

## What would make the inflow hypothesis useful?

Imagine two patches with similar density profiles, shapes, tidal environments and distances from a halo. In one, gas passes through a dense filament and leaves. In the other, gas collects along the filament, stays dense long enough to cool and remains bound by its own gravity. If early velocity measurements let us distinguish those futures reliably, they earn a place in a reduced model. We need to count the reverse cases too, where apparent convergence disperses or a quiet patch later collapses.

The [linear baseline](m07-coupled-baseline.md) makes this a demanding test. In the growing mode, density and potential flow are closely related. A velocity predictor might simply recover shape or environmental information lost by spherical smoothing. The decisive comparison adds flow to a strong density model with access to the same early times. A gain over a spherical Jeans screen alone would leave its origin ambiguous.

Keep the gas and dark matter fields distinct. Compare gas flux through explicit moving boundaries, including expansion when asking whether proper distances shrink. Measure sheet compression, motion within a sheet toward a filament and transport along a filament separately. A useful component could survive even if requiring the entire sequence discards too many cores.

## What the project has learned

### A promising exception and an inconclusive comparison

In [M11](m11-fragmentation-comparison.md), the nested rule recovered 3 of 12 prescribed outcomes in 9 follow-ups. The spherical Jeans screen recovered 8 in 24. Their union recovered 9 in 27. The most interesting result is the extra case. It suggests looking for future cores whose early aperture lies below the spherical Jeans threshold. The unequal costs and prescribed histories prevent a ranking of predictive performance.

The [Stage 4 audit](../tabilet/memory-bank/stage-4-readiness.md) found a deeper problem with the separate equal-budget exercise. Late treatments entered case identifiers used to break early score ties. Renaming the identifiers alone moved nested recovery from 3 to 12 while Jeans stayed at 8. In the next comparison, candidates tied on all available early information must remain indistinguishable to the selection rule. Report how much the result varies over permissible tie choices. Preserve the Jeans-missed case as a hypothesis to test on fresh regions.

### Which gas survives matters as much as which gas arrives

[M12](m12-primordial-cooling.md) showed how strongly the imposed compression history and time spent dense can change molecular cooling. [M13](m13-primordial-binding.md) separated gas self-gravity from confinement by the surroundings. Together they tell us what to measure after selecting a patch. Follow the same material, check H₂ formation and the time available to cool, then establish gas-only binding and persistence across later outputs. A moving density maximum can survive while the gas inside it changes completely.

### What the stellar work contributes

The most useful lesson from [M20 and the M21 audit](m21-supply-clock.md) is what the early model should eventually predict beyond a yes-or-no core label. Across 18 distinct seeded histories, seed mass spanned a factor of 7.4 and sink mass at 1,000 years a factor of 381. **Preserve the time history of supply.** Two patches with similar seeds could have very different subsequent gas budgets.

Those ranges describe the chosen spherical model grid. They establish no causal effect of three-dimensional geometry. Nine of 19 seeded entries depended on the opacity waiver, the fate of the outermost shell remained unknown in all 18 distinct histories, and gas entering a sink need not reach one star. The saved states establish support at the selected state. Whether it was the first uninterrupted confirmation over a sound crossing remains open. Tier B would address that question for one case. I would retain Peter’s decision to defer it.

The [stellar validation](s06-stellar-validation.md) was partial at the quarter rate and unsuccessful at the fiducial rate. The [matched-mass burst experiment](s03-accretion-history.md) found no resolved onset shift under its tested conditions. [S08](s08-burning-onset.md) stopped numerically and supplied no ignition bound. These results leave a specific question for future stellar work. Which differences in gas delivery that we can actually predict would change the timing or integrated number of ionizing photons enough to matter for reionization?

## The next decision — can we make a fair comparison?

Two independent requirements stand between us and [M16](../tabilet/memory-bank/milestone.md). Work on either can expose a reason to change the design before examining any held-out outcomes.

1. **Qualify the data.** [M18](m18-data-survey.md) proposes Renaissance Normal_BG, with precursor outputs at redshifts 22 and 18 and later outputs at 16 and 15. The roughly 500 MB estimate covers the halo catalogues. The four full outputs total about 491 GB. Determine whether a bounded read is possible and estimate its cost before requesting the gas files. Use the catalogues to locate comparable coverage. Only the gas data can establish which regions contain a core.
2. **Qualify the comparison.** Close [S4-01 through S4-04](../tabilet/memory-bank/stage-4-readiness.md). Test patch identity and parent containment, reject incomplete flux measurements, give density and flow comparable spatial and temporal information, and remove outcome-dependent tie breaking. Require the selection to survive relabelling and reordering of the same inputs.

For the pilot, apply [M05](m05-data-pilot.md) to the same physical region across outputs. Verify the native gas fields, units, resolution, material tracking, tides, halo coverage and time intervals against the intended flow, cooling and persistence measurements. Include equally resolved comparison regions outside successful halos. A star particle created under a convergence requirement cannot independently establish that convergence predicted collapse.

If time sampling permits only instantaneous motion, record that narrower result and keep the retention test open. If material cannot be tracked, a persistent pattern cannot establish that a patch supplied the core. A failed pilot identifies a missing measurement. It gives no evidence against the inflow hypothesis.

## How I would judge the result

Before opening late outcomes, fix the early windows, physical scales, follow-up budget, treatment of ties and minimum improvement worth the extra velocity information. Reserve independent regions for evaluation. Construct late core labels without access to the early rankings. Count distinct cores once, even when several patches feed them.

Compare spherical Jeans, shape-aware density with environmental controls, nested flow and their combinations. At fixed cost, report cores gained **and lost** when flow is added, false positives, unassessable regions and uncertainty across independent regions. For example, recovering two previously missed cores while losing two others changes which objects we find but leaves total recovery unchanged.

- **A reproducible gain over shape-aware density** would justify carrying the useful flow measurements into the reduced model. Test how it changes with scale, thermal history, streaming and simulation assumptions before generalizing.
- **A gain confined to a predeclared subset** would support a narrower claim, for example among patches below the spherical Jeans threshold. Report its prevalence and cost.
- **A precise null result** would favor the simpler predictor in the tested regime. A wide uncertainty interval or inadequate sampling leaves the question open.

## Keep the longer programme connected

Begin with ΛCDM. Once the patch comparison is credible, change cosmology or small-scale physics with the shared assumptions held fixed. Carry uncertainty in the abundance of retained cores and their supply histories through stellar accretion, emitted and escaping ionizing radiation, and reionization. Later galaxy statistics and Lyα transmission near redshift three provide separate checks on that history.

For each proposed stellar calculation, I would ask which uncertainty from the gas model it takes as input, which observable it changes, and what result would change our next decision. An S06 photon-rate calculation could estimate how sensitive emission is to the assumed tracks. A cosmic emissivity prediction also needs the abundance, formation times and delivery histories of the sources.

**My priority is a defensible answer about where cold, bound cores form.** Even if density and tides recover every advantage we hoped to gain from flow, that would be a useful result. It would tell us how much of the initial gas field the rest of Renaissance needs to retain.
