"""Compare the first-pass response kernel with the saved coupled tangents.

No perturbed integrations. Only the six reference solutions are regenerated.
"""
import sys
from pathlib import Path
import numpy as np
from scipy.integrate import cumulative_simpson, simpson
import primary as p
from feedback import coefficients


def kernel(case, path, tau, count):
    # Initial log responses at fixed reference coefficients. Integrate each
    # smooth interval separately so that b can have a jump at 300 K.
    u = np.array([0., 2e-6])
    memory = 0.
    segments = []
    for sol, k, hot in path:
        if sol.ts[0] >= tau:
            break
        t = np.linspace(sol.ts[0],min(sol.ts[-1],tau),count+1)
        y = sol(t)[:3]
        n = case.density(t)
        _, b, L, _, s, _ = coefficients(y,n,hot)
        dx = y[1]**2 / 2e-4
        ux = u[0]+cumulative_simpson(b*dx,x=t,initial=0.)
        u[0] = ux[-1]
        depth = memory+cumulative_simpson(y[2]*s,x=t,initial=0.)
        memory = depth[-1]
        w = (n/6)**(-2/3)
        segments.append((t,depth,np.array([ux, np.full_like(t,u[1])])*L*w))
        speed = p.flow(y[:,-1],n[-1],k,hot)[0]
        w_end = w[-1]
    assert speed<0
    def slope(damped):
        v = sum(simpson(src*np.exp((d-memory)*damped),x=t) for t,d,src in segments)
        return (v/(speed*w_end)).tolist()
    return dict(unattenuated=slope(0),thermal=slope(1),depth=memory)


def main(base,output):
    out = {}
    for h in p.HIST:
        case = p.Case(*h,1)
        path,_ = case.coupled(p.REF,True)
        row = p.read_block(base,'forecast',h)[1]['reference']
        assert row['cuts']==['T']
        first = kernel(case,path,row['tau'],1024)
        fine = kernel(case,path,row['tau'],2048)
        for name in first:
            np.testing.assert_allclose(first[name],fine[name],rtol=1e-7,atol=1e-10)
        fine['coupled'] = row['slopes']
        out[p.key(h)] = fine
        print(h, fine)
    p.dump(output,out)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    main(*map(Path,sys.argv[1:]))
