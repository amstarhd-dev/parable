"""Check the fixed host gates and archive the raw measurement rows."""
import argparse
import csv
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def rows(path):
    with path.open(newline='') as fp:
        return list(csv.DictReader(fp))


def qualify(raw, data, archive):
    alias=rows(raw/'alias.csv')
    recovery=rows(raw/'recovery.csv')
    sizes={name:len(rows(raw/(name+'.csv'))) for name in ('tones','im','recovery','nodes','alias','motion')}
    if sizes!={'tones':846,'im':1440,'recovery':108,'nodes':16800,'alias':126,'motion':4}:
        raise ValueError('Incomplete measurement record: '+str(sizes))
    totals={}
    for mode,leaky in (('healthy',0),('leaky',1)):
        cases=[r for r in alias if int(r['leaky'])==leaky]
        if len(cases)!=63:
            raise ValueError('Missing alias case')
        counts={key:sum(int(r[key]) for r in cases) for key in
                ('new_absolute_miss','absolute_miss','relative_frozen_miss','relative_higher_miss','converges')}
        if counts['new_absolute_miss'] or counts['relative_frozen_miss'] or counts['converges']!=63:
            raise ValueError('Frozen alias parity or diagnostic convergence')
        totals[mode]=counts
    deltas={}
    for ms in (20,80):
        r=[x for x in recovery if float(x['register'])==1 and int(x['gap_ms'])==ms]
        if len(r)!=2:
            raise ValueError('Missing recovery pair')
        weak,fast=[float(x['incremental_onset_vs_isolated_dB'])
                   for x in sorted(r,key=lambda x:int(x['leaky']))]
        deltas[ms]=fast-weak
        if deltas[ms]<3:
            raise ValueError('Weak-note onset does not separate the release modes')
    guards={}
    for build in ('plain','fma','sanitizer'):
        verdict=(data/f'guards-{build}.txt').read_text()
        match=re.fullmatch(r'(\d+) checks passed\n',verdict)
        if not match or int(match[1])!=1675936:
            raise ValueError('Incomplete host guard evidence')
        guards[build]=int(match[1])
    if len(rows(data/'guitar.csv'))!=8:
        raise ValueError('Missing DI comparisons')
    summary=dict(restricted_audition_ready=True, unrestricted_alias_pass=not any(
                     c['absolute_miss'] or c['relative_higher_miss'] for c in totals.values()),
                 measurement_rows=sizes,guards=guards,alias=totals,fault_probe_margin_dB=deltas)
    (data/'qualification.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    with ZipFile(archive,'w') as z:
        for f in sorted(raw.glob('*.csv')):
            entry=ZipInfo('Parable-Capricorn-Level-Loc-REC018-Measurements/'+f.name,(2026,11,30,0,0,0))
            entry.compress_type=ZIP_DEFLATED
            z.writestr(entry,f.read_bytes())
    with ZipFile(archive) as z:
        if z.testzip():
            raise ValueError('Measurement archive CRC')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('raw','data','archive'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    qualify(a.raw,a.data,a.archive)
