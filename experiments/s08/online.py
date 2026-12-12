"""Python mirror of the S08 MESA extras' run-time logic, for tests. Standard library only.

- OnlineS02: the follow-through stop (plan run_rules.stop (a)). It applies S02's frozen rule
  (experiments/s02/plan.json) to each accepted model as it is written, for all nine sensitivity
  pairs, and keeps the state the extras save per model in LOGS/s08_state.dat so that a restart
  from a photo resumes the retained branch's state. It is a stop trigger only; verdicts are
  scored offline from the retained rows (onset.py, row 4).
- deposit: the hot boundary's heating (plan boundaries.hot), G M Mdot / R spread uniformly per
  unit mass over the outer 1% of the star's mass, cell by cell as other_energy does it.

The Fortran in mesa/run_star_extras.f90 implements the same steps in the same order.
"""
import json
from pathlib import Path

S02 = json.loads((Path(__file__).resolve().parent.parent/"s02"/"plan.json").read_text(encoding="utf-8"))
R, C = S02["rule"], S02["constants"]
Q = C["Q_H_erg_per_g"]*C["Msun_g"]/C["yr_s"]/C["Lsun_erg_s"]   # Lsun per (Msun/yr), as classify.py
SHARES = tuple(R["sensitivity"]["share_min"])
TIMES = tuple(R["sensitivity"]["thermal_times"])
PAIRS = tuple((f, k) for f in SHARES for k in TIMES)          # bit i of the mask is PAIRS[i]
HEATED_FRACTION = 0.01


def row_tests(row, h0):
    """share, gamma and fuel of one row, as classify.evidence computes them."""
    lh = 10**row["log_LH"]
    pc = max(0.0, -row["s05_dh1_nuc_rate_msun_yr"])*Q
    gamma = (pc/C["central_region_msun"])/(lh/row["star_mass"]) if lh > 0 else 0.0
    return lh/row["s05_L_intrinsic_lsun"], gamma, (h0-row["s05_h1_central_msun"])/h0


class OnlineS02:
    def __init__(self):
        self.h0 = None
        self.prev = None                        # (age, t_kh) of the previous accepted row
        self.in_ep = [False]*len(SHARES)
        self.tau = [0.0]*len(SHARES)
        self.confirmed = [False]*len(PAIRS)

    def step(self, row):
        if self.h0 is None:
            self.h0 = row["s05_h1_central_msun"]
        share, gamma, fuel = row_tests(row, self.h0)
        age, tkh = row["star_age"], row["s05_t_kh_yr"]
        for i, f in enumerate(SHARES):
            if share >= f and gamma >= R["gamma_min"]:
                if self.in_ep[i]:
                    self.tau[i] += 0.5*(age-self.prev[0])*(1/self.prev[1]+1/tkh)
                else:
                    self.in_ep[i], self.tau[i] = True, 0.0
                for j, k in enumerate(TIMES):
                    if self.tau[i] >= k and fuel >= R["fuel_min"]:
                        self.confirmed[i*len(TIMES)+j] = True
            else:
                self.in_ep[i], self.tau[i] = False, 0.0
        self.prev = (age, tkh)

    def all_confirmed(self):
        return all(self.confirmed)

    def mask(self):
        return sum(1 << i for i, c in enumerate(self.confirmed) if c)

    def state(self):
        return json.loads(json.dumps(self.__dict__))

    def restore(self, state):
        self.__dict__.update(json.loads(json.dumps(state)))
        self.prev = tuple(self.prev) if self.prev else None


def run_stream(rows):
    """Run the stop over rows in file order, restoring the saved state at each rewind (a
    restart from the photo at the model before the first new row). Returns the final state
    and the row index where all nine pairs first confirmed on the branch that was kept."""
    online, saved, stop_at = OnlineS02(), {}, None
    last = None
    for n, r in enumerate(rows):
        m = int(r["model_number"])
        if last is not None and m <= last:
            online = OnlineS02()
            if m-1 in saved:
                online.restore(saved[m-1])
            stop_at = None
        online.step(r)
        saved[m] = online.state()
        if stop_at is None and online.all_confirmed():
            stop_at = n
        last = m
    return online, stop_at


def deposit(m_outer, dm, mstar, L):
    """Per-cell specific heating (erg/g/s) for cells k = 0 (surface) .. nz-1, where m_outer[k]
    is the mass outside the centre at the cell's outer face (m_outer[0] = mstar) and dm[k] its
    mass. The heated layer is m >= (1 - HEATED_FRACTION) mstar; a straddling cell gets its
    share. sum(heat * dm) = L exactly up to rounding."""
    cut = (1-HEATED_FRACTION)*mstar
    per_gram = L/(HEATED_FRACTION*mstar)
    heat = []
    for mo, d in zip(m_outer, dm):
        if mo <= cut:
            heat.append(0.0)
        elif mo-d >= cut:
            heat.append(per_gram)                       # wholly inside the heated layer
        else:
            heat.append(per_gram*(mo-cut)/d)            # the cell that straddles the cut
    return heat
