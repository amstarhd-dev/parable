"""Summarize memory, faults, and reference convergence without training on holdouts."""

import argparse
import json
from pathlib import Path

import numpy as np

from fit import complex_node, table


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def db(x):
    return float(20*np.log10(max(1e-20,x)))


def read_characterization(d):
    trace=table(d/'memory.csv')
    port=table(d/'port.csv')
    faults=table(d/'fault.csv')
    amp=table(d/'amplitude.csv')
    rates=[table(d/f'convergence-{rate}.csv') for rate in (192000,384000,768000)]
    summary={}
    summary['linear_centers']={'signal_reference_V':0.0,'opamp_bias_nominal_V':4.5,
                               'clip_and_jack_reference':'ground; stationary DC removed by coupling'}
    summary['convergence']=[]
    for a,b in zip(rates,rates[1:]):
        mask=np.isclose(a['bin_hz'],a['f0_hz'],rtol=1e-9) & np.isclose(b['bin_hz'],b['f0_hz'],rtol=1e-9)
        stage={}
        for node in ('conditioned_V','demand_V','opamp_V','clip_V','filter_V','jack_V'):
            z1,z2=[complex_node(x[mask],node) for x in (a,b)]
            ratios=z2/z1
            stage[node]=[float(np.max(abs(20*np.log10(abs(ratios))))),
                         float(np.max(abs(np.angle(ratios,deg=True))))]
        summary['convergence'].append(dict(low_hz=int(a['rate_hz'][0]),high_hz=int(b['rate_hz'][0]),
                                            max_H1_dB_deg=stage))
    result=[]
    for drive in np.unique(trace['distortion']):
        for color in np.unique(trace['filter']):
            q=trace[(trace['distortion']==drive)&(trace['filter']==color)]
            raw=q[q['conditioned']==0]; hot=q[q['conditioned']==1]
            for w,start,stop in [('gap',.13,.153),('onset',.153,.158),('sustain',.165,.24),
                                  ('poststep',.321,.347),('HF',.36,.38),('release',.38,.53)]:
                m=(raw['seconds']>=start)&(raw['seconds']<stop)
                out={}
                for node in ('demand_V','opamp_V','clip_V','filter_V','jack_V'):
                    x,y=raw[m][node],hot[m][node]
                    out[node]=[rms(x),rms(y),rms(x-y),db(rms(y))-db(rms(x))]
                out.update(drive=float(drive),filter=float(color),window=w)
                result.append(out)
    summary['conditioning']=result
    summary['port']={'max_abs_A':float(max(abs(port['diode_A']))),
                     'max_clip_V':float(max(abs(port['clip_V'])))}
    summary['amp_rail_max_record_fraction']=float(max(amp['rail_samples']/amp['samples']))
    summary['amp_slew_max_record_fraction']=float(max(amp['slew_samples']/amp['samples']))
    summary['faults']=[]
    for kind in np.unique(faults['fault']):
        q=faults[(faults['fault']==kind)&np.isclose(faults['bin_hz'],faults['f0_hz'],rtol=1e-9)]
        summary['faults'].append(dict(fault=str(kind), freq=q['f0_hz'].tolist(),
            demand=abs(complex_node(q,'demand_V')).tolist(),jack=abs(complex_node(q,'jack_V')).tolist(),
            dc_clip_V=q['clip_V_mean'].tolist(),peak_clip_V=q['clip_V_peak'].tolist()))
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path)
    p.add_argument('result',type=Path)
    a=p.parse_args()
    a.result.write_text(json.dumps(read_characterization(a.capture),indent=2)+'\n')
