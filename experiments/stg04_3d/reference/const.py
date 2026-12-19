"""The reference pass's own constants, written apart from the reducer's (plan section 2:
sharing no code beyond the HDF5 reader). Same units: proper kpc, Msun, km/s, Myr, K."""
import math

GRAV = 4.300917270e-6
KMS_IN_KPC_PER_MYR = 1.022712165e-3
BOLTZMANN_CGS = 1.380649e-16
PROTON_G = 1.67262192e-24
MU = 1.22
X_H = 0.76
CUBE_FACTOR = -0.941
OM, OB, OL = 0.3153, 0.0493, 1 - 0.3153
H0 = 67.4e-3                      # km/s per kpc


def h_of_z(z):
    return H0 * math.sqrt(OM * (1 + z) ** 3 + OL)


def mean_matter_density(z):
    rho_c0 = 3 * H0 * H0 / (8 * math.pi * GRAV)
    return OM * rho_c0 * (1 + z) ** 3


def u_thermal(T):
    """3/2 k T / (mu m_p) in (km/s)^2 (1 erg/g = 1e-10 (km/s)^2)."""
    return 1.5 * BOLTZMANN_CGS * T / (MU * PROTON_G) * 1e-10


# Plan 5.1 temperature cuts, inclusive (Dots, 0054989 item 1)
T_E1 = 500.0
T_LABEL = 400.0
N_MIN = 1e2                       # cm^-3
X_MIN = 1e-4                      # n_H2 / n_H
