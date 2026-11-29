"""One write to a known BOOT_NONE Seed3, followed by bounded CDC diagnostics."""
import io
import json
import platform
import re
import secrets
import shutil
import select
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import seed3_runner as shared

ROOT = Path(__file__).resolve().parent
SERIAL = '200364500000'  # Known bench unit in the PR86 runner.
REVISION = '180100096222521a3777e2f3bec85889c6c7d889'
FLASH_SIZE = 128 * 1024
ADDRESS = '0x08000000'


def load(expected):
    raw = (ROOT / 'manifest.json').read_bytes()
    shared.require(shared.sha(raw) == expected, 'Manifest checksum mismatch')
    m = json.loads(raw.decode('utf-8'))
    for key, value in {'layout': 'BOOT_NONE', 'origin': ADDRESS, 'candidate': REVISION,
                       'flash_bytes': FLASH_SIZE, 'dfu_serial': SERIAL}.items():
        shared.require(m[key] == value, 'Unexpected manifest ' + key)
    blob = (ROOT / 'klon_live.bin').read_bytes()
    shared.require(len(blob) == m['bin_bytes'] and 8 < len(blob) <= FLASH_SIZE and
                   shared.sha(blob) == m['bin_sha256'], 'Wrong image length or hash')
    sp, pc = struct.unpack_from('<II', blob)
    shared.require(0x20000000 < sp <= 0x20020000 and not sp % 8 and pc & 1 and
                   0x08000000 <= pc < 0x08000000 + len(blob), 'Bad BOOT_NONE vectors')
    return m, blob


def allowed_prior(prior, allowlist):
    if prior == b'\xff' * FLASH_SIZE:
        return 'erased'
    # Refuse unfamiliar firmware, and never replace an identified Daisy bootloader.
    if b'Daisy Bootloader' in prior or b'daisy_boot_log.txt' in prior:
        return None
    for known in allowlist:
        size = known['bytes']
        if 8 < size <= FLASH_SIZE and shared.sha(prior[:size]) == known['sha256']:
            return known['name']
    return None


def command_log(args, target, timeout):
    try:
        proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        target.write_bytes(exc.output or b'')
        raise shared.Stop('DFU timeout; STOP without retry')
    target.write_bytes(proc.stdout)
    shared.require(proc.returncode == 0, 'DFU command failed. See ' + str(target))
    return proc.stdout.decode('utf-8', errors='replace').replace('\r', '\n')


def confirm_write(text):
    for verb in ('Erase', 'Download'):
        shared.require(re.search(r'(?m)^' + verb + r'[ \t]+done\.[ \t]*$', text),
                       'DFU did not confirm ' + verb.lower())
    shared.require('File downloaded successfully' in text, 'Missing DFU completion record')


def flash_once(mac, m, blob, out):
    print('Disconnect other STM32 boards. Turn monitoring down.')
    print('Hold BOOT, tap RESET, then release BOOT.')
    current = mac.wait_dfu(60)
    (out / 'rom.json').write_text(json.dumps(current, indent=2) + '\n')

    def selectors():
        shared.require(mac.wait_dfu(10) == current, 'ROM device changed')
        return mac.selectors(current)

    backup = out / 'previous-internal-flash.bin'
    command_log(selectors() + ['-s', ADDRESS + ':' + str(FLASH_SIZE), '-U', str(backup)],
                out / 'preflight-dfu.log', 45)
    prior = backup.read_bytes()
    shared.require(len(prior) == FLASH_SIZE, 'Incomplete internal flash preflight')
    known = allowed_prior(prior, m['allowed_prior_apps'] + [
        {'name': 'this exact kit', 'bytes': len(blob), 'sha256': m['bin_sha256']}])
    shared.require(known is not None, 'Installed image is unfamiliar or a bootloader. No write attempted.')
    print('Prior flash verified: {}. Backup and logs: {}'.format(known, out))
    print('ROM serial {} at {}. ROM cannot report CPU registers.'.format(current['serial'], current['path']))
    shared.require(input('Type FLASH to replace that known application: ').strip() == 'FLASH',
                   'Flash cancelled')
    image = ROOT / 'klon_live.bin'
    shared.require(image.read_bytes() == blob, 'Image changed after verification')
    # Keep ROM active for byte verification. No -R, :leave, force, erase option or retry.
    text = command_log(selectors() + ['-s', ADDRESS, '-D', str(image)], out / 'write-dfu.log', 90)
    confirm_write(text)
    verified = out / 'written-readback.bin'
    command_log(selectors() + ['-s', ADDRESS + ':' + str(len(blob)), '-U', str(verified)],
                out / 'verify-dfu.log', 45)
    shared.require(verified.read_bytes() == blob, 'Internal flash readback mismatch. STOP.')
    input('Image readback matches. Tap RESET only (leave BOOT released), then press Return here. ')


