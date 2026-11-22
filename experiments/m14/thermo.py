"""Prescribed-compression high-density H/He thermal/chemical audit.

One neutral gas parcel, H₂ fractions per H nucleus, H-nucleus proper density.
Thermal+chemical energy is evolved through the temperature/composition pair;
molecular binding enters as -4.48 eV per H₂ exactly once. Rates and escape
are bounded proxies; no momentum equation, hydrostatic object or sink.
"""

from dataclasses import asdict, dataclass
from math import exp, expm1, isfinite, log, pi, sqrt
from types import SimpleNamespace

import numpy as np
from scipy.constants import G as G_SI, electron_volt, h, m_p
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

KB = 1.380649e-16
PLANCK_CGS = h*1e7
M_H_CGS = m_p*1e3
G_CGS = G_SI*1e3
E_DISS_ERG = 4.48*electron_volt*1e7
DISS_K = E_DISS_ERG / KB
YEAR_S = 365.25*86400
HE_PER_H = .083
MASS_PER_H = M_H_CGS*(1+4*HE_PER_H)
T_MIN, T_MAX = 300., 6000.
N_MIN, N_MAX = 1e7, 8e18
LINE_RHO0 = 1.34e-14
CIE_RHO0 = 3.3e-8
CIE_A = .054  # erg cm^3 g^-2 s^-1 K^-4 in mass-specific law
CIE_MIN_MOL_NUCLEUS_FRACTION = .5
CIE_OMISSION_MAX_FRACTION_OF_WORK = .01
X_H2_ATOL = 2e-11  # Radau absolute tolerance on x_H2 at the default rtol

REFERENCES = {
    "H_three_body_and_Saha": "https://arxiv.org/html/1306.5163",
    "molecular_collider_ratio_escape_and_CIE": "https://arxiv.org/html/astro-ph/0311355",
    "multifrequency_transfer_limit": "https://academic.oup.com/mnras/article/444/2/1566/1749680",
}

# Approximate E/kB levels from H₂ ground-state rotational theta~85.4 K and
# vibrational theta~5987 K. Drop pseudo-levels above dissociation. Truncated
# rigid rotor + harmonic oscillator omit anharmonic and centrifugal shifts;
# not presented as an exact high-temperature molecular partition table.
_levels = [(85.4*j*(j+1)+5987.*v, (2*j+1)*(3 if j%2 else 1))
           for v in range(10) for j in range(32) if 85.4*j*(j+1)+5987.*v < DISS_K]
LEVEL_K, LEVEL_WEIGHT = np.asarray(_levels, dtype=float).T


@dataclass(frozen=True)
class Config:
    n_start_cm3: float = 1e8
    n_end_cm3: float = N_MAX
    T_initial_K: float = 500.
    xH2_initial: float = .002
    collapse_time_ff: float = 1.
    line_cooling: bool = True
    line_trapping: bool = True
    cie_cooling: bool = True
    continuum_trapping: bool = True
    rate_multiplier: float = 1.
    molecular_collider_ratio: float = 1/8
    lte_relaxation_threshold: float = 1000.
    rtol: float = 2e-8
    samples: int = 321


def partition(T):
    """Internal partition sum, mean E/kB and Cv/kB for toy bound H₂ levels."""
    pop = LEVEL_WEIGHT*np.exp(-LEVEL_K/T)
    Q = float(pop.sum())
    mean = float(np.dot(pop, LEVEL_K)/Q)
    c = float(np.dot(pop,(LEVEL_K-mean)**2)/Q/T**2)
    return Q,mean,c


def forward_coefficient(T):
    """Forrey Eq. 6 (cm^6/s), most accurate vs his calculation at 600–6000 K."""
    return 6e-32*T**(-.25)+2e-31*T**(-.5)


def equilibrium_constant(T):
    """Forrey Eq. 5 with toy internal H₂ levels and atomic statistical g=4."""
    Q,_,_ = partition(T)
    translational = (pi*M_H_CGS*KB*T)**1.5/PLANCK_CGS**3
    return Q*exp(DISS_K/T)/(16*translational)


