import sys, re, collections
d=sys.argv[1]; d2=sys.argv[2]
pat=re.compile(r'STG04MASK (\S+) t=(\S+) L=(\d+) edge=(\S+) dim=(\S+) n=(\d+) h=(\w+)')
def load(f):
    out=[]
    for line in open(f, errors='replace'):
        m=pat.search(line)
        if m: out.append(m.groups())
    return out
s1=load(d+'/seg1.err'); s2=load(d2+'/seg2.err')
T=[x[1] for x in s2 if x[0]=='field-start'][0]
def pick(s, kinds):
    return collections.Counter((x[0].replace('field-loop','field').replace('field-start','field'),)+x[2:] for x in s if x[1]==T and x[0] in kinds)
a=pick(s1,('flag','field-loop')); b=pick(s2,('flag','field-start'))
print('time', T)
for k in ('field','flag'):
    ak=collections.Counter({x:c for x,c in a.items() if x[0]==k}); bk=collections.Counter({x:c for x,c in b.items() if x[0]==k})
    print(k, 'unbroken', sum(ak.values()), 'restarted', sum(bk.values()), 'equal' if ak==bk else 'DIFFER',
          'flagged cells', sum(int(x[4])*c for x,c in ak.items()) if k=='flag' else '')
    if ak!=bk:
        print(' only unbroken', list((ak-bk).items())[:3]); print(' only restarted', list((bk-ak).items())[:3])