def parse(line):
    fields = {}
    for item in line.split()[1:]:
        key, sep, val = item.partition('=')
        shared.require(sep and key and val and key not in fields, 'Malformed CDC report')
        fields[key] = val
    return fields


def identify(port, m, log):
    nonce = secrets.token_hex(16)
    deadline = time.monotonic() + 15
    for _ in range(3):
        port.send('HELLO ' + nonce + '\n')
        until = min(deadline, time.monotonic() + 5)
        try:
            while True:
                line = port.line(until)
                log.write(line)
                if not line.startswith('KLON_ID '):
                    continue
                state = parse(line)
                if state['nonce'] != nonce:
                    continue
                expected = dict(build=m['build_id'], candidate=REVISION, flash_kib='128',
                                seed3='1', core='480000000', rate='48000', frames='48',
                                counter='1', deadline='480000', ready='1', fatal='0')
                shared.require(all(state.get(k) == v for k, v in expected.items()),
                               'Wrong build or unsafe board/clock/preparation status')
                uid = state['uid']
                shared.require(bool(re.fullmatch('[0-9a-f]{24}', uid)) and
                               uid not in ('0'*24, 'f'*24) and int(state['chip']) & 0xfff == 0x450 and
                               int(state['stack_bytes']) >= 65536, 'Wrong silicon/stack identity')
                return nonce, state
        except shared.WaitTimeout:
            pass
    raise shared.Stop('No nonce-bound Klon CDC identity. No write retry.')


def summary(fields):
    values = {key: int(fields[key]) for key in (
        'blocks', 'peak', 'mean', 'deadline', 'hits', 'nonfinite', 'frame_errors',
        'resets', 'clamps', 'containment', 'rails', 'in_peak_uV', 'in_rms_uV',
        'out_peak_ppm', 'out_rms_ppm')}
    shared.require(values['deadline'] == 480000 and values['blocks'] > 0 and
                   0 < values['mean'] <= values['peak'] and all(v >= 0 for v in values.values()),
                   'Invalid callback counters')
    print('{mode} {index} | {blocks} blocks | peak {peak}, mean {mean} cycles | '
          'hits {hits}, nonfinite {nonfinite}, resets {resets}, clamps {clamps} | '
          'input {in_peak_uV} µV peak, output {out_peak_ppm} ppm peak'.format(
              mode=fields['mode'], index=fields['index'], **values), flush=True)
    shared.require(not any(values[n] for n in ('hits', 'nonfinite', 'frame_errors', 'resets')) and
                   values['peak'] < 480000, 'Callback safety stop. Firmware is muted. RESET to recover.')
    return values


