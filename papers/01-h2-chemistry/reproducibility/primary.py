"""Paper I primary block only. See README for phase ordering. Run with assertions enabled."""
from pathlib import Path
from itertools import product
from dataclasses import dataclass
from math import log, exp
import hashlib
import json
import sys
import platform

import numpy as np
import scipy
from scipy.integrate import solve_ivp, quad
from scipy.optimize import brentq

from experiments.m12 import cooling as m, run as archive

HERE = Path(__file__).resolve().parent
SPEC = HERE / 'm12-extension.json'
S = json.loads(SPEC.read_text())
X, F = (S['primary'][k] for k in ('xe_multiplier', 'xH2_multiplier'))
GRID = list(product(X, F))
OFF = S['local_checks']['one_log_axis_at_a_time']
DEAD = S['endpoint']['report_hold_myr']
REF = (1, 1)
AX = ('x', 'f')
HIST = list(product(S['cross']['n_end_cm3'], S['cross']['ramp_myr']))
ATOL = np.array([1e-8, 1e-13, 1e-13, 1e-8, 1e-8, 1e-8])
CMB = 21*m.TCMB0
COMP = 8*m.SIGMA_T_CM2*m.A_RAD_CGS*CMB**4/(3*m.M_E_G*m.C_CMS)*m.MYR
assert __debug__ and len(GRID) == 9 and len(HIST) == 6
EPS = 5e-9  # conservative half-width of root enclosure, Myr


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, data):
    with open(path, 'x') as out:
        json.dump(data, out, allow_nan=False, sort_keys=True, separators=(',', ':'),
                  default=lambda x: x.item())
        out.write('\n')


def key(pair):
    return '/'.join(map(str, pair))


def power(T, n):
    """M02 cooling extended analytically on smooth branches for complex-step columns."""
    l = np.log10(T)
    low = 10**(-103+l*(97.59+l*(-48.05+l*(10.80-0.9032*l))))
    t = T/1000
    rot = 9.5e-22*t**3.76/(1+.12*t**2.1)*np.exp(-(.13/t)**3)+3e-24*np.exp(-.51/t)
    vib = 6.7e-19*np.exp(-5.86/t)+1.6e-18*np.exp(-11.7/t)
    return n*low/(1+n*low/(rot+vib))


def coeff(y, n, hot):
    """Return a, b, signed net power per molecule/C, Compton loss/C,
    recombination-only a and H- lifetime. Time in Myr."""
    T, x, f = y[:3]
    h = 1-x-2*f
    attach = 1.4e-18*T**.928*np.exp(-T/16200)
    ad = (4e-9*T**(-.17) if hot else 1.5e-9)*h
    mn = (5.7e-6*T**(-.5)+6.3e-8-9.2e-11*np.sqrt(T)+4.4e-13*T)*x
    z = 315614./T
    ar = 2.753e-14*z**1.5/(1+(z/2.740)**.407)**2.242*n*m.MYR
    b0 = attach*n*h*m.MYR
    ell = (power(T,n*h)-power(CMB,n*h))*m.MYR/m.CV_H
    return (ar+b0*mn/((ad+mn)*x), b0*ad/(ad+mn), ell,
            COMP*x/(1+m.HE_H+x)*(T-CMB), ar, 1/(n*(ad+mn)*m.MYR))


def flow(y, n, k, hot):
    T, x, f = y[:3]
    a, b, ell, c, _, _ = coeff(y, n, hot)
    return np.array([k*T-f*ell-c, -a*x*x, b*x, k*T, f*ell, c])


