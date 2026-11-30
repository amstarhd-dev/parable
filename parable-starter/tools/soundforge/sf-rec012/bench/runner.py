"""High Sierra runner for the bounded TS808 comparison app."""

import csv
import json
import platform
from pathlib import Path
import select
import shutil
import sys
import tempfile
import time

import seed3_runner as shared
from transport import load, flash_once, identify, dfu_path, parse, SERIAL

BLOCKS = 3000
PROFILE_BLOCKS = (BLOCKS - 1) // 32 + 1
FRAMES = 48


def append(out, name, record):
    path = out / name
    empty = not path.exists()
    with path.open('a', newline='') as f:
        fields = {k: v for k, v in record.items() if k != 'nonce'}
        w = csv.DictWriter(f, fieldnames=list(fields))
        if empty:
            w.writeheader()
        w.writerow(fields)


def row_ok(fields):
    values = {k: int(fields[k]) for k in (
        'blocks', 'peak', 'mean', 'deadline', 'aborted', 'hits', 'nonfinite', 'frame_errors',
        'resets', 'clamps', 'containment', 'plain_blocks', 'plain_peak', 'plain_mean')}
    shared.require(values['deadline'] == 480000 and 0 < values['mean'] <= values['peak'] and
                   0 <= values['plain_mean'] <= values['plain_peak'] <= values['peak'] and
                   all(v >= 0 for v in values.values()), 'Invalid callback counters')
    shared.require(not any(values[k] for k in (
        'aborted', 'hits', 'nonfinite', 'frame_errors', 'resets', 'clamps', 'containment'))
                   and values['peak'] < 480000, 'TS808 stopped by callback safety gate. Results archived.')
    return values


def diag(port, nonce, log, out):
    print('Running nine muted calibration cases. About 27 seconds. Every case prints one row.')
    port.send('DIAG ' + nonce + '\n')
    until = time.monotonic() + 60
    rows = profiles = maximum = 0
    failure = None
    while True:
        line = port.line(until)
        log.write(line)
        if not line.startswith(('TS808_ROW ', 'TS808_PROFILE ', 'TS808_END ')):
            continue
        f = parse(line)
        if f['nonce'] != nonce:
            continue
        if line.startswith('TS808_END '):
            if failure is not None:
                raise failure
            shared.require(rows == profiles == 9 and f['rows'] == '9' and f['fatal'] == '0',
                           'Incomplete or faulted muted comparison')
            print('Unprofiled maximum {} cycles ({:.2f}%).'.format(maximum, 100 * maximum / 480000))
            return maximum
        if line.startswith('TS808_PROFILE '):
            shared.require(rows == profiles + 1 and int(f['index']) == profiles, 'Unexpected profile order')
            append(out, 'attribution.csv', f)
            profiles += 1
            if failure is None:
                total,kernel = int(f['sampled_total_mean']),int(f['kernel_mean'])
                shared.require(int(f['sampled']) == PROFILE_BLOCKS and int(f['pairs']) == PROFILE_BLOCKS * FRAMES and
                               0 < kernel <= total and int(f['foreground']) == 0,
                               'Invalid sampled callback attribution')
            continue
        if f['mode'] != 'diag':
            continue
        shared.require(rows < 9 and rows == profiles and int(f['index']) == rows and
                       int(f['gain_index']) == rows // 3 and f['engine'] == '2',
                       'Unexpected diagnostic case')
        append(out, 'comparison.csv', f)
        rows += 1
        print('Case {} of 9, unprofiled peak {} cycles, mean {}, aborts {}'.format(
            rows, f['plain_peak'], f['plain_mean'], f['aborted']), flush=True)
        try:
            v = row_ok(f)
            shared.require(v['blocks'] == BLOCKS and v['plain_blocks'] == BLOCKS - PROFILE_BLOCKS,
                           'Incorrect block count')
            maximum = max(maximum, v['plain_peak'])
        except shared.Stop as exc:
            failure = exc


def live(port, nonce, log, gain, engine):
    port.send('LIVE {} {} {}\n'.format(gain, engine, nonce))
    reply = 'TS808_LIVE nonce={} gain_index={} engine={}\n'.format(nonce, gain, engine)
    until = time.monotonic() + 5
    while True:
        line = port.line(until)
        log.write(line)
        if line == reply:
            print('{} live, Drive {}. Monitoring starts quiet.'.format(
                'Bypass' if engine == 1 else 'TS808', ('low','mid','high')[gain]))
            return


def stop(port, nonce, log):
    port.send('STOP ' + nonce + '\n')
    until = time.monotonic() + 4
    while True:
        line = port.line(until)
        log.write(line)
        if line == 'TS808_STOP nonce={}\n'.format(nonce):
            return


def monitor(port, nonce, log, out):
    gain, engine = 1, 1
    live(port, nonce, log, gain, engine)
    print('Enter l/m/h for Drive, b/o for bypass/TS808, or q/Q to stop audio.')
    while True:
        if select.select([sys.stdin], [], [], 0)[0]:
            key = sys.stdin.readline().strip().lower()
            if key in ('', 'q'):
                stop(port, nonce, log)
                return
            if key in ('b', 'o'):
                engine = 1 if key == 'b' else 2
                live(port, nonce, log, gain, engine)
            elif key in ('l','m','h'):
                gain = ('l','m','h').index(key)
                live(port, nonce, log, gain, engine)
        line = port.line(time.monotonic() + 5)
        log.write(line)
        if line.startswith('TS808_ROW '):
            f = parse(line)
            if f['nonce'] == nonce:
                append(out, 'live.csv', f)
                row_ok(f)
                print('Live peak {} cycles'.format(f['plain_peak']),flush=True)


def main():
    shared.require(len(sys.argv) == 2 and sys.platform == 'darwin' and platform.machine() == 'x86_64',
                   'Use RUN_TS808.command on Intel macOS')
    m, image = load(sys.argv[1])
    out = Path(tempfile.mkdtemp(prefix='TS808-Seed3-', dir=str(Path.home()/'Desktop')))
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    try:
        backend = shared.Mac(dfu_path(out), out, SERIAL)
        action = input('1 = verify/flash once, 2 = reconnect to this exact build: ').strip()
        shared.require(action in ('1','2'),'No selection')
        if action == '1':
            flash_once(backend, m, image, out)
        port = backend.open_cdc(45)
        try:
            with (out/'cdc.log').open('w',buffering=1) as log:
                nonce, identity = identify(port, m, log)
                (out/'identity.json').write_text(json.dumps(identity, indent=2)+'\n')
                shared.require(int(identity['target_samples']) == 672 and identity['target_faults'] == '0' and
                               int(identity['target_peak_ppb']) <= 10000 and int(identity['target_ratio_ppm']) <= 100,
                               'Target failed its own host fixture. Audio is held.')
                diag(port, nonce, log, out)
                try:
                    monitor(port, nonce, log, out)
                except KeyboardInterrupt:
                    stop(port, nonce, log)
        finally:
            port.close()
    finally:
        archive = shutil.make_archive(str(out),'zip',root_dir=str(out))
        print('Saved',out,'and',archive)


if __name__ == '__main__':
    try:
        main()
    except (shared.Stop, ValueError, KeyError, OSError) as exc:
        sys.exit('STOP: ' + str(exc))
