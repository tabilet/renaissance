import pickle, numpy as np, collections
from experiments.s4 import scoring as sc
recs = pickle.load(open('/tmp/sheet/recs4.pkl','rb'))
g=collections.defaultdict(list)
for r in recs:
    if not len(r["keys"]): continue
    iou=np.asarray(r["cand_truth_iou"]).reshape(len(r["keys"]),-1)
    for k in range(len(r["keys"])):
        if iou.shape[1] and iou[k].max()>=sc.IOU_MIN: lab=r["truth_ids"][int(iou[k].argmax())]
        else: lab="false"
        g[(lab,r["axis_counts"][k])].append(r["velocity"][k])
for key in sorted(g):
    a=np.array(g[key]); print(key, len(a), "NaN flux", int(np.isnan(a[:,0]).sum()), "median", np.round(np.nanmedian(a,0),2))
