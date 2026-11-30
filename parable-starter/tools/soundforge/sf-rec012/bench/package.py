"""Package the measured BOOT_NONE build with the exact PR110 transport."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
PR110_KIT = '1f083e755fcf602d2826ea8bff09af5e2b57cea15b4d5b6a9754b6c1b8801cfb'
PR110_BIN = 'c1c6cd42601dc29c96b95167ffd9c30a1f980c4537e640876b7ec4a93af72112'
PR110_SIZE = 128084
MAIN = '767a3c402b972fc20df8aea0729adf794f4b7a38'


def sha(x):
    return hashlib.sha256(x).hexdigest()


def transport(old):
    before, _ = old.split('def summary(', 1)
    flasher = old.split('def dfu_path(', 1)[1].split('def main(', 1)[0]
    return (before + 'def dfu_path(' + flasher).replace(
        'rat_comp.bin','ts808_seed3.bin').replace(
        'abb4204ef2dfcbf789431631f62d5ba09274e6ce',MAIN).replace(
        'RAT_ID','TS808_ID').replace('RAT CDC','TS808 CDC').replace(
        "return 'erased'", 'return None')


def package(build, prior, notice, name):
    if sha(prior.read_bytes()) != PR110_KIT:
        raise ValueError('Wrong PR110 kit')
    with ZipFile(prior) as kit:
        files = {item: kit.read('RAT-Seed3-Compare-v1/'+item) for item in (
            'hardware.py','seed3_runner.py','run_rat.py','RUN_RAT.command','manifest.json','rat_comp.bin')}
    original = files.pop('rat_comp.bin')
    if len(original)!=PR110_SIZE or sha(original)!=PR110_BIN:
        raise ValueError('Wrong PR110 image')
    old_manifest = json.loads(files.pop('manifest.json'))
    old_runner = files.pop('run_rat.py').decode()
    old_launcher = files.pop('RUN_RAT.command').decode()
    meta = json.loads((build/'build.json').read_text())
    image = (build/'build/ts808_seed3.bin').read_bytes()
    if len(image)!=meta['bin_bytes'] or sha(image)!=meta['bin_sha256'] or meta['candidate']!=MAIN:
        raise ValueError('Wrong TS808 BOOT_NONE build')
    allowed = [dict(name='exact PR110 RAT comparison', bytes=PR110_SIZE, sha256=PR110_BIN)]
    meta.update(dfu_serial=old_manifest['dfu_serial'], allowed_prior_apps=allowed,
                pr110_transport_archive_sha256=PR110_KIT,
                host_helpers_sha256={k:sha(v) for k,v in files.items()})
    manifest = (json.dumps(meta,indent=2,sort_keys=True)+'\n').encode()
    launcher = old_launcher.replace('run_rat.py','runner.py').replace(
        '73fa56bb8cf1f7e96853c3ae8a5d0508de219fbf4aec5d5237eb46f11e843487',sha(manifest))
    if launcher==old_launcher or sha(manifest) not in launcher:
        raise ValueError('No manifest guard in launcher')
    files.update({'manifest.json':manifest, 'transport.py':transport(old_runner).encode(),
                  'runner.py':(HERE/'runner.py').read_bytes(), 'RUN_TS808.command':launcher.encode(),
                  'ts808_seed3.bin':image, 'README.md':(HERE/'BENCH.md').read_bytes(),
                  'ACME-LICENSE.md':notice.read_bytes(), 'sections.txt':(build/'sections.txt').read_bytes()})
    files['SHA256SUMS'] = ''.join(sha(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode()
    with ZipFile(name, 'w') as kit:
        for filename,data in sorted(files.items()):
            info = ZipInfo('Parable-TS808-Seed3-REC012-v1/'+filename, (2026,11,29,0,0,0))
            info.create_system=3
            info.external_attr=(0o100755 if filename.endswith('.command') else 0o100644)<<16
            info.compress_type=ZIP_DEFLATED
            kit.writestr(info, data)
    with ZipFile(name) as kit:
        if kit.testzip() is not None:
            raise ValueError('Archive CRC failure')
    print(sha(name.read_bytes()), name)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('build','prior','notice','out'):
        p.add_argument(key,type=Path)
    a = p.parse_args()
    package(a.build,a.prior,a.notice,a.out)
