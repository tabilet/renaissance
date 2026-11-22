"""Digitize fixed-mass anchors from Omukai & Palla (2003) vector PDF.

Fetch the exact author preprint, https://arxiv.org/pdf/astro-ph/0302345v1,
and run `python -m experiments.s01.digitize_op03 FILE.pdf --out FILE.json`
with PyMuPDF. No model enters selection or digitization. Radii and luminosities
are only printed curves, not raw stellar evolution output.
"""
from dataclasses import dataclass
from math import log10
import argparse
import hashlib
import json
from pathlib import Path

SOURCE_SHA256 = "7c3c81717b0849e34cb4c7a54b252a8b98388de9932f3ab6c1143532312590ec"
ANCHOR_MASSES = (.3, .5, 1., 2., 3., 4., 5., 8., 10., 15., 20., 30., 40., 60., 80., 100.)
PRIMARY_EARLY = (.3, .5, 1., 2., 3., 5.)


@dataclass(frozen=True)
class Axis:
    point0: float
    value0: float
    points_per_unit: float
    maximum_tick_residual_pt: float

    def point(self, displayed):
        return self.point0 + (displayed-self.value0)*self.points_per_unit

    def displayed(self, point):
        return self.value0 + (point-self.point0)/self.points_per_unit


def calibrated(ticks):
    """Least-squares slope in plotted coordinates anchored to an exact first tick."""
    value0, point0 = ticks[0]
    offset = [(val-value0, pt-point0) for val, pt in ticks]
    slope = sum(x*y for x,y in offset)/sum(x*x for x,_ in offset)
    err = max(abs(y-slope*x) for x,y in offset)
    return Axis(point0, value0, slope, err)


def coord(paths, path, item, xy):
    command, start, *_ = paths[path]["items"][item]
    if command != "l":
        raise ValueError("source vector tick no longer line")
    return (start.x,start.y)[xy]


def axes(data, xspec, yspec):
    def one(spec, direction):
        return calibrated([(val,coord(data,path,i,direction)) for val,path,i in spec])
    return one(xspec,0),one(yspec,1)


def segments(paths, path_ids):
    """Use vector polyline centerlines and preserve source stroke width."""
    out=[]
    for i in path_ids:
        p=paths[i]
        for rule,a,b in p["items"]:
            if rule != "l":
                raise ValueError("expected vector trace composed only of line segments")
            if a.x>b.x+1e-5:
                raise ValueError(f"nonmonotonic curve trace at PDF path {i}")
            out.append((a.x,a.y,b.x,b.y,p["width"]))
    return out


def _trace_domain(line, x_ax):
    return [10**x_ax.displayed(point) for point in (line[0][0],line[-1][2])]


def read(line, axes_pair, mass, *, minimum_uncertainty_dex):
    x_ax,y_ax=axes_pair
    target=x_ax.point(log10(mass))
    if target < line[0][0]-1e-4 or target > line[-1][2]+1e-4:
        return None,None,"outside_plotted_vector_support_no_extrapolation"
    vals=[]
    for ax,ay,bx,by,width in line:
        if bx==ax:
            if abs(target-ax)<1e-4 and abs(ay-by)>width/2:
                return None,None,"vertical_trace_ambiguous_at_requested_mass"
            continue
        if ax-1e-4<=target<=bx+1e-4:
            f=min(1.,max(0.,(target-ax)/(bx-ax)))
            y=ay+f*(by-ay)
            uy=width/2+y_ax.maximum_tick_residual_pt
            ux=width/2+x_ax.maximum_tick_residual_pt
            u=(uy+abs((by-ay)/(bx-ax))*ux)/abs(y_ax.points_per_unit)
            vals.append((y_ax.displayed(y),u))
    if not vals or max(v for v,_ in vals)-min(v for v,_ in vals)>.01:
        return None,None,"no_unique_trace_intersection"
    output=sum(v for v,_ in vals)/len(vals)
    uncertainty=max(minimum_uncertainty_dex,*[u for _,u in vals])
    return round(10**output,6),round(uncertainty,5),None


def _fig5_luminosity_check(paths, cases):
    """Independent printed L/M traces at masses with useful linear-axis resolution."""
    x,y=axes(paths,((0,10,3),(100,10,42),(200,10,120),(300,10,230),(400,11,45)),
                  ((0,10,3),(30000,12,18),(40000,12,108)))
    by_case={}
    for name,path_no in (("fiducial",1),("quarter_fiducial",4)):
        line=segments(paths,(path_no,))
        by_mass={a["mass_msun"]:a["L_intrinsic_lsun"] for a in cases[name]["anchors"]}
        points=[]
        for mass in (20.,30.,40.,60.,80.,100.):
            px=x.point(mass)
            for ax,ay,bx,by,_ in line:
                if ax<=px<=bx and bx!=ax:
                    yy=ay+(by-ay)*(px-ax)/(bx-ax)
                    intrinsic=mass*y.displayed(yy)
                    points.append(dict(mass_msun=mass, fig5_times_mass_lsun=round(intrinsic,4),
                        fig4_intrinsic_lsun=by_mass[mass],
                        fractional_fig5_over_fig4_minus_one=intrinsic/by_mass[mass]-1))
                    break
            else:
                raise ValueError("Figure 5 curve lacks the selected cross-check mass")
        by_case[name]={"vector_index":path_no,"overlap_points":points,
                       "max_absolute_fractional_difference":max(abs(
                           row["fractional_fig5_over_fig4_minus_one"]) for row in points)}
    return {"scope":("Cross-check of **printed track identity**, not separate stellar-model validation. "
                     "Do not use the low-mass end of Figure 5's linear axes to substitute L below "
                     "the resolved support of Figure 4."),
            "figure":5,"pdf_page_1_indexed":27,"cases":by_case}