@dataclass
class Case:
    n: int
    r: float
    level: int

    def __post_init__(self):
        self.h = self.r+6
        self.rate = log(self.n/6)/self.r
        self.t100 = log(100/6)/self.rate
        self.tol = S['numerics']['rtol'][self.level]
        self.step = S['numerics']['max_step_myr'][self.level]

    def density(self, t):
        return 6*np.exp(self.rate*np.minimum(t,self.r))

    def solve(self, rhs, start, end, y, atol, event=None):
        ans = solve_ivp(rhs,(start,end),y,method='Radau',dense_output=True,
                        max_step=self.step,rtol=self.tol,atol=atol*self.tol/2e-8,
                        events=event)
        if not ans.success:
            raise RuntimeError(ans.message)
        return ans

    def coupled(self, pair, tangent=False):
        y = np.array([180.,2e-4*pair[0],2e-6*pair[1],0.,0.,0.])
        atol = ATOL
        if tangent:
            y = np.r_[y,0,y[1],0,0,0,y[2]]
            atol = np.r_[ATOL, ATOL[:3], ATOL[:3]]
        chunks, switches = [], []
        start, hot = 0., False
        for end, k in [(self.r, self.rate*2/3), (self.h, 0.)]:
            while start < end:
                def rhs(t, state):
                    n = self.density(t)
                    v = flow(state, n, k, hot)
                    if not tangent:
                        return v
                    # Directional derivative along each evolving sensitivity column.
                    ds = [flow(state[:3]+1e-20j*s,n,k,hot)[:3].imag/1e-20
                          for s in state[6:].reshape(2,3)]
                    return np.concatenate([v,*ds])

                def switch(t, state):
                    return state[0]-300
                switch.direction = -1 if hot else 1
                switch.terminal = True
                ans = self.solve(rhs,start,end,y,atol,switch)
                chunks.append((ans.sol,k,hot))
                assert ans.t[-1] > start
                start, y = ans.t[-1], ans.y[:,-1].copy()
                if ans.status == 1:
                    switches.append(start)
                    before, after = [flow(y,self.density(start),k,b)[:3]
                                     for b in (hot,not hot)]
                    assert before[0]*after[0]>0 and len(switches)<12
                    if tangent:
                        for s in y[6:].reshape(2,3):
                            s += (after-before)*s[0]/before[0]
                    hot = not hot
        return chunks, switches

    def forecast(self, chunks):
        # Integrate (1),(5) as a linear-in-seed basis [T_at_zero_seed,x,F,P].
        # T=T_at_zero_seed-P*f0, w*P=K. No destruction in the primary block.
        rows = list(product(('effective','literal'),X))
        x0 = np.array([2e-4*x for _,x in rows])
        y = np.column_stack((np.full(6,180.),x0,np.zeros((6,2)))).ravel()
        output = []
        for ref,k,hot in chunks:
            def rhs(t,state):
                a,b,ell,c,ar,_ = coeff(ref(t),self.density(t),hot)
                T,x,f,p = state.reshape(-1,4).T
                return np.column_stack((k*T-f*ell-c,-np.repeat([a,ar],3)*x*x,
                                        b*x,k*p+ell)).ravel()
            ans = self.solve(rhs,ref.ts[0],ref.ts[-1],y,
                             np.tile([1e-8,1e-13,1e-13,1e-4],6))
            output.append((ans.sol,k,hot))
            y = ans.y[:,-1]
        return output, rows

def project(z, basis):
    if basis is None:
        return z[:3]
    i,f0 = basis
    T,x,f,p = z[4*i:4*i+4]
    return np.array([T-p*f0,x,f])


def roots(q, limit):
    """All unit-step cubic roots on [0,limit], splitting at interior extrema."""
    a,b,c,d = q
    if abs(a)>abs(b)+abs(c)+abs(d):
        return []
    edges = [0.,limit]
    if d:
        disc = c*c-3*b*d
        if disc>=0:
            z = -c-np.copysign(np.sqrt(disc),c)
            if z:
                edges += [v for v in (z/(3*d),b/z) if 0<v<limit]
    elif c and 0 < -b/(2*c) < limit:
        edges.append(-b/(2*c))
    def fun(t):
        return a+t*(b+t*(c+t*d))
    edges.sort()
    out = [t for t in edges if fun(t)==0]
    for l,r in zip(edges,edges[1:]):
        if fun(l)*fun(r)<0:
            out.append(brentq(fun,l,r,xtol=1e-14))
    return sorted(out)


def at(chunks,t):
    for sol,_,_ in chunks:
        if t<=sol.ts[-1]+1e-13:
            return sol(t)
    raise ValueError(t)


