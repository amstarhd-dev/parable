"""Bounded rendering, reset, nonfinite input and overload checks for the reduction."""
import argparse
import json
from pathlib import Path

import numpy as np

from validate import candidate, FS


def work(host):
    t=np.arange(FS//5)/FS
    quiet=np.zeros_like(t)
    r=1.75*np.sin(2*np.pi*193*t)+.8*np.sin(2*np.pi*8917*t)
    x=np.where(t<.05,.5,np.where(t<.1,-2.,0))
    result={}
    for label,z in (("silence",quiet),("two_tone_overload",r),("DC_step",x)):
        y=candidate(host,z)
        bound=float(np.max(np.abs(y[:,:2])))
        if bound>8 or not np.logical_and(y[:,2]>=0,y[:,2]<=9).all():
            raise ValueError(f"Port bound failure: {label}")
        result[label]=dict(peak_port_v=bound,peak_detector_v=float(y[:,2].max()))
        if label=="silence" and bound!=0:
            raise ValueError("Reset silence changed")
    bad=r.copy()
    bad[400:403]=[np.nan,np.inf,-np.inf]
    zero=r.copy(); zero[400:403]=0
    for a,b in ((bad,zero),(r,np.clip(r,-2,2)),(r,r.copy())):
        if not np.array_equal(candidate(host,a),candidate(host,b)):
            raise ValueError("Invalid input containment or nondeterministic reset")
    result["sanitation_and_reset"]="pass"
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("build",type=Path)
    a=p.parse_args()
    print(json.dumps({f:work(a.build/f"host{f}") for f in (1,2,4)},indent=2))
