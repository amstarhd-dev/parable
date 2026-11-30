"""Compile the immutable gates and retain all measured rows."""
import argparse
import csv
import json
from pathlib import Path


def rows(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))


def join(src,out,count):
    data=[row for p in src for row in rows(p)]
    if len(data)!=count or any(None in row or None in row.values() for row in data):
        raise ValueError('Incomplete '+out.name)
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader();w.writerows(data)
    return data


def qualify(raw,out):
    def bad(data,k,match='0'):return sum(r[k]==match for r in data)
    def worst(data,k):return max(abs(float(r[k])) for r in data)
    receipt={}
    gate=True
    for version in ('plain','fma'):
        t,w,a=[join([raw/f'{version}-{mode}-{i}.csv' for i in range(3)],out/f'{version}-{mode}.csv',n)
               for mode,n in (('tones',135),('windows',180),('alias',189))]
        join([raw/f'{version}-spice.csv'],out/f'{version}-spice.csv',2)
        checks={'tone_H1_misses':bad(t,'H1_pass'),'strong_misses':bad(t,'strong_pass'),
                'envelope_misses':bad(w,'pass'),'alias_H1_misses':bad(a,'H1_pass'),
                'new_absolute_misses':bad(a,'new_absolute_miss','1'),'relative_misses':bad(a,'relative')}
        gate&=not any(checks.values())
        receipt[version]=dict(**checks,inherited_alias_absolute_misses=bad(a,'ref_absolute'),
            absolute_misses=bad(a,'absolute'),
            H1_dB=worst([r for r in t if float(r['ref_H1_dBFS'])>=-70],'H1_dB'),
            H1_deg=worst([r for r in t if float(r['ref_H1_dBFS'])>=-70],'H1_deg'),
            strong_dB=worst(t,'strong_delta_dB'),
            strong_deg=worst(t,'strong_max_deg'),
            envelope_dB=worst([r for r in w if float(r['reference_dBFS'])>=-80],'delta_dB'),
            max_alias_dBFS=max(float(r['candidate_alias_dBFS']) for r in a))
    for v in ('plain','fma','san'):
        g=join([raw/f'{v}-guards.csv'],out/f'{v}-guards.csv',45)
        gate&=not(bad(g,'pass') or bad(g,'normal_clamps','0')!=45 or bad(g,'resets','0')!=45)
    d=[r for r in rows(out/'guitar.csv') if r['case'].startswith('fresh_') and r['model']=='revised']
    f=[r for r in rows(out/'fresh-coherent.csv') if r['model']=='revised']
    gate&=len(d)==2 and len(f)==180 and not (bad(d,'raw_pass') or bad(f,'pass'))
    (out/'qualification.json').write_text(json.dumps(dict(host_output_pass=bool(gate),checks=receipt,
        fresh_guitar_pairs=len(d),fresh_coherent_comparisons=len(f)),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('raw',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();qualify(a.raw,a.out)