def inspect(case,chunks,basis=None):
    """Exhaust cuts and validity limits on the actual dense polynomials."""
    events = [(case.t100,'n')]
    stop = case.h
    def state(t):
        y = project(at(chunks,t),basis).copy()
        if basis:
            y[2] += basis[1]
        return y

    for sol,_,_ in chunks:
        for p,t1 in zip(sol.interpolants,sol.ts[1:]):
            # Radau may truncate its last interpolant at the rate switch.
            end = (t1-p.t_old)/p.h
            T,x,f = project(np.column_stack([p.y_old,p.Q]),basis)
            if basis:
                f[0] += basis[1]
            for q,cut,name in [(T,500,'T'),(f,1e-4,'f'),(T,10,''),(T,4000,''),
                               (x,0,''),(f,0,''),(x,.02,''),(f,.02,''),
                               (x+2*f,1,'')]:
                if abs(q[0]-cut)>abs(q[1])+abs(q[2])+abs(q[3]):
                    continue
                for z in roots((q[0]-cut,*q[1:]),end):
                    t = p.t_old+z*p.h
                    if name:
                        events.append((t,name))
                    else:
                        stop = min(stop,t)
    points = [(0.,'start')]+sorted(e for e in events if e[0]<stop)+[(stop,'end')]
    spells, cuts = [], []
    for (l,name),(r,_) in zip(points,points[1:]):
        if r<=l:
            continue
        T,x,f = state((r+l)/2)
        if l>=case.t100 and T<=500 and f>=1e-4:
            if spells and spells[-1][1]==l:
                spells[-1][1] = r
            else:
                spells.append([l,r])
                cuts.append(name)
    tau = spells[0][0] if spells else None
    points_out = []
    for u in DEAD:
        t = case.r+u
        if t>stop or t==stop<case.h:
            points_out.append(None)
            continue
        T,x,f = state(t)
        row = [T,x,f]
        if basis:
            idx,f0 = basis
            Tzero,_,formed,P = at(chunks,t)[4*idx:4*idx+4]
            assert P>0
            row.extend([1e-4-formed,(Tzero-500)/P])
        points_out.append(row)
    return dict(tau=tau,spells=spells,cuts=cuts,stop=stop,states=points_out,
                roots=sorted(e for e in events if e[0]<=stop))


def tangent_check(case,chunks,row):
    t = row['tau']
    if t is None:
        return None
    cut = row['cuts'][0]
    if cut=='n':
        return [0.,0.]
    y = at(chunks,t)
    g = flow(y,case.density(t),case.rate*2/3 if t<case.r else 0.,y[0]>300)
    j = 0 if cut=='T' else 2
    assert abs(g[j])>1e-12 and abs(t-case.r)>EPS
    return -y[6:].reshape(2,3)[:,j]/g[j]


def quadrature(paths,extra):
    grid = np.unique(np.concatenate([extra]+[s.ts for path in paths for s,_,_ in path]))
    a,b = grid[:-1],grid[1:]
    nodes,weights = np.polynomial.legendre.leggauss(5)
    return ((a+b)[:,None]/2+(b-a)[:,None]*nodes/2).ravel(), ((b-a)[:,None]*weights/2).ravel()


def sample(path,t):
    y = np.empty((6,len(t)))
    hot = np.zeros(len(t),bool)
    k = np.zeros_like(t)
    for sol,comp,high in path:
        ix = (t>=sol.ts[0]) & (t<=sol.ts[-1])
        if ix.any():
            y[:,ix] = sol(t[ix])[:6]
            hot[ix], k[ix] = high, comp
    return y,hot,k


def thermal(case,path,t):
    y,hot,k = sample(path,t)
    n = case.density(t)
    vals = np.empty_like(y)
    for b in (False,True):
        ix = hot==b
        vals[:,ix] = coeff(y[:,ix],n[ix],b)
    return y,vals,k


def audit(case,path,row):
    assert row['stop']==case.h, 'coupled path outside domain, stop for review'
    t,wt = quadrature([path],[])
    y,(a,b,ell,c,ar,lifetime),k = thermal(case,path,t)
    T,x,f = y[:3]
    cp = k*T
    loss = f*ell
    frac = lifetime*np.maximum.reduce([k*1.5, a*x, b*x/f,abs(cp-loss-c)/T])
    heat = np.array([cp,loss,c])@wt
    end = at(path,case.h)
    scale = max(abs(end[0]-180),abs(heat[0]),abs(heat[1]+heat[2]),1)
    err = max(abs(end[0]-180-heat[0]+heat[1]+heat[2]),max(abs(end[3:6]-heat)))/scale
    assert err<=1e-6, err
    row.update(ledger_K=heat.tolist(),residual=err,max_ratio=frac.max(),
               lifetime_range=[min(lifetime),max(lifetime)])
    if case.r in (.8,3.2):
        equal = case.r+(3.2-case.r)*(1-6/case.n)/log(case.n/6)
        row['equal_U'] = at(path,equal)[:3].tolist()


