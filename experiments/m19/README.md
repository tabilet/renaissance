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
| `collapse.Collapse` | `m17.collapse.Collapse` | a subclass; with `helium=False` every physics method is M17's own (the host-off test), and the halo hooks below are the only change. |
| `Collapse.comp`, `_pressure_sound` | M17's | the composition carries y1, y2; pressure, sound speed and frozen temperature from M19's `vec`. |
| `Collapse.hydro` | M17's | M17's leapfrog and fixed point line for line; the final frozen-composition temperature is M19's, computed before the state is committed. |
| `Collapse._equilibrate`, `_update_modes` | M17's | equilibrium shells solved by M19's `vec.temperature_equilibrium` (stored variable: ln x_e, where M17 stores ln of the atomic fraction); kinetic shells set to y1 = y2 = 0. M17's switch criteria unchanged. |
| `Collapse.opacities`, `radiation` | M17's | M19's Planck and Rosseland means; M17's radiation step line for line with M19's equilibrium heat capacity (helium's latent heat). |
| `Collapse._forces`, `forces_now` | M17's | an acting halo adds `Halo.acceleration` to gravity (and the halo's gravity to the support test's); `self_gravity=False` (hydrostatic test only) removes the gas's own. |
| `Collapse.energy` | M17's | adds `halo`, the sum of dual mass x psi(r) over moving edges, to the dict; part of the total only when the halo acts. |
| `Collapse.specific_energy`, `entropy_profile`, `model_limited`, `limitations` | M17's | M19's thermal energy and entropy (helium's stages), psi in the specific energy when the halo acts, and the plan's rules (a)–(d) with the reasons per shell. |
| `Collapse.save`, `load` | M17's | add y1, y2, the host and the helium and self-gravity switches. |
| `collapse.cloud`, `pilot_cloud` | `m17.collapse.envelope` | the plan's profile family; `pilot_cloud` reads M14's envelope file after checking its hash and equals M17's `envelope` (test). |

**Halo potential.** [halo.py](halo.py) evaluates psi(r) = Phi(r) − Phi(0)
rather than Phi: at seed scales (r ~ 1e-9 r_s) the change of Phi across a
step is far below Phi's rounding. psi uses its Taylor series below
x = 0.05 and the closed form above. The halo's ledger term therefore omits
the constant Phi(0) x (moving mass).

**A finding from the hydrostatic halo test.** M17's dual-mass split
(`CENTRAL_SHARE` = 0.6 for edge 1) balances gravity that rises linearly from
the centre. The NFW cusp's gravity is nearly constant there, so the analytic
profile sampled on the test grid leaves edge 1 10% out of balance (rms
residual 6.4e-3 at N = 256, against the 1e-3 tolerance), while every other
edge is within 4e-5. The test sets the central shell's mass so that edge 1 is
in discrete balance, as M17's test sets the edge pressure for the outer edge;
it then holds at 2.6e-5 (no self-gravity) and 1.6e-4 (self-gravitating). In
the pilot the halo's gravity at seed scales is negligible next to the gas's.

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

## Amendments

1. **Host (2026-11-29, Peter).** The pilots run on this session's cloud
   machine, at most three at a time at one thread each, with outputs under
   `/mnt/project-files/m19` and hash-checked copies in `runs/`; yixin is not
   used. Set before any pilot run.

## Reproduction

```bash
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/m19
python -m unittest discover -s experiments/m17
```

Row 2's tests (`test_eos.py`, `test_vec.py`, `test_opacity.py`, 28 tests)
take about 75 s. Row 3's (`test_halo.py`, `test_collapse.py`, 19 tests) add
about 250 s (the whole M19 suite, 47 tests, took 324 s); the slowest are the host-off comparison (four models, 2000
steps each) and the halo ledger. The pilot runs come with row 4.

Test set-up choices beyond the plan's wording: the host-off cold comparison
also runs M17's dense equilibrium-chemistry cloud below 4000 K, since the
pilot cloud has no equilibrium shell in its first 2000 steps; the halo ledger
test uses a halo with r_s equal to the cloud radius and as much mass inside it
as the gas, for both profiles, since the pilot halo has almost no mass inside
a test cloud of 100 au.