def _saha_fractions(n,T):
    q=n*equilibrium_constant(T)
    root=sqrt(1+8*q)
    atom=2/(1+root)
    # q*A² is accurate in the atomic limit, (1-A)/2 avoids x>0.5 in the
    # molecular limit. Retain A separately: subtracting x from .5 would
    # round away nonzero atomic abundances in some allowed LTE states.
    x=q*atom**2 if q < .5 else .5*(1-atom)
    return q,root,atom,x


def equilibrium_H2(n, T):
    return _saha_fractions(n,T)[-1]


def chemical_rates(n, T, x, multiplier=1., molecular_collider_ratio=1/8,
                   *, atomic_fraction=None):
    """H and optional H₂ collider. Shared equilibrium by detailed balance."""
    atom = 1-2*x if atomic_fraction is None else atomic_fraction
    collider = atom + molecular_collider_ratio*x
    kr = multiplier*forward_coefficient(T)
    kd = kr/equilibrium_constant(T)
    form = kr*n*n*collider*atom*atom
    diss = kd*n*collider*x
    return form,diss


def line_lte_power_per_molecule(T):
    """Hollenbach–McKee LTE power; sum in Ripamonti–Abel Eq. 7."""
    y = T/1000
    return (9.5e-22*y**3.76/(1+.12*y**2.1)*exp(-(.13/y)**3)
            +3e-24*exp(-.51/y)+6.7e-19*exp(-5.86/y)+1.6e-18*exp(-11.7/y))


def slab_escape(tau):
    """Numerically stable (1−exp(−tau))/tau; one-zone fitted escape only."""
    return -expm1(-tau)/tau if tau else 1.


def _cie_full_molecular_proxy(c,rho,T):
    tau=(rho/CIE_RHO0)**2.8
    cfrac=slab_escape(tau) if c.continuum_trapping else 1.
    return CIE_A*rho*T**4*M_H_CGS*cfrac,tau,cfrac


def _radiation(c, rho, T, x):
    lthin = x*line_lte_power_per_molecule(T)
    lfrac = min(1.,(rho/LINE_RHO0)**(-.45)) if c.line_trapping else 1.
    full_mol,tau,cfrac=_cie_full_molecular_proxy(c,rho,T)
    # Ripamonti–Abel Eq. 36 mass specific CIE × mass/H nucleus: X cancels
    # the He correction of mass/H; f_H2=2x is nuclei in molecular form.
    cthin = CIE_A*rho*T**4*M_H_CGS*(2*x)
    # Below f_H2=.5 the fitted formula is not used. A full-molecular proxy
    # gauges whether omission could matter and triggers a model stop if so.
    candidate = cthin*cfrac

    omitted_proxy = full_mol if 2*x < CIE_MIN_MOL_NUCLEUS_FRACTION else 0.
    cie = candidate if c.cie_cooling and omitted_proxy == 0. else 0.
    line = lfrac*lthin if c.line_cooling else 0.
    return line,cie,lthin,lfrac,cthin,tau,cfrac,omitted_proxy if c.cie_cooling else 0.


def thermal_energy_over_kb(T,x):
    """Thermal internal energy in K-equivalent per H nucleus; no binding."""
    _,mean,_=partition(T)
    return 1.5*(1+HE_PER_H-x)*T+x*mean


def _thermo_derivatives(T,x):
    _,mean,cv=partition(T)
    p = 1+HE_PER_H-x
    return p,1.5*p+x*cv,mean-1.5*T


def _kinematics(c,n,T,x):
    rho=MASS_PER_H*n
    tff=sqrt(3*pi/(32*G_CGS*rho))
    tcomp=c.collapse_time_ff*tff
    return rho,tff,tcomp,(1+HE_PER_H-x)*T


def _equilibrium_x_gradient(n,T):
    _,root,_,x=_saha_fractions(n,T)
    _,mean,_=partition(T)
    dx_dlnn=x/root
    dx_dT=dx_dlnn*((mean-DISS_K)/T**2-1.5/T)
    return x,dx_dlnn,dx_dT