def paired_heat(case,lo,hi):
    dates = case.r+np.array(DEAD)
    t,wt = quadrature([lo,hi],dates)
    l,vl,_ = thermal(case,lo,t)
    h,vh,_ = thermal(case,hi,t)
    w = (case.density(t)/6)**(-2/3)
    terms = np.array([vl[3]-vh[3],-(vl[2]+vh[2])*(h[2]-l[2])/2,
                      -(l[2]+h[2])*(vh[2]-vl[2])/2])*w*wt
    out = []
    for d in dates:
        vals = terms[:,t<d].sum(axis=1)
        delta = (at(hi,d)[0]-at(lo,d)[0])*(case.n/6)**(-2/3)
        err = abs(delta-sum(vals))/max(1,abs(delta),max(abs(vals)))
        assert err<=1e-6, (vals,delta,err)
        out.append([*vals,delta,err])
    return out


def contrasts():
    for j,axis in enumerate(AX):
        for fixed in (F,X)[j]:
            low,_,high = (X,F)[j]
            pair = lambda z: (fixed,z) if j else (z,fixed)
            yield axis+'/'+str(fixed),pair(low),pair(high)

def preflight():
    for name,c,*_ in archive.registry(m.Config):
        if name not in ('baseline','fewer_electrons','short_residence','late_shock',
                        'strong_shock_domain_probe'):
            continue
        from dataclasses import replace
        out = m.evolve(replace(c,**archive.PRIMARY_NUMERICS))['summary']
        if name.startswith('strong'):
            assert not out['valid'] and out['reason']=='imposed_shock_exceeds_temperature_domain'
        else:
            want = 2.6613605001893026 if name=='fewer_electrons' else 2.089153247295179
            assert out['valid'] and abs(out['cold_cross_myr']-want)<1e-5
            assert out['cold_molecular']==(name!='late_shock')
        print(name,out['cold_cross_myr'],out['status'])
    for T in [180.,300.,300.01,500.,3000.]:
        y = np.array([T,.0002,.000002])
        for n in [6,120,360]:
            r = m.state_rates(m.Config(),*y,n,.6)
            v = flow(y,n,.4,T>300)
            np.testing.assert_allclose(v[[1,2,3,4,5]],np.array([
                r['dx_e_per_s'], r['dx_H2_per_s'],r['compress_erg_s_per_H']/m.CV_H,
                r['H2_net_erg_s_per_H']/m.CV_H,r['Compton_net_erg_s_per_H']/m.CV_H])*m.MYR,
                rtol=1e-11)
    for loss in (0,2):
        def form(s):
            return 2e-4 if loss else .0004/(1+s)
        def f(t,seed=.0001 if not loss else .00004):
            return seed*exp(-loss*t)+quad(lambda s: form(s)*exp(-loss*(t-s)),0,t)[0]
        exact = .0001-.00006*exp(-2) if loss else .0001+.0004*log(2)
        assert abs(f(1)-exact)<1e-10
        energy = quad(lambda t: 1e5*f(t),0,1)[0]
        rev = quad(lambda s: 1e5*form(s)*quad(lambda t: exp(-loss*(t-s)),s,1)[0],0,1)[0]
        seed = 2*(1-exp(-2)) if loss else 10
        assert abs(energy-seed-rev)<1e-7
        assert abs(energy-(10-3*(1-exp(-2)) if loss else 10+40*(2*log(2)-1)))<1e-7
        if not loss:
            def root(initial):
                return brentq(lambda t: quad(lambda s: 1e5*f(s,initial),0,t)[0]-energy,0,2)
            assert abs((root(.00010001)-root(.00009999))/2e-8*exact+1)<1e-7
    for W in (0,-1e5,1e5):
        ans = solve_ivp(lambda t,v: [-2*v[0],W*v[0],2*log(8)*v[2]/3],
                        (0,1),[.00004,0.,1.],method='Radau',rtol=1e-10,atol=1e-15)
        np.testing.assert_allclose(ans.y[:,-1],[.00004*exp(-2),W*.00002*(1-exp(-2)),4],
                                   rtol=1e-7)
    for n in (120,360):
        vals = []
        for r in (.8,3.2):
            case = Case(n,r,1)
            end = r+(3.2-r)*(1-6/n)/log(n/6)
            U = quad(case.density,0,end,points=[r])[0]
            vals.append([.0002/(1+.0002*10*U),2e-6+.0004*log(1+.0002*10*U)])
        np.testing.assert_allclose(*vals,rtol=1e-7)
    np.testing.assert_allclose(roots([-.08,.66,-1.5,1],1),[.2,.5,.8],atol=1e-12)
    print('Rate, limit, exposure and cubic checks passed')


