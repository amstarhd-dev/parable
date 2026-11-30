"""Describe the calibrated internal voltage/current sweeps and memory assays."""

import argparse
import json
from pathlib import Path

import numpy as np

from fit import phasor, read, score

def rms(a):
    return float(np.sqrt(np.mean(a*a)))

def stats(path):
    out={}
    lo,hi=[read(path/f'convergence-{fs}.csv.gz') for fs in (192000,384000)]
    f=np.isclose(lo['bin_hz'],lo['f0_hz'],rtol=1e-9)
    out['convergence_192_to_384']={n:score(phasor(hi[f],n),phasor(lo[f],n))
        for n in ('C4','C3','C2','tone_V','C1','jack_V')}
    a=read(path/'amplitude.csv.gz')
    q=a[(a['group']=='amplitude')&np.isclose(a['bin_hz'],a['f0_hz'],rtol=1e-9)]
    out['stage_range']={}
    for j in (4,3,2,1):
        out['stage_range'][j]=dict(min_collector=float(min(q[f'C{j}_min'])),
            max_collector=float(max(q[f'C{j}_max'])),max_reverse_transport_A=float(max(q[f'Q{j}_reverse_A_max'])))
    out['gain_examples']=[]
    for g in (.18,.55,.92):
        for a0 in (.00011,.013,.14,.41):
            row=q[np.isclose(q['sustain'],g)&np.isclose(q['input_peak_V'],a0)&(q['requested_hz']==967)][0]
            out['gain_examples'].append(dict(sustain=g,input_V=a0,hz=967,
                sequence_peak_V={n:float(abs(phasor(row,n))) for n in ('C4','C3','C2','tone_V','C1','jack_V')}))
    m=read(path/'memory.csv.gz')
    out['conditioning']=[]
    for drive in np.unique(m['sustain']):
        for color in np.unique(m['tone']):
            x=m[(m['sustain']==drive)&(m['tone']==color)]
            a,b=[x[x['conditioned']==k] for k in (0,1)]
            for name,start,stop in [('probe_onset',.133,.145),('probe_late',.22,.26),('released',.46,.59)]:
                w=(a['seconds']>=start)&(a['seconds']<stop)
                columns=('B4','B3','B2','B1','Q3_block_V','Q2_block_V','interstage2_cap_V','jack_V')
                out['conditioning'].append(dict(sustain=float(drive),tone=float(color),window=name,
                  rms_delta={n:rms(b[n][w]-a[n][w]) for n in columns},
                  raw_RMS_V=[rms(q['jack_V'][w]) for q in (a,b)]))
    m=read(path/'fault-time.csv.gz')
    out['fault_recovery']=[]
    for fault in (0,1):
        a,b=[m[(m['conditioned']==h)&(m['high_R15']==fault)] for h in (0,1)]
        for start in (.09,.16,.29,.40,.60):
            w=(a['seconds']>=start)&(a['seconds']<start+.02)
            x,y=[rms(z['jack_V'][w]) for z in (a,b)]
            out['fault_recovery'].append(dict(R15_ohm=2200000 if fault else 470000,
                start_s=start,probe_RMS_V=x,preceded_RMS_V=y,ratio=y/x))
    a=read(path/'sustain.csv.gz')
    out['sustain']=[]
    for g in np.unique(a['sustain']):
        for start in (.04,.14,.34,.64,1.14,1.54):
            w=(a['sustain']==g)&(a['seconds']>=start)&(a['seconds']<start+.08)
            out['sustain'].append(dict(sustain=float(g),start_s=start,
                input_RMS_V=rms(a['input_V'][w]),jack_RMS_V=rms(a['jack_V'][w])))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path)
    p.add_argument('result',type=Path)
    a=p.parse_args()
    a.result.write_text(json.dumps(stats(a.capture),indent=2)+'\n')
