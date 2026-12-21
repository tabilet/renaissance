"""Conditional interruption study. Run from the repository root with PYTHONPATH=."""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import exp, log, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.constants import G, m_p, parsec
from scipy.integrate import solve_ivp, quad
from scipy.interpolate import CubicSpline

import primary as p

HERE = Path(__file__).resolve().parent
D = json.loads((HERE/'residence/scenarios.json').read_text())
N, END = D['n_entry'], D['n_stop']
EXTENDED = len(sys.argv)>1 and sys.argv[1] in ('extend','rescore','refine')
if EXTENDED:
    END = 10000
    D['compression_per_freefall'] = [10]
FF = sqrt(3*pi/(32*G*m_p*(1+4*p.m.HE_H)*1e6))/p.m.MYR
H100 = 1e5/(1e6*parsec)*p.m.MYR
OM, OR = .1424, 4.18e-5
OL = .674**2-OM-OR
GRID = list(product(range(3),repeat=2))
METHODS = ('coupled','one','two')


def hz(z):
    return H100*np.sqrt(OM*(1+z)**3+OR*(1+z)**4+OL)


def rates(y,n,z,hot):
    # Change only the CMB subtraction and Compton coefficient in M12.
    T,x,f = y[:3]
    a,b,_,_,_,_ = p.coeff(y,n,hot)
    bath = p.m.TCMB0*(1+z)
    hi = n*(1-x-2*f)
    ell = (p.power(T,hi)-p.power(bath,hi))*p.m.MYR/p.m.CV_H
    cp = p.COMP*(bath/p.CMB)**4*x/(1+p.m.HE_H+x)*(T-bath)
    return a,b,ell,cp


def solve_block(task):
    profile,z0,alpha,level = task
    n0,T0,xs,fs = D['profiles'][profile]
    end = log(END/n0)
    dense = log(N/n0)
    def clock(u):
        return (2*FF/(alpha*sqrt(n0)))*(-np.expm1(-.5*u))
    zsol = solve_ivp(lambda t,z: -(1+z)*hz(z),(0,clock(end)),[z0],
                     rtol=1e-12,atol=1e-13,dense_output=True,method='DOP853')
    assert zsol.success
    mesh = np.linspace(0,end,1501)
    z = CubicSpline(mesh,zsol.sol(clock(mesh))[0])
    assert z(end)>3 and abs(quad(lambda v:1/((1+v)*hz(v)),z(end),z0)[0]-clock(end))<1e-7
    step = (.08,.04,.008)[level]
    tol = (2e-9,2e-10,2e-11)[level]

    def solve(pair,prev=None):
        # u = ln(n/n0). The coupled solution uses live coefficients. Each
        # forecast tabulates the preceding path only, as in feedback.py.
        y = np.array([T0,xs[pair[0]],fs[pair[1]]])
        hot = T0>300
        t = 0.
        path = []
        cuts = [dense,end]
        jumps = []
        limits = [0,end]
        if prev:
            limits = sorted(set(limits+prev[1]))
        for right in limits[1:]:
            if prev:
                tgrid = np.linspace(t,right,max(9,1+int(np.ceil((right-t)*[160,320,1280][level]))))
                old = prev[0](tgrid)
                n = n0*np.exp(tgrid)
                a,b,ell,cp = rates(old,n,z(tgrid),prev[0]((t+right)/2)[0]>300)
                slope = p.power(old[0]+1e-20j,n*(1-old[1]-2*old[2])).imag/1e-20*p.m.MYR/p.m.CV_H
                tab = CubicSpline(tgrid,np.array([a,b,ell,cp,slope,old[0]]).T)
            while t<right:
                def rhs(u,v):
                    T,x,f = v
                    n = n0*exp(u)
                    dt = FF/(alpha*sqrt(n))
                    if prev:
                        a,b,ell,cp,s,lag = tab(u)
                        ell += s*(T-lag)
                    else:
                        a,b,ell,cp = rates(v,n,z(u),hot)
                    return [2*T/3-dt*(f*ell+cp),-dt*a*x*x,dt*b*x]

                def switch(u,v):
                    return v[0]-300
                switch.terminal = not prev
                switch.direction = 0 if prev else (-1 if hot else 1)
                sol = solve_ivp(rhs,(t,right),y,method='DOP853',dense_output=True,
                                rtol=tol,atol=tol*np.array([.1,1e-6,1e-7]),max_step=step,
                                events=(switch,lambda u,v:v[0]-500,lambda u,v:v[2]-1e-4))
                assert sol.success and sol.t[-1]>t
                path.append(sol.sol)
                t,y = sol.t[-1],sol.y[:,-1]
                jumps.extend(sol.t_events[0])
                for vs in sol.t_events[1:]:
                    cuts.extend(vs)
                if sol.status==1:
                    hot = not hot
                assert len(jumps)<20

        def value(u):
            v = np.atleast_1d(u)
            result = np.full((3,len(v)),np.nan)
            for seg in path:
                mask = (v>=seg.ts[0]) & (v<=seg.ts[-1])
                if mask.any():
                    result[:,mask] = seg(v[mask])
            assert np.isfinite(result).all()
            return result if np.ndim(u) else result[:,0]

        T,x,f = value(mesh)
        assert min(T)>10 and max(T)<4000 and min(x)>0 and max(x)<=.02 and min(f)>0 and max(f)<=.02
        assert min(1-x-2*f)>0
        # Independent weighted heat integral. Evaluate the unsplined rates.
        edges = np.unique(np.r_[np.concatenate([seg.ts for seg in path]),limits,jumps])
        a,b = edges[:-1],edges[1:]
        points,wt = np.polynomial.legendre.leggauss(6)
        u = ((a+b)[:,None]/2+(b-a)[:,None]*points/2).ravel()
        v = value(u)
        lag = prev[0](u) if prev else v
        n = n0*np.exp(u)
        _,_,ell,cp = rates(lag,n,z(u),False)  # branching does not enter these two powers
        if prev:
            slope = p.power(lag[0]+1e-20j,n*(1-lag[1]-2*lag[2])).imag/1e-20*p.m.MYR/p.m.CV_H
            ell += slope*(v[0]-lag[0])
        loss = np.exp(-2*u/3)*(ell*v[2]+cp)*FF/(alpha*np.sqrt(n))
        total = np.sum((b-a)[:,None]*wt/2*loss.reshape(-1,6))
        residual = abs(T0-exp(-2*end/3)*T[-1]-total)/T0
        assert residual<1e-6, residual

        edges = sorted(set(t for t in cuts if t>=dense))
        def eligible(u):
            T,x,f = value(u)
            return T<=500 and f>=1e-4
        windows = []
        for l,h in zip(edges,edges[1:]):
            if eligible((l+h)/2):
                if windows and windows[-1][1]==l:
                    windows[-1][1] = h
                else:
                    windows.append([l,h])
        entry = windows[0][0] if windows else None
        # A negative is defined only through END. Exposure clipped there.
        summary = dict(entry_myr=None if entry is None else clock(entry),
                       entry_n=None if entry is None else n0*exp(entry),
                       exposure=((end if entry is None else entry)-dense)/alpha,
                       spells=[[clock(l),clock(h)] for l,h in windows],
                       at_6=value(log(6/n0)).tolist(),at_100=value(dense).tolist(),
                       maximum_K=max(T),energy_error=residual)
        if level==2:
            scan = np.linspace(dense,end,30001)
            temp = value(scan)[0]
            j = np.argmin(temp)
            summary.update(minimum_dense_K=temp[j],at_n=n0*exp(scan[j]))
            assert (min(temp)<=500)==(entry is not None)
        return value,jumps,summary

    ref = solve((1,1))
    cells = {}
    for pair in GRID:
        prev = ref
        for stage in ('thermal','one','two'):
            prev = solve(pair,prev)
            if stage!='thermal':
                cells.setdefault(p.key(pair),{})[stage] = prev[2]
        truth = ref if pair==(1,1) else solve(pair)
        cells[p.key(pair)]['coupled'] = truth[2]
    return dict(profile=profile,start_z=z0,speed=alpha,level=level,
                dense_myr=clock(dense),dense_z=z(dense),end_myr=clock(end),end_z=z(end),
                cells=cells)

