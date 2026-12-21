"""Independent interval calculation using only validation outputs, no solver imports."""
from pathlib import Path
import csv
import json
import math
import sys
from statistics import mean

root = Path(sys.argv[1])
records = list(csv.DictReader((root/'entries.csv').open()))
score = json.loads((root/'scores.json').read_text())
spec = json.loads((root/'inputs.json').read_text())
assert len(records)==144
rows = {tuple(row[k] for k in ('n_end','ramp','shape','x_factor','f_factor')):row
        for row in records}
assert len(rows)==144
table = []
for n,r,shape in spec['histories']:
    history = f'{n}/{r}/{shape}'
    for tag,low,high in spec['contrasts']:
        pair = [rows[tuple(map(str,[n,r,shape,*chem]))] for chem in (low,high)]
        for method in ('one','two'):
            block = score['detail'][history][tag][method]
            def delay(row,field):
                return max(0.,float(row[field])-r) if row[field] else 6.
            # Exact length of the signed difference of two indicator intervals.
            for resolution in ('0','1'):
                a,b,c,d = [delay(z,k+resolution) for k in ('target',method) for z in pair]
                overlap = max(0,min(max(a,b),max(c,d))-max(min(a,b),min(c,d)))
                same = (a-b)*(c-d)>0
                miss = (abs(a-b)+abs(c-d)-(2*overlap if same else 0))/6
                stats = [abs(a-b)/6,miss,(a-b)/6,(c-d)/6]
                for j,value in enumerate(stats):
                    assert block[j]-1e-11<=value<=block[j+5]+1e-11, (history,tag,j)
            table.append([n,r,shape,tag,method,*stats,a,b,c,d])

with open(root/'intervals.csv','x') as out:
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow('n,ramp,shape,contrast,method,M,L,signed,predicted,truth_low,truth_high,pred_low,pred_high'.split(','))
    writer.writerows(table)

for axis in ('x','f'):
    for method in ('one','two'):
        group = [v for v in table if v[3][0]==axis and v[4]==method]
        assert len(group)==48
        print(axis,method,'M L signed forecast',*[mean(z[i] for z in group) for i in range(5,9)])
        print('worst L',max(group,key=lambda z:z[6]),'largest M',max(group,key=lambda z:z[5]))
        for shape in spec['shapes']:
            subset = [z for z in group if z[2]==shape]
            print(shape,*[mean(z[i] for z in subset) for i in (5,6,8)])
print('Compared signed clipped intervals with every resolution envelope.')

svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 810" width="1120" height="810">',
       '<title>Prospective test across sixteen imposed compression histories</title>',
       '<rect width="1120" height="810" fill="#fbfaf7"/>',
       '<g font-family="DejaVu Sans,Arial,sans-serif" fill="#1b2736">']


def label(x,y,txt,size=14,bold=400,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-weight="{bold}" text-anchor="{anchor}" font-size="{size}">{txt}</text>')


def line(x,y,u,v,color,width=1):
    svg.append(f'<line x1="{x}" x2="{u}" y1="{y}" y2="{v}" stroke="{color}" stroke-width="{width}"/>')


label(32,44,'Cooling decisions on new compression histories',27,700)
label(32,76,'Average share of uniform hold times affected by changing one initial fraction (%)',17)
label(32,110,'Final n',14,700)
label(107,110,'Ramp',14,700)
label(174,110,'Shape',14,700)
for i,(n,r,shape) in enumerate(spec['histories']):
    y = 143+i*34
    if not i%4:
        label(32,y+5,n,15,700)
        label(107,y+5,r,15,700)
        line(30,y-18,1088,y-18,'#9daeb4')
    label(174,y+5,shape)
for axis,start,title in [('x',290,'Electron change'),('f',732,'H₂ seed change')]:
    label(start,110,title,16,700)
    data = []
    for n,r,shape in spec['histories']:
        block = [z for z in table if z[:3]==[n,r,shape] and z[3][0]==axis and z[4]=='one']
        data.append([100*mean(z[j] for z in block) for j in (7,8)])
    peak = max(max(abs(x) for x in v) for v in data)
    step = 10**math.floor(math.log10(peak/4))
    limit = 4*step*math.ceil(peak/(4*step))
    assert min(min(z) for z in data)>=0
    for j in range(5):
        x = start+84*j
        line(x,125,x,672,'#d7dcdf')
        label(x,698,f'{j*limit/4:g}%',14,400,'middle')
    for i,(truth,pred) in enumerate(data):
        y = 143+i*34
        for pos,dy,color in [(truth,-5,'#007568'),(pred,5,'#bf4c12')]:
            line(start,y+dy,start+336*pos/limit,y+dy,color,7)
            if pos==0:
                svg.append(f'<circle cx="{start}" cy="{y+dy}" r="2.4" fill="{color}"/>')
line(32,735,70,735,'#007568',7)
label(81,740,'Coupled M12',15,600)
line(234,735,272,735,'#bf4c12',7)
label(284,740,'One update',15,600)
label(488,740,'Dots indicate zero. The two horizontal scales differ.',15)
label(32,781,'Density in H nuclei per cm³   ·   Ramp in Myr   ·   Six-Myr hold   ·   Three matched pairs per bar',14)
svg.append('</g></svg>')
with open(root/'validation.svg','x') as out:
    out.write('\n'.join(svg)+'\n')
