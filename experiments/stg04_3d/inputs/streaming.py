"""The streaming boost (plan section 1; prep plan §3.2): v_bc = 30 km/s (1 + z) / (1 + 1020),
5.9 km/s at z = 200, added to the gas velocity along +x, with the total energy updated so that
it equals internal plus kinetic in every cell (T1's IC check (c), in code form)."""
import numpy as np

V_BC_REC_KMS = 30.0
Z_REC = 1020.0


def v_bc(z):
    return V_BC_REC_KMS * (1 + z) / (1 + Z_REC)


def boost(vx, vy, vz, e_internal, z, axis="x"):
    """Returns (vx, vy, vz, e_total) after the boost; specific energies in (km/s)^2."""
    dv = v_bc(z)
    vx, vy, vz = (np.array(a, float) for a in (vx, vy, vz))
    if axis == "x":
        vx = vx + dv
    else:
        raise ValueError("the plan's offset is along +x")
    e_total = np.asarray(e_internal, float) + 0.5 * (vx ** 2 + vy ** 2 + vz ** 2)
    return vx, vy, vz, e_total


def energy_consistent(vx, vy, vz, e_internal, e_total, rtol=1e-12):
    return bool(np.allclose(e_total, np.asarray(e_internal) + 0.5 * (np.asarray(vx) ** 2 + np.asarray(vy) ** 2
                                                                      + np.asarray(vz) ** 2), rtol=rtol))
