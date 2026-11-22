"""Spherical, time-dependent Lagrangian barotropic support control.

Code units have G=1 and initial outer radius R=1. These runs do not model
primordial radiation, thermal/chemical energy or a cosmological halo mass.
"""
from dataclasses import asdict, dataclass
from math import pi, isfinite
from numbers import Integral

import numpy as np

VOL = 4*pi/3


@dataclass(frozen=True)
class Config:
    n_shells: int = 192
    stiffening: bool = True
    gamma_soft: float = 1.05
    gamma_stiff: float = 1.75
    rho_stiff: float = 10.
    log_transition_width: float = .25
    sound_scale2: float = .06
    central_density: float = 1.
    flat_radius: float = .30
    initial_infall: float = .04
    t_end: float = 1.4
    snapshot_count: int = 180
    viscosity_quadratic: float = 3.
    viscosity_linear: float = .9
    cfl: float = .24
    max_steps: int = 100000
    density_limit: float = 3e5
    min_core_shells: int = 8
    min_core_radius: float = .025
    max_retained_radius_spread: float = .20
    max_mach_inner: float = .25
    max_force_residual: float = .28
    max_viscous_fraction_rms: float = .10
    min_outer_infall_mach: float = .05
    min_sound_crossings: float = 1.


def _check(c):
    if any(not isfinite(v) for v in asdict(c).values()):
        raise ValueError("finite settings required")
    for item in (c.n_shells,c.snapshot_count,c.max_steps,c.min_core_shells):
        if isinstance(item,bool) or not isinstance(item,Integral):
            raise ValueError("shell, output and step counts must be integers")
    if not (c.n_shells>=32 and c.snapshot_count>=2 and c.max_steps>1
            and 1<=c.gamma_soft<4/3<c.gamma_stiff and c.log_transition_width>0
            and 0<c.central_density<c.rho_stiff<c.density_limit and c.sound_scale2>0
            and c.flat_radius>0 and c.t_end>0 and 0<c.cfl<=.4
            and c.initial_infall>=0 and c.viscosity_quadratic>=0 and c.viscosity_linear>=0
            and 4<=c.min_core_shells<c.n_shells-3 and c.min_sound_crossings>0
            and 0<c.min_core_radius<=1 and 0<c.max_retained_radius_spread<1
            and c.max_mach_inner>0 and 0<=c.max_force_residual<1
            and c.max_viscous_fraction_rms>=0 and c.min_outer_infall_mach>=0):
        raise ValueError("unsupported barotropic fixture settings")


def eos(rho,c):
    """Matched pressure below the knee and continuous dP/drho through it."""
    rho=np.asarray(rho)
    gamma=np.full_like(rho,c.gamma_soft,dtype=float)
    power=0.
    if c.stiffening:
        delta=c.gamma_stiff-c.gamma_soft
        s=np.log(rho/c.rho_stiff)
        width=c.log_transition_width
        u=np.clip(s/width,0,1)
        gamma=gamma+delta*u*u*(3-2*u)
        power=delta*(width*(u**3-.5*u**4)+np.maximum(s-width,0.))
    p=c.sound_scale2*c.central_density*(rho/c.central_density)**c.gamma_soft*np.exp(power)
    return p,gamma*p/rho


def initial(c):
    r=np.linspace(0.,1.,c.n_shells+1)
    sample=.5*(r[:-1]+r[1:])
    rho=c.central_density/(1+(sample/c.flat_radius)**2)**1.5
    dm=VOL*np.diff(r**3)*rho
    v=-c.initial_infall*r
    p_out=eos(rho[-1],c)[0].item()
    return r,v,dm,p_out


def radial_accelerations(r, m, dual, p, visc, p_out):
    """Return gravity, thermal and artificial-viscosity terms on shell edges."""
    f=(4*pi*r[1:]**2)/dual
    grav=-m[1:]/r[1:]**2
    thermal=f*(p-np.r_[p[1:],p_out])
    viscous=f*(visc-np.r_[visc[1:],0.])
    return thermal,grav,viscous


