"""Assemble the single-flash comparison kit with the pinned transport."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HELPERS = {
    'seed3_runner.py': '764d589fcc68d72ec5583eba537f923eb23453f5dcc3d6a6b3e84996ccfeeeb7',
    'hardware.py': 'd52c5bc51f90445f899908730e911eb3917fcdd21d3e1c7e7b62e642033b006a',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def package(build, helpers, prior, prior005, prior006, target):
    pin = '7d76f511a2d61d28cd8ff3a726f1c8cc53775ad9c9cc738b87deb986737f6c25'
    if digest((prior006 / 'kit_runner.py').read_bytes()) != pin:
        raise RuntimeError('Wrong PR102 runner')
    pins = {
        'RUN_KLON.command': '00618053580bffcd7654a9a0f6dfe34cd1bfe25a591a7d896161c608621149c9',
        'known-apps.json': '90893cca8083fc3a0ec07c13a9f920dd415c24a6f8cff2e78942a67bc8b76c8f',
    }
    for name, expected in pins.items():
        if digest((prior / name).read_bytes()) != expected:
            raise RuntimeError('Wrong PR98 package source: ' + name)
    sys.path[:0] = [str(prior006), str(prior005)]
    from kit_runner import runner
    launcher = runner(prior, prior005).replace('klon_structure.bin', 'klon_fir.bin')
    launcher = launcher.replace("ENGINES = ('ordered', 'structured', 'ordered_profile', 'structured_profile')",
                                "ENGINES = ('structured', 'fir', 'structured_profile', 'fir_profile')")
    launcher = launcher.replace('Structured mode held. Ordered baseline',
                                'Optimized FIR held. Structured baseline')
    launcher = launcher.replace('ordered/structured', 'structured/optimized FIR')
    m = json.loads((build / 'build.json').read_text())
    image = (build / 'build/klon_fir.bin').read_bytes()
    if digest(image) != m['bin_sha256']:
        raise RuntimeError('Binary differs from build receipt')
    m.update(dfu_serial='200364500000',
             allowed_prior_apps=json.loads((prior / 'known-apps.json').read_text()) + [
                 dict(name='exact SF-REC-004 bench app (PR98)', bytes=109716,
                      sha256='0cacfefe2671d8a06f051058251ac16463211d8ac49665fc08926fe5af7fb168'),
                 dict(name='exact SF-REC-005 comparison app (PR100)', bytes=117296,
                      sha256='950656e88123e7e9e4b8cb8eded0feb6081e8a97276accf93c664f890a131a19'),
                 dict(name='exact SF-REC-006 structured app (PR102)', bytes=124416,
                      sha256='7f5e2181da0c811267d59da1ab2534d68188395fdcaee91932acda2f0db02d6d')],
             helper_source='amstarhd-dev/parable@4c42af33139337501696bad13c19e588624da2b3',
             host_helpers_sha256=HELPERS)
    manifest = (json.dumps(m, indent=2, sort_keys=True) + '\n').encode()
    files = {
        'manifest.json': manifest, 'klon_fir.bin': image,
        'README.md': (HERE / 'README.md').read_bytes(),
        'run_klon.py': launcher.encode(),
        'RUN_KLON.command': (prior / 'RUN_KLON.command').read_bytes().replace(
            b'@MANIFEST_SHA@', digest(manifest).encode()),
    }
    for name, sha in HELPERS.items():
        data = (helpers / name).read_bytes()
        if digest(data) != sha:
            raise RuntimeError('Wrong reuse pin for ' + name)
        files[name] = data
    files['SHA256SUMS'] = ''.join(digest(data) + '  ' + name + '\n'
                                 for name, data in sorted(files.items())).encode()
    with zipfile.ZipFile(target, 'w') as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo('Klon-Seed3-FIR-v1/' + name, (2026, 11, 29, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith('.command') else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('ZIP CRC error')
    print(digest(target.read_bytes()), target.name)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ('build', 'helpers', 'prior', 'prior005', 'prior006', 'zip'):
        p.add_argument('--' + flag, type=Path, required=True)
    a = p.parse_args()
    package(a.build, a.helpers, a.prior, a.prior005, a.prior006, a.zip)
