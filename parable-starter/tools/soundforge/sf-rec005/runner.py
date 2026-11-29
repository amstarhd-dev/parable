"""Reuse PR98 flash/readback/CDC transport and add comparative reports."""
import hashlib
from pathlib import Path

from variant import one


def runner(prior):
    path = prior / 'run_klon.py'
    digest = '16a530c2ee757aac69d6df66d7c03eb28912a72b1311265b2d031ab741a62acc'
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Wrong PR98 runner')
    s = path.read_text().replace('import io\n','import csv\nimport io\n')
    s = one(s, 'Confirmed running Klon build and native Seed3 identity.',
            'Confirmed running comparison build and native Seed3 identity.')
    start, end = s.index('def diag('), s.index('def dfu_path(')
    s = s[:start] + CONTROLS + s[end:]
    s = one(s, """                if action == '1':
                    diag(port, nonce, log)
                monitor(port, nonce, log)""", """                shared.require(int(identity['null_samples']) == 18432,
                               'Target startup null was not completed')
                fast_ok = identity['null_mismatches'] == '0'
                print('Target startup null: {} samples, {} mismatches'.format(
                      identity['null_samples'], identity['null_mismatches']))
                if not fast_ok:
                    print('Optimized mode held. Baseline and attribution remain available.')
                if action == '1':
                    diag(port, nonce, log, out, fast_ok)
                monitor(port, nonce, log, out, fast_ok)""")
    return s.replace("klon_live.bin", "klon_compare.bin")


CONTROLS = '''ENGINES = ('bypass', 'baseline', 'optimized', 'profile')


def csv_row(out, name, record):
    path = out / name
    new = not path.exists()
    with path.open('a', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(record))
        if new:
            writer.writeheader()
        writer.writerow(record)


def diag(port, nonce, log, out, fast_ok):
    ids = list(range(36)) if fast_ok else list(range(18)) + list(range(27, 36))
    print('Running {} muted cases, about {} seconds. A row prints each 3 seconds.'.format(
          len(ids), 3 * len(ids)))
    port.send('DIAG ' + nonce + '\\n')
    deadline, rows, profiles, failure = time.monotonic() + 155, 0, 0, None
    while True:
        line = port.line(deadline)
        log.write(line)
        if not line.startswith(('KLON_ROW ', 'KLON_PROFILE ', 'KLON_END ')):
            continue
        fields = parse(line)
        if fields['nonce'] != nonce:
            continue
        if line.startswith('KLON_END '):
            if failure:
                raise failure
            shared.require(rows == len(ids) and fields['rows'] == str(rows) and
                           fields['fatal'] == '0' and profiles == 9,
                           'Incomplete or faulted comparison')
            return
        if line.startswith('KLON_PROFILE '):
            shared.require(rows and int(fields['index']) == ids[rows-1] and
                           ids[rows-1] == 27 + profiles and int(fields['sampled']) > 0,
                           'Unexpected attribution row')
            if not failure:
                shared.require(int(fields['sampled']) == 94, 'Wrong profile block count')
            csv_row(out, 'attribution.csv', {k:v for k,v in fields.items() if k != 'nonce'})
            profiles += 1
            continue
        if fields['mode'] != 'diag':
            continue
        expected = ids[rows] if rows < len(ids) else -1
        shared.require(int(fields['index']) == expected and expected >= 0 and
                       int(fields['engine']) == expected // 9 and
                       int(fields['gain_index']) == (expected % 9) // 3, 'Unexpected diagnostic case')
        print(ENGINES[expected // 9], flush=True)
        csv_row(out, 'comparison.csv', {k:v for k,v in fields.items() if k != 'nonce'})
        rows += 1
        try:
            shared.require(summary(fields)['blocks'] == 3000, 'Incomplete diagnostic case')
        except shared.Stop as error:
            failure = error  # Capture the scope breakdown and end marker before stopping.


def live(port, nonce, log, gain, engine):
    port.send('LIVE {} {} {}\\n'.format(gain, engine, nonce))
    deadline = time.monotonic() + 5
    while True:
        line = port.line(deadline)
        log.write(line)
        if line == 'KLON_LIVE nonce={} gain_index={} engine={}\\n'.format(nonce, gain, engine):
            print('{} live, Gain {}.'.format(ENGINES[engine], ('low','mid','high')[gain]))
            return


def monitor(port, nonce, log, out, fast_ok):
    gain, engine = 1, 1
    live(port, nonce, log, gain, engine)
    print('Enter l/m/h for Gain, b/o for baseline/optimized, d for diagnostics, or q/Q to close monitor.')
    while True:
        if select.select([sys.stdin], [], [], 0)[0]:
            key = sys.stdin.readline()
            if not key or key.strip().lower() == 'q':
                return
            key = key.strip().lower()
            if key == 'd':
                diag(port, nonce, log, out, fast_ok)
                live(port, nonce, log, gain, engine)
            elif key in ('l', 'm', 'h'):
                gain = ('l', 'm', 'h').index(key)
                live(port, nonce, log, gain, engine)
            elif key == 'b' or (key == 'o' and fast_ok):
                engine = 1 if key == 'b' else 2
                live(port, nonce, log, gain, engine)
            elif key == 'o':
                print('Optimized mode held by the target null check.')
        line = port.line(time.monotonic() + 5)
        log.write(line)
        if line.startswith('KLON_ROW '):
            fields = parse(line)
            if fields['nonce'] == nonce:
                summary(fields)


'''
