"""Link the frozen 4× LabRAT recovery with the pinned official BOOT_NONE SDK."""
import argparse
import hashlib
import json
import shutil
import struct
import subprocess
from pathlib import Path

from bench import generate
from stage import stage, PINS

HERE = Path(__file__).resolve().parent
REV = '767a3c402b972fc20df8aea0729adf794f4b7a38'
SDK = '1289a000bc29dae1bc0ed4129cfa2df40ef71574'
LINKER = 'd45452b0f9f5b722b16e3a8fc168a76e2a5022d46a4efd10054880dcc5a87e8d'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def output(*args):
    return subprocess.check_output(list(map(str, args)), text=True).strip()


def build(sdk, arm, source, transport, dest, pair):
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
    files = tuple(HERE / name for name in ('Makefile','build.py','stage.py','bench.py','recovered.h','recovered.inc'))
    identity = dict(candidate=REV, libdaisy=SDK, submodules=submodules.splitlines(),
                    libdaisy_archive=sha(sdk / 'build/libdaisy.a'), compiler=version,
                    compiler_sha256=sha(compiler), linker_sha256=LINKER,
                    layout='BOOT_NONE', origin='0x08000000', flash_bytes=131072,
                    reference=PINS, symmetry_pair=pair, transport_sha256=sha(transport),
                    source_sha256={f.name: sha(f) for f in files})
    build_id = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    stage(source,dest)
    shutil.copyfile(HERE / 'Makefile',dest / 'Makefile')
    if pair:
        with (dest / 'Makefile').open('a') as stream:
            stream.write('CPPFLAGS += -DRAT_RECOVERY_PAIR\n')
    (dest / 'live.cpp').write_text(generate(transport))
    (dest / 'identity.h').write_text('#define BUILD_ID "{}"\n#define CANDIDATE_REV "{}"\n'.format(build_id, REV))
    with (dest / 'build.log').open('wb') as log:
        subprocess.run(['make', '-j2', 'GCC_PATH=' + str(arm), 'LIBDAISY_DIR=' + str(sdk)],
                       cwd=dest, stdout=log, stderr=subprocess.STDOUT, check=True)
    image = dest / 'build/rat_recovery.bin'
    blob = image.read_bytes()
    sp, pc = struct.unpack_from('<II', blob)
    if not (8 < len(blob) <= 131072 and sp == 0x20020000 and pc & 1 and
            0x08000000 <= pc < 0x08000000 + len(blob)):
        raise RuntimeError('Wrong flash span or vectors')
    nm = output(arm / 'arm-none-eabi-nm', '-n', dest / 'build/rat_recovery.elf')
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
    for flag in ('sdk', 'arm', 'source', 'transport', 'out'):
        parser.add_argument('--' + flag, type=Path, required=True)
    parser.add_argument('--pair', action='store_true')
    args = parser.parse_args()
    build(*(p.resolve() for p in (args.sdk, args.arm, args.source, args.transport, args.out)), args.pair)
