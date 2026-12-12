"""M20 acting recheck: M19's Collapse with the H- free-free scale of recheck-plan.json.

Only opacities() and limitations() differ from M19's; at scale 1 both return what M19's
return. The scale is a run constant, saved with the state.
"""
import numpy as np

from experiments.m19 import collapse as cl, eos
from experiments.m20 import opacity as o


class Collapse(cl.Collapse):
    _SCALARS = cl.Collapse._SCALARS+("hm_ff_scale",)

    def __init__(self, *args, hm_ff_scale=o.CENTRAL, **kw):
        self.hm_ff_scale = float(hm_ff_scale)
        super().__init__(*args, **kw)

    def opacities(self, n, sl):
        if self.hm_ff_scale == o.CENTRAL or not self.helium:
            return super().opacities(n, sl)
        if self.ph.kappa_planck is not None:
            kP = np.full(n[sl].size, self.ph.kappa_planck)
        else:
            xm = np.where(self.equilibrium[sl], self.xm[sl], self.hminus_steady(n, sl))
            kP = o.planck_mean(n[sl], self.T[sl], self.comp(sl), xm=xm, scale=self.hm_ff_scale)
        if self.ph.kappa_rosseland is not None:
            kR = np.full(n[sl].size, self.ph.kappa_rosseland)
        else:
            kR = o.rosseland_mean(n[sl], self.T[sl], self.ph.cia_rosseland_scale, scale=self.hm_ff_scale)
        return kP, kR

    def limitations(self, shells=None, *, rule="m19"):
        """M19's rules (a)-(d) per shell with this run's own opacities. rule "m19" is M19's
        frozen rule; "m20" drops H- free-free above 10,080 K from (d), as the recheck plan
        allows only if its sensitivity check passes."""
        if not self.helium:
            raise ValueError("the recheck runs with helium")
        k = self.k
        sl = slice(k, None)
        rho = self.density()
        n = rho/eos.MASS_PER_H
        kP, _ = self.opacities(n, sl)
        tau = self.optical_depth(rho, kP, sl)
        idx = np.arange(k, self.dm.size) if shells is None else np.asarray(shells, dtype=int)
        out = []
        for j in idx:
            c = self._shell_comp(j)
            nj, Tj = float(n[j]), float(self.T[j])
            why = []
            if Tj > eos.T_MAX:
                why.append("a: T > 1e6 K")
            if eos.electron_degeneracy(nj, Tj, c) >= 1:
                why.append("b: degenerate electrons")
            if eos.electron_coupling(nj, Tj, c) >= 1:
                why.append("c: coupled electrons")
            if tau[j-k] >= .01 and Tj <= eos.T_MAX:
                res = o.means(nj, Tj, c, cia_rosseland_scale=self.ph.cia_rosseland_scale, scale=self.hm_ff_scale)
                for t in o.counted_out_of_range(Tj, rule):
                    share = max(res["share_P"].get(t, 0.), res["share_R"].get(t, 0.))
                    if share >= .01:
                        why.append(f"d: {t} carries {share:.3g} of a mean")
            out.append(why)
        return out

    def model_limited(self):
        return np.array([bool(w) for w in self.limitations()])

    @classmethod
    def load(cls, path):
        self = super().load(path)
        if not hasattr(self, "hm_ff_scale"):
            self.hm_ff_scale = o.CENTRAL     # an M19 state: scale 1 by construction
        return self


def build(start, *, host, hm_ff_scale):
    return Collapse(start["r"], start["v"], start["dm"], T=start["T"], x2=start["x2"], xe=start["xe"],
                    host=host, hm_ff_scale=hm_ff_scale)

