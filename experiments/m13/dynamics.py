"""Homologous spherical M13 controls with gas-only and external work ledgers.

All geometry is proper. Uniform-density one-radius mechanics is a deliberately
reduced closure: no radial stratification, deformations, turbulence cascade,
explicit accretion shock, material tracer map or real core identification.
"""
from dataclasses import asdict, dataclass, replace
from math import isfinite, pi, sqrt

import numpy as np
from scipy.constants import G, m_p, parsec
from scipy.integrate import solve_ivp
from experiments.m13.clock import DEFAULT_CLOCK, H100_INV_MYR, age_myr

from experiments.m12.cooling import (Config as Thermochemistry, CV_H, HE_H, KB, MYR,
                                     NMAX, TCMB0, TMAX, TMIN, state_rates)

MSUN_KG = 1.98847e30
MSUN_G = 1000*MSUN_KG
M_H_NUC_G = 1000*m_p*(1+4*HE_H)
PC_CM = 100*parsec
KMS_TO_PC_MYR = 1e3*MYR/parsec
G_UNITS = G*MSUN_KG*MYR**2/parsec**3  # pc^3 Msun^-1 Myr^-2
ERG_UNITS = MSUN_G*(PC_CM/MYR)**2  # erg per (Msun pc² Myr^-2)
THERMAL_K = CV_H/M_H_NUC_G/(PC_CM/MYR)**2
VOLUME = 4*pi/3
INERTIA_FRAC = 3/5



@dataclass(frozen=True)
class Config:
    mass_msun: float = 5500.
    radius_pc: float = 8.
    radial_velocity_kms: float = -.2
    T_initial_K: float = 300.
    xe_initial: float = 2e-4
    xH2_initial: float = 5e-4
    sigma_turb_kms: float = 0.
    rotation_edge_kms: float = 0.
    external_pressure_over_kB_K_cm3: float = 0.
    host_omega_myr_inv: float = 0.
    release_myr: float | None = None
    accretion_msun_per_myr: float = 0.
    supply_stop_myr: float | None = None
    incoming_T_K: float | None = None
    incoming_xe: float | None = None
    incoming_xH2: float | None = None
    incoming_radial_kms: float = 0.
    duration_myr: float = 12.
    residence_myr: float | None = None
    z_start: float = 20.
    z_floor: float = 3.
    cooling: bool = True
    cmb: bool = True
    fixed_cmb: bool = False
    rtol: float = 2e-8
    samples_per_segment: int = 160
    max_step_myr: float = .10


def hubble_per_myr(a):
    return DEFAULT_CLOCK.H_km_s_mpc(1/a-1)/(100*H100_INV_MYR)


def density_H_cm3(M, R):
    return M*MSUN_G/(VOLUME*(R*PC_CM)**3*M_H_NUC_G)


def thermal_self_energies(M, R, v, T, J, turbulence):
    """Uniform-sphere energies in internal units.

    J is total spin angular momentum (Msun pc²/Myr). Turbulence stores
    K_turb R², a lossless adiabatic invariant for this control.
    """
    return dict(K_rad=.5*INERTIA_FRAC*M*v*v, K_rot=J*J/(.8*M*R*R),
                K_turb=turbulence/R**2, U=M*THERMAL_K*T,
                W_gas=-INERTIA_FRAC*G_UNITS*M*M/R)


def forces(M, R, energies, pressure, host_omega):
    """Forces conjugate to R, with generalized inertia (3/5)M."""
    return dict(gravity=energies["W_gas"]/R,
                support=2*(energies["U"]+energies["K_rot"]+energies["K_turb"])/R,
                surface=-4*pi*R*R*pressure, host=-INERTIA_FRAC*M*host_omega**2*R)


def _check(c):
    for key, val in asdict(c).items():
        if val is not None and not isfinite(val):
            raise ValueError(f"nonfinite value: {key}")
    if not (c.mass_msun>0 and c.radius_pc>0 and c.duration_myr>0
            and 3 <= c.z_floor < c.z_start <= 100 and 0<c.rtol<.01
            and 0<c.max_step_myr and isinstance(c.samples_per_segment, int)
            and c.samples_per_segment>=4 and c.sigma_turb_kms>=0
            and c.external_pressure_over_kB_K_cm3>=0 and c.host_omega_myr_inv>=0
            and c.accretion_msun_per_myr>=0 and 0<=c.xe_initial<.02
            and 0<=c.xH2_initial<.02 and TMIN<c.T_initial_K<TMAX):
        raise ValueError("outside declared M13 model or M12 chemical domain")
    for key in ("release_myr", "supply_stop_myr", "residence_myr"):
        val = getattr(c, key)
        if val is not None and val<0:
            raise ValueError(f"{key} must be nonnegative")
    if c.incoming_T_K is not None and not TMIN<c.incoming_T_K<TMAX:
        raise ValueError("incoming temperature beyond M12 scope")
    for key in ("incoming_xe", "incoming_xH2"):
        val = getattr(c, key)
        if val is not None and not 0<=val<.02:
            raise ValueError(f"{key}: outside trace chemistry")
    if density_H_cm3(c.mass_msun,c.radius_pc)>=NMAX:
        raise ValueError("initial parcel exceeds M12 density domain")