def local_pairs():
    for j,axis in enumerate(AX):
        for off in OFF:
            pair = list(REF)
            pair[j] = exp(off)
            yield key((axis,off)),tuple(pair)


def manifest():
    return dict(files={p.name: sha(p) for p in map(Path,[__file__,SPEC,m.__file__,
                archive.__file__,Path(m.__file__).parents[1]/'m02'/'onezone.py'])},
                env=[platform.python_version(),np.__version__,scipy.__version__],
                grid=GRID,local=dict(local_pairs()),histories=HIST,
                contrasts=list(contrasts()),resolution=S['numerics'])


def reference(case):
    path,sw = case.coupled(REF,True)
    row = inspect(case,path)
    row['switches'] = sw
    audit(case,path,row)
    slopes = tangent_check(case,path,row)
    row['slopes'] = None if slopes is None else list(slopes)
    pred,rows = case.forecast(path)
    forecast = {}
    for name in ('effective','literal'):
        forecast[name] = {key((x,f)):inspect(case,pred,(rows.index((name,x)),f*2e-6))
                          for x,f in GRID}
    replay = forecast['effective'][key(REF)]
    assert replay['cuts']==row['cuts']
    np.testing.assert_allclose(replay['spells'],row['spells'],atol=1e-5,rtol=0)
    peak = np.zeros(3)
    for (a,_,hot),(b,_,_) in zip(path,pred):
        t = np.union1d(a.ts,b.ts)
        z = a(t)[:3]
        comp = project(b(t),(rows.index(('effective',1)),2e-6))
        comp[2] += 2e-6
        peak = np.maximum(peak,(abs(z-comp)/np.maximum(abs(z)*1e-7,
                          np.array([1e-5,1e-10,1e-10])[:,None])).max(axis=1))
    assert max(peak)<=1,peak
    row['replay_max_fraction_of_tolerance'] = peak.tolist()
    return dict(reference=row,**forecast)

# Envelopes use all roots in both resolutions, with conservative binary choices
# in a disputed interval. No estimate of a missing tail by extrapolation.
def labels(row,t,endpoint):
    if endpoint=='entry' and row['tau'] is not None and row['tau']<=t:
        return 1
    if t>row['stop']:
        return None
    if endpoint=='entry':
        return 0
    dwell = .25 if endpoint=='persist' else 0
    return int(any(l+dwell<=t<=r for l,r in row['spells']))


def compatible(pair):
    a,b = pair
    if a['cuts']!=b['cuts'] or abs(a['stop']-b['stop'])>1e-5:
        return False
    return all(abs(i-j)<=1e-5 for u,v in zip(a['spells'],b['spells']) for i,j in zip(u,v))


