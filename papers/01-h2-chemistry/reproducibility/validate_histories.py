"""Prospective test of Paper I equation (19) on new imposed density histories."""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

import feedback as model
import primary as p

# Knots in (fractional ramp time, fractional log-density increment).
SHAPES = {
    'steady': [(0,0),(1,1)],
    'early': [(0,0),(.5,.8),(1,1)],
    'late': [(0,0),(.5,.2),(1,1)],
    'pause': [(0,0),(.3,.7),(.7,.7),(1,1)],
}
HIST = list(product([150,420],[1.4,4.7],SHAPES))
METHODS = ('one','two')


class Profile(p.Case):
    def __init__(self,hist,level):
        n,r,self.kind = hist
        super().__init__(n,r,level)
        knots = np.array(SHAPES[self.kind],float)
        self.time = np.r_[r*knots[:,0], self.h]
        self.delta = np.r_[knots[:,1],1.]*np.log(n/6)
        self.grad = np.diff(self.delta)/np.diff(self.time)
        j = np.searchsorted(self.delta,np.log(100/6))-1
        self.t100 = self.time[j]+(np.log(100/6)-self.delta[j])/self.grad[j]

    def density(self,t):
        return 6*np.exp(np.interp(t,self.time,self.delta))

    def coupled(self,pair):
        """Segment the M12 system at ramp knots and rate switches."""
        y = np.array([180.,2e-4*pair[0],2e-6*pair[1],0.,0.,0.])
        path, switches = [], []
        hot = False
        t = 0.
        for end,grad in zip(self.time[1:],self.grad):
            k = grad*2/3
            while t<end:
                def rhs(u,v):
                    return p.flow(v,self.density(u),k,hot)

                def switch(u,v):
                    return v[0]-300
                switch.direction = -1 if hot else 1
                switch.terminal = True
                sol = self.solve(rhs,t,end,y,p.ATOL,switch)
                assert sol.t[-1]>t
                path.append((sol.sol,k,hot))
                t,y = sol.t[-1],sol.y[:,-1].copy()
                if sol.status==1:
                    switches.append(t)
                    assert len(switches)<32
                    hot = not hot
        record = p.inspect(self,path)
        record['switches'] = switches
        p.audit(self,path,record)
        # Compare accepted states with the archived scalar rate implementation.
        for sol,k,high in path:
            for u in (sol.ts[0]+.37*(sol.ts[-1]-sol.ts[0]),
                      sol.ts[0]+.81*(sol.ts[-1]-sol.ts[0])):
                y = sol(u)[:3]
                n = self.density(u)
                vals = p.m.state_rates(p.m.Config(),*y,n,k*1.5)
                cp,ell,c = [vals[j]*p.m.MYR/p.m.CV_H for j in
                            ('compress_erg_s_per_H','H2_net_erg_s_per_H','Compton_net_erg_s_per_H')]
                np.testing.assert_allclose(p.flow(y,n,k,high),
                    [cp-ell-c,vals['dx_e_per_s']*p.m.MYR,vals['dx_H2_per_s']*p.m.MYR,cp,ell,c],
                    rtol=1e-9,atol=1e-14)
        return path,record


def tables(case,path):
    """Only the forcing segmentation changes from feedback.tables."""
    knots = set(case.time)
    for left,right,_,_ in model.segments(case,path):
        for t in (left,right):
            if min(abs(t-k) for k in knots)>1e-10:
                knots.add(t)
    mesh = np.unique(np.concatenate([sol.ts for sol,_,_ in path]))
    out = []
    edges = sorted(knots)
    for left,right in zip(edges,edges[1:]):
        mid = (left+right)/2
        k = case.grad[np.searchsorted(case.time,mid)-1]*2/3
        hot = p.at(path,mid)[0]>300
        points = np.r_[left,mesh[(mesh>left+1e-10)&(mesh<right-1e-10)],right]
        times = np.r_[np.linspace(points[:-1],points[1:],4+4*case.level,
                                  endpoint=False).T.ravel(),right]
        cf = model.coefficients(model.lagged(path,times),case.density(times),hot)
        out.append((left,right,k,hot,CubicSpline(times,cf.T)))
    return out


def fixtures():
    model.tests()
    assert not set((n,r) for n,r,_ in HIST).intersection(p.HIST)
    for h in HIST:
        c = Profile(h,0)
        assert np.all(c.grad>=0) and abs(c.density(c.t100)-100)<1e-10
        np.testing.assert_allclose(c.density(c.time),6*np.exp(c.delta))
        assert abs(np.diff(c.time)@c.grad-np.log(c.n/6))<1e-12
        assert abs(c.density(c.h)-c.n)<1e-10
    # Development history only. Compare the new segmentation with the original.
    old = p.Case(120,.8,0)
    new = Profile((120,.8,'steady'),0)
    a,_ = old.coupled(p.REF)
    b,rec = new.coupled(p.REF)
    assert abs(p.inspect(old,a)['tau']-rec['tau'])<1e-6
    for _ in range(3):
        pair = (.5,1)
        a = model.advance(old,pair,model.tables(old,a))
        b = model.advance(new,pair,tables(new,b))
        assert abs(p.inspect(old,a)['tau']-p.inspect(new,b)['tau'])<1e-6