def extract(path):
    import fitz
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != SOURCE_SHA256:
        raise ValueError("This selector is specific to the verified arXiv v1 vector bytes")
    with fitz.open(path) as document:
        r=document[22].get_drawings()
        l=document[25].get_drawings()
        lm=document[26].get_drawings()
    ar=axes(r,((-2,5,3),(-1,6,45),(0,6,94),(1,6,108),(2,6,156),(3,6,238)),
               ((1,7,105),(2,7,153),(3,7,235)))
    a_low=axes(l,((0,8,3),(1,8,17),(2,8,65),(3,8,147)),
                  ((0,9,80),(2,9,116),(4,9,155),(6,9,162),(8,9,206)))
    a_fid=axes(l,((0,21,3),(1,21,17),(2,21,65)),
                  ((0,21,165),(2,21,201),(4,22,2),(6,22,9),(8,22,53)))
    choices=(
        ("fiducial",.00441,.0044,"comparison_reference",(0,),(14,),a_fid,9),
        ("quarter_fiducial",.0011025,.0011,"reserved_cross_rate_holdout",(4,),(3,4),a_low,11),
    )
    output={}
    for name,mdot,rounded_mdot,role,rpath,lpath,al,cn_i in choices:
        rr,ll=segments(r,rpath),segments(l,lpath)
        points=[]
        for m in ANCHOR_MASSES:
            radius,dr,why_r=read(rr,ar,m,minimum_uncertainty_dex=.01)
            lum,dl,why_l=read(ll,al,m,minimum_uncertainty_dex=.02)
            points.append(dict(mass_msun=m,radius_rsun=radius,L_intrinsic_lsun=lum,
                               radius_uncertainty_dex=dr,L_intrinsic_uncertainty_dex=dl,
                               radius_missing_reason=why_r,L_intrinsic_missing_reason=why_l,
                               anchor_role=("predeclared_early_comparison" if m in PRIMARY_EARLY
                                            else "context_or_transition_diagnostic")))
        circ=r[cn_i]["rect"]
        output[name]=dict(mdot_msun_per_yr=mdot,rounded_figure_label_mdot_msun_per_yr=rounded_mdot,
                          role=role,anchors=points,
                          path_mass_range_msun={"radius_fig1":_trace_domain(rr, ar[0]),
                                                "L_intrinsic_fig4":_trace_domain(ll, al[0])},
                          source_zero_based_vector_indices={"figure1":rpath,"figure4":lpath},
                          CN_onset_marker_fig1={"mass_msun_approx": round(10**ar[0].displayed(
                              (circ.x0+circ.x1)/2),2), "radius_rsun_approx":round(10**ar[1].displayed(
                              (circ.y0+circ.y1)/2),2), "scope":"plotted onset marker, not sustained-burning proof"})
    fig4_note = ("The v1 prose on printed p. 6 names the lower Fig. 4 panel 2x fiducial; "
                 "its actual in-panel label and its caption both name it 1x fiducial. "
                 "The immediately following prose associates its ~8 M_sun luminosity jump with "
                 "1x fiducial, consistent with the filled path and caption. "
                 "The lower panel is used as the directly printed 1x trace. "
                 "Figures 2 and 3 show internal profiles/structure rather than this luminosity track.")
    return {
        "reference": {"authors":"Kazuyuki Omukai and Francesco Palla","year":2003,
            "title":"Formation of the First Stars by Accretion","journal":"ApJ 589, 677–687",
            "doi":"10.1086/374810","pdf_url":"https://arxiv.org/pdf/astro-ph/0302345v1",
            "pdf_sha256":sha,
            "mdot_basis":"Section 3.1 gives 4.41e-3 precisely; figure captions round to 4.4e-3.",
            "figures":{"radius":{"figure":1,"pdf_page_1_indexed":23,"quantity":"stellar/core radius R_*; not photospheric radius"},
                       "L_intrinsic":{"figure":4,"pdf_page_1_indexed":26,
                         "quantity":"solid line interior L_*, excludes accretion luminosity",
                         "fiducial_panel":"bottom", "quarter_fiducial_panel":"top"}},
            "figure4_label_conflict_resolution":fig4_note,
            "figure1_label_note": ("The v1 caption's top-to-bottom list does not match the "
                "labels printed on the left segment. The 1x curve is uniquely dashed; the "
                "1/4x trace is the lowest early solid radius, explicitly marked and with its "
                "separate CN onset marker."),
        },
        "extraction":{"method":"SHA-pinned PyMuPDF 1.26.6 vector centerlines; calibrate each log axis from printed major ticks; interpolate neighboring source stroke vertices in plot coordinates.",
                      "uncertainty":"Independent visual digitization only. Conservative floors 0.01 dex radius, 0.02 dex luminosity, or greater from half stroke, local slope and max labeled tick discrepancy. Not numerical stellar/model uncertainty.",
                      "support":"No extrapolation; Fig. 4 starts at 1 solar mass, and Figure 5 L/M is not resolved in the lowest-mass region.",
                      "use":"Comparison anchor and reserved accretion-rate holdout, not a fit/scoring or physical model."},
        "axes_pdf_point_calibration":{"radius_fig1":[a.__dict__ for a in ar],
                                      "fiducial_L_fig4":[a.__dict__ for a in a_fid],
                                      "quarter_L_fig4":[a.__dict__ for a in a_low]},
        "cases":output,
        "figure5_identity_crosscheck":_fig5_luminosity_check(lm,output),
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.write_text(json.dumps(extract(args.pdf),indent=2,sort_keys=True,allow_nan=False)+"\n",
                        encoding="utf-8")


if __name__=="__main__":
    main()
