# Radial inflow in 18 primordial cloud and host setups

Hongguang Bi · Renaissance · Research note · 23 December 2026

**The choice of radius can reverse the order of two inflow rates.** At the saved
seed stage a 19,000 M☉ cloud with initial infall carries 0.911 M☉/yr inward at
0.1 pc, almost twice the 0.470 M☉/yr of its initially static counterpart. At
1 pc the ordering reverses, with 0.0268 versus 0.0433 M☉/yr. Both start at
the same uniform density and temperature. These profiles motivate a comparison
at matched stages over a range of radii. They leave open whether starting
with a uniform density raises the early rates.

![Four radial profiles comparing initial infall with an initially static cloud](profiles.svg)

Both seed profiles use the state where each calculation records pressure support.
That occurs at 244 kyr for `base` and 446 kyr for `v0`. The gray curve shows the
baseline start. The static start has the same density and temperature and zero
velocity and flux. The figure covers radii ≥ 10⁻⁴ pc within the sampled range.

## Initial conditions

The spherical, self-gravitating calculation follows 2,048 Lagrangian gas shells
with primordial chemistry and radiative cooling. Each starts with uniform gas
density and temperature and a velocity proportional to radius,
$v_r(r)=v_R r/R$. The outer pressure is zero. Five setups add a fixed NFW potential.
There is no stellar feedback, rotational support or fragmentation. A 10 AU sink
measures supply after the seed stage. Gas crossing that boundary need not reach
a single star.

The [18 setups](initial.csv) comprise 13 nominal gas starts and five changes of
host. The original 20 entries include a duplicate control and a case that reached
its wall-time limit before a seed was established. Neither enters this table.
The latter is censored and cannot serve as a failed-collapse control.

Mass is in M☉, radius in pc, hydrogen nuclei density in cm⁻³, temperature in K
and edge velocity in km/s, positive outward. The abundance columns give H₂
molecules and electrons per H nucleus, scaled as indicated. The last column
gives halo mass in millions of M☉ and concentration. A dash indicates no halo.

| Setup | Mass | R | n_H | T | v_R | 10⁴ x_H₂ | 10⁶ x_e | M₂₀₀ / c |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `base` | 19000 | 2.397 | 10000 | 344.7 | -5.141 | 5.310 | 2.106 | — |
| `T200` | 19000 | 2.397 | 10000 | 200.0 | -5.141 | 5.310 | 2.106 | — |
| `T600` | 19000 | 2.397 | 10000 | 600.0 | -5.141 | 5.310 | 2.106 | — |
| `v0` | 19000 | 2.397 | 10000 | 344.7 | 0.000 | 5.310 | 2.106 | — |
| `v2p5` | 19000 | 2.397 | 10000 | 344.7 | -2.500 | 5.310 | 2.106 | — |
| `M4750` | 4750 | 1.510 | 10000 | 344.7 | -5.141 | 5.310 | 2.106 | — |
| `M76000` | 76000 | 3.806 | 10000 | 344.7 | -5.141 | 5.310 | 2.106 | — |
| `n1e3` | 19000 | 5.165 | 1000 | 344.7 | -5.141 | 5.310 | 2.106 | — |
| `n1e5` | 19000 | 1.113 | 100000 | 344.7 | -5.141 | 5.310 | 2.106 | — |
| `low_initial_H2` | 19000 | 4.445 | 1568.7 | 297.2 | -2.538 | 3.324 | 3.231 | — |
| `low_initial_and_incoming_H2` | 19000 | 6.995 | 402.7 | 260.7 | -1.124 | 2.484 | 4.768 | — |
| `warmer_incoming_gas` | 19000 | 9.824 | 145.3 | 188.3 | -0.676 | 4.652 | 6.957 | — |
| `no_incoming_coherent_speed` | 19000 | 10.014 | 137.2 | 194.5 | -0.854 | 3.765 | 7.620 | — |
| `base_acting` | 19000 | 2.397 | 10000 | 344.7 | -5.141 | 5.310 | 2.106 | 1 / 2 |
| `n1e3_acting` | 19000 | 5.165 | 1000 | 344.7 | -5.141 | 5.310 | 2.106 | 1 / 2 |
| `n1e5_acting` | 19000 | 1.113 | 100000 | 344.7 | -5.141 | 5.310 | 2.106 | 1 / 2 |
| `base_acting_c10` | 19000 | 2.397 | 10000 | 344.7 | -5.141 | 5.310 | 2.106 | 1 / 10 |
| `base_acting_m1e7` | 19000 | 2.397 | 10000 | 344.7 | -5.141 | 5.310 | 2.106 | 10 / 2 |

