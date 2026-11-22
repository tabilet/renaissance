"""S01 figure reconstruction audit, external radius scaling, and clock budgets."""
from __future__ import annotations
import argparse
import hashlib
import json
from math import isfinite, log10
from pathlib import Path

from scipy.constants import G

HERE=Path(__file__).resolve().parent
MSUN_KG=1.98847e30
RSUN_M=6.957e8
LSUN_W=3.828e26
YR_S=365.25*86400


def scaling(mass, rate, law):
    if not all(isfinite(v) and v>0 for v in (mass,rate)):
        raise ValueError("positive finite stellar mass and accretion rate required")
    return (law["prefactor_rsun"]*mass**law["mass_exponent"]*
            (rate/law["normalizing_rate_msun_per_yr"])**law["rate_exponent"])


def clocks(mass, rate, radius, lstar, seed):
    """Construct diagnostics from reference values, not an interior solution."""
    if not all(isfinite(v) and v>0 for v in (mass,rate,radius,seed)) or mass<seed:
        raise ValueError("nonphysical stellar state for clock")
    elapsed=(mass-seed)/rate
    tacc=mass/rate
    lacc=G*(mass*MSUN_KG)*(rate*MSUN_KG/YR_S)/(radius*RSUN_M)/LSUN_W
    out=dict(elapsed_from_declared_seed_yr=elapsed, accretion_time_M_over_Mdot_yr=tacc,
             GM_Mdot_over_R_lsun=lacc, tKH_yr=None, tKH_over_tacc=None, algebra_identity_residual=None)
    if lstar is not None:
        if not isfinite(lstar) or lstar<=0:
            raise ValueError("nonphysical internal luminosity")
        tkh=G*(mass*MSUN_KG)**2/(radius*RSUN_M*lstar*LSUN_W)/YR_S
        ratio=tkh/tacc
        # These are algebraically dependent, not two independent validations.
        residual=abs(ratio-lacc/lstar)/ratio
        out.update(tKH_yr=tkh,tKH_over_tacc=ratio,algebra_identity_residual=residual)
    return out


def assess(plan, reference):
    supports={}
    for track in ("fiducial_radius_track","heldout_radius_track"):
        name=plan[track]
        case=reference["cases"][name]
        rate=case["mdot_msun_per_yr"]
        if abs(rate/plan["fiducial_rate_msun_per_yr"] - (1. if track=="fiducial_radius_track" else .25))>1e-12:
            raise ValueError("reference case rate disagrees with frozen benchmark")
        seq=sorted(case["anchors"],key=lambda row:row["mass_msun"])
        if len({o["mass_msun"] for o in seq})!=len(seq):
            raise ValueError("duplicate reference masses")
        screen=[]
        budgets=[]
        for point in seq:
            m,r,L=(point[k] for k in ("mass_msun","radius_rsun","L_intrinsic_lsun"))
            if r is None:
                continue
            if m in plan["early_checkpoint_mass_msun"]:
                er=point.get("radius_uncertainty_dex")
                if er is None or not isfinite(er) or not 0<=er<=plan["radius_digitization_target_error_dex"]:
                    raise ValueError("reference radius uncertainty exceeds frozen screen target")
                theory=scaling(m,rate,plan["early_radius_scaling"])
                residual=log10(theory/r)
                challenge=(m==plan["heldout_phase_boundary_challenge_mass_msun"] and track=="heldout_radius_track")
                screen.append(dict(mass_msun=m,figure_radius_rsun=r,predicted_early_radius_rsun=theory,
                                   residual_log10_pred_over_figure=residual,
                                   radius_reference_uncertainty_dex=point.get("radius_uncertainty_dex"),
                                   ratio=theory/r,role="transition_challenge" if challenge else "primary_screen"))
            row=dict(mass_msun=m,radius_rsun=r,interior_luminosity_lsun=L,
                     **clocks(m,rate,r,L,plan["seed_mass_msun"]))
            if L is not None:
                er=point.get("radius_uncertainty_dex"); el=point.get("L_intrinsic_uncertainty_dex")
                if er is not None and el is not None:
                    row["tKH_over_tacc_figure_error_interval"]=[
                        row["tKH_over_tacc"]/10**(er+el),row["tKH_over_tacc"]*10**(er+el)]
            budgets.append(row)
        expected=set(plan["early_checkpoint_mass_msun"])
        if {row["mass_msun"] for row in screen}!=expected:
            raise ValueError("missing pre-registered radius checkpoints")
        primary=[abs(row["residual_log10_pred_over_figure"]) for row in screen
                 if row["role"]=="primary_screen"]
        last_gt_1=None
        first_lt_1=None
        for row in budgets:
            ratio=row["tKH_over_tacc"]
            if ratio is None:
                continue
            if ratio>=1 and first_lt_1 is None:
                last_gt_1=row["mass_msun"]
            if ratio<1 and last_gt_1 is not None and first_lt_1 is None:
                first_lt_1=row["mass_msun"]
        supports[name]=dict(mdot_msun_per_yr=rate,role=case["role"],early_radius_screen=screen,
                            early_radius_screen_max_abs_error_dex=max(primary),
                            early_radius_screen_pass=max(primary)<=plan["early_radius_screen_max_abs_error_dex"],
                            closure_from_figures=budgets,
                            first_sampled_KH_crossing_bracket_msun=[last_gt_1,first_lt_1])
    return dict(tracks=supports,
                gate="reference_and_reduced_checks_only__stellar_structure_unqualified",
                excitation_scope="No modeled interior luminosity, central fuel or sustained fusion.",
                time_origin="Elapsed from the declared 0.01-Msun seed; no cosmological epoch.")


def make(plan, reference, out):
    p=plan.read_bytes(); r=reference.read_bytes()
    data=assess(json.loads(p),json.loads(r))
    data.update(plan_sha256=hashlib.sha256(p).hexdigest(),reference_sha256=hashlib.sha256(r).hexdigest())
    out.write_text(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+"\n")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",type=Path,default=HERE/"benchmark-plan.json")
    p.add_argument("--reference",type=Path,default=HERE/"reference-curves.json")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    make(a.plan,a.reference,a.out)


if __name__=="__main__":
    main()
