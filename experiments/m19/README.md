# M19: bridge physics for a cloud with an optional host halo

M19 removes M17's main model limit, neutral helium, and adds a host option, so
that a metal-free cloud can be followed to a hydrostatic seed with and without
a dark-matter halo. It reuses M17's code unchanged. The milestone
specification is in
[milestone.md](../../tabilet/memory-bank/milestone.md#m19---bridge-physics-for-a-cloud-with-an-optional-host-halo)
and its state in [status-M19.md](../../tabilet/memory-bank/status-M19.md).

## Frozen plan

[plan.json](plan.json) was frozen on 2026-11-29, before any M19 code, test or
solver run. It fixes:

- **Physics:** Saha equilibrium for He I and He II solved together with M17's
  hydrogen and H2 equilibrium, the ionization energy counted once inside the
  internal energy; He II bound-free and helium free-free opacities in Kramers
  form, and a He I bound-free estimate that always counts as out of range.
- **Host:** none; a static NFW or Burkert (cored) halo whose force acts on the
  gas with exact work; or the same halo as a no-force control.
- **Starting profiles:** uniform or Bonnor–Ebert-like density, static or
  homologous infall, with diagnostic rigid spin, set by cloud mass, radius,
  temperature, composition, infall speed and spin.
- **Model-limited rule:** a shell above 1e6 K, with degenerate or strongly
  coupled electrons, or with an out-of-range opacity term carrying at least 1%
  of a mean where the gas is not thin. A seed is labelled model-limited above a
  0.1 mass fraction.
- **Known-answer tests and tolerances,** the pilot cloud (M17's baseline), the
  pilot halo (NFW, 1e6 Msun, c = 2), three resolutions (N = 512, 1024, 2048),
  deadlines, the run budget and the scoring rule.

## Reuse of M17

M17's modules are imported and never edited or patched at run time; their
hashes are pinned in `plan.json` and checked by `test_eos.py`. Each M19
function that replaces an M17 one, and the difference:

| M19 | Replaces | Difference |
|---|---|---|
| `eos.composition` | `m17.eos.composition` | adds He+ and He++ by Saha; solves the charge balance by brentq in ln x_e, bracketed from M17's x_e (helium only adds electrons) to that value plus 2 He/H; returns x_e and the neutral He fraction y0 explicitly. `K` selects the H2 equilibrium constant (M14's by default). |
| `eos` energy, pressure, entropy | `m17.eos` | read x_e from the composition rather than x_p − x_m; add y1 χ₁ + y2 (χ₁ + χ₂) to the chemical energy; entropy adds He, He+ and He++ with weights 1, 2, 1. |
| `eos.ideal_gas_limited` | `m17.eos.helium_limited` | the plan's rules (a)–(c) replace the 2 × 10⁴ K flag. |
| `vec.composition` | `m17.vec.composition` | same equilibrium as `eos.composition`, solved in logarithms by bracketed Newton in ln x_e, starting from M17's own solution. With `helium=False` it returns M17's result unchanged. |
| `vec` energy, pressure, inversions, `cv_equilibrium` | `m17.vec` | as `eos`: stored x_e and helium's energy. Kinetic shells (no y1, y2) give M17's values bit for bit. |
| `opacity.monochromatic`, `opacity.means` | `m17.opacity` | M17's `monochromatic` takes electrons as x_p − x_m, so M19 writes its own with the stored x_e and the helium terms; `means` is M17's quadrature on those terms. |
| `opacity.out_of_range`, `opacity.model_limited` | `m17.opacity` | drop M17's helium flag; the He I estimate always counts as out of range. |
| `opacity.planck_mean` | `m17.vec.planck_mean` | M17's value (which already reads the stored x_e) plus helium's terms, tabulated in ln T. |
| `opacity.rosseland_mean` | `m17.vec.rosseland_mean` | table rebuilt with helium at LTE composition, log T up to 6 (M17: 5.3); M17's interpolation. Building it takes about 20 s. |

**Reading of two frozen tests.** The independent-solve test compares the two
solves at the same H2 constant (the tabulated one `vec` uses): M17's tabulated
partition sum differs from M14's exact one by up to 1e-6, which is not a solver
difference, and `test_vec.py` checks that separately at M17's own 1e-7
tolerance. The energy-once test measures the difference relative to the energy
per H nucleus, where a double count would show up as the whole chemical term.

**A finding from the opacity checks.** At the check points 10²⁰ cm⁻³ and
5 × 10⁴ K, and 10²² cm⁻³ and 10⁵ K, the He I estimate carries 12% and 21% of
the Rosseland mean. By the frozen rule (d), gas at such conditions that is not
optically thin is model-limited, so a hot seed may be labelled model-limited
on this term alone. Replacing the estimate with a cited fit would be a plan
amendment and needs Peter's approval.

## Reproduction

```bash
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/m19
python -m unittest discover -s experiments/m17
```

Row 2's tests (`test_eos.py`, `test_vec.py`, `test_opacity.py`, 28 tests)
take about 75 s. Row 3 adds the halo and collapse tests; the pilot runs come
with row 4.
