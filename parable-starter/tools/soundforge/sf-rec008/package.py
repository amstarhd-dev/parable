"""Repackage the hash-pinned PR104 Mac runner with the circuit experiment."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build import BASE, BIN
from stage import one

HERE = Path(__file__).resolve().parent
PR104_ZIP = 'ea44b22cd56070b15d2c6a2110929a7349a516c14bcf80ab56ae446083c5315d'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def package(root, prior_zip, output):
    if digest(prior_zip.read_bytes()) != PR104_ZIP:
        raise ValueError('Wrong PR104 package')
    old = 'Klon-Seed3-FIR-v1/'
    with ZipFile(prior_zip) as original:
        archive = {name: original.read(old + name) for name in
                   ('manifest.json', 'hardware.py', 'seed3_runner.py', 'RUN_KLON.command', 'run_klon.py')}

    m = json.loads((root / 'build.json').read_text())
    image = (root / 'build/klon_circuit.bin').read_bytes()
    if m['baseline'] != BASE or m['baseline_bin_sha256'] != BIN or digest(image) != m['bin_sha256']:
        raise ValueError('Image does not match the build receipt')
    previous = json.loads(archive['manifest.json'])
    m.update(dfu_serial=previous['dfu_serial'],
             helper_source=previous['helper_source'],
             host_helpers_sha256=previous['host_helpers_sha256'],
             allowed_prior_apps=previous['allowed_prior_apps'] + [
                 dict(name='exact SF-REC-007 optimized FIR app (PR104)',
                      bytes=previous['bin_bytes'], sha256=BIN)])
    manifest = (json.dumps(m, indent=2, sort_keys=True) + '\n').encode()

    runner = archive['run_klon.py'].decode().replace('klon_fir.bin', 'klon_circuit.bin')
    runner = one(runner, "ENGINES = ('structured', 'fir', 'structured_profile', 'fir_profile')",
                 "ENGINES = ('fir', 'circuit', 'fir_profile', 'circuit_profile')")
    runner = one(runner, 'Optimized FIR held. Structured baseline',
                 'Optimized circuit held. PR104 FIR baseline')
    runner = one(runner, 'structured/optimized FIR', 'PR104 FIR/optimized circuit')
    command = one(archive['RUN_KLON.command'].decode(), digest(archive['manifest.json']), digest(manifest))
    files = {'manifest.json': manifest, 'RUN_KLON.command': command.encode(),
             'klon_circuit.bin': image, 'run_klon.py': runner.encode(),
             'README.md': (HERE / 'README.md').read_bytes(),
             'hardware.py': archive['hardware.py'], 'seed3_runner.py': archive['seed3_runner.py']}
    files['SHA256SUMS'] = ''.join(digest(data) + '  ' + name + '\n'
                                 for name, data in sorted(files.items())).encode()
    with ZipFile(output, 'w') as kit:
        for name, data in sorted(files.items()):
            info = ZipInfo('Klon-Seed3-Circuit-v1/' + name, (2026, 11, 29, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith('.command') else 0o100644) << 16
            info.compress_type = ZIP_DEFLATED
            kit.writestr(info, data)
    with ZipFile(output) as kit:
        if kit.testzip() is not None:
            raise RuntimeError('ZIP CRC error')
    print(digest(output.read_bytes()), output.name)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('build', 'pr104', 'zip'):
        p.add_argument('--' + arg, type=Path, required=True)
    a = p.parse_args()
    package(a.build, a.pr104, a.zip)
