"""The reducer's own units and constants. The reference pass keeps its own copy, written
separately, so a wrong factor here cannot reach both paths (Dots, a0f8f7a item 2).

Units: proper kpc, solar masses, km/s; times in Myr; temperatures in K.
"""
G = 4.300917270e-6            # kpc (km/s)^2 / Msun
KMS_TO_KPC_PER_MYR = 1.022712165e-3
K_B = 1.380649e-16            # erg / K
M_P = 1.67262192e-24          # g
KMS2_PER_ERG_PER_G = 1e-10    # (km/s)^2 per (erg / g)
MU_NEUTRAL = 1.22
X_HYDROGEN = 0.76             # Grackle's hydrogen mass fraction, confirmed in T1's source check
CUBE_SELF_ENERGY = -0.941     # -0.941 G m^2 / dx for a uniform cube
OMEGA_M, OMEGA_B = 0.3153, 0.0493
OMEGA_C = OMEGA_M - OMEGA_B
H0_KMS_PER_KPC = 0.0674       # 67.4 km/s/Mpc
OMEGA_L = 1 - OMEGA_M
RHO_CRIT0 = 3 * H0_KMS_PER_KPC ** 2 / (8 * 3.141592653589793 * G)   # Msun / kpc^3, proper z = 0


def hubble(z):
    """H(z) in km/s per proper kpc (matter plus Lambda; radiation is negligible below z = 30
    for this purpose and is included in the clock, not here)."""
    return H0_KMS_PER_KPC * (OMEGA_M * (1 + z) ** 3 + OMEGA_L) ** 0.5


def rho_mean_matter(z):
    """Mean matter density at z, Msun per proper kpc^3."""
    return OMEGA_M * RHO_CRIT0 * (1 + z) ** 3


def thermal_specific_energy(T, mu=MU_NEUTRAL):
    """3/2 k T / (mu m_p), in (km/s)^2."""
    return 1.5 * K_B * T / (mu * M_P) * KMS2_PER_ERG_PER_G
