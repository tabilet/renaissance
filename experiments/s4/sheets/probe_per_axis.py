import pickle, copy, numpy as np, collections
from experiments.s4 import methods as me, holdout as ho, scoring as sc
fit = me.Fit.from_json(ho.FIT.read_text())
recs = pickle.load(open('/tmp/sheet/recs4.pkl','rb'))
B = int(round(fit.mean_selections["R4"]*len(recs)))
def kinds(copies):
    s=sc.select(copies,B); out={}
    for kind in ("sheet_only","nested","knot","filament","disconnected_crossing"):
        idx=[i for i,r in enumerate(recs) if r["kind"]==kind]
        out[kind]=sc.bounds([copies[i] for i in idx], sc.Selection(s.budget,s.spend,s.cutoff,[s.fixed[i] for i in idx],[s.tied[i] for i in idx],0))[0]
    return sc.bounds(copies,s)[0], out
r4=me.rung_scenes(recs,fit,"R4"); print("R4",kinds(r4)); print("R5",kinds(me.rung_scenes(recs,fit,"R5")))
# probe: flux per compressed axis
alt=[]
for r in recs:
    r2=dict(r); v=np.array(r["velocity"],float).copy()
    if len(v): v[:,0]=v[:,0]/np.array(r["axis_counts"])
    r2["velocity"]=v; alt.append(r2)
allv=np.concatenate([r["velocity"] for r in alt if len(r["velocity"])])
f2=copy.copy(fit); mu=list(fit.velocity_mu); sd=list(fit.velocity_sd)
mu[0]=float(np.nanmean(allv[:,0])); sd[0]=float(np.nanstd(allv[:,0]))
f2.velocity_mu=mu; f2.velocity_sd=sd
x=[]
for r in alt:
    s,fl=me.score(r,f2,"R5"); x.append(me.scene_of(r,s,fl))
print("probe flux/axis",kinds(x))
