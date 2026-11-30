"""Summarize internal changes and memory in the frozen SF-010 laboratory."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np


def table(path):
    return np.genfromtxt(path, names=True, delimiter=',', encoding='utf8', dtype=None)


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def db(x):
    return 20*np.log10(max(x,1e-15))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('training',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    curves=table(a.training/'amplitude.csv')
    memory=table(a.training/'memory.csv')
    port=table(a.training/'port.csv')
    low=table(a.training/'linear.csv')
    if len(curves)!=456 or len(memory)!=9600 or len(port)!=3840 or len(low)!=450:
        raise ValueError('Incomplete frozen characterization')
    if sum(curves['faults'])+sum(low['faults'])!=0:
        raise ValueError('Virtual reference reported a numerical fault')
    a.out.mkdir(exist_ok=True)
    with (a.out/'memory-by-stage.csv').open('w') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(('drive','stage','window','unconditioned_RMS','conditioned_RMS','delta_RMS','RMS_delta_dB'))
        for d in np.unique(memory['drive']):
            r=memory[memory['drive']==d]
            a0=r[r['conditioned']==0];b=r[r['conditioned']==1]
            for stage in ('plus','clip','gap','c3','jack'):
                dc=a0[stage][0]
                for name,lo,hi in (('between',.063,.073),('onset',.073,.078),('sustain',.085,.104),('release',.108,.127)):
                    m=(a0['seconds']>=lo)&(a0['seconds']<hi)
                    x,y=a0[stage][m]-dc,b[stage][m]-dc
                    w.writerow((d,stage,name,rms(x),rms(y),rms(y-x),db(rms(y))-db(rms(x))))
    with (a.out/'harmonic-gain.csv').open('w') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(('drive','fault','volts','frequency','bin','clip_peak_V','jack_peak_V','gap_peak_V','clip_deg','jack_deg'))
        for r in curves:
            z=lambda name: complex(r[name+'_re'],r[name+'_im'])
            w.writerow((r['drive'],r['open_D2'],r['volts'],r['stimulus_hz'],r['bin_hz'],
                        abs(z('clip')),abs(z('jack')),abs(z('gap')),np.angle(z('clip'),deg=True),
                        np.angle(z('jack'),deg=True)))
    f=port[port['open_D2']!=0]
    n=port[port['open_D2']==0]
    out=dict(linear_rows=len(low),complex_harmonic_rows=len(curves),port_rows=len(port),
             memory_rows=len(memory),healthy_max_gap_V=float(np.max(abs(n['gap']))),
             open_max_gap_V=float(np.max(abs(f['gap']))),
             open_D2_max_abs_A=float(np.max(abs(f['diode2_A']))))
    (a.out/'training-summary.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    main()