def diag(port, nonce, log):
    print('Running nine muted cases. Allow about 30 seconds.')
    port.send('DIAG ' + nonce + '\n')
    deadline, rows = time.monotonic() + 60, 0
    while True:
        line = port.line(deadline)
        log.write(line)
        if not line.startswith(('KLON_ROW ', 'KLON_END ')):
            continue
        fields = parse(line)
        if fields['nonce'] != nonce:
            continue
        if line.startswith('KLON_END '):
            shared.require(rows == 9 and fields['rows'] == '9' and fields['fatal'] == '0',
                           'Incomplete or faulted muted cases')
            return
        if fields['mode'] != 'diag':
            continue
        shared.require(rows < 9 and int(fields['index']) == rows and
                       int(fields['gain_index']) == rows // 3, 'Unexpected diagnostic case')
        shared.require(summary(fields)['blocks'] == 3000, 'Incomplete diagnostic case')
        rows += 1


def live(port, nonce, log, gain):
    port.send('LIVE {} {}\n'.format(gain, nonce))
    deadline = time.monotonic() + 5
    while True:
        line = port.line(deadline)
        log.write(line)
        if line == 'KLON_LIVE nonce={} gain_index={}\n'.format(nonce, gain):
            return


def monitor(port, nonce, log):
    live(port, nonce, log, 1)
    print('Mid Gain is live. Enter l/m/h for Gain, d for diagnostics, or q to close the monitor.')
    while True:
        if select.select([sys.stdin], [], [], 0)[0]:
            key = sys.stdin.readline()
            if not key or key.strip() == 'q':
                return
            key = key.strip()
            if key == 'd':
                diag(port, nonce, log)
                live(port, nonce, log, 1)
                print('Mid Gain is live again.')
            elif key in ('l', 'm', 'h'):
                live(port, nonce, log, ('l', 'm', 'h').index(key))
        line = port.line(time.monotonic() + 5)
        log.write(line)
        if line.startswith('KLON_ROW '):
            fields = parse(line)
            if fields['nonce'] == nonce:
                summary(fields)


def dfu_path(out):
    prior = Path.home() / 'Parable-PAR009/runner84-v11/darwin_amd64/dfu-util'
    if prior.is_file():
        shared.require(shared.sha(prior.read_bytes()) == shared.DFU_SHA,
                       'Prior dfu-util differs from the verified benchmark tool')
        return prior
    # Exact Arduino distributor archive used in PAR-009. Only extract this member.
    url = 'https://downloads.arduino.cc/tools/dfu-util-0.11-arduino5-darwin_amd64.tar.gz'
    print('Fetching the pinned Intel Arduino dfu-util because the earlier kit is absent.')
    proc = subprocess.run(['/usr/bin/curl', '-fsSL', '--max-time', '25', url],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=30)
    shared.require(shared.sha(proc.stdout) ==
                   '9e576c6e44f54b1e921a43ea77bcc08ec99e0e4e0905f4b9acf9ab2c979f0a22',
                   'Arduino archive checksum mismatch')
    with tarfile.open(fileobj=io.BytesIO(proc.stdout), mode='r:gz') as archive:
        binary = archive.extractfile('darwin_amd64/dfu-util').read()
    shared.require(shared.sha(binary) == shared.DFU_SHA, 'Intel flasher checksum mismatch')
    path = out / 'dfu-util'
    path.write_bytes(binary)
    path.chmod(0o700)
    return path


def main():
    shared.require(len(sys.argv) == 2, 'Use RUN_KLON.command')
    shared.require(sys.platform == 'darwin' and platform.machine() == 'x86_64',
                   'Use the Intel Mac at the bench')
    m, blob = load(sys.argv[1])
    out = Path(tempfile.mkdtemp(prefix='Klon-Seed3-', dir=str(Path.home() / 'Desktop')))
    print('Run folder:', out, flush=True)
    (out / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n')
    try:
        mac = shared.Mac(dfu_path(out), out, SERIAL)
        action = input('1 = flash and run diagnostics, 2 = connect to this build without flashing: ').strip()
        shared.require(action in ('1', '2'), 'No selection')
        if action == '1':
            flash_once(mac, m, blob, out)
        port = mac.open_cdc(45)
        try:
            with (out / 'cdc.log').open('w', buffering=1) as log:
                nonce, identity = identify(port, m, log)
                (out / 'identity.json').write_text(json.dumps(identity, indent=2) + '\n')
                print('Confirmed running Klon build and native Seed3 identity.')
                if action == '1':
                    diag(port, nonce, log)
                monitor(port, nonce, log)
        finally:
            port.close()
    finally:
        archive = shutil.make_archive(str(out), 'zip', root_dir=str(out))
        print('Logs retained at', out, 'and', archive)


if __name__ == '__main__':
    try:
        main()
    except (shared.Stop, OSError, ValueError, KeyError, subprocess.SubprocessError, EOFError) as exc:
        sys.exit('STOP: ' + str(exc))
