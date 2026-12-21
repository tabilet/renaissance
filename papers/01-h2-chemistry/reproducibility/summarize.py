"""Post-score summaries and time-window figure. No new trajectory solves."""
import json
import sys
import csv
from pathlib import Path
import numpy as np
from primary import (X, F, AX, DEAD, GRID, HIST, REF, key, labels, checksums, read_block, contrasts)


root = Path(sys.argv[1])
for stage in ['forecast','target']:
    assert checksums(root/stage)==json.loads((root/(stage+'.json')).read_text())
report = json.loads((root/'scores.json').read_text())
rows, windows, cells = [], [], []
diag = {'paths':[], 'heat':[], 'joint':[], 'delay':[], 'boundaries':[], 'abstain':[]}
for hist in HIST:
    n,r = hist
    a,b = [read_block(root,stage,hist) for stage in ('forecast','target')]
    grids = [dict(t['grid'],**{key(REF):ref['reference']}) for ref,t in zip(a,b)]
    pred = a[1]['effective']
    high = grids[1]
    metrics = report['history'][key(hist)]
    for grid,extra in zip(grids,b):
        diag['paths'].extend([*grid.values(),*extra['local'].values()])
        diag['heat'].extend(q[-1] for vals in extra['heat'].values() for q in vals)
    for tag in high:
        row = high[tag]
        x,f = tag.split('/')
        p = pred[tag]
        cells.append([n,r,x,f,row['tau'],p['tau'],p['stop'],row['states'][-1][0],
                      row['states'][-1][1],row['states'][-1][2]])
        diag['abstain'].append([p['tau'] is None,p['stop']<r+6,
                                row['tau'] is None,len(row['spells'])>1])
    for i,t in enumerate(DEAD):
        for x in X:
            v = [high[key((x,f))]['states'][i] for f in F]
            actual = [int(T<=500 and z>=1e-4) for T,_,z in v]
            p = pred[key((x,1))]['states'][i]
            limit = max(0,*p[3:]) if p else None
            guess = [None if pred[key((x,f))]['states'][i] is None else
                     int(f*2e-6>=limit) for f in F]
            diag['boundaries'].append([n,r,t,x,limit,*actual,*guess])
    for axis in AX:
        d = metrics['derivatives'][axis]
        effects = []
        for tag,lo,hi in contrasts():
            if tag[0]!=axis:
                continue
            times = [group[key(cell)]['tau'] for group in (high,pred) for cell in (lo,hi)]
            dates = [6 if t is None else max(0,t-r) for t in times]
            effects.append([(dates[0]-dates[1])/6,(dates[2]-dates[3])/6])
            if None not in times[:2]:
                diag['delay'].append([axis,tag,n,r,times[0]-times[1]])
            windows.append([n,r,tag,*dates])
            vals = metrics['scores'][tag]['effective/entry/uniform']
            assert vals[2]-1e-10<=effects[-1][0]<=vals[7]+1e-10
        if axis=='f':
            diag['joint'].append(np.subtract(effects[-1],effects[0]))
        score = report['axes'][axis]['effective/entry/uniform']['by_history'][HIST.index(hist)]
        rows.append([n,r,axis,high[key(REF)]['tau'],*score[:2],d['status'],
                     d.get('tangent',[None])[-1],*[np.mean(z) for z in d.get('differences',[])]])
    print(n,r,'ref and local',[(v[2],*[round(z,7) if isinstance(z,float) else z for z in v[3:]]) for v in rows[-2:]])

for name,header,table in [
    ('derivatives','n,r,axis,tau,Mmin,Lmin,status,tangent_upper,fd02_center,fd01_center',rows),
    ('cells','n,r,x_factor,f_factor,tau,forecast_tau,forecast_valid_through,T_end,x_end,f_end',cells),
    ('windows','n,r,axis_fixed,coupled_low,coupled_high,predicted_low,predicted_high',windows),
    ('boundaries','n,r,hold,x_factor,predicted_min_seed,low,mid,high,p_low,p_mid,p_high',
     diag['boundaries'])]:
    with open(root/(name+'.csv'),'x',newline='') as fp:
        writer = csv.writer(fp,lineterminator='\n')
        writer.writerow(header.split(','))
        writer.writerows(table)
print('heat and coupled maxima',max(diag['heat']),*[max(row[k] for row in diag['paths'])
                                                   for k in ('residual','max_ratio')])
print('forecast no entry, stop, coupled no entry, reentry',np.sum(diag['abstain'],axis=0))
print('seed interaction',np.array(diag['joint']))
for axis in AX:
    print(axis,'delay range',np.array([q[-1] for q in diag['delay'] if q[0]==axis])[[0,-1]])
    print('min and max',min((v[-1],v) for v in diag['delay'] if v[0]==axis),
          max((v[-1],v) for v in diag['delay'] if v[0]==axis))
    for k,v in report['axes'][axis].items():
        if k.startswith('effective/entry') or k.endswith('uniform'):
            print(axis,k,np.round(v['mean'],8))

# A center slice on the other axis. Exact endpoints are retained in windows.csv.
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="560" viewBox="0 0 1080 560">',
       '<title>When does higher initial abundance alone allow cooling by a deadline?</title>',
       '<rect width="1080" height="560" fill="#fafaf7"/>',
       '<g font-family="DejaVu Sans,Arial,sans-serif" fill="#162536">']


def label(x,y,s,size=15,bold=400,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" text-anchor="{anchor}">{s}</text>')


def line(x,y,x2,y2,color,width):
    svg.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')


label(32,43,'When does starting chemistry change the cooling decision?',25,700)
label(32,77,'Hold times for which only the higher-abundance parcel has entered the cold state',16)
colors = ['#00726b','#c45117']
for i,s in enumerate(('Coupled','Forecast')):
    line(760+i*137,73,788+i*137,73,colors[i],7)
    label(796+i*137,78,s)
label(34,130,'n₁',16,700)
label(88,130,'Ramp',16,700)
for i,(n,r) in enumerate(HIST):
    y = 171+48*i
    label(34,y+4,n)
    label(93,y+4,r)
    line(30,y+24,1050,y+24,'#d2d8da',1)
for axis,start,width,span,title in [('f',183,381,1,'Initial H₂  ·  electrons fixed'),
                                    ('x',642,385,6,'Initial electrons  ·  H₂ fixed')]:
    label(start,130,title,18,700)
    ticks = 5 if axis=='f' else 6
    for j in range(ticks+1):
        u = start+width*j/ticks
        line(u,146,u,435,'#d2d8da',1)
        label(u,462,f'{span*j/ticks:g}',14,400,'middle')
    for i,(_,_,_,*dates) in enumerate(v for v in windows if v[2]==axis+'/1'):
        for k,col in enumerate(colors):
            b,a = dates[2*k:2*k+2]
            assert 0<=a<=b<=span
            y = 171+i*48+14*k-7
            if a==b:
                label(start+6,y+4,'∅',13)
            else:
                line(start+width*a/span,y,start+width*b/span,y,col,8)
    label(start+width/2,490,'Hold after compression (Myr)',15,600,'middle')
label(32,534,'n₁ in H nuclei per cm³   ·   Ramp in Myr   ·   ∅ = no interval   ·   Horizontal scales differ   ·   Full hold = 6 Myr',14)
svg.append('</g></svg>')
with open(root/'windows.svg','x') as fp:
    fp.write('\n'.join(svg)+'\n')
