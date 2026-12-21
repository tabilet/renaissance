"""Independent score, cadence and refinement checks. Standard library only."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean, median
from math import exp

base,fast = map(Path,sys.argv[1:3])
def read(folder,name):
    with (folder/name).open() as f:
        return list(csv.DictReader(f))


def table(file,header,records):
    with file.open('x') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(header.split(','))
        writer.writerows(records)


def output(folder):
    data = read(folder,'windows.csv')
    groups = {}
    for r in data:
        k = float(r['lambda'])
        hit = exp(-k*float(r['U_start']))-exp(-k*float(r['U_end']))
        assert abs(hit-float(r['hit']))<1e-12
        assert 0<=float(r['hit'])<=float(r['capped'])<=float(r['upper'])<=1+1e-13
        key = (r['profile'],r['history'] if r['profile']!='archive' else 'all',r['axis'],k)
        groups.setdefault(key,[]).append(r)
    means,cadence = [],[]
    for g,rows in groups.items():
        means.append([*g,len(rows),sum(int(r['censored'])>0 for r in rows),
                      *[mean(float(r[x]) for r in rows) for x in ('hit','one','L1','two','L2','upper')]])
        if g[3]==1:
            widths = [float(r['width_Myr']) for r in rows if int(r['censored'])==0 and float(r['width_Myr'])>0]
            if widths:
                cadence.append([*g[:3],len(widths),median(widths),
                                *[mean(min(1,v/d) for v in widths) for d in (1.1,.275)]])
    return means,cadence


diag = []
for z in [20,30]:
    a,b = [json.loads((fast/f).read_text())['cells'] for f in
           (f'wide-{z}-10-1.json',f'refine-{z}.json')]
    for k in a:
        for method in ('coupled','one','two'):
            r,s = a[k][method],b[k][method]
            assert (r['entry_myr'] is None)==(s['entry_myr'] is None)
            assert len(r['spells'])==len(s['spells'])
            dt = max([0.]+[abs(v-w) for u,t in zip(r['spells'],s['spells']) for v,w in zip(u,t)])
            assert dt<1e-5
            diag.append([z,k,method,s['minimum_dense_K'],s['at_n'],s['entry_n'],dt])
print('Largest refined event drift (Myr)',max(r[-1] for r in diag))
table(fast/'minima.csv','z,cell,method,min_dense_K,n_at_min,entry_density,drift',diag)
for folder in (base,fast):
    means,cadence = output(folder)
    table(folder/'by_speed.csv','profile,speed,axis,lambda,pairs,any_censored,hit,one,L1,two,L2,upper',means)
    table(folder/'cadence.csv','profile,speed,axis,closed_nonempty,median_Myr,phase_1.1,phase_0.275',cadence)
    for z in means:
        if z[3]==1:
            print(*z[:3],*[round(100*v,5) for v in z[6:]])
