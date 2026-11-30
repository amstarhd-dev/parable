"""Aggregate the fixed gate receipts and preserve the measured rows."""
import argparse
import csv
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

def rows(p):
    with p.open(newline='') as f:
        return list(csv.DictReader(f))

def count(data, **fields):
    return sum(all(row[k]==value for k,value in fields.items()) for row in data)

def report(in_dir, data_dir, archive):
    gates=[]
    for build in ('plain','fma'):
        for reference in ('orig','approved'):
            for mode in (2,3):
                prefix=f'{build}-{reference}-{mode}'
                for gate,expected,fail_fields in (
                    ('tones',135,{'H1_pass':'0','strong_pass':'0'}),
                    ('windows',180,{'pass':'0'}),
                    ('alias',189,{'H1_pass':'0','relative':'0','new_absolute_miss':'1'}),
                    ('guards',45,{'pass':'0'}),
                ):
                    paths=sorted(in_dir.glob(f'{prefix}-{gate}*.csv'))
                    cases=[row for p in paths for row in rows(p)]
                    if len(cases)!=expected:
                        raise ValueError(f'Incomplete {prefix}-{gate}: {len(cases)}')
                    failures=sum(any(row[k]==v for k,v in fail_fields.items()) for row in cases)
                    gates.append(dict(build=build,reference=reference,mode=mode,gate=gate,cases=len(cases),
                                      failing_cases=failures,H1_misses=count(cases,H1_pass='0') if 'H1_pass' in fail_fields else 0,
                                      strong_misses=count(cases,strong_pass='0') if gate=='tones' else 0,
                                      alias_relative_misses=count(cases,relative='0') if gate=='alias' else 0,
                                      alias_absolute_misses=count(cases,absolute='0') if gate=='alias' else 0,
                                      alias_new_absolute_misses=count(cases,new_absolute_miss='1') if gate=='alias' else 0))
    for mode,model in ((2,'AA1_96'),(3,'split')):
        safe=rows(in_dir/f'san-orig-{mode}-guards.csv')
        if len(safe)!=45 or count(safe,**{'pass':'0'}):
            raise ValueError('Sanitizer receipt')
        gates.append(dict(build='san',reference='orig',mode=mode,gate='guards',cases=45,failing_cases=0))
        for suffix,build in (('','plain'),('-fma','fma')):
            for name,expected in (('coherent',180),('guitar',6)):
                table=rows(data_dir/f'{name}{suffix}.csv')
                for ref in ('SF009','REC016'):
                    selected=[r for r in table if r['reference']==ref and r['model']==model]
                    if len(selected)!=expected:
                        raise ValueError(f'Incomplete {build} {model} {name} {ref}')
                    gates.append(dict(build=build, reference=ref, mode=mode, gate=name, cases=expected,
                                      failing_cases=count(selected, **{'pass':'0'})))

    with (data_dir/'gates.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=gates[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(gates)
    isa=rows(data_dir/'isa-3.csv')
    if len(isa)!=9:
        raise ValueError('Split resource grid incomplete')
    (data_dir/'qualification.json').write_text(json.dumps(dict(
        mode='split',host_output_pass=not any(x['failing_cases'] for x in gates if x['mode']==3),
        peak_kernel_isa_steps=max(int(r['peak_kernel_isa_steps']) for r in isa),
    ), indent=2)+'\n')

    with ZipFile(archive,'w') as z:
        for path in sorted(in_dir.glob('*.csv')):
            info=ZipInfo('Parable-Big-Muff-REC017-Measurements-v1/'+path.name,(2026,11,30,0,0,0))
            info.compress_type=ZIP_DEFLATED
            z.writestr(info,path.read_bytes())
    with ZipFile(archive) as z:
        if z.testzip():
            raise ValueError('Measurement archive CRC')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('in_dir','data_dir','archive'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    report(a.in_dir,a.data_dir,a.archive)