def run(root):
    root.mkdir()
    for z in (13,20,30):
        for T in (160,500,1200):
            y = np.array([T,2e-4,6e-7])
            a,b,ell,c = rates(y,150,z,T>300)
            orig = p.m.state_rates(p.m.Config(z=z),*y,150.,0.)
            np.testing.assert_allclose([-a*y[1]**2,b*y[1],ell*y[2],c],np.array([
                orig['dx_e_per_s'],orig['dx_H2_per_s'],orig['H2_net_erg_s_per_H']/p.m.CV_H,
                orig['Compton_net_erg_s_per_H']/p.m.CV_H])*p.m.MYR,rtol=1e-10)
    jobs = list(product(D['profiles'],D['z_start'],D['compression_per_freefall'],[0,1]))
    with ProcessPoolExecutor(max_workers=4) as pool:
        for job,result in zip(jobs,pool.map(solve_block,jobs)):
            name = '-'.join(map(str,job))+'.json'
            p.dump(root/name,result)
            print(name,flush=True)

def archived():
    """Restore the ramp before clipping to the start of the dense episode."""
    from validate_histories import Profile, HIST
    folder = Path(sys.argv[3]) if len(sys.argv)>3 else HERE/'validation'
    with open(folder/'entries.csv') as source:
        rows = list(csv.DictReader(source))
    assert len(rows)==144
    for h in HIST:
        c = Profile(h,1)
        def exposure(t):
            a = c.t100
            if t<=a:
                return 0.
            return quad(lambda s:sqrt(c.density(s))/FF,a,t,
                        points=[v for v in c.time if a<v<t],epsabs=1e-11)[0]
        cells = {}
        for row in rows:
            if (int(row['n_end']),float(row['ramp']),row['shape'])!=h:
                continue
            name = p.key((p.X.index(float(row['x_factor'])),p.F.index(float(row['f_factor']))))
            cells[name] = {}
            for label,k in zip(METHODS,['target1','one1','two1']):
                t = float(row[k])
                cells[name][label] = dict(entry_myr=t,exposure=exposure(t))
        assert len(cells)==9
        yield dict(profile='archive',start_z=20,speed='/'.join(map(str,h)),level=1,
                   dense_myr=c.t100,end_myr=c.h,cells=cells,stop=exposure(c.h))


