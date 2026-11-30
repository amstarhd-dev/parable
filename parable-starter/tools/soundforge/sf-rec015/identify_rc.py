"""Cross-check input and feedback admittance from independent loaded training channels."""

import argparse
import json
from pathlib import Path

import numpy as np

from fit import analog, phasor, read


def identify(r):
    keep=(r['group']=='sustain')&(r['f0_hz']>45)
    data=r[keep]
    s=analog(data)
    v=lambda name:phasor(data,name)
    current=v('input_A')
    q=v('input_cap_V')
    out={'input':{'R_ohm':float(np.median(((v('input_V')-v('B4')-q)/current).real)),
                   'C_F':float(np.median((current/(s*q)).real))}}
    measured=[current,(v('sustain_wiper')-v('B3')-v('interstage3_cap_V'))/10000,
              (v('C3')-v('B2')-v('interstage2_cap_V'))/10000]
    for stage,src in zip((4,3,2),measured):
        b=v(f'B{stage}')
        c=v(f'C{stage}')
        base=v(f'Q{stage}_forward_A')/300+v(f'Q{stage}_reverse_A')/4
        diode=v(f'D{stage}_A') if stage!=4 else 0
        admittance=(src-b/(47000 if stage==4 else 100000)-base-diode)/(b-c)
        R=float(1/np.median(admittance.real))
        C=float(np.median((admittance.imag/s.imag)))
        error=admittance-(1/R+s*C)
        out[f'Q{stage}_base_feedback']=dict(R_ohm=R,C_F=C,
                        max_relative_admittance_error=float(max(abs(error/admittance))))
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('linear',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    a.output.write_text(json.dumps(identify(read(a.linear)),indent=2)+'\n')
