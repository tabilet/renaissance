# M02: reduced one-zone cooling check

Run with Python 3, no dependencies:

    python experiments/m02/onezone.py
    python experiments/m02/onezone.py --json experiments/m02/result.json

This is an imposed **proper-density history**, not a hydrodynamic collapse calculation or a calibrated predictor. Every pair starts at $n_{H,\mathrm{nuc}}=3\,\mathrm{cm}^{-3}$, $T=300\,\mathrm K$, $x_e=2\times10^{-4}$, and $x_{H_2}=2\times10^{-6}$. It reaches 300 hydrogen nuclei/cm³ with the same uniform rate of log-density growth within each pair. Different 2, 8, and 24 Myr ramps illustrate the compression/cooling time competition; they are not fitted to halos. $x_{H_2}=n_{H_2}/n_{H,\mathrm{nuc}}$ counts molecules per H nucleus (molecular H nuclei fraction is twice this). $x_{H^+}=x_e$ and $x_{HI}=1-x_e-2x_{H_2}$ in this neutral-He model. The fixed monatomic heat capacity per H nucleus includes neutral helium at He/H=0.083; composition corrections are ignored at these trace fractions.

## Physics and coefficients

- H₂ formation uses [Galli & Palla 1998](https://arxiv.org/pdf/astro-ph/9803315#page=3), Table 1 H3, for radiative attachment H + e → H⁻ + photon, followed by assumed rapid, efficient associative detachment H⁻ + H → H₂ + e. There is no explicit H⁻ intermediate or H₂ destruction.
- Electron loss uses a case-B H⁺ recombination fit, [Hui & Gnedin 1997 coefficients reproduced in Glover 2015](https://academic.oup.com/mnras/article/453/3/2901/1079636), with $\lambda=315614\,\mathrm K/T$. Neither recombination cooling nor formation heating is included. Case B is one chosen approximation, not verified optical depth.
- H₂ line cooling assumes **atomic H colliders**, not all hydrogen nuclei as colliders. [Galli & Palla 1998, Appendix A, Eqs. A.5–A.7](https://arxiv.org/pdf/astro-ph/9803315#page=17) gives the 10–10,000 K low-density rate coefficient $\Lambda_0(T)$, in erg cm³/s. Multiply by $n_{HI}$ to obtain power per molecule in the low-density limit. Bridge that rate harmonically to the Hollenbach–McKee rotational plus vibrational LTE power per molecule [as reproduced with equations by Glover 2015](https://academic.oup.com/mnras/article/453/3/2901/1079636). This avoids using a rate linear in density without limit; it does not capture all colliders, optical depth, or detailed level populations. For convergence tests the solver rejects out-of-range temperatures rather than extrapolating.
- The temperature equation balances compressional work against this single radiative loss term. The radiative-off control disables the H₂ thermal loss, keeping the same chemical equations and prescribed compression. This is an ablation, not a realistic model of hot gas.
- For orientation only, the end-state table applies a [Schauer et al. 2019](https://arxiv.org/pdf/1811.12920#page=3)-inspired parcel proxy: density >100 cm⁻³, T ≤500 K, molecular abundance ≥10⁻⁴. This parcel uses H-nucleus density and explicitly defined molecular abundance; the literature cut at a gas cell inside a resolved halo is not a universal physical threshold. It does not diagnose binding or predict a star.

## Results and checks

| Ramp duration | H₂-off final T | H₂-on final T | H₂-on final molecular abundance | Proxy first crossing, H₂ on |
|---:|---:|---:|---:|---:|
| 2 Myr | 6463 K | 602 K | 4.43×10⁻⁴ | none |
| 8 Myr | 6463 K | 300 K | 5.37×10⁻⁴ | 6.34 Myr |
| 24 Myr | 6463 K | 196 K | 5.23×10⁻⁴ | 18.29 Myr |

### Same entry state, different time at high density

Both cases follow the **identical 2 Myr 3→300 cm⁻³ rise** and then stop compressing. The plateau starts at the same time, density, temperature, and chemical abundances for both runs within each radiative setting; no compressional work is added on the plateau. The roots of the parcel proxy are not required to coincide at the discrete integration sample times.

| Plateau duration | H₂-off final temperature | H₂-on final temperature | H₂-on final molecular abundance | H₂-on time from plateau entry to first proxy crossing |
|---:|---:|---:|---:|---:|
| 0.25 Myr | 6463 K | 389 K | 5.12×10⁻⁴ | ≈0.08 Myr |
| 6 Myr | 6463 K | 128 K | 6.50×10⁻⁴ | ≈0.08 Myr |

H₂-on entry is 602 K with molecular abundance 4.43×10⁻⁴. Both molecular-cooling examples cross the literature-inspired proxy, but only after compressional heating stops; the longer hold permits further molecular build-up and cooling. The imposed hold suggests a residence-time comparison, not a dynamical retention calculation. H₂ abundance in the hot no-cooling control is not physically interpretable because destruction channels are absent. Worst 500→1000 steps per segment relative change in end-state quantities for the plateau cases is below 1.2×10⁻⁸.

Crossing times have output granularity of one integration step (8 or 24 kyr for ramp examples and 0.25 or 6 kyr for plateau examples), not event-root precision. In the 8 Myr electron-free control the tiny initial H₂ abundance remains unchanged and the final gas stays warmer than the run with electron-catalyzed formation. The archived JSON includes cooling times and the compressional work and radiated energy per H nucleus. At 250, 500 and 1000 steps, the no-loss history recovers the exact adiabatic end temperature and the internal ledger closes. This closure uses the same RK4 stages and tests bookkeeping rather than serving as an independent physical validation. The worst 500→1000 step relative change in end-state T, $x_e$, or $x_{H_2}$ is less than $8\times10^{-10}$.

Grackle is not used; `pygrackle` is unavailable in the execution environment. This is an explicit reduced example, not a substitute for a multi-species test. It omits LW/ionizing fields and shielding, H₂ destruction, other radiative processes including HD and metal/dust cooling, the CMB floor, shocks, and self-gravity. The terminal density is simply where the specified ramp ends; neither that endpoint nor a temperature near 200 K is evidence of a physical stall, collapse, fragmentation, or star formation. A next check should compare these rates and histories with a versioned Grackle installation, then replace prescribed compression with measured histories before testing a prediction.
