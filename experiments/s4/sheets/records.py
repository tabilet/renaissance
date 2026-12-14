import sys, json, time, pickle
import numpy as np
from experiments.s4 import methods as me, holdout as ho
fit = me.Fit.from_json(ho.FIT.read_text())
set_index, per_kind = int(sys.argv[1]), int(sys.argv[2])
out = sys.argv[3]
recs = []
t0 = time.time()
for kind, seed in me.scene_seeds("tuning", set_index, per_kind):
    recs.append(me.process(kind, seed, fit.standard))
    print(kind, seed, round(time.time()-t0, 1), flush=True)
pickle.dump(recs, open(out, "wb"))
