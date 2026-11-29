"""Link SF-REC-007 on the pinned PR102 BOOT_NONE recipe."""
import argparse
import hashlib
import json
import shutil
import struct
import sys
import subprocess
from pathlib import Path

from fir_stage import stage

BASE = "482587b405bb4c2048af4c8b05f65d62327c7240"

HERE = Path(__file__).resolve().parent
REV = '180100096222521a3777e2f3bec85889c6c7d889'
SDK = '1289a000bc29dae1bc0ed4129cfa2df40ef71574'
LINKER = 'd45452b0f9f5b722b16e3a8fc168a76e2a5022d46a4efd10054880dcc5a87e8d'
CANDIDATE = {
    'klon_graybox.h': 'a921257bd717a854aa5c87894162fe8e05424b783dfdc5df1aecdfe2d41b7680',
    'klon_graybox.cpp': 'a5e2701b52890cb167a4d08ea7e8ffec097013fa60a8b71546bca108d95f7390',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def output(*args):
    return subprocess.check_output(list(map(str, args)), text=True).strip()


def build(sdk, arm, source, prior, prior005, prior006, dest):
    compiler = arm / 'arm-none-eabi-g++'
    version = output(compiler, '--version').splitlines()[0]
    if 'xPack' not in version or output(compiler, '-dumpfullversion') != '14.2.1':
        raise RuntimeError('Wrong compiler')
    if output('git', '-C', sdk, 'rev-parse', 'HEAD') != SDK or output(
            'git', '-C', sdk, 'status', '--porcelain', '--untracked-files=no'):
        raise RuntimeError('Wrong or modified SDK')
    submodules = output('git', '-C', sdk, 'submodule', 'status')
    if any(line.startswith(("+", "-", "U")) and " tests/googletest" not in line
           for line in submodules.splitlines()):
        raise RuntimeError('Unpinned SDK submodule')
    if sha(sdk / 'core/STM32H750IB_flash.lds') != LINKER:
        raise RuntimeError('Official BOOT_NONE linker required')
    if sha(prior / 'live.cpp') != '2e71bde65a23b129c4ae7e6d334812558ae1461b7db7ebe5650a05fb60a5bf48':
        raise RuntimeError('PR98 callback source mismatch')
    closures = {
        'variant.py': 'adac3be38a7789970db8b652a1887b521217bc23d132f01231092a1f7272d828',
        'firmware.py': 'ed58eb9a8851c2450690d8b77099302e82c2fb52cf729f32f2b2e16df995483f',
    }
    for name, digest in closures.items():
        if sha(prior005 / name) != digest:
            raise RuntimeError('Wrong PR100 source: ' + name)
    # Pin all code inherited from the measured PR102 image.
    pins = {
        'stage.py': '94112b52082714f983dd3965dfd4b569698ff6b5545b1d42f9dac904ed9a53d8',
        'bench.py': '3009b681418bce4cadb459dbf0cc0a3ffbe88ebf97b4c04e006e8194140e733d',
        'Makefile': '58c3f5891a92e1c336ddd13f7dc54c55e57864ce93b7cdbfe15256c1602224bc',
        'structure.cpp': 'e1e4f5070f99569529e137f50c9e14f671deabf52437ffd333165eab1b86ea65',
        'structure.h': '10cebefb9feba3e0a0f53d56cb9309db6d97bcfd9e466b8069a7b011803b1a6d',
        'structured_body.inc': '2972c71d3d1f622f4f1a2f7a5f00ff75da528004d45a00870463b758418bd1af',
    }
    for name, digest in pins.items():
        if sha(prior006 / name) != digest:
            raise RuntimeError('Wrong PR102 source: ' + name)
    files = [prior / 'live.cpp', *(prior005 / name for name in closures),
             *(prior006 / name for name in pins),
             *(HERE / name for name in ('fir_build.py', 'fir_stage.py', 'fir_history.h', 'mirrored.inc'))]
    for name, digest in CANDIDATE.items():
        path = source / name
        if sha(path) != digest:
            raise RuntimeError('Auditioned source mismatch: ' + name)
        files.append(path)
    identity = dict(candidate=REV, prior=BASE, libdaisy=SDK, submodules=submodules.splitlines(),
                    libdaisy_archive=sha(sdk / 'build/libdaisy.a'), compiler=version,
                    compiler_sha256=sha(compiler), linker_sha256=LINKER,
                    layout='BOOT_NONE', origin='0x08000000', flash_bytes=131072,
                    source_sha256={f.name: sha(f) for f in files})
    build_id = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    dest.mkdir()
    sys.path[:0] = [str(prior006), str(prior005)]
    from bench import bench
    makefile = (prior006 / 'Makefile').read_text().replace('TARGET = klon_structure', 'TARGET = klon_fir')
    (dest / 'Makefile').write_text(makefile)
    stage(bench, source, prior, prior005, dest)
    for name in ("structure.h", "structure.cpp"):
        shutil.copyfile(prior006 / name, dest / name)
    (dest / 'identity.h').write_text('#define BUILD_ID "{}"\n#define CANDIDATE_REV "{}"\n'.format(build_id, REV))
    with (dest / 'build.log').open('wb') as log:
        subprocess.run(['make', '-j2', 'GCC_PATH=' + str(arm), 'LIBDAISY_DIR=' + str(sdk)],
                       cwd=dest, stdout=log, stderr=subprocess.STDOUT, check=True)
    image = dest / 'build/klon_fir.bin'
    blob = image.read_bytes()
    sp, pc = struct.unpack_from('<II', blob)
    if not (8 < len(blob) <= 131072 and sp == 0x20020000 and pc & 1 and
            0x08000000 <= pc < 0x08000000 + len(blob)):
        raise RuntimeError('Wrong flash span or vectors')
    nm = output(arm / 'arm-none-eabi-nm', '-n', dest / 'build/klon_fir.elf')
    symbols = {row.split()[-1]: int(row.split()[0], 16) for row in nm.splitlines()
               if row.endswith((' _estack', ' _edtcmram_bss'))}
    stack = symbols['_estack'] - symbols['_edtcmram_bss']
    if stack < 65536:
        raise RuntimeError('DTCM preparation stack guard failed')
    identity.update(build_id=build_id, bin_bytes=len(blob), bin_sha256=sha(image),
                    vector_msp=hex(sp), vector_pc=hex(pc), dtcm_stack_bytes=stack)
    (dest / 'build.json').write_text(json.dumps(identity, indent=2) + '\n')
    print(json.dumps(identity, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('sdk', 'arm', 'source', 'prior', 'prior005', 'prior006', 'out'):
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    build(*(p.resolve() for p in (args.sdk, args.arm, args.source, args.prior, args.prior005, args.prior006, args.out)))
