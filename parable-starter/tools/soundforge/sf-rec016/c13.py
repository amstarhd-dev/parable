"""Recover C13 from the independent local voltage/current training observables."""
import argparse
import json
from pathlib import Path

import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('linear',type=Path)
a=p.parse_args()
r=np.genfromtxt(a.linear,names=True,delimiter=',',dtype=None,encoding='utf8')
r=r[(r['group']=='sustain')&(r['f0_hz']>45)]
def v(k):return r[k+'_re']+1j*r[k+'_im']
s=2j*r['rate_hz']*np.tan(np.pi*r['f0_hz']/r['rate_hz'])
cap=v('interstage2_cap_V')
current=(v('C3')-v('B2')-cap)/10000
fit=current/(s*cap)
print(json.dumps(dict(observations=len(r),median_F=float(np.median(fit.real)),
         max_abs_reactive_residual_F=float(max(abs(fit.imag)))),indent=2))
