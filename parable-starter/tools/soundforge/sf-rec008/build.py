"""Build from the exact PR104 generated source closure."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess

from stage import stage

HERE = Path(__file__).resolve().parent
BASE = 'b188236104a7ca8a836bbe82de59e6a09bcaae3c'
BIN = '7f2f93e2ce85c8e6181ff17977302b13d3ac6adc8a144d8c8df126d285bd4467'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(sdk, arm, lab, dest):
    base = dest.parent / (dest.name + '-pr104')
    subprocess.run(['python3', str(lab / 'sf-rec007/fir_build.py'), '--sdk', str(sdk), '--arm', str(arm),
                    '--source', str(lab / 'sf-rec003'), '--prior', str(lab / 'sf-rec004'),
                    '--prior005', str(lab / 'sf-rec005'), '--prior006', str(lab / 'sf-rec006'),
                    '--out', str(base)], check=True)
    if sha(base / 'build/klon_fir.bin') != BIN:
        raise RuntimeError('Rebuilt baseline disagrees with published and flashed PR104 BIN')
    m = json.loads((base / 'build.json').read_text())
    m['baseline'] = BASE
    m['baseline_bin_sha256'] = BIN
    # Cover the exact generated sources, including both reference and candidate.
    dest.mkdir()
    names = ('Makefile', 'live.cpp', 'klon_graybox.h', 'klon_graybox.cpp', 'variants.cpp',
             'structured.cpp', 'structure.cpp', 'structure.h', 'fir_history.h')
    for name in names:
        shutil.copyfile(base / name, dest / name)
    makefile = dest / 'Makefile'
    makefile.write_text(makefile.read_text().replace('TARGET = klon_fir', 'TARGET = klon_circuit'))
    stage(dest)
    m['generated_sha256'] = {name: sha(dest / name) for name in names}
    m['experiment_sources'] = {name: sha(HERE / name) for name in ('build.py', 'stage.py', 'tick.inc')}
    stamp = hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()
    (dest / 'identity.h').write_text('#define BUILD_ID "{}"\n#define CANDIDATE_REV "{}"\n'
                                    .format(stamp, m['candidate']))
    with (dest / 'build.log').open('wb') as log:
        subprocess.run(['make', '-j2', 'GCC_PATH=' + str(arm), 'LIBDAISY_DIR=' + str(sdk)],
                       cwd=dest, stdout=log, stderr=subprocess.STDOUT, check=True)
    image = dest / 'build/klon_circuit.bin'
    data = image.read_bytes()
    sp, pc = struct.unpack_from('<II', data)
    if not (8 < len(data) <= 131072 and sp == 0x20020000 and pc & 1
            and 0x08000000 <= pc < 0x08000000 + len(data)):
        raise RuntimeError('Wrong flash span or vectors')
    symbols = subprocess.check_output([str(arm / 'arm-none-eabi-nm'), '-n',
                                       str(dest / 'build/klon_circuit.elf')], text=True)
    addr = {row.split()[-1]: int(row.split()[0], 16) for row in symbols.splitlines()
            if row.endswith((' _estack', ' _edtcmram_bss'))}
    stack = addr['_estack'] - addr['_edtcmram_bss']
    if stack < 65536:
        raise RuntimeError('DTCM preparation stack guard failed')
    m.update(build_id=stamp, bin_bytes=len(data), bin_sha256=sha(image),
             vector_msp=hex(sp), vector_pc=hex(pc), dtcm_stack_bytes=stack)
    (dest / 'build.json').write_text(json.dumps(m, indent=2) + '\n')
    print(json.dumps(m, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('sdk', 'arm', 'lab', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    build(*(path.resolve() for path in (a.sdk, a.arm, a.lab, a.out)))