def _instant(c,n,T,x,mode="kinetic"):
    rho,tff,tcomp,work=_kinematics(c,n,T,x)
    atom=_saha_fractions(n,T)[2] if mode=="equilibrium" else None
    form,diss=chemical_rates(n,T,x,c.rate_multiplier,c.molecular_collider_ratio,
                             atomic_fraction=atom)
    line,cie,lthin,lfrac,cthin,tau,cfrac,omitted=_radiation(c,rho,T,x)
    _,cv,ux=_thermo_derivatives(T,x)
    l,c2=line*tcomp/KB,cie*tcomp/KB
    if mode=="equilibrium":
        _,x_n,x_T=_equilibrium_x_gradient(n,T)
        dT=(work-l-c2-(ux-DISS_K)*x_n)/(cv+(ux-DISS_K)*x_T)
        xp=x_n+x_T*dT
    else:
        xp=(form-diss)*tcomp
        dT=(work-l-c2-(ux-DISS_K)*xp)/cv
    return dT,xp,tcomp,work,l,c2,tff,(form,diss,lthin,lfrac,cthin,tau,cfrac,omitted)


def _relaxation_per_log_density(c,n,T):
    q,_,atom,x=_saha_fractions(n,T)
    _,_,tcomp,_=_kinematics(c,n,T,x)
    kr=c.rate_multiplier*forward_coefficient(T)
    return tcomp*kr*n*n*(atom+c.molecular_collider_ratio*x)*(4*atom+1/q)


def _cie_margin(c,n,T,x):
    """Continuous event for the edge of the union of two allowed regions.

    The parcel is allowed if its molecular fraction is calibrated OR if
    the full-molecular cooling proxy is too small to matter here. The
    separate omitted-power readout is discontinuous at f_H2=.5 and must
    not be used as an event root.
    """
    if not c.cie_cooling:
        return 1.
    rho,_,tc,work=_kinematics(c,n,T,x)
    full_mol,_,_=_cie_full_molecular_proxy(c,rho,T)
    significant=full_mol*tc/KB/work
    return max(2*x-CIE_MIN_MOL_NUCLEUS_FRACTION,
               CIE_OMISSION_MAX_FRACTION_OF_WORK-significant)


def _singleton(coord,state):
    snapshot=np.array(state,dtype=float)
    return SimpleNamespace(t=np.array([coord]),y=snapshot[:,None],sol=lambda _:snapshot.copy())


def _eq_match_temperature(n,T,x):
    target=thermal_energy_over_kb(T,x)-DISS_K*x
    def error(Teq):
        xe=equilibrium_H2(n,Teq)
        return thermal_energy_over_kb(Teq,xe)-DISS_K*xe-target
    return brentq(error,T_MIN,T_MAX,xtol=1e-10)


def _check(c):
    numeric=(c.n_start_cm3,c.n_end_cm3,c.T_initial_K,c.xH2_initial,c.collapse_time_ff,
             c.rate_multiplier,c.molecular_collider_ratio,c.lte_relaxation_threshold,c.rtol)
    if (not all(isfinite(v) for v in numeric)
            or not(N_MIN<=c.n_start_cm3<c.n_end_cm3<=N_MAX and T_MIN<c.T_initial_K<T_MAX
                   and 0<=c.xH2_initial<=.5 and 0<c.collapse_time_ff
                   and c.rate_multiplier>=0 and 0<=c.molecular_collider_ratio<=1
                   and 10<=c.lte_relaxation_threshold<=1e5
                   and 0<c.rtol<.01 and c.samples>=8)):
        raise ValueError("outside declared high-density neutral parcel controls")


