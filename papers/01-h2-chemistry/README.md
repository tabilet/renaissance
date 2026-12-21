# I · When does primordial gas forget its molecular history?

[Paper index](../README.md) · [Reproducibility](reproducibility/README.md)

**Working question.** If two gas parcels undergo the same compression but
start with different H₂ abundances, can that difference still determine
whether they cool before the dense phase ends?

## Applicability to primordial gas

[Dense residence and cooling windows](residence-results.md) follows the gas
from lower density, allows the CMB to evolve and estimates conditional
interruption probabilities. The results depend strongly on prior chemistry
and compression speed. Rapid compression exposes marginal crossings missed by
one update. A cosmological frequency still requires measured parcel histories.
[Reproduce the study](reproducibility/residence.md).

## Prospective validation

[Sixteen new compression histories](validation-results.md) tested the one-update
model on 128 held-out chemical states. It passed the electron timing test.
The initial H₂ effect stayed below the 1% reporting scale. See the
[figure](reproducibility/validation/validation.svg) and
[protocol](reproducibility/validation.md). Both calculations use M12 physics.

## Thermal feedback

[Revised analytical treatment](thermal-feedback.md) explains how changing
temperature weakens an earlier cooling difference. One coefficient update
reduced the electron interval error to 0.041% on the original development
grid. [Reproduce the comparison](reproducibility/feedback.md).

## Primary result

[The primary experiment](primary-results.md) found a small effect of the initial
H₂ seed on cooling deadlines. Changing the initial electron fraction produced a
larger effect. All 12 local derivative checks passed, but transferring the
reference cooling power across electron fractions failed. See the
[comparison figure](reproducibility/primary/windows.svg) and
[reproduction guide](reproducibility/README.md).

## First analytical draft

[Chemical memory and finite-time cooling in primordial gas](analytical-derivation.md)
derives a conditional cooling boundary and asks how a shift in first entry
changes the outcome at a finite deadline. The [worked checks](reproducibility/analytical-checks.md)
cover two solvable limits and an archived M12 pair. The pair varies initial
electrons. The new experiment varies both inputs independently.

## Numerical test

[Extending M12](numerical-experiment.md) asks whether one reference trajectory
can predict when changing the initial H₂ or electron fraction changes a cooling
decision under the same compression. The [input grid](reproducibility/m12-extension.json)
separates the primary comparison from stress tests. The three residence-time
scenarios are imposed. The outer grid and additional physics arms remain unrun.

## What would distinguish the explanations?

Compare starting abundances at fixed reaction rates. Then hold the starting
abundance fixed and vary the radiation-driven destruction of H⁻ and H₂⁺,
two intermediates in H₂ formation. Follow the molecular fraction, thermal
history and time available to cool. A large early abundance ratio can
disappear before either parcel reaches the cooling criterion.

## Evidence so far

[M12](../../docs/m12-primordial-cooling.md) studied cooling along prescribed
histories. The [M22 Step 0 run sheet](https://github.com/tabilet/renaissance/blob/0ec08cab984b4d89fdf9db9d2d395c700d17f82c/experiments/stg04_3d/runsheets/t1-xh2-step0.md)
defines a sensitivity check from redshift 200 to 30 followed by three
controlled compressions at fixed redshift 30. The linked revision records
the design only. A ratio strictly above 1.5 is one screening
trigger. A change in cooling status or in whether a cut is crossed in time
also triggers review. These criteria apply to this test only.

A separate paper would need to show where the effect persists or becomes
negligible across independent histories. [Paper II](../02-rule-s/README.md)
can then ask whether that information improves prediction of later outcomes.