def _density(r, dm):
    """Shell-average density from proper spherical volume."""
    if not np.isfinite(r).all():
        raise FloatingPointError("nonfinite shell geometry")
    dr=np.diff(r)
    if np.any(dr<=0):
        raise ArithmeticError("Lagrangian shell crossing")
    volume=VOL*dr*(r[1:]**2+r[1:]*r[:-1]+r[:-1]**2)
    return dm/volume


def _state(r,v,dm,m,dual,p_out,c):
    """Pressure jump on a dual mass edge and exact enclosed-mass gravity."""
    rho=_density(r,dm)
    p,cs2=eos(rho,c)
    sound=np.sqrt(cs2)
    jump=np.maximum(0.,v[:-1]-v[1:])
    visc=rho*(c.viscosity_quadratic*jump**2+c.viscosity_linear*sound*jump)
    thermal,grav,viscous=radial_accelerations(r,m,dual,p,visc,p_out)
    total=np.r_[0.,grav+thermal+viscous]
    if not (np.isfinite(v).all() and np.isfinite(total).all() and np.isfinite(sound).all()
            and (sound>0).all()):
        raise FloatingPointError("nonfinite pressure, acceleration or velocity")
    return rho,p,sound,total,thermal,grav,viscous


def support(r,v,dm,rho,sound,thermal,grav,viscous,c,*,fixed_inner_shells=None,fixed_test_edges=None):
    """Check a contiguous knee-dense core independent of the EOS branch.

    Require resolved inner thermal pressure balance and subsonic flow, plus
    inward gas velocity outside the candidate at the same time. Viscosity
    is reported but does not count as thermal support.
    """
    below=np.flatnonzero(rho<c.rho_stiff)
    n=int(below[0]) if below.size else len(rho)
    out=dict(core_shells=n,core_radius=float(r[n]),core_mass=float(np.sum(dm[:n])),
             sound_crossing_time=None,inner_max_mach=None,inner_force_residual_rms=None,
             inner_viscous_fraction_rms=None,outer_infall_mach=None,
             outer_inward_flux=None,qualifies=False)
    tracked = n if fixed_inner_shells is None else fixed_inner_shells
    if n<c.min_core_shells or n>=len(rho)-3 or tracked>n or tracked<c.min_core_shells:
        return out
    R=r[tracked]
    rim_radius=r[n]
    if R<c.min_core_radius:
        return out
    out.update(tracked_inner_shells=tracked,tracked_inner_radius=float(R),
               tracked_inner_mass=float(np.sum(dm[:tracked])))
    # Interior edges (avoid the transition/shock and do not count r=0).
    ids=np.where((r[1:-1]<=.75*R) & (np.arange(1,len(r)-1)<tracked))[0]
    if fixed_test_edges is not None:
        if not 0<fixed_test_edges<tracked:
            raise ValueError("fixed force/Mach edges must lie inside retained shell mass")
        ids=np.arange(fixed_test_edges)
    if len(ids)<max(3,c.min_core_shells//2):
        return out
    vs=.5*(sound[:-1]+sound[1:])
    norm=np.maximum(np.abs(thermal[ids])+np.abs(grav[ids]),1e-50)
    error=float(np.sqrt(np.mean(((thermal[ids]+grav[ids])/norm)**2)))
    av=float(np.sqrt(np.mean((viscous[ids]/norm)**2)))
    mach=float(np.max(np.abs(v[ids+1]/vs[ids])))
    rim=np.where((r[1:-1]>=1.2*rim_radius)&(r[1:-1]<=2.*rim_radius))[0]
    if rim.size<2:
        return out
    mu=float(np.median(-v[rim+1]/vs[rim]))
    flux=float(np.median(4*pi*r[rim+1]**2*.5*(rho[rim]+rho[rim+1])*(-v[rim+1])))
    t_sc=float(np.sum(np.diff(r[:tracked+1])/sound[:tracked]))
    out.update(sound_crossing_time=t_sc, test_edges=len(ids), inner_max_mach=mach, inner_force_residual_rms=error,
               inner_viscous_fraction_rms=av, outer_infall_mach=mu, outer_inward_flux=flux,
               qualifies=bool(error<=c.max_force_residual and mach<=c.max_mach_inner
                              and av<=c.max_viscous_fraction_rms and mu>=c.min_outer_infall_mach and flux>0.))
    return out


def evolve(c=Config(), *, keep_profiles=True):
    _check(c)
    r,v,dm,p_out=initial(c)
    m=np.r_[0.,np.cumsum(dm)]
    dual=.5*(dm+np.r_[dm[1:],0.])
    snapshots=[]
    t=0.
    step=0
    schedule=np.linspace(0.,c.t_end,c.snapshot_count)
    i_snap=0
    continuous=0.
    peak=0.
    start=None
    tracked_inner=None
    tracked_edges=None
    window=None
    best=None
    first_confirmed=None
    status="completed"
    density_limit_bracket=None

    def store(t,s,d):
        row=dict(t=float(t),central_density=float(s[0][0]),**d,
                 continuous_sound_crossings=float(continuous))
        if keep_profiles:
            row.update(r_edge=r.tolist(),v_edge=v.tolist(),rho=s[0].tolist(),
                       pressure=s[1].tolist(),viscosity_acceleration=s[6].tolist())
        snapshots.append(row)

    s=_state(r,v,dm,m,dual,p_out,c)
    peak_density=float(s[0].max())
    min_shell_width=float(np.diff(r).min())
    old_diag=support(r,v,dm,s[0],s[2],s[4],s[5],s[6],c)
    store(t,s,old_diag)
    i_snap=1
    while t<c.t_end and step<c.max_steps:
        rho,p,a_sound,a,thermal,g,vis=s
        if rho.max()>=c.density_limit:
            status="density_limit_unresolved"
            break
        dr=np.diff(r)
        radial_diff=np.maximum(0.,-np.diff(v))
        dt=c.cfl*min(float(np.min(dr/(a_sound+radial_diff))),
                     float(np.min(np.sqrt(dr/(np.abs(np.diff(a))+1e-30)))))
        target=float(schedule[i_snap]) if i_snap<len(schedule) else c.t_end
        dt=min(dt,target-t)
        if not(dt>0 and t+dt>t) or (dt<1e-13 and dt!=target-t):
            status="step_limit_unresolved"
            break
        # Position in explicit midpoint is a quadratic function of step
        # length using the acceleration at its left endpoint. Locate the
        # guard before evaluating endpoint pressure or support statistics.
        def drift(h):
            return r+h*(v+.5*h*a)

        def at_or_beyond_cap(h):
            try:
                return np.max(_density(drift(h),dm))>=c.density_limit
            except FloatingPointError:
                raise
            except ArithmeticError:
                # Before a shell pair crosses its positive mass would have
                # passed the finite density limit. Leave earlier states intact.
                return True

        try:
            hi=.5*dt if at_or_beyond_cap(.5*dt) else dt
            crossed=at_or_beyond_cap(hi)
            if crossed:
                lo=0.
                for _ in range(52):
                    if hi-lo <= 8*np.finfo(float).eps*max(1.,t):
                        break
                    mid=.5*(lo+hi)
                    if at_or_beyond_cap(mid):
                        hi=mid
                    else:
                        lo=mid
                density_limit_bracket=[float(t+lo),float(t+hi)]
                dt=lo
                if not dt>0 or t+dt==t:
                    status="density_limit_unresolved"
                    break
            midpoint=_state(r+.5*dt*v,v+.5*dt*a,dm,m,dual,p_out,c)
            r2=drift(dt)
            v2=v+dt*midpoint[3]
            next_state=_state(r2,v2,dm,m,dual,p_out,c)
        except FloatingPointError:
            status="nonfinite_state_unresolved"
            break
        except ArithmeticError:
            status="shell_crossing_unresolved"
            break
        r,v=r2,v2
        s=next_state
        t=target if not crossed and dt==target-t else t+dt
        step+=1
        peak_density=max(peak_density,float(s[0].max()))
        min_shell_width=min(min_shell_width,float(np.diff(r).min()))
        d=support(r,v,dm,s[0],s[2],s[4],s[5],s[6],c,
                  fixed_inner_shells=tracked_inner,fixed_test_edges=tracked_edges)
        if tracked_inner is not None and d["qualifies"]:
            rr=d["tracked_inner_radius"]
            window["R_min"]=min(window["R_min"],rr)
            window["R_max"]=max(window["R_max"],rr)
            d["qualifies"]=window["R_max"]/window["R_min"]-1 <= c.max_retained_radius_spread
        if tracked_inner is not None and d["qualifies"]:
            for stat in ("inner_force_residual_rms","inner_viscous_fraction_rms","inner_max_mach"):
                window["max_"+stat]=max(window["max_"+stat],d[stat])
            window["min_outer_infall_mach"]=min(window["min_outer_infall_mach"],d["outer_infall_mach"])
            continuous+=.5*dt*(1/d["sound_crossing_time"]+1/old_diag["sound_crossing_time"])
            if continuous>peak:
                peak=continuous
                best=dict(start_time=float(start),end_time=float(t),
                          sound_crossings=float(continuous),
                          retained_shells=tracked_inner,retained_mass=d["tracked_inner_mass"],
                          end_diagnostics=d, window_diagnostics=dict(window))
            if first_confirmed is None and continuous>=c.min_sound_crossings:
                first_confirmed=dict(time=float(t),window_start=float(start),
                                     accumulated_sound_crossings=float(continuous),
                                     window_diagnostics=dict(window),**d)
        else:
            # Freeze shell IDs at the start of each accepted window.
            # A density front cannot replace already tracked material.
            if tracked_inner is not None:
                d=support(r,v,dm,s[0],s[2],s[4],s[5],s[6],c)
            tracked_inner=d["core_shells"] if d["qualifies"] else None
            tracked_edges=d["test_edges"] if d["qualifies"] else None
            start=t if tracked_inner is not None else None
            if start is None:
                window=None
            else:
                window=dict(R_min=d["tracked_inner_radius"],R_max=d["tracked_inner_radius"],
                            max_inner_force_residual_rms=d["inner_force_residual_rms"],
                            max_inner_viscous_fraction_rms=d["inner_viscous_fraction_rms"],
                            max_inner_max_mach=d["inner_max_mach"],
                            min_outer_infall_mach=d["outer_infall_mach"])
            continuous=0.
        old_diag=d
        if t==target:
            store(t,s,d)
            i_snap+=1
        if crossed:
            status="density_limit_unresolved"
            break
    if status=="completed" and step>=c.max_steps and t<c.t_end:
        status="step_limit_unresolved"
    if snapshots[-1]["t"]!=t:
        store(t,s,old_diag)
    return dict(config=asdict(c),mass_per_shell=dm.tolist(),snapshots=snapshots,
                summary=dict(status=status,t_final=float(t),steps=step,
                             total_mass=float(m[-1]),outer_pressure=float(p_out),
                             highest_density=float(peak_density), smallest_shell_width=float(min_shell_width),
                             density_limit_bracket=density_limit_bracket,
                             first_supported_candidate=first_confirmed,best_contiguous_window=best,
                             support_candidate_confirmed=(first_confirmed is not None),
                             scope="matched barotropic control; no physical protostar signature inferred"))