def run(config=Config()):
    """Integrate a one-zone rate/energy trajectory; density is prescribed."""
    c=config
    _check(c)
    xmax=log(c.n_end_cm3/c.n_start_cm3)
    start=[c.T_initial_K,c.xH2_initial,0.,0.,0.,0.]
    def n(s):
        return c.n_start_cm3*exp(s)

    def state(t,y,mode):
        T=min(T_MAX,max(T_MIN,y[0]))
        x=equilibrium_H2(n(t),T) if mode=="equilibrium" else min(.5,max(0.,y[1]))
        return T,x

    def integrate(left, initial, mode):
        def rhs(t,y):
            T,x=state(t,y,mode)
            dT,xp,tcomp,w,l,cie,_,_=_instant(c,n(t),T,x,mode)
            return dT,xp,tcomp,w,l,cie

        def cool_edge(_,y):return y[0]-T_MIN
        def hot_edge(_,y):return T_MAX-y[0]
        def cie_edge(t,y):
            T,x=state(t,y,mode)
            return _cie_margin(c,n(t),T,x)

        events=[cool_edge,hot_edge,cie_edge]
        statuses=["temperature_below_neutral_rate_domain","temperature_above_neutral_rate_domain",
                  "CIE_composition_uncalibrated_and_may_matter"]
        for evt in events:
            evt.terminal=True
            evt.direction=-1

        if cie_edge(left,initial)<0:
            return _singleton(left,initial),"CIE_composition_uncalibrated_and_may_matter"
        if mode=="kinetic" and c.rate_multiplier>0:
            def entry(t,y):
                T,x=state(t,y,mode)
                # Enter once chemistry can relax much faster than compression
                # and the kinetic solution is close to equilibrium. No
                # fit to the resulting thermal trajectory.
                return min(_relaxation_per_log_density(c,n(t),T)/c.lte_relaxation_threshold-1.,
                           1.-abs(equilibrium_H2(n(t),T)-x)/.003)
            if entry(left,initial)>=0.:
                return _singleton(left,initial),"equilibrium_transition"
            entry.terminal=True
            entry.direction=1
            events.append(entry)
            statuses.append("equilibrium_transition")
        if mode=="equilibrium":
            def too_slow(t,y):
                T,_=state(t,y,mode)
                return _relaxation_per_log_density(c,n(t),T)/(.1*c.lte_relaxation_threshold)-1.
            too_slow.terminal=True
            too_slow.direction=-1
            events.append(too_slow)
            statuses.append("equilibrium_relaxation_too_slow")
        ans=solve_ivp(rhs,(left,xmax),initial,method="Radau",rtol=c.rtol,
                 atol=np.array([2e-6,X_H2_ATOL,.1,2e-6,2e-6,2e-6])*(c.rtol/2e-8),
                 max_step=.16,dense_output=True,events=events)
        reason=next((name for name,e in zip(statuses,ans.t_events) if len(e)),None)
        return ans, reason if ans.success else "integration_unresolved"

    ans,reason=integrate(0.,start,"kinetic")
    switch = None
    pieces=[("kinetic",ans)]
    if reason=="equilibrium_transition":
        left=float(ans.t[-1])
        old=ans.y[:,-1].copy()
        try:
            Tnew=_eq_match_temperature(n(left),old[0],old[1])
        except ValueError:
            reason="energy_preserving_equilibrium_match_outside_domain"
        else:
            init=old.copy()
            init[0]=Tnew
            init[1]=equilibrium_H2(n(left),Tnew)
            uold=thermal_energy_over_kb(old[0],old[1])-DISS_K*old[1]
            unew=thermal_energy_over_kb(init[0],init[1])-DISS_K*init[1]
            if _cie_margin(c,n(left),init[0],init[1])<0:
                reason="equilibrium_handoff_enters_uncalibrated_CIE_composition"
            elif _relaxation_per_log_density(c,n(left),init[0])<.1*c.lte_relaxation_threshold:
                reason="equilibrium_handoff_enters_slow_chemistry"
            else:
                switch=dict(log_density_coord=left,n_H_cm3=n(left),T_K_before=float(old[0]),
                          T_K_after=float(Tnew),x_H2_before=float(old[1]),x_H2_after=float(init[1]),
                          total_energy_jump_erg_per_H=float((unew-uold)*KB),
                          kinetic_chemical_relaxation_per_log_density=float(
                              _relaxation_per_log_density(c,n(left),old[0])))
                late,reason=integrate(left,init,"equilibrium")
                pieces.append(("equilibrium",late))

    last_coord=float(pieces[-1][1].t[-1])
    coords=np.linspace(0.,last_coord,c.samples) if last_coord>0. else np.array([0.])
    history_states=[]
    for coord in coords:
        mode,segment=pieces[-1] if switch and coord>=switch["log_density_coord"] else pieces[0]
        values=segment.sol(coord)
        if mode=="equilibrium":
            values[1]=equilibrium_H2(n(coord),values[0])
        history_states.append((mode,values))
    out=[]
    e0=thermal_energy_over_kb(c.T_initial_K,c.xH2_initial)
    # Solver absolute tolerance on x_H2; dense output may undershoot zero by that much.
    x_undershoot=X_H2_ATOL*(c.rtol/2e-8)
    for ss,(mode,(T,x,time,comp,line,cie)) in zip(coords,history_states):
        if not -x_undershoot<=x<=.5+1e-9:
            raise ValueError("evolved H₂ outside nuclei conservation")
        # Accept only microscopic solver interpolation overshoot and never
        # publish negative molecular or atom fractions. In LTE keep the exact Saha atom.
        x=min(max(x,0.),.5)
        nH=n(ss)
        atom=_saha_fractions(nH,T)[2] if mode=="equilibrium" else 1-2*x
        dT,xp,tcomp,w,ll,cc,tff,r=_instant(c,nH,T,x,mode)
        form,diss,lthin,lfrac,cthin,tau,cf,omitted=r
        e_th=thermal_energy_over_kb(T,x)
        lat=DISS_K*(x-c.xH2_initial)
        particles,cv,_=_thermo_derivatives(T,x)
        err=e_th-e0-comp+line+cie-lat
        scale=max(abs(e_th-e0),abs(comp),abs(line)+abs(cie),abs(lat),1e-20)
        out.append(dict(chemistry_closure=mode,n_H_cm3=float(nH),T_K=float(T),x_H2=float(x),x_HI=float(atom),
                        time_yr=float(time/YEAR_S),t_ff_yr=tff/YEAR_S,
                        pressure_erg_cm3=float(nH*KB*T*(1+HE_PER_H-x)),
                        local_comp_time_yr=tcomp/YEAR_S,
                        path_gamma_rhs=float(1+dT/T-xp/particles),
                        frozen_composition_adiabatic_gamma=float(1+particles/cv),
                        chemical_relaxation_per_log_density=float(_relaxation_per_log_density(c,nH,T)),
                        x_H2_equilibrium_proxy=equilibrium_H2(nH,T),
                        H2_formation_per_s=form,H2_dissociation_per_s=diss,
                        compression_erg_per_H_dlnn=w*KB,
                        line_thin_erg_s_per_H=lthin,line_escape_fraction=lfrac,
                        line_erg_per_H_dlnn=ll*KB,CIE_thin_molecular_fit_erg_s_per_H=cthin,
                        continuum_optical_depth_proxy=tau,continuum_escape_fraction=cf,
                        CIE_erg_per_H_dlnn=cc*KB,
                        CIE_applied=bool(c.cie_cooling and 2*x>=CIE_MIN_MOL_NUCLEUS_FRACTION),
                        CIE_composition_omission_proxy_over_work=omitted*tcomp/KB/w,
                        latent_net_erg_per_H_dlnn=DISS_K*xp*KB,
                        thermal_energy_change_erg_per_H=(e_th-e0)*KB,
                        compression_work_erg_per_H=float(comp*KB),
                        line_energy_loss_erg_per_H=float(line*KB),
                        CIE_energy_loss_erg_per_H=float(cie*KB),
                        chemical_to_thermal_net_erg_per_H=lat*KB,
                        energy_relative_residual=float(err/scale)))
    if coords[-1]>0:
        path_gamma=np.gradient(np.log([r["pressure_erg_cm3"] for r in out]),coords,edge_order=2)
    else:
        path_gamma=[r["path_gamma_rhs"] for r in out]
    for row,gamma in zip(out,path_gamma):
        row["gamma_eff"]=float(gamma)
    return {"config":asdict(c),"history":out,
            "summary":{"status":"domain_exit" if reason else "reached_requested_density",
                       "reason":reason,"not_evaluated":("ionization, chemistry outside neutral model, full "
                                                        "multifrequency transfer, momentum and hydrostatic support"),
                       "n_end_reached_cm3":out[-1]["n_H_cm3"],"T_final_K":out[-1]["T_K"],
                       "xH2_final":out[-1]["x_H2"],"elapsed_yr":out[-1]["time_yr"],
                       "max_thermal_energy_ledger_relative_residual":
                           max(abs(r["energy_relative_residual"]) for r in out),
                       "references":REFERENCES,"equilibrium_handoff":switch,
                       "density_prescribed":True,"hydrostatic_seed_evaluated":False}}
