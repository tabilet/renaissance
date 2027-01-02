import pickle, numpy as np, collections
from experiments.s4 import methods as me, holdout as ho, scoring as sc, pipeline as pl
fit = me.Fit.from_json(ho.FIT.read_text())
recs = pickle.load(open('/tmp/sheet/recs4.pkl','rb'))
B = int(round(fit.mean_selections["R4"]*len(recs)))
r4 = me.rung_scenes(recs, fit, "R4"); r5 = me.rung_scenes(recs, fit, "R5")
s4, s5 = sc.select(r4, B), sc.select(r5, B)
print("B", B, "R4", sc.bounds(r4, s4), "R5", sc.bounds(r5, s5), "cut4", s4.cutoff, "cut5", s5.cutoff)
# per-kind recovered via bounds on subsets
for kind in sorted(set(r["kind"] for r in recs)):
    idx=[i for i,r in enumerate(recs) if r["kind"]==kind]
    def kb(copies, s):
        return sc.bounds([copies[i] for i in idx], sc.Selection(s.budget, s.spend, s.cutoff, [s.fixed[i] for i in idx],[s.tied[i] for i in idx], 0))
    print(kind, kb(r4,s4), kb(r5,s5))
# sheet candidates
rows=[]
for i,r in enumerate(recs):
    if "sheet" not in r["truth_ids"]: continue
    j=r["truth_ids"].index("sheet")
    iou=np.asarray(r["cand_truth_iou"])[:,j] if len(r["keys"]) else np.zeros(0)
    if not len(iou) or iou.max()<sc.IOU_MIN:
        rows.append((r["kind"],r["seed"],"no sheet candidate")); continue
    k=int(iou.argmax())
    v=r["velocity"][k]
    rows.append((r["kind"],r["seed"],round(float(iou[k]),2), int(r["axis_counts"][k]),
                 round(float(r4[i].scores[k]),2), k in s4.fixed[i], round(float(r5[i].scores[k]),2), k in s5.fixed[i],
                 np.round(v,2).tolist()))
c=collections.Counter()
for row in rows:
    if len(row)==3: c[(row[0],"none")]+=1; continue
    kind,_,_,_,_,in4,_,in5,v=row
    nan=np.isnan(v[0])
    c[(kind,"R4" if in4 else "-","R5" if in5 else "-","fluxNaN" if nan else "flux")]+=1
for k in sorted(c): print(k,c[k])
print("velocity mu,sd", fit.velocity_mu, fit.velocity_sd)
import statistics
for kind in ("sheet_only","nested"):
    fl=[row[8][0] for row in rows if len(row)>3 and row[0]==kind and not np.isnan(row[8][0])]
    co=[row[8][1] for row in rows if len(row)>3 and row[0]==kind and not np.isnan(row[8][1])]
    fs=[row[8][2] for row in rows if len(row)>3 and row[0]==kind and not np.isnan(row[8][2])]
    print(kind,"flux med",np.round(np.median(fl),2),"contr med",np.round(np.median(co),2),"fs med",np.round(np.median(fs),2), "n",len(fl))
# all eligible candidates (non-sheet truth matches and false) medians
allv=np.concatenate([r["velocity"] for r in recs if len(r["keys"])])
print("all cand medians", np.round(np.nanmedian(allv,axis=0),2))
pickle.dump(rows,open('/tmp/sheet/rows.pkl','wb'))
for row in rows:
    if len(row)>3 and row[5]!=row[7]: print(row)
print("--- selections by label")
def lab(r,k):
    iou=np.asarray(r["cand_truth_iou"]).reshape(len(r["keys"]),-1)
    return r["truth_ids"][int(iou[k].argmax())] if iou.shape[1] and iou[k].max()>=sc.IOU_MIN else "false"
for name,s in (("R4",s4),("R5",s5)):
    c=collections.Counter(lab(recs[i],k) for i in range(len(recs)) for k in s.fixed[i])
    print(name, dict(c), "tied", sum(map(len,s.tied)))