def bounds(rows, r, endpoint='entry', law='uniform'):
    edges = {r,r+6}
    for pair in rows:
        for row in pair:
            for x in [row['stop']]+[v for a,b in row['spells'] for v in (a,a+.25,b)]:
                edges.update(x+d for d in (-EPS,0,EPS) if r<x+d<r+6)
    def cdf(t):
        u = (t-r)/6
        return {'uniform':u,'early':u*(2-u),'late':u*u}[law]
    vals = np.zeros(13)
    edges = sorted(edges)
    for a,b in zip(edges,edges[1:]):
        t = (a+b)/2
        choices = []
        for pair in rows:
            opts = {labels(row,min(r+6,t+dt),endpoint) for row in pair for dt in (-EPS,0,EPS)}
            choices.append([0,1] if None in opts or not compatible(pair) else list(opts))
        terms = []
        for l,h,p,q in product(*choices):
            c,z = h-l,q-p
            terms.append([abs(c),abs(z-c),c,z,(abs(l-p)+abs(h-q))/2])
        terms = np.array(terms)
        miss = fake = reverse = unknown = 0
        if any(len(item)>1 for item in choices):
            unknown = 1
        else:
            miss,fake,reverse = (c!=0 and z==0),(c==0 and z!=0),(c*z<0)
        vals += (cdf(b)-cdf(a))*np.r_[terms.min(axis=0),terms.max(axis=0)[:4],
                                       miss,fake,reverse,unknown]
    # Independent first-entry integral using clipped event times.
    if endpoint=='entry':
        for i,j in [(0,2),(2,3)]:
            ends = [pair[1] for pair in rows[i:i+2]]
            if all(e['tau'] is not None or e['stop']==r+6 for e in ends):
                diff = np.subtract(*[cdf(max(r,e['tau'] if e['tau'] is not None else r+6))
                                     for e in ends])
                assert vals[j]-1e-10<=diff<=vals[j+5]+1e-10
    return vals


FIELDS = ['Mmin','Lmin','signed_min','pred_min','individual_min','Mmax','Lmax',
          'signed_max','pred_max','miss','spurious','reversed','unknown']


def score_tests():
    def fixture(start,stop=6):
        v = dict(tau=start,spells=[] if start is None else [[start,stop]],
                 cuts=[] if start is None else ['T'],stop=stop)
        return [v,v]
    a,b,c = map(fixture,[1,2,3])
    for forecast,want in [([c,b],2/6),([a,b],2/6),([b,a],0.)]:
        v = bounds([b,a]+forecast,0)
        assert v[1]-1e-12<=want<=v[6]+1e-12 and v[6]-v[1]<1e-7
    pulse = dict(spells=[[1,2],[3,6]],tau=1,stop=6)
    assert labels(pulse,1,'entry') and not labels(pulse,2.5,'occupy')
    assert labels(pulse,2.5,'entry') and not labels(pulse,3.1,'persist')
    assert labels(pulse,3.25,'persist')
    assert labels(fixture(None,3)[0],4,'entry') is None
    assert bounds([fixture(None),a,b,a],0)[0]>0.83
    assert bounds([a,b,a,b],3)[5]==0
    assert bounds([fixture(None,3),a,b,a],0)[-1]>.49


def derivatives(ref,checks):
    results = {}
    for j,axis in enumerate(AX):
        pairs = {d:[z[key((axis,d))] for z in checks] for d in OFF}
        allpairs = [ref,*pairs.values()]
        if not all(compatible(pair) and pair[0]['tau'] is not None for pair in allpairs):
            results[axis] = {'status':'unresolved'}
            continue
        signatures = {(q['cuts'][0],sum(s<q['tau'] for s in q['switches'])) for pair in allpairs for q in pair}
        if len(signatures)>1 or any(abs(t-q['tau'])<1e-5 for pair in allpairs for q in pair
                                    for t,name in q['roots'] if name!=q['cuts'][0]):
            results[axis] = {'status':'finite contrast only'}
            continue
        def enclosure(pair):
            t = [p['tau'] for p in pair]
            return np.array([min(t)-EPS,max(t)+EPS])
        slopes = [(enclosure(pairs[h])-enclosure(pairs[-h])[::-1])/(2*h) for h in (.02,.01)]
        theory = np.sort([p['slopes'][j] for p in ref])
        def magnitude(z):
            return np.array([0 if z[0]<=0<=z[1] else min(abs(z)),max(abs(z))])
        limit = np.maximum(.002,.05*magnitude(theory))
        error = np.maximum(*[magnitude(slopes[1]-a[::-1]) for a in (theory,slopes[0])])
        status = 'pass' if error[1]<=limit[0] else 'fail' if error[0]>limit[1] else 'unresolved'
        results[axis] = dict(status=status,tangent=theory.tolist(),error=error.tolist(),
                             limit=limit.tolist(),differences=[s.tolist() for s in slopes])
    return results


