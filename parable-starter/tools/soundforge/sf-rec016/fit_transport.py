"""Reproduce the sparse bridge and compare linear transport before nonlinear tests."""
import csv
import sys

import numpy as np
from scipy.signal import remez

R=192000
def bridge():
    h=remez(17,[0,21600,74400,96000],[1,0],fs=R)
    h[::2]=0
    h[8]=.5
    return h

def blackman(factor):
    t=np.arange(-24*factor,24*factor+1)
    h=.8/factor*np.sinc(.8/factor*t)*np.blackman(len(t))
    return h/sum(h)

h=bridge()
print('bridge',' '.join(f'{v:.10f}' for v in h[1:8:2]),file=sys.stderr)
source=blackman(4)
first=blackman(2)
lifted=np.zeros(2*len(first)-1)
lifted[::2]=first
new=np.convolve(lifted,h)
writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow(('Hz','original_pair_dB','two_stage_pair_dB','difference_dB','bridge_dB'))
def db(c,f):
    return float(20*np.log10(max(1e-15,abs(c@np.exp(-2j*np.pi*f*np.arange(len(c))/R)))))
for f in (0,100,1000,5000,10000,16000,18000,19200,20000,21600,23033,24000,74400,80000,96000):
    a,b=2*db(source,f),2*db(new,f)
    writer.writerow((f,a,b,b-a,db(h,f)))
