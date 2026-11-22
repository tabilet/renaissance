"""Resolution sensitivity of selected disclosed development scenes only."""
import argparse
import json
from pathlib import Path

import numpy as np

from experiments.m10.detect import Config, detect
from experiments.m10.evaluate import _strict_dataset, score, truth_objects
from experiments.m10.scenes import DEVELOPMENT_SEEDS, create_scene


def run(config):
    results=[]
    for n in (32,40,48):
        for kind in ("nested","disconnected_crossing","density_peak"):
            data=create_scene(kind,DEVELOPMENT_SEEDS[kind],n=n)
            support=np.ones(data["density"].shape,dtype=bool)
            pred=detect(_strict_dataset(data),config)
            truth=truth_objects(data,support)
            scored=score(pred,truth,support)
            results.append({"n":n,"kind":kind,**scored})
    return {"scope":"post-freeze resolution diagnostic on disclosed scenes; no tuning",
            "comparisons":results}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    config=Config(**json.loads(a.freeze.read_text())["flow_config"])
    a.out.write_text(json.dumps(run(config),indent=2,allow_nan=False)+"\n")