def decision(v):
    # History x fixed level x score column
    by = np.mean(v,axis=1)
    a = np.mean(by,axis=0)
    if a[5]<.01:
        return 'small average'
    if a[0]>=.01:
        if sum(by[:,5]>=.01)<2:
            return 'localized'
        if sum(by[:,0]>=.01)>=2:
            if a[6]<=min(.01,.75*a[0]):
                return 'predictive'
            if a[1]>.01 or a[1]>.75*a[5]:
                return 'transfer failed'
    return 'inconclusive'

def location(hist,level):
    return f'n{hist[0]}-r{hist[1]}-v{level}.json'


def generate(task):
    stage,hist,level,folder = task
    case = Case(*hist,level)
    if stage=='forecast':
        data = reference(case)
    else:
        work = [('grid',key(p),p) for p in GRID if p!=REF]
        work += [('local',name,p) for name,p in local_pairs()]
        data = dict(grid={},local={},heat={})
        paths = {}
        for group,tag,pair in work:
            path,sw = case.coupled(pair)
            row = inspect(case,path)
            audit(case,path,row)
            row['switches'] = sw
            data[group][tag] = row
            if group=='grid':
                paths[pair] = path
        for tag,l,h in contrasts():
            data['heat'][tag] = paired_heat(case,paths[l],paths[h])
    name = location(hist,level)
    dump(folder/name,data)
    print(stage,name,flush=True)


def read_block(root,stage,hist):
    return [json.loads((root/stage/location(hist,i)).read_text()) for i in range(2)]


def score(root):
    report = {'fields':FIELDS,'history':{},'axes':{}}
    for hist in HIST:
        refs = read_block(root,'forecast',hist)
        targets = read_block(root,'target',hist)
        theory = [z['reference'] for z in refs]
        local = derivatives(theory,[z['local'] for z in targets])
        data = {'derivatives':local,'scores':{}}
        for tag,lo,hi in contrasts():
            truth = [[z['grid'][key(cell)] for z in targets] for cell in (lo,hi)]
            assert all(compatible(pair) for pair in truth), 'check target convergence'
            entries = {}
            for name in ('effective','literal'):
                pred = [[z[name][key(cell)] for z in refs] for cell in (lo,hi)]
                for endpoint,law in product(('entry','occupy','persist'),('uniform','early','late')):
                    label = '/'.join((name,endpoint,law))
                    entries[label] = bounds(truth+pred,hist[1],endpoint,law).tolist()
            data['scores'][tag] = entries
        report['history'][key(hist)] = data
    for axis in AX:
        scores = {}
        for method in entries:
            vals = np.array([[row[method] for tag,row in h['scores'].items()
                              if tag.startswith(axis+'/')] for h in report['history'].values()])
            scores[method] = dict(mean=vals.mean(axis=(0,1)).tolist(),
                                  by_history=vals.mean(axis=1).tolist(),
                                  decision=decision(vals))
        report['axes'][axis] = scores
        print(axis,scores['effective/entry/uniform']['decision'],
              scores['effective/entry/uniform']['mean'])
    dump(root/'scores.json',report)


def checksums(folder):
    return {p.name:sha(p) for p in sorted(folder.glob('*.json'))}


def main():
    from concurrent.futures import ProcessPoolExecutor
    if not __debug__:
        raise RuntimeError('Assertions required')
    stage,folder = sys.argv[1:]
    root = Path(folder)
    if stage=='prepare':
        preflight()
        score_tests()
        root.mkdir()
        dump(root/'inputs.json',manifest())
        return
    assert json.loads((root/'inputs.json').read_text())==json.loads(json.dumps(manifest()))
    for name in ('forecast','target'):
        if stage==name:
            out = root/stage
            out.mkdir()
            tasks = [(stage,h,i,out) for h in HIST for i in range(2)]
            with ProcessPoolExecutor(max_workers=4) as pool:
                list(pool.map(generate,tasks))
            dump(root/(name+'.json'),checksums(out))
            return
        seal = json.loads((root/(name+'.json')).read_text())
        assert len(seal)==12 and seal==checksums(root/name)
    if stage!='score':
        raise ValueError(stage)
    score(root)


if __name__=='__main__':
    main()
