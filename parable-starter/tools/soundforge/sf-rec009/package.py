"""Package the verified PR106 Intel Mac transport and new RAT application."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build import REV
from bench import one

HERE = Path(__file__).resolve().parent
PR106_ZIP = '4b8e76de366822889171a4a068dda71a41e04d4c5f45f921dd1fd5d156c7737d'
PR106_BIN = '8d4c790c31dc0d2ead492a61c5b66b3fff839293709aafca7ba841595402da30'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def runner(source):
    s = source.decode().replace('KLON_', 'RAT_').replace('Klon-Seed3-', 'RAT-Seed3-')
    s = s.replace('klon_circuit.bin','rat_recovery.bin').replace('RUN_KLON.command','RUN_RAT.command')
    s = one(s, "REVISION = '180100096222521a3777e2f3bec85889c6c7d889'", "REVISION = '{}'".format(REV))
    s = one(s, "ENGINES = ('fir', 'circuit', 'fir_profile', 'circuit_profile')",
            "ENGINES = ('recovered RAT', 'RAT attribution', 'bypass')")
    s = one(s, 'list(range(36)) if fast_ok else list(range(9)) + list(range(18, 27))', 'list(range(18))')
    s = one(s, 'time.monotonic() + 155, 0, 0, None', 'time.monotonic() + 95, 0, 0, None')
    s = one(s, 'profiles == (18 if fast_ok else 9)', 'profiles == 9')
    s = one(s, 'ids[rows-1] == 18 + profiles', 'ids[rows-1] == 9 + profiles')
    s = one(s, "int(fields['sampled']) == 94", "int(fields['sampled']) == 94 and int(fields['pairs']) == 45120")
    s = one(s, 'gain, engine = 1, 1', 'gain, engine = 1, 1 if fast_ok else 3')
    s = one(s, 'for Gain, b/o for PR104 FIR/optimized circuit', 'for Distortion, b/o for bypass/RAT')
    s = one(s, 'live, Gain {}.', 'live, Distortion {}.')
    s = one(s, "if key == 'd':", "if key == 'd' and fast_ok:")
    s = one(s, "engine = 1 if key == 'b' else 2", "engine = 3 if key == 'b' else 1")
    s = one(s, 'Structured mode held by the target null check.', 'RAT held by the target null check.')
    s = one(s, "                shared.require(int(identity['null_samples']) == 18432,\n"
               "                               'Target startup null was not completed')\n", '')
    s = one(s, "                rail = int(identity['rail_diff'])\n", '')
    s = one(s, "identity['null_mismatches'] == '0' and peak <= 10000 and ratio <= 100",
            "int(identity['null_samples']) == 18432 and identity['null_mismatches'] == '0' and peak <= 10000 and ratio <= 100")
    s = one(s, "Target null peak {} ppb, relative RMS {} ppm, rail-count differences in {} cases",
            "Target null peak {} ppb, relative RMS {} ppm")
    s = one(s, '.format(peak, ratio, rail)', '.format(peak, ratio)')
    s = one(s, 'Optimized circuit held. PR104 FIR baseline and attribution remain available.',
            'RAT held by startup comparator. Bypass is available.')
    s = one(s, "if action == '1':\n                    diag(port, nonce, log, out, fast_ok)",
            "if action == '1' and fast_ok:\n                    diag(port, nonce, log, out, fast_ok)")
    return s.replace('No nonce-bound Klon CDC', 'No nonce-bound RAT CDC')


def package(build, prior, source, output):
    if digest(prior.read_bytes()) != PR106_ZIP:
        raise ValueError('Wrong PR106 package')
    prefix = 'Klon-Seed3-Circuit-v1/'
    with ZipFile(prior) as kit:
        archived = {name: kit.read(prefix + name) for name in
                    ('manifest.json', 'hardware.py', 'seed3_runner.py', 'RUN_KLON.command', 'run_klon.py')}
    old = json.loads(archived['manifest.json'])
    if old['bin_sha256'] != PR106_BIN or old['bin_bytes'] != 125960:
        raise ValueError('Unexpected PR106 application')
    manifest = json.loads((build / 'build.json').read_text())
    image = (build / 'build/rat_recovery.bin').read_bytes()
    if digest(image) != manifest['bin_sha256']:
        raise ValueError('Image differs from build receipt')
    manifest.update(dfu_serial=old['dfu_serial'], helper_source=old['helper_source'],
                    host_helpers_sha256=old['host_helpers_sha256'],
                    allowed_prior_apps=old['allowed_prior_apps'] + [
                        dict(name='exact PR106 Klon circuit app', bytes=125960, sha256=PR106_BIN)])
    metadata = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    shell = one(archived['RUN_KLON.command'].decode(),
                digest(archived['manifest.json']), digest(metadata))
    shell = one(shell, 'run_klon.py', 'run_rat.py')
    files = {'manifest.json': metadata, 'RUN_RAT.command': shell.encode(),
             'rat_recovery.bin': image, 'run_rat.py': runner(archived['run_klon.py']).encode(),
             'README.md': (HERE / 'BENCH.md').read_bytes(),
             'hardware.py': archived['hardware.py'], 'seed3_runner.py': archived['seed3_runner.py']}
    for name in ('PiRAT-LICENSE.txt','Rodent-LICENSE.txt','provenance.json'):
        files[name] = (source / 'third_party' / 'labrat' / name).read_bytes()
    files['SHA256SUMS'] = ''.join(digest(blob) + '  ' + name + '\n'
                                 for name, blob in sorted(files.items())).encode()
    with ZipFile(output, 'w') as kit:
        for name, blob in sorted(files.items()):
            info = ZipInfo('RAT-Seed3-Recovery-v1/' + name,(2026,11,29,0,0,0))
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith('.command') else 0o100644) << 16
            info.compress_type = ZIP_DEFLATED
            kit.writestr(info,blob)
    with ZipFile(output) as kit:
        if kit.testzip() is not None:
            raise RuntimeError('ZIP CRC error')
    print(digest(output.read_bytes()), output.name)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('build','prior','source','zip'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    package(a.build,a.prior,a.source,a.zip)
