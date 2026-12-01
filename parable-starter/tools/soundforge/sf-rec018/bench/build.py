"""Link a guarded Level-Loc image using the stock pinned BOOT_NONE layout."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from stage import active_header

REVISION = '767a3c402b972fc20df8aea0729adf794f4b7a38'
KERNEL = '787bedd4ab190f8ffa9d5ecfd15ca7743742d600'
SDK = '1289a000bc29dae1bc0ed4129cfa2df40ef71574'
ARCHIVE = 'c4c68a4cc668610bd5c46613d1b859903fc81d0ab267e6d02c019b867fbc071e'
LINKER = 'd45452b0f9f5b722b16e3a8fc168a76e2a5022d46a4efd10054880dcc5a87e8d'
GCC = '45b67f0cb647f69b0fbd0512b43f7d257458916ca77c8fd538708309845ff76c'
DEP = 'c0d9b48b83d31b1669f061cfe9aa81d6411dc9cb3bf4ff45c166b1ce31149263'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(*args,cwd=None):
    return subprocess.check_output(args,text=True,cwd=cwd).strip()


def build(source, sdk, arm, out):
    dep = source/'firmware/dependencies.json'
    if sha(dep)!=DEP:
        raise ValueError('Unexpected main dependencies')
    compiler = arm/'arm-none-eabi-g++'
    if (sha(compiler),sha(sdk/'core/STM32H750IB_flash.lds'),sha(sdk/'build/libdaisy.a')) != (GCC,LINKER,ARCHIVE):
        raise ValueError('Toolchain, linker or SDK archive mismatch')
    if call('git','-C',sdk,'rev-parse','HEAD')!=SDK:
        raise ValueError('SDK revision')
    for name,pin in json.loads(dep.read_text())['libdaisy']['submodules'].items():
        if call('git','-C',sdk/name,'rev-parse','HEAD')!=pin:
            raise ValueError('Unpinned libDaisy dependency '+name)
    out.mkdir()
    for name in ('Makefile','fixture.h','fixture.cpp','model.h','model.cpp','live.cpp'):
        shutil.copyfile(HERE/name,out/name)
    (out/'capricorn_loc.h').write_text(active_header())
    subprocess.run(['c++','-O3','-DNDEBUG','-std=c++17','-ffp-contract=off','fixture.cpp','-o','fixture'],
                   check=True,cwd=out)
    (out/'expected.inc').write_text(call(out/'fixture')+'\n')
    m = dict(candidate=REVISION,source_kernel=KERNEL,profile='capricorn-level-loc-rec018',
             layout='BOOT_NONE',origin='0x08000000',flash_bytes=131072,rate_hz=48000,nonlinear_hz=96000,
             libdaisy=SDK,libdaisy_archive=ARCHIVE,compiler_sha256=GCC,linker_sha256=LINKER,
             files={p.name:sha(p) for p in sorted(out.iterdir()) if p.name!='fixture'})
    m['build_id'] = hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()
    (out/'identity.h').write_text('#define BUILD_ID "'+m['build_id']+'"\n#define CANDIDATE_REV "'+REVISION+'"\n')
    build_log = out/'build.log'
    with build_log.open('w') as log:
        result = subprocess.run(['make','-j2',f'GCC_PATH={arm}',f'LIBDAISY_DIR={sdk}'],cwd=out,
                                stdout=log,stderr=subprocess.STDOUT)
    if result.returncode:
        print('\n'.join(build_log.read_text().splitlines()[-26:]),file=sys.stderr)
        result.check_returncode()
    target = out/'build/capricorn_loc_rec018'
    image = target.with_suffix('.bin')
    elf = target.with_suffix('.elf')
    size = image.stat().st_size
    sp,entry = struct.unpack_from('<II',image.read_bytes())
    if not 8<size<=131072 or not (0x20000000<sp<=0x20020000 and sp%8==0
                                  and entry&1 and 0x08000000<=entry<0x08000000+size):
        raise ValueError('Invalid BOOT_NONE vectors or image size')
    symbols = {row.split()[-1]:int(row.split()[0],16) for row in call(arm/'arm-none-eabi-nm','-n',elf).splitlines()
               if row.endswith((' _estack',' _edtcmram_bss'))}
    stack = symbols['_estack']-symbols['_edtcmram_bss']
    if stack<65536:
        raise ValueError('DTCM stack')
    m.update(bin_bytes=size,bin_sha256=sha(image),vector_msp=hex(sp),vector_pc=hex(entry),dtcm_stack_bytes=stack)
    (out/'build.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
    sections = call(arm/'arm-none-eabi-size','-Ax',elf)
    (out/'sections.txt').write_text('\n'.join(sections.splitlines()[1:])+'\n')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source','sdk','arm','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a = p.parse_args()
    build(*(getattr(a,k).resolve() for k in ('source','sdk','arm','out')))