## Which stages can be compared?

The archive gives full radial states at the start and the selected seed. The
initial temperature and abundances follow the uniform prescription and the first
central history row. The seed states have central hydrogen densities of
2.36–4.97 × 10²¹ cm⁻³. For a comparison ending near 10⁶ cm⁻³, those states
are far too late. The following [baseline values](profiles.csv) illustrate
the radial structure at support.

| Radius | n_H (cm⁻³) | T (K) | v_r (km/s) | Net inward (M☉/yr) |
|---|---:|---:|---:|---:|
| 10 AU | 7.83 × 10¹³ | 2,596 | −22.85 | 1.78 |
| 100 AU | 1.35 × 10¹² | 1,958 | −29.13 | 3.90 |
| 1,000 AU | 2.63 × 10¹⁰ | 1,548 | −42.69 | 11.16 |
| 0.01 pc | 3.80 × 10⁹ | 1,305 | −41.33 | 6.65 |
| 0.1 pc | 8.95 × 10⁶ | 803 | −24.06 | 0.911 |
| 1 pc | 7,277 | 223 | −8.73 | 0.0268 |

**Intermediate collapse.** [Central histories](central.csv) give a thermal
and chemical comparison. At 10⁴ H nuclei cm⁻³, ten runs begin at the target,
six approach it from below and two start above it. At 10⁵, sixteen approach
from below and two begin there. At 10⁶, all eighteen bracket the target.
The first saved samples at or above 10⁶ overshoot by at most 0.74%, with
temperatures of 555–676 K and H₂/H of 6.41–8.90 × 10⁻⁴. These are descriptive
ranges over a selected grid. Central samples cannot recover a radial profile.

**After sink creation.** [Instantaneous fluxes](inflow.csv) are available at
selected radii at creation and at the first stored times at or after 100 and
1,000 years. For example, at 0.1 pc the baseline gives 0.911, 0.896 and
0.779 M☉/yr at 0, 100.51 and 1,012.41 years. Blanks indicate unavailable
interior edges. The 10 AU value above is evaluated before sink insertion.
It is distinct from the average over a subsequent 100 M☉ gain.

## Proposed comparison with three-dimensional gas

1. Match by measured central **H nuclei** density. Convert any nucleon-density
   label using the composition. Separate initialized states from evolved
   crossings. To extend the radial comparison through the early stages, save
   shell arrays at the bracketed events in a separately authorized calculation.
2. Use physical radii in the common resolved domain. For a moving center,
   subtract its peculiar velocity and add the local expansion term once when
   starting from peculiar velocities. In a shell of width $\Delta r$, estimate
   net inward flow by $-\sum_i m_i v_{r,i}/\Delta r$. Report gross inward
   flow separately using only negative velocities. Apply the same shell
   averaging to 1D for a direct test. Vary center, shell width and inner
   resolution cut. Check angular coverage and report both gas mass and particle
   count in each shell.
3. Compare density, temperature, radial speed and flux together. In
   [Hirano et al. (2014), §4.1.1 and Figs. 13–14](https://arxiv.org/pdf/1308.4456#page=11),
   the maximum of enclosed gas mass divided by local Bonnor–Ebert mass
   identifies the characteristic cloud mass. The inflow is evaluated at the
   radius enclosing that mass. Recovering this scale requires the relevant
   evolution. A fixed 10 AU surface alone cannot identify it.

## Calculation and limits

[Rebuild the tables and figure](profiles.py) from the repository root with
Python 3 and NumPy, using the [saved outputs](../../../experiments/m20/sweep-runs/)
at `04f1fcb6b327e17657add797404f3e56dff0836b`.

```sh
python docs/drafts/cloud-profiles/profiles.py --out /tmp/cloud-profiles
```

The script also exports all 73,692 interior edge records. Density is shell mass
divided by shell volume, with mass per H nucleus $m_p(1+4\times0.083)$.
At each interior edge take the arithmetic mean of adjacent densities and
temperatures and use the edge velocity. Evaluate $-4\pi r^2\rho v_r$ before
interpolating each quantity linearly in log radius. Never extrapolate.
The code checks initial homology, the uniform-cloud cubic flux law, shell mass,
central values and all 69 available fluxes at sink creation. The last check
tests internal consistency, without establishing spatial convergence.

The [audit](../../m21-supply-clock.md) describes the support and opacity
qualifications. The saved states cannot establish whether support first
appeared and persisted continuously. The comparison above uses 1D data only.
The grid supplies neither a cosmological frequency nor a final stellar mass.
