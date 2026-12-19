"""The initial gas state at z_init in Enzo's own input conventions (Dots b3ca2cb item 6).

Enzo's cosmology initializer (Grid_CosmologySimulationInitializeGrid.C:446-482, 561-573, at the
pinned commit 7409c9a) does not take T, x_e and x_H2 as such:

- the energy is T_in / TemperatureUnits / DEFAULT_MU / (gamma - 1), with DEFAULT_MU = 0.6,
  so a recovered temperature is T_in * mu / 0.6 for gas of mean molecular weight mu;
- rho_HII = f_HII * X * rho * sqrt(Omega_m) / (Omega_b h);
- rho_H2I = f_H2I * X * rho * 301^5.1 * Omega_m^1.5 / (Omega_b h) * 2.

Here x_e = n_e / n_H, taken equal to n_HII / n_H at z = 200 where helium is neutral, and
x_H2 = n_H2 / n_H (plan section 1). `enzo_settings` turns sourced values into Enzo's inputs and
`recovered` applies Enzo's formulas forward, so the conversion is checked both ways here, and
on the real fields in T1 before evolution. H-, H2+ and the helium ions keep Enzo's defaults,
which are negligible at z = 200; T1 reads them back too."""

DEFAULT_MU = 0.6          # Enzo's DEFAULT_MU (phys_constants.h)
X_PLAN = 0.755            # Y_He = 0.245


def mu(x_e, x_h2, X=X_PLAN):
    """Mean molecular weight in m_H of gas with these hydrogen-relative abundances, helium
    neutral and counted with mass 4 m_H as Enzo counts it."""
    y = (1.0 - X) / (4.0 * X)                  # n_He / n_H
    return (1.0 / X) / (1.0 + y + x_e - x_h2)


def _cosmo(om, ob, h):
    if not (om > 0 and ob > 0 and h > 0):
        raise ValueError("cosmology parameters must be positive")


def enzo_settings(T, x_e, x_h2, om, ob, h, X=X_PLAN):
    """Enzo inputs that reproduce T, x_e and x_H2. Refuses values outside their physical
    ranges, so a missing or unsourced input cannot pass silently."""
    _cosmo(om, ob, h)
    if not (T > 0):
        raise ValueError("T must be positive")
    if not (0 <= x_e <= 1.2) or not (0 <= x_h2 <= 0.5):
        raise ValueError("x_e or x_H2 out of range")
    f_hii = x_e * ob * h / om ** 0.5
    f_h2i = x_h2 * ob * h / (301.0 ** 5.1 * om ** 1.5)
    t_in = T * DEFAULT_MU / mu(x_e, x_h2, X)
    return {"CosmologySimulationInitialTemperature": f"{t_in:.10g}",
            "CosmologySimulationInitialFractionHII": f"{f_hii:.10g}",
            "CosmologySimulationInitialFractionH2I": f"{f_h2i:.10g}"}


def recovered(settings, om, ob, h, X=X_PLAN):
    """Enzo's formulas applied forward: the T, x_e and x_H2 that a run started from these
    inputs would hold, the H2 correction to the particle count included."""
    _cosmo(om, ob, h)
    t_in = float(settings["CosmologySimulationInitialTemperature"])
    x_e = float(settings["CosmologySimulationInitialFractionHII"]) * om ** 0.5 / (ob * h)
    x_h2 = float(settings["CosmologySimulationInitialFractionH2I"]) * 301.0 ** 5.1 * om ** 1.5 / (ob * h)
    return {"T": t_in * mu(x_e, x_h2, X) / DEFAULT_MU, "x_e": x_e, "x_h2": x_h2}
