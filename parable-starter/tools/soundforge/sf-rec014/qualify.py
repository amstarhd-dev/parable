"""Join the held-out records and enforce separate behavioral and alias gates."""

import argparse
import csv
import json
from pathlib import Path


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def merge(inputs,target):
    data=[row for p in inputs for row in read(p)]
    if not data or any(None in row or None in row.values() for row in data):
        raise ValueError('Incomplete records for '+target.name)
    with target.open('w',newline='') as f:
        writer=csv.DictWriter(f,data[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    return data


def count(rows,key,value='0'):
    return sum(r[key]==value for r in rows)


def maxabs(rows,key):
    return max(abs(float(r[key])) for r in rows)


def screen(inp,out):
    results={}
    for variant in ('a','b','fma'):
        combined={mode:merge([inp/f'{variant}-{mode}-{p}.csv' for p in range(3)],out/f'{variant}-{mode}.csv')
                  for mode in ('alias','tones','transients')}
        results[variant]={}
        for reference in ('original','approved'):
            a,t,win=[[r for r in combined[k] if r['reference']==reference] for k in ('alias','tones','transients')]
            if (len(a),len(t),len(win))!=(189,135,168):
                raise ValueError('Wrong holdout count')
            tones=[r for r in t if float(r['H1_ref_dBFS'])>=-70]
            windows=[r for r in win if float(r['reference_dBFS'])>=-80]
            results[variant][reference]=dict(reference_absolute_alias_misses=count(a,'ref_absolute'),
                    absolute_alias_misses=count(a,'absolute'),new_absolute_misses=count(a,'new_absolute_miss','1'),
                    relative_misses=count(a,'relative'),alias_H1_misses=count(a,'H1_pass'),
                    nominal_H1_misses=count(t,'H1_pass'),strong_misses=count(t,'strong_pass'),
                    window_misses=count(win,'pass'),worst_H1_dB=maxabs(tones,'H1_dB'),
                    worst_H1_deg=maxabs(tones,'H1_deg'),strong_max_dB=maxabs(t,'strong_delta_dB'),
                    window_max_dB=maxabs(windows,'delta_dB'),maximum_alias_delta_dB=max(
                        float(r['candidate_alias_dBFS'])-max(-75.,float(r['ref_alias_dBFS'])) for r in a),
                    worst_alias_dBFS=max(float(r['candidate_alias_dBFS']) for r in a))
    for source in ('a-guards','b-guards','fma-guards','guards-san'):
        rows=merge([inp/f'{source}.csv'],out/f'{source}.csv')
        if len(rows)!=45 or count(rows,'pass') or count(rows,'clean_resets','0')!=45 or count(rows,'clean_clamps','0')!=45:
            raise ValueError('Guard gate failed')
    return results


def qualify(raw,guitar,out):
    rows=read(guitar)
    if len(rows)!=6 or count(rows,'raw_pass'):
        raise ValueError('DI gate failed')
    metrics=screen(raw,out)
    gate=('new_absolute_misses','relative_misses','alias_H1_misses','nominal_H1_misses','strong_misses','window_misses')
    passed=all(not v[k] for model in ('b','fma') for v in metrics[model].values() for k in gate)
    doc=dict(candidate='b',host_output_pass=passed,reference_results=metrics,held_out_DI=len(rows),
             DI_worst_original_dB=maxabs(rows,'raw_worst_original_dB'),DI_worst_approved_dB=maxabs(rows,'raw_worst_approved_dB'),
             guards_per_build=45,sanitized_guards=45)
    (out/'qualification.json').write_text(json.dumps(doc,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('raw','guitar','out'):p.add_argument(name,type=Path)
    a=p.parse_args()
    qualify(a.raw,a.guitar,a.out)
