"""Record all case outcomes and independently gate processing/alias/DI."""

import argparse
import csv
import json
from pathlib import Path


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def join(inputs, destination, count):
    data=[row for p in inputs for row in read(p)]
    if len(data)!=count or any(None in row or None in row.values() for row in data):
        raise ValueError('Incomplete '+destination.name)
    with destination.open('w',newline='') as f:
        writer=csv.DictWriter(f,data[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    return data


def zeros(rows,key):
    return sum(r[key]=='0' for r in rows)


def extreme(rows,key):
    return max(abs(float(r[key])) for r in rows)


def screen(raw,out):
    receipt={}
    for v in ('a','b','fma'):
        r={}
        for mode,n in (('tones',135),('windows',180),('alias',189)):
            r[mode]=join([raw/f'{v}-{mode}-{i}.csv' for i in range(3)],out/f'{v}-{mode}.csv',n)
        t,w,a=[r[m] for m in ('tones','windows','alias')]
        meaningful=[x for x in t if float(x['ref_H1_dBFS'])>=-70]
        envelope=[x for x in w if float(x['reference_dBFS'])>=-80]
        receipt[v]=dict(H1_cases_missed=zeros(t,'H1_pass'),H1_worst_dB=extreme(meaningful,'H1_dB'),
                        H1_worst_deg=extreme(meaningful,'H1_deg'),strong_misses=zeros(t,'strong_pass'),
                        strong_max_dB=extreme(t,'strong_delta_dB'),strong_max_deg=extreme(t,'strong_max_deg'),
                        window_misses=zeros(w,'pass'),max_window_delta_dB=extreme(envelope,'delta_dB'),
                        inherited_absolute_misses=zeros(a,'ref_absolute'),absolute_misses=zeros(a,'absolute'),
                        relative_misses=zeros(a,'relative'),new_absolute_misses=sum(x['new_absolute_miss']=='1' for x in a),
                        alias_H1_misses=zeros(a,'H1_pass'),
                        worst_alias_dBFS=max(float(x['candidate_alias_dBFS']) for x in a),
                        max_alias_increase_dB=max(float(x['candidate_alias_dBFS'])-max(-75,float(x['ref_alias_dBFS'])) for x in a))
        join([raw/f'{v}-spice.csv'],out/f'{v}-spice.csv',2)
    for name in ('a-guards','b-guards','fma-guards','guards-san'):
        r=join([raw/f'{name}.csv'],out/f'{name}.csv',45)
        if zeros(r,'pass') or zeros(r,'normal_clamps')!=45 or zeros(r,'resets')!=45:
            raise ValueError('Safety gate failed')
    return receipt


def qualify(raw,key,out):
    listening=read(key)
    if len(listening)!=6:raise ValueError('Missing audition pairs')
    checks=screen(raw,out)
    expected=('H1_cases_missed','strong_misses','window_misses','relative_misses','new_absolute_misses','alias_H1_misses')
    passes=not zeros(listening,'raw_pass') and all(not checks[v][k] for v in ('b','fma') for k in expected)
    result=dict(candidate='b',host_output_pass=passes,control_guard_cases=45,sanitized_guard_cases=45,
                DI_pairs=6,DI_worst_window_dB=extreme(listening,'raw_window_worst_dB'),
                DI_worst_peak_residual_FS=extreme(listening,'peak_residual_FS'),
                DI_worst_relative_residual_dB=max(float(r['relative_residual_dB']) for r in listening),
                held_out=checks)
    (out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('raw','key','out'):p.add_argument(n,type=Path)
    a=p.parse_args()
    qualify(a.raw,a.key,a.out)