def manifest():
    return dict(base='e2d67dacea9b9180cb0fe3a5f6f8bebf15791d03',
                implementation=p.sha(__file__),model=p.sha(model.__file__),
                inputs=p.manifest()['files'],env=p.manifest()['env'],
                shapes=SHAPES,histories=HIST,grid=p.GRID,reference=p.REF,
                primary='one',diagnostic='two',resolution=p.S['numerics'],
                contrasts=list(p.contrasts()),criteria=p.S['decision'])


def filename(h,j):
    return f'{h[2]}-{h[0]}-{h[1]}-v{j}.json'


def worker(job):
    stage,h,j,folder = job
    case = Profile(h,j)
    name = filename(h,j)
    if stage=='predict':
        ref,anchor = case.coupled(p.REF)
        result = dict(anchor=anchor,one={},two={})
        tab = tables(case,ref)
        for pair in p.GRID:
            prev = ref
            for method in ('thermal',*METHODS):
                path = model.advance(case,pair,tab if method=='thermal' else tables(case,prev))
                row = p.inspect(case,path)
                assert row['stop']==case.h, (name,pair,method,'domain exit')
                check = model.balance(case,prev,path)
                if pair==p.REF:
                    assert p.compatible((anchor,row))
                    t = np.unique(np.concatenate([s.ts for z in (ref,path) for s,_,_ in z]))
                    actual = model.lagged(ref,t)
                    scale = np.maximum(abs(actual)*1e-7,np.array([1e-5,1e-10,1e-10])[:,None])
                    assert np.max(abs(model.lagged(path,t)-actual)/scale)<=1
                if method in METHODS:
                    row['balance_errors'] = check['errors']
                    result[method][p.key(pair)] = row
                prev = path
    else:
        result = {p.key(pair):case.coupled(pair)[1] for pair in p.GRID if pair!=p.REF}
    p.dump(folder/name,result)
    print(stage,name,flush=True)


def score(root):
    detail,entries = {},[]
    for h in HIST:
        def read(stage):
            return [json.loads((root/stage/filename(h,j)).read_text()) for j in (0,1)]
        pred,target = read('predict'),read('target')
        for j in (0,1):
            target[j][p.key(p.REF)] = pred[j]['anchor']
        for pair in p.GRID:
            tag = p.key(pair)
            rows = [target]+[[u[m] for u in pred] for m in METHODS]
            record = [*h,*pair]
            for group in rows:
                a,b = [u[tag] for u in group]
                assert p.compatible((a,b)), (h,tag,'unresolved event')
                record.extend([a['tau'],b['tau']])
            entries.append(record)
        by = {}
        for tag,lo,hi in p.contrasts():
            truth = [[row[p.key(pair)] for row in target] for pair in (lo,hi)]
            by[tag] = {}
            for method in METHODS:
                guesses = [[row[method][p.key(pair)] for row in pred] for pair in (lo,hi)]
                by[tag][method] = p.bounds(truth+guesses,h[1]).tolist()
        detail[p.key(h)] = by
    out = {}
    for axis,method in product(p.AX,METHODS):
        scores = np.array([[d[method] for tag,d in v.items() if tag.startswith(axis+'/')]
                           for v in detail.values()])
        avg = scores.mean(axis=(0,1))
        assert scores.shape==(len(HIST),3,len(p.FIELDS))
        out[axis+'/'+method] = dict(mean=avg.tolist(),by_history=scores.mean(axis=1).tolist(),
                                    verdict=p.decision(scores) if method=='one' else 'diagnostic')
        print(axis,method,out[axis+'/'+method]['verdict'],avg[[0,1,3,5,6,8]])
    complete = [z for z in entries if z[3:5]!=[1,1] and None not in z]
    a = np.array([z[5:] for z in complete])
    diag = dict(finite=len(complete),expected=len(HIST)*8)
    if complete:
        for j in (0,1):
            t,one,two = a[:,j::2].T
            err1,err2 = abs(one-t),abs(two-t)
            diag[str(j)] = dict(mae=[err1.mean(),err2.mean()],maximum=[err1.max(),err2.max()],
                                smaller=int(sum(err2<err1)),max_change=max(abs(two-one)))
    print(diag)
    p.dump(root/'scores.json',dict(fields=p.FIELDS,detail=detail,summary=out,convergence=diag))
    with open(root/'entries.csv','x') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow('n_end,ramp,shape,x_factor,f_factor,target0,target1,one0,one1,two0,two1'.split(','))
        w.writerows(entries)


def main():
    if not __debug__:
        raise RuntimeError('assertions required')
    stage,output = sys.argv[1:]
    root = Path(output)
    spec = root/'inputs.json'
    if stage=='prepare':
        fixtures()
        root.mkdir()
        p.dump(spec,manifest())
        return
    assert json.loads(spec.read_text())==json.loads(json.dumps(manifest()))
    for name in ('predict','target'):
        folder = root/name
        index = root/(name+'.json')
        if stage==name:
            folder.mkdir()
            jobs = [(name,h,j,folder) for h in HIST for j in range(2)]
            with ProcessPoolExecutor(max_workers=4) as pool:
                list(pool.map(worker,jobs))
            p.dump(index,p.checksums(folder))
            return
        records = json.loads(index.read_text())
        assert len(records)==2*len(HIST) and records==p.checksums(folder)
    if stage!='score':
        raise ValueError(stage)
    score(root)


if __name__=='__main__':
    main()
