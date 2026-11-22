"""S01 analytic seed/shock sanity checks, not a reproduction or stellar track.

The only dimensional inputs from the OP03 fiducial seed are its stated seed
mass, constant accretion rate, and starting central temperature. No plotted
radius or luminosity enters any calculated quantity.
"""
import argparse
from functools import lru_cache
from importlib.util import find_spec
import json
from math import isfinite, pi, sqrt
import os
from pathlib import Path
from shutil import which

import numpy as np
from scipy.constants import G, Boltzmann as KB, m_p, physical_constants
from scipy.integrate import simpson, solve_ivp

MSUN_KG = 1.98847e30
RSUN_M = 6.957e8
LSUN_W = 3.828e26
YEAR_S = 365.25*86400.
SIGMA_T_M2 = physical_constants["Thomson cross section"][0]
REFERENCE = "https://arxiv.org/html/astro-ph/0302345#S2"
M0_MSUN = .01
MDOT_MSUN_YR = 4.41e-3
TC0_K = 1e5
X = .72
Y = .28
N_POLY = 1.5
ENTROPY_BETA_OVER_R = 7.488


def assess_engine():
    """Bounded availability check; no downloads and no claim about remote hosts."""
    env = os.environ.get("MESA_DIR")
    root = Path(env).expanduser() if env else None
    return dict(
        mesa_command_visible=any(which(i) for i in ("mesa", "MESA")),
        mesa_dir_declared=root is not None,
        mesa_dir_has_star_make=(root/"star"/"make").is_dir() if root else False,
        mesa_reader_visible=find_spec("mesa_reader") is not None,
        independent_evolution_qualified=False,
        missing_qualification=[
            "Executable/version/inlist implementing matched metal-free radial evolution",
            "EOS with entropy zero and composition consistent with the reported initial profile",
            "Exact low-T opacity and OPAL table options, interpolation and join",
            "Matched radiative/convective transport, shock jump and precursor/photospheric boundary",
            "Published-comparison interior profiles and luminosity/entropy fluxes, convergence and independent holdout",
        ],
    )


@lru_cache(maxsize=4)
def lane_emden(n=N_POLY):
    """Dimensionless stellar polytrope with regular centre and P_surface=0."""
    if not 0 <= n < 5:
        raise ValueError("finite-radius Lane–Emden solver requires 0<=n<5")
    # Include terms through fourth order in theta and fifth in mass.
    xi0 = 1e-6
    theta0 = 1-xi0**2/6+n*xi0**4/120
    m0 = xi0**3/3-n*xi0**5/30

    def rhs(x,y):
        theta,m = y
        return -m/x**2, x**2*max(theta,0.)**n

    def boundary(x,y):
        return y[0]

    boundary.direction = -1
    boundary.terminal = True
    solution=solve_ivp(rhs,(xi0,200.),(theta0,m0),events=boundary,
                       rtol=2e-11,atol=2e-13,method="DOP853",
                       max_step=.04,dense_output=True)
    if not (solution.success and len(solution.t_events[0])==1):
        raise RuntimeError("polytrope surface unresolved on declared domain")
    xi = float(solution.t_events[0][0])
    omega = float(solution.y_events[0][0][1])
    # Quadrature of the sampled force potential and pressure yields a virial
    # check independent of R(M,Tc) scaling; these are dimensionless integrals.
    x=np.linspace(xi0,xi,4001)
    theta, mass=solution.sol(x)
    rho=np.maximum(theta,0.)**n
    iw=simpson(mass*rho*x,x=x)
    ip=simpson(np.maximum(theta,0.)**(n+1)*x**2,x=x)
    residual=abs(3*ip/(n+1)-iw)/abs(iw)
    return dict(n=n,xi_surface=xi,mass_coefficient=omega,virial_relative_residual=float(residual))


