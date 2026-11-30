"""Link the auditioned 10x TS808 against the official, pinned BOOT_NONE layout."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess

from stage import derive

HERE = Path(__file__).resolve().parent
MAIN = '767a3c402b972fc20df8aea0729adf794f4b7a38'
GCC = '45b67f0cb647f69b0fbd0512b43f7d257458916ca77c8fd538708309845ff76c'
LINKER = 'd45452b0f9f5b722b16e3a8fc168a76e2a5022d46a4efd10054880dcc5a87e8d'
SDK = '1289a000bc29dae1bc0ed4129cfa2df40ef71574'
ARCHIVE = 'c4c68a4cc668610bd5c46613d1b859903fc81d0ab267e6d02c019b867fbc071e'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def command(*args):
    return subprocess.check_output([str(x) for x in args], text=True).strip()


def build(source, scratch, sdk, arm, transport, fixture, out):
    pins = json.loads((source/'firmware/dependencies.json').read_text())
    revision = command('git', '-C', sdk, 'rev-parse', 'HEAD')
    compiler = arm/'arm-none-eabi-g++'
    linker = sdk/'core/STM32H750IB_flash.lds'
    if revision != SDK or sha(compiler) != GCC or sha(linker) != LINKER or sha(sdk/'build/libdaisy.a') != ARCHIVE:
        raise ValueError('Mismatch in pinned SDK, linker, toolchain or built archive')
    for name, expected in pins['libdaisy']['submodules'].items():
        if command('git', '-C', sdk/name, 'rev-parse', 'HEAD') != expected:
            raise ValueError('Wrong SDK dependency ' + name)
    out.mkdir()
    for source_file in (HERE/'Makefile', HERE/'fixture.h', HERE.parent/'port.h', HERE.parent/'port.cpp',
                        scratch/'parable_ts808.h', scratch/'port_anchor.cpp'):
        shutil.copyfile(source_file, out/source_file.name)
    shutil.copyfile(fixture, out/'expected.inc')
    (out/'live.cpp').write_text(derive(transport.read_bytes()))
    files = {p.name: sha(p) for p in sorted(out.iterdir())}
    files['ts808_device.h'] = sha(source/'src/ts808_device.h')
    metadata = dict(candidate=MAIN, layout='BOOT_NONE', origin='0x08000000', flash_bytes=131072,
                    sample_rate=48000, processing_rate=480000, fir='97+61 cascade',
                    libdaisy=SDK, libdaisy_archive=ARCHIVE, compiler=command(compiler,'--version').splitlines()[0],
                    compiler_sha256=GCC, linker_sha256=LINKER, files=files)
    build_id = hashlib.sha256(json.dumps(metadata,sort_keys=True).encode()).hexdigest()
    (out/'identity.h').write_text(f'#define BUILD_ID "{build_id}"\n#define CANDIDATE_REV "{MAIN}"\n')
    with (out/'build.log').open('w') as log:
        subprocess.run(['make', '-j2', f'GCC_PATH={arm}', f'LIBDAISY_DIR={sdk}', f'TS_SOURCE={source}'],
                       cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True)
    bin_path = out/'build/ts808_seed3.bin'
    image = bin_path.read_bytes()
    sp,pc = struct.unpack_from('<II', image)
    if not (8<len(image)<=131072 and 0x20000000<sp<=0x20020000 and not sp%8 and pc&1 and
            0x08000000<=pc<0x08000000+len(image)):
        raise ValueError('Wrong BOOT_NONE vectors or flash size')
    elf = out/'build/ts808_seed3.elf'
    sm = command(arm/'arm-none-eabi-nm','-n',elf)
    symbols={r.split()[-1]:int(r.split()[0],16) for r in sm.splitlines()
             if r.endswith((' _estack',' _edtcmram_bss'))}
    stack=symbols['_estack']-symbols['_edtcmram_bss']
    if stack < 65536:
        raise ValueError('Insufficient DTCM stack space')
    metadata.update(build_id=build_id,bin_bytes=len(image),bin_sha256=sha(bin_path),
                    vector_msp=hex(sp),vector_pc=hex(pc),dtcm_stack_bytes=stack)
    (out/'build.json').write_text(json.dumps(metadata, indent=2, sort_keys=True)+'\n')
    (out/'sections.txt').write_text('\n'.join(command(arm/'arm-none-eabi-size','-Ax',elf).splitlines()[1:])+'\n')
    print(json.dumps(metadata, indent=2, sort_keys=True))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    names = ('source','scratch','sdk','arm','transport','fixture','out')
    for name in names:
        p.add_argument('--'+name, required=True, type=Path)
    a = p.parse_args()
    build(*(getattr(a,n).resolve() for n in names))
