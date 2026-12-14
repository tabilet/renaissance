import numpy as np, sys
from experiments.m10 import scenes, evaluate as ev
from experiments.s4 import flow, masked as mk, methods as me
import experiments.s4.flow as fl
rows=[]
orig=mk.surface
def run(kind, seed):
    sc=scenes.create_scene(kind, seed); obs=ev._strict_dataset(sc)
    p,dx,t,v,rho,H,m=fl.read_scene(obs)
    det=flow.detect(obs)
    sup=np.ones_like(sc["density"],bool)
    truth=[o for o in ev.truth_objects(sc,sup) if o["id"]=="sheet"][0]
    best=max(det,key=lambda o:ev.iou(o["mask"],truth["mask"])) if det else None
    if best is None or ev.iou(best["mask"],truth["mask"])<.25: return (kind,seed,"none")
    cov=best.get("face_coverage_tracked")
    # why invalid: recompute points at epoch 0 for tangential faces
    hw=np.asarray(best["halfwidths"]); c=np.asarray(best["center"]); B=np.asarray(best["axes"])
    corners=[c+sa*hw[0]*B[:,0]+sb*hw[1]*B[:,1]+sz*hw[2]*B[:,2] for sa in(-1,1) for sb in(-1,1) for sz in(-1,1)]
    reach=np.max(np.abs(corners))
    msupp=m[0].mean()
    return (kind,seed,best["state"],np.round(hw,3).tolist(),round(float(reach),3),None if cov is None else np.round(np.min(np.asarray(cov).reshape(len(cov),3,2),axis=(0,2)),3).tolist(), round(float(msupp),3), round(ev.iou(best["mask"],truth["mask"]),2))
for kind in ("sheet_only","nested"):
    for s in me.scene_seeds("tuning",0,8):
        if s[0]!=kind: continue
        print(run(*s)); sys.stdout.flush()
