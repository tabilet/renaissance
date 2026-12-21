"""Thermal feedback on the original Paper I development grid only.

Run from the repository root with PYTHONPATH=. and assertions enabled.
The first phase reads no target trajectories. The second compares with
the already published grid. Never refit to its outcomes.
"""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.integrate import quad

import primary as p

NAMES = ('thermal', 'refresh1', 'refresh2')
AXES = ('x', 'f')


def lagged(path, t):
    """Continuous states in time order, including segment endpoints."""
    out = np.empty((3, len(t)))
    for sol, _, _ in path:
        take = (t >= sol.ts[0]) & (t <= sol.ts[-1])
        if take.any():
            out[:, take] = sol(t[take])[:3]
    if not (t.min() >= 0 and t.max() <= path[-1][0].ts[-1]):
        raise ValueError('outside lagged solution')
    return out


def coefficients(y, n, hot):
    a, b, ell, c, _, _ = p.coeff(y, n, hot)
    z = y.astype(complex)
    z[0] += 1e-20j
    slope = p.coeff(z, n, hot)[2].imag / 1e-20
    return np.stack((a, b, ell, c, slope, y[0]))


def rates(state, k, frozen):
    T, x, f = state[:3]
    a, b, ell, c, slope, Tlag = frozen
    return np.array([k*T - c - f*(ell + slope*(T-Tlag)), -a*x*x, b*x])


def segments(case, path):
    """Find switches on the previous approximation, never on a test target."""
    knots = [0., case.r, case.h]
    for sol, _, _ in path:
        for poly, end in zip(sol.interpolants, sol.ts[1:]):
            co = (poly.y_old[0]-300, *poly.Q[0])
            for z in p.roots(co, (end-poly.t_old)/poly.h):
                t = poly.t_old + z*poly.h
                if all(abs(t-s)>1e-10 for s in knots):
                    knots.append(t)
    knots.sort()
    for left, right in zip(knots, knots[1:]):
        mid = (left+right)/2
        yield left, right, case.rate*2/3 if mid<case.r else 0., p.at(path,mid)[0]>300


def tables(case, path):
    # Piecewise coefficients, with no interpolation through a jump.
    # Verify the resulting solve against unsplined rates in balance().
    mesh = np.unique(np.concatenate([s.ts for s, _, _ in path]))
    out = []
    for left, right, k, hot in segments(case, path):
        interior = mesh[(mesh>left+1e-10) & (mesh<right-1e-10)]
        points = np.r_[left, interior, right]
        t = np.r_[np.linspace(points[:-1], points[1:], 4+4*case.level,
                              endpoint=False).T.ravel(), right]
        cf = coefficients(lagged(path,t), case.density(t), hot)
        out.append((left,right,k,hot,CubicSpline(t,cf.T)))
    return out


def advance(case, pair, tab):
    """Each pass starts at the pair's own initial state."""
    path = []
    y = np.array([180.,2e-4*pair[0],2e-6*pair[1]])
    for left,right,k,hot,table in tab:
        def rhs(t, state):
            return rates(state,k,table(t))
        ans = case.solve(rhs,left,right,y,p.ATOL[:3])
        path.append((ans.sol,k,hot))
        y = ans.y[:,-1]
    return path


def balance(case, prev, path):
    # Five-point Gauss integration on the union mesh. Check weighted heat,
    # reciprocal electron abundance and formation without spline coefficients.
    t, wt = p.quadrature([prev,path],[])
    y = lagged(path,t)
    last = lagged(prev,t)
    T,x,f = y
    w = (case.density(t)/6)**(-2/3)
    cf = np.empty((6,len(t)))
    for hot in (False,True):
        take = (last[0]>300)==hot
        cf[:,take] = coefficients(last[:,take],case.density(t[take]),hot)
    a,b,ell,c,slope,Tlag = cf
    y0, y1 = p.at(path,0), p.at(path,case.h)
    heat = np.array([w*c,w*f*ell,w*f*slope*(T-Tlag)])@wt
    change = (case.n/6)**(-2/3)*y1[0] - y0[0]
    err = [abs(change+sum(heat))/max(1,abs(change),max(abs(heat))),
           abs(1/y1[1]-1/y0[1]-a@wt)*y1[1],
           abs(y1[2]-y0[2]-(b*x)@wt)/y1[2]]
    if max(err)>1e-6 or not np.isfinite(err).all():
        raise ValueError(('quadrature discrepancy',err))
    return dict(errors=err,damping_integral=(f*slope)@wt,
                slope_min=slope.min(), thermal_terms_K=heat.tolist(),
                largest_temperature_update_K=max(abs(T-Tlag)))


def generate(job):
    hist, level, folder = job
    case = p.Case(*hist,level)
    ref,_ = case.coupled(p.REF, True)
    base = p.inspect(case,ref)
    common = tables(case,ref)
    result = {name:{} for name in NAMES}
    for pair in p.GRID:
        prev = ref
        for i,name in enumerate(NAMES):
            path = advance(case,pair,common if not i else tables(case,prev))
            row = p.inspect(case,path)
            if row['stop']<case.h:
                raise RuntimeError(('unresolved domain exit',hist,level,pair,name))
            row['balance'] = balance(case,prev,path)
            if pair==p.REF:
                t = np.unique(np.concatenate([s.ts for z in (ref,path) for s,_,_ in z]))
                target = lagged(ref,t)
                scale = np.maximum(abs(target)*1e-7,np.array([1e-5,1e-10,1e-10])[:,None])
                assert np.max(abs(lagged(path,t)-target)/scale)<=1
                assert abs(row['tau']-base['tau'])<=1e-5
            result[name][p.key(pair)] = row
            prev = path
    file = p.location(hist,level)
    p.dump(folder/file,result)
    print(file,flush=True)