def ideal_seed(*, mass_msun=M0_MSUN, central_T=TC0_K, ionized=True):
    """Static, artificially isentropic model; never infer a physical photosphere."""
    if not (isfinite(mass_msun) and mass_msun>0 and isfinite(central_T) and central_T>0):
        raise ValueError("seed mass and central temperature must be positive")
    sol=lane_emden()
    mu=1/(2*X+.75*Y) if ionized else 1/(X+.25*Y)
    M=mass_msun*MSUN_KG
    c2=KB*central_T/(mu*m_p)
    a=G*M/((N_POLY+1)*sol["mass_coefficient"]*c2)
    R=a*sol["xi_surface"]
    rho_c=M/(4*pi*a**3*sol["mass_coefficient"])
    return dict(
        eos=("fully ionized" if ionized else "atomic neutral")+
            " fixed-composition ideal monatomic endmember",
        eos_sensitivity_note="forced constant ionization state; especially atomic neutral at "
                             "the quoted central temperature is not an equilibrium model",
        mass_msun=mass_msun,central_T_K=central_T,mu_m_H=mu,R_m=R,R_Rsun=R/RSUN_M,
        central_density_g_cm3=rho_c*1e-3,central_pressure_Pa=rho_c*c2,
        dynamical_time_yr=sqrt(R**3/(G*M))/YEAR_S,
        entropy_contrast_over_R_model=0.,
        entropy_contrast_over_R_reference=ENTROPY_BETA_OVER_R,
        match_qualified=False,
        missing="radius has a vacuum surface; accretion-shock entropy deposition not modeled",
    )


def cold_strong_shock(seed, mdot_msun_yr=MDOT_MSUN_YR):
    """Conditional freely falling cold upstream, nonradiative gamma=5/3 jump."""
    if not (isfinite(mdot_msun_yr) and mdot_msun_yr>0):
        raise ValueError("a stationary accretion shock requires positive mass supply")
    gamma=5/3
    M,R=seed["mass_msun"]*MSUN_KG,seed["R_m"]
    mdot=mdot_msun_yr*MSUN_KG/YEAR_S
    v1=sqrt(2*G*M/R)
    rho1=mdot/(4*pi*R**2*v1)
    ratio=(gamma+1)/(gamma-1)
    rho2,v2=rho1*ratio,v1/ratio
    p2=rho1*v1**2-rho2*v2**2
    mu=seed["mu_m_H"]
    e1=.5*v1**2
    e2=.5*v2**2+gamma/(gamma-1)*p2/rho2
    # Fully ionized constant-opacity stress, regardless of actual ionization.
    # The free-fall exterior obeys rho proportional to r^-3/2.
    kappa_es=SIGMA_T_M2*(X+Y/2)/m_p
    tau_es=2*kappa_es*rho1*R
    return dict(
        mdot_msun_yr=mdot_msun_yr,t_acc_yr=M/mdot/YEAR_S,
        t_dyn_over_t_acc=seed["dynamical_time_yr"]/(M/mdot/YEAR_S),
        preshock_speed_km_s=v1/1000,preshock_density_g_cm3=rho1*1e-3,
        compression_ratio=ratio,immediate_ideal_postshock_T_K=p2*mu*m_p/(rho2*KB),
        postshock_to_polytrope_central_pressure=p2/seed["central_pressure_Pa"],
        available_GMdot_over_R_Lsun=G*M*mdot/R/LSUN_W,
        mass_flux_relative_error=abs(rho2*v2/(rho1*v1)-1),
        momentum_flux_relative_error=abs((p2+rho2*v2**2)/(rho1*v1**2)-1),
        specific_energy_relative_error=abs(e2/e1-1),
        hypothetical_constant_electron_scattering_tau_exterior=tau_es,
        caveat="Vacuum-surface model and shock are not joined. No radiated/inward energy split. "
               "A fully ionized constant-opacity exterior is a stress assumption only; "
               "no photospheric radius or stellar luminosity is inferred.")


def build_report():
    seeds={name:ideal_seed(ionized=ion) for name,ion in
           (("ionized_endmember",True),("neutral_endmember",False))}
    return dict(
        source=REFERENCE,
        printed_seed=dict(mass_msun=M0_MSUN,mdot_msun_yr=MDOT_MSUN_YR,central_T_K=TC0_K,
                          s0_over_R=-13.05,beta_over_R=ENTROPY_BETA_OVER_R,
                          entropy_zero_reference=dict(T_K=2.05e5,rho_g_cm3=5.16)),
        lane_emden=lane_emden(),
        structural_checks={k:dict(seed=s,shock=cold_strong_shock(s)) for k,s in seeds.items()},
        available_engine=assess_engine(),
        gate="analytic normalization and scale checks only; S01 independent stellar reproduction unresolved",
    )


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    payload=json.dumps(build_report(),indent=2,allow_nan=False)+"\n"
    if a.out:
        a.out.write_text(payload)
    else:
        print(payload,end="")