def intervals(block):
    for j,axis in enumerate(['x','f']):
        for i in range(3):
            keys = [p.key((v,i) if j==0 else (i,v)) for v in (0,2)]
            pairs = [[block['cells'][name][m] for name in keys] for m in METHODS]
            coords = np.array([[z['exposure'] for z in pair] for pair in pairs])
            stop = block['stop']
            assert np.min(coords)>=-1e-12 and np.max(coords)<=stop+1e-10
            left,right = sorted(coords[0])
            physical = [z['entry_myr'] if z['entry_myr'] is not None else block['end_myr']
                        for z in pairs[0]]
            width = abs(physical[1]-physical[0])
            count = sum(z['entry_myr'] is None for z in pairs[0])
            for rate in D['exit_per_freefall']:
                # First-entry disagreement at an actual exit prior to the horizon.
                # End survivors and unresolved tails are separate observables.
                edges = sorted(set([0.,stop,*coords.ravel()]))
                values = np.zeros(5)
                for a,b in zip(edges,edges[1:]):
                    lo,hi = ((a+b)/2>=coords).astype(int).T
                    d = hi-lo
                    mass = exp(-rate*a)-exp(-rate*b)
                    values += mass*np.array([abs(d[0]),abs(d[1]),abs(d[2]),
                                             abs(d[1]-d[0]),abs(d[2]-d[0])])
                assert abs(values[0]-(exp(-rate*left)-exp(-rate*right)))<1e-10
                tail = exp(-rate*stop)
                yield [block['profile'],block['start_z'],block['speed'],axis,i,rate,
                       left,right,width,count,tail,*values,values[0]+(tail if count else 0.),
                       values[0]+(tail if count==1 else 0.)]


def score(root):
    import statistics as st
    def save(name,columns,rows):
        with open(root/name,'x') as fp:
            w = csv.writer(fp,lineterminator='\n')
            w.writerow(columns.split(','))
            w.writerows(rows)
    rows,grid,checks = [],[],[]
    for block in ([] if EXTENDED else archived()):
        rows.extend(intervals(block))
    for profile,z,speed in product(D['profiles'],D['z_start'],D['compression_per_freefall']):
        data = [json.loads((root/f'{profile}-{z}-{speed}-{j}.json').read_text()) for j in (0,1)]
        fine = data[1]
        for key,cell in fine['cells'].items():
            for method,v in cell.items():
                w = data[0]['cells'][key][method]
                assert len(w['spells'])==len(v['spells'])
                drift = max([0.]+[abs(a-b) for u,t in zip(w['spells'],v['spells']) for a,b in zip(u,t)])
                assert drift<=1e-5 and v['energy_error']<1e-6
                checks.append((drift,v['energy_error'],w['energy_error']))
                grid.append([profile,z,speed,key,method,fine['dense_myr'],fine['dense_z'],
                             fine['end_myr'],fine['end_z'],*v['at_6'],*v['at_100'],
                             v['entry_myr'],v['entry_n'],v['maximum_K'],drift])
        fine['stop'] = log(END/N)/speed
        rows.extend(intervals(fine))
    assert len(rows)==(6 if EXTENDED else 34)*6*3
    save('states.csv','profile,z,speed,cell,method,t100,z100,tend,zend,T6,x6,f6,T100,x100,f100,entry,n_entry,maxT,drift',grid)
    save('windows.csv','profile,z,history,axis,fixed_index,lambda,U_start,U_end,width_Myr,censored,tail,hit,one,two,L1,L2,upper,capped',rows)
    print('freefall at n=1',FF,'max errors',np.max(checks,axis=0))
    summary = []
    for profile,axis in product(list(D['profiles']) if EXTENDED else ['archive',*D['profiles']],['x','f']):
        for rate in D['exit_per_freefall']:
            take = [v for v in rows if v[0]==profile and v[3]==axis and v[5]==rate]
            mean = [st.mean(v[i] for v in take) for i in (8,10,11,12,13,14,15,16,17)]
            summary.append([profile,axis,rate,len(take),sum(v[9]>0 for v in take),
                            sum(v[8]>0 for v in take),*mean])
            if rate==1:
                print(profile,axis,np.round(mean,7))
    save('summary.csv','profile,axis,lambda,pairs,any_censored,nonzero,width_Myr,tail,hit,one,two,L1,L2,upper,capped',summary)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    action,output = sys.argv[1:3]
    if action=='refine':
        for z in D['z_start']:
            p.dump(Path(output)/f'refine-{z}.json',solve_block(('wide',z,10,2)))
    elif action in ('run','extend'):
        run(Path(output))
    elif action in ('score','rescore'):
        score(Path(output))
    else:
        raise ValueError(action)
