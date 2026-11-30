"""Collect every held-out case and fail closed before making a bench package."""
import argparse
import csv
import json
from pathlib import Path


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def count_pass(rows, fields):
    return sum(all(r[x] == '1' for x in fields) and
               all(r[x] == '0' for x in ('candidate_faults', 'reference_faults') if x in r)
               for r in rows)


def summary(raw, listening, data):
    spec = {'tones': (153, ('H1_pass', 'strong_pass')),
            'alias': (162, ('absolute_pass', 'relative_pass')),
            'attack': (36, ('pass',)), 'recovery': (6, ('pass',)), 'hard': (1, ('pass',))}
    results = {}
    for variant in ('a', 'b', 'fma', 'aa1', 'aa2'):
        results[variant] = verdicts = {}
        for kind, (expected, fields) in spec.items():
            sources = sorted(raw.glob(f'{variant}-{kind}*.csv'))
            if kind in ('hard', 'recovery') and variant.startswith('aa'):
                continue
            rows = [r for p in sources for r in read(p)]
            if variant.startswith('aa'):
                expected = {'tones': 12, 'alias': 18, 'attack': 4}[kind]
            if len(rows) != expected:
                raise ValueError(f'{variant} {kind}: {len(rows)} vs {expected}')
            with (data/f'{variant}-{kind}.csv').open('w', newline='') as f:
                writer = csv.DictWriter(f, rows[0], lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
            verdicts[kind] = {'passed': count_pass(rows, fields), 'total': expected}
    guard_fields = ('variant', 'drive', 'tone', 'level', 'pass')
    for name in ('guards', 'guards-san'):
        rows = read(raw/f'{name}.csv')
        if len(rows) != 90 or len([r for r in rows if r['variant'] == 'b' and r['pass'] == '1']) != 45:
            raise ValueError('Candidate guard failure')
        with (data/f'{name}.csv').open('w', newline='') as f:
            writer = csv.DictWriter(f, guard_fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    di = [next(csv.reader([(listening/f'item-{i}.csv').read_text()])) for i in range(6)]
    if not all(r[-2] == '1' for r in di):
        raise ValueError('Raw DI gate failed')
    result = dict(candidate='b', host_output_pass=all(x['passed'] == x['total'] for k in ('b', 'fma')
                  for x in results[k].values()), screens=results, raw_di_passed=len(di),
                  raw_di_worst_window_dB=max(float(r[-3]) for r in di),
                  guards_b=45, sanitized_guards_b=45)
    (data/'qualification.json').write_text(json.dumps(result, indent=2)+'\n')
    if not result['host_output_pass']:
        raise SystemExit('Candidate B did not qualify')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('raw', 'listening', 'data'):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    summary(a.raw, a.listening, a.data)
