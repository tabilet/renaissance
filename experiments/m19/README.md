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
hashes are pinned in `plan.json`. Each M19 function or method that replaces an
M17 one is listed here, with the difference, as rows 2 and 3 write them.

## Reproduction

```bash
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/m19
python -m unittest discover -s experiments/m17
```

The tests arrive with rows 2 and 3; the pilot runs with row 4.