def tests():
    # At constant density the response to a step in f is exponential.
    # Also check the limits of zero slope and zero formation.
    case = p.Case(120,.8,1)
    for s in (0.,2400.):
        f = .0005
        frozen = (0.,0.,90000.,0.,s,650.)
        ans = case.solve(lambda t,y: rates(y,0.,frozen),0.,1.,
                         np.array([650.,.0002,f]),p.ATOL[:3])
        kernel = 1. if not s else -np.expm1(-f*s)/(f*s)
        np.testing.assert_allclose(ans.y[:,-1],[650.-f*90000*kernel,.0002,f],rtol=1e-9)
        assert abs(quad(lambda t: np.exp(-f*s*(1-t)),0,1)[0]-kernel)<1e-12
    for T in (120.,299.,500.,1800.,3700.):
        y = np.array([T,.0002,.000002])
        cf = coefficients(y,120.,T>300)
        d = np.array([T*1e-5,0,0])
        slope = (p.coeff(y+d,120.,T>300)[2]-p.coeff(y-d,120.,T>300)[2])/(2*d[0])
        np.testing.assert_allclose(cf[4],slope,rtol=1e-6)
        np.testing.assert_allclose(rates(y,.5,cf),p.flow(y,120.,.5,T>300)[:3])
    p.score_tests()
    print('Slope, equilibrium response, anchor and score checks passed',flush=True)


def predict(folder):
    tests()
    folder.mkdir()
    jobs = [(h,i,folder) for h in p.HIST for i in range(2)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(generate,jobs))
    p.dump(folder/'seal.json',dict(source=p.sha(__file__),inputs=p.manifest(),
                                  blocks=p.checksums(folder)))

def evaluate(base,folder):
    seal = json.loads((folder/'seal.json').read_text())
    assert seal['source']==p.sha(__file__)
    assert seal['inputs']==json.loads(json.dumps(p.manifest()))
    assert all(p.sha(folder/file)==digest for file,digest in seal['blocks'].items())
    assert len(seal['blocks'])==12
    assert json.loads((base/'inputs.json').read_text())==seal['inputs']
    for stage in ('forecast','target'):
        assert p.checksums(base/stage)==json.loads((base/(stage+'.json')).read_text())
    scores, cells = {}, []
    for hist in p.HIST:
        f = p.read_block(base,'forecast',hist)
        g = p.read_block(base,'target',hist)
        pred = [json.loads((folder/p.location(hist,i)).read_text()) for i in range(2)]
        for i in range(2):
            pred[i]['frozen'] = f[i]['effective']
            g[i]['grid'][p.key(p.REF)] = f[i]['reference']
        for method in ('frozen',*NAMES):
            dest = scores.setdefault(method,{})
            history = dest.setdefault(p.key(hist),{})
            for pair in p.GRID:
                tag = p.key(pair)
                rows = [z[method][tag] for z in pred]
                if method!='frozen':
                    assert p.compatible(rows)
                truth = g[1]['grid'][tag]
                cells.append([*hist,method,*pair,truth['tau'],rows[1]['tau'],rows[1]['stop'],
                              rows[0]['tau'],truth['states'][-1][0],
                              rows[1]['states'][-1][0] if rows[1]['states'][-1] else None])
            for tag,lo,hi in p.contrasts():
                truth = [[z['grid'][p.key(v)] for z in g] for v in (lo,hi)]
                forecast = [[z[method][p.key(v)] for z in pred] for v in (lo,hi)]
                history[tag] = p.bounds(truth+forecast,hist[1]).tolist()
    summary = {}
    for method,byhist in scores.items():
        summary[method] = {}
        for axis in AXES:
            vals = np.array([[v for tag,v in h.items() if tag.startswith(axis+'/')]
                             for h in byhist.values()])
            mean = vals.mean(axis=(0,1))
            by = vals.mean(axis=1)
            summary[method][axis] = dict(decision=p.decision(vals),mean=mean.tolist(),
                                         history=by.tolist())
            print(method,axis,p.decision(vals),mean[[0,1,3,6,8,-1]])
            if method=='frozen':
                old = json.loads((base/'scores.json').read_text())['axes'][axis]
                np.testing.assert_allclose(mean,old['effective/entry/uniform']['mean'],atol=1e-13)
    p.dump(folder/'comparison.json',dict(fields=p.FIELDS,details=scores,summary=summary))
    with open(folder/'cells.csv','x') as fp:
        writer = csv.writer(fp,lineterminator='\n')
        writer.writerow('n,r,method,x_factor,f_factor,coupled_tau,tau,stop,coarse_tau,coupled_final_K,final_K'.split(','))
        writer.writerows(cells)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    phase, base, output = sys.argv[1:]
    if phase=='predict':
        predict(Path(output))
    elif phase=='evaluate':
        evaluate(Path(base),Path(output))
    else:
        raise ValueError(phase)