def evolve(config=Config()):
    """Integrate proper R(dR/dt), coupled chemistry, scale factor, and ledgers."""
    _check(config)
    c = config
    a0 = 1/(1+c.z_start)
    age = age_myr(c.z_start)
    horizons = [(c.duration_myr,"completed"),
                (DEFAULT_CLOCK.elapsed_myr(c.z_start,c.z_floor),"evaluation_epoch")]
    if c.residence_myr is not None:
        horizons.append((c.residence_myr,"residence_elapsed"))
    end, status = min(horizons, key=lambda q: (q[0], q[1]=="completed"))
    pressure0 = c.external_pressure_over_kB_K_cm3*KB*PC_CM**3/ERG_UNITS
    host0 = c.host_omega_myr_inv
    J = .4*c.mass_msun*c.radius_pc*c.rotation_edge_kms*KMS_TO_PC_MYR
    turb = 1.5*c.mass_msun*(c.sigma_turb_kms*KMS_TO_PC_MYR*c.radius_pc)**2
    blend = lambda a, b: b if a is None else a
    T_in = blend(c.incoming_T_K,c.T_initial_K)
    xe_in = blend(c.incoming_xe,c.xe_initial)
    x2_in = blend(c.incoming_xH2,c.xH2_initial)
    v_in = c.incoming_radial_kms*KMS_TO_PC_MYR
    chem_base = Thermochemistry(z=c.z_start, cooling=c.cooling, cmb=c.cmb,
                                k_LW_thin_s=0., k_Hminus_detach_s=0.)

    def flags(t):
        ext = (pressure0>0 or host0>0) and (c.release_myr is None or t<c.release_myr)
        supply = c.accretion_msun_per_myr if c.supply_stop_myr is None or t<c.supply_stop_myr else 0.
        return ext, supply

    def get_rates(R, v, M, T, xe, x2, a):
        z = 1/a-1
        bath_z = c.z_start if c.fixed_cmb else float(np.clip(z,3.,100.))
        return state_rates(replace(chem_base,z=bath_z), T, xe, x2,
                           density_H_cm3(M,R), -3*v/R)

    y = np.array([c.radius_pc,c.radial_velocity_kms*KMS_TO_PC_MYR,c.mass_msun,
                  c.T_initial_K,c.xe_initial,c.xH2_initial,a0,0.,0.,0.,0.])
    E0 = sum(thermal_self_energies(y[2],y[0],y[1],y[3],J,turb).values())
    rows = []
    reason = None

    def measure(t,b):
        R,v,M,T,xe,x2,a,Wp,Wh,Ein,Erad = b
        n = density_H_cm3(M,R)
        energy = thermal_self_energies(M,R,v,T,J,turb)
        ext,supply = flags(t)
        P,w = (pressure0,host0) if ext else (0.,0.)
        force = forces(M,R,energy,P,w)
        e = sum(energy.values())
        z = 1/a-1
        rate = get_rates(R,v,M,T,xe,x2,a)
        ratio = (energy["U"]+energy["K_rad"]+energy["K_rot"]+energy["K_turb"])/abs(energy["W_gas"])
        heat = rate["H2_net_erg_s_per_H"]+rate["Compton_net_erg_s_per_H"]
        rescale = max(abs(E0),abs(e),abs(Ein),abs(Erad),abs(Wp+Wh),abs(energy["W_gas"]),1e-30)
        rows.append(dict(
            t_myr=float(t), cosmic_age_myr=float(age+t), z=float(z),
            Tcmb_K=float(TCMB0*(1+(c.z_start if c.fixed_cmb else z))),
            radius_pc=float(R), radial_velocity_kms=float(v/KMS_TO_PC_MYR),
            mass_msun=float(M), n_H_cm3=float(n), T_K=float(T), x_e=float(xe), x_H2=float(x2),
            gas_binding_ratio=float(ratio), E_self_erg=float(e*ERG_UNITS),
            t_ff_myr=float(sqrt(3*pi/(32*G_UNITS*(M/(VOLUME*R**3))))),
            K_rad_erg=float(energy["K_rad"]*ERG_UNITS), K_rot_erg=float(energy["K_rot"]*ERG_UNITS),
            K_turb_erg=float(energy["K_turb"]*ERG_UNITS), U_erg=float(energy["U"]*ERG_UNITS),
            W_gas_erg=float(energy["W_gas"]*ERG_UNITS),
            surface_virial_erg=float(R*force["surface"]*ERG_UNITS),
            host_virial_erg=float(R*force["host"]*ERG_UNITS), external_active=bool(ext),
            pressure_work_erg=float(Wp*ERG_UNITS), host_work_erg=float(Wh*ERG_UNITS),
            external_work_erg=float((Wp+Wh)*ERG_UNITS),
            incoming_energy_erg=float(Ein*ERG_UNITS), radiated_erg=float(Erad*ERG_UNITS),
            supply_msun_per_myr=float(supply),
            thermal_net_loss_erg_s_per_H=float(heat),
            pressure_over_kB_K_cm3=c.external_pressure_over_kB_K_cm3 if ext else 0.,
            energy_relative_residual=float(abs(e-E0-Wp-Wh-Ein+Erad)/rescale),
        ))

    measure(0.,y)
    breaks = sorted(set([0.,end]+[t for t in (c.release_myr,c.supply_stop_myr)
                                 if t is not None and 0.<t<end]))
    for left,right in zip(breaks,breaks[1:]):
        ext,Mdot = flags(left)
        P,w = (pressure0,host0) if ext else (0.,0.)

        def rhs(_t,b):
            R,v,M,T,xe,x2,a,*_ = b
            # Prevent evaluation of singular trial stages. Physical states
            # terminate at far larger radius at the M12 density boundary.
            R = max(R,1e-10*c.radius_pc)
            energy = thermal_self_energies(M,R,v,T,J,turb)
            f = forces(M,R,energy,P,w)
            fractional = Mdot/M
            inertial = INERTIA_FRAC*M
            acc = sum(f.values())/inertial + fractional*(v_in-v)
            rate = get_rates(R,v,M,T,xe,x2,a)
            net = rate["H2_net_erg_s_per_H"] + rate["Compton_net_erg_s_per_H"]
            radiated = net*MYR/CV_H
            # Growth of homologous inertia at accretion drives momentum
            # mixing. Lost coherent/spin kinetic energy becomes heat.
            mixing = fractional*(T_in-T) + fractional*(
                .5*INERTIA_FRAC*(v-v_in)**2+energy["K_rot"]/M)/THERMAL_K
            dT = -(2*T*v/R) - radiated + mixing
            dx_e = rate["dx_e_per_s"]*MYR+fractional*(xe_in-xe)
            dx_2 = rate["dx_H2_per_s"]*MYR+fractional*(x2_in-x2)
            # Loading adds the change to the uniform sphere's self potential
            # dW/dM at fixed R, NOT a second free-fall heating term.
            energy_in = Mdot*(THERMAL_K*T_in+.5*INERTIA_FRAC*v_in**2+2*energy["W_gas"]/M)
            return (v,acc,Mdot,dT,dx_e,dx_2,a*hubble_per_myr(a),
                    f["surface"]*v,f["host"]*v,energy_in,M*THERMAL_K*radiated)

        def bounds(_t,b):
            R,_,M,T,xe,x2,*_ = b
            safe_R = max(R,1e-10*c.radius_pc)
            return min(1-density_H_cm3(M,safe_R)/NMAX,(T-TMIN)/TMAX,
                       (TMAX-T)/TMAX,(.02-xe)*50,(.02-x2)*50)
        bounds.terminal = True
        bounds.direction = -1
        ode = solve_ivp(rhs,(left,right),y,method="Radau",rtol=c.rtol,
                        atol=np.array([1e-10,1e-10,1e-7,1e-7,1e-13,1e-13,1e-13,
                                       1e-7,1e-7,1e-7,1e-7])*(c.rtol/2e-8),
                        max_step=c.max_step_myr,dense_output=True,events=bounds)
        if not ode.success:
            raise RuntimeError(ode.message)
        for t in np.linspace(left,ode.t[-1],c.samples_per_segment+1)[1:]:
            measure(t,ode.sol(t))
        y = ode.y[:,-1]
        if len(ode.t_events[0]):
            status = "model_domain_exit"
            margins = {"density_upper_boundary": 1-density_H_cm3(y[2],y[0])/NMAX,
                       "temperature_lower_boundary": (y[3]-TMIN)/TMAX,
                       "temperature_upper_boundary": (TMAX-y[3])/TMAX,
                       "ionization_ceiling": (.02-y[4])*50,
                       "molecular_trace_ceiling": (.02-y[5])*50}
            reason = min(margins, key=lambda name: abs(margins[name]))
            break
    return dict(config=asdict(c),history=rows,
                summary=dict(status=status, valid=status!="model_domain_exit", reason=reason,
                             elapsed_myr=rows[-1]["t_myr"], z=rows[-1]["z"],
                             final_mass_msun=rows[-1]["mass_msun"],
                             final_radius_pc=rows[-1]["radius_pc"],
                             min_radius_pc=min(r["radius_pc"] for r in rows),
                             max_energy_relative_residual=max(r["energy_relative_residual"] for r in rows),
                             z_reference_clock_model="flat LCDM H0=67.4, omega_m h2=.1424, photons + N_eff=3.044 massless",
                             mass_exchange_model="specified accretion with conservative mixing; residence cutoff does not evolve parcel escape",
                             endpoint="trajectory only; no bound-core endpoint assigned here"))
