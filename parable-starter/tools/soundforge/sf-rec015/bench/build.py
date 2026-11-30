"""Link the standalone behavioral Muff with pinned REC014 Seed3 diagnostics."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess

HERE=Path(__file__).resolve().parent
MAIN='767a3c402b972fc20df8aea0729adf794f4b7a38'
REC014_BUILD='ac0a60eaab453489d21b36c6e719a9bef7a910c4a52f2187713c3bbeaaea9ba3'
REC014_LIVE='64f5111f65b5b66a0ca34c4fb5307dfb448d0120cbbbb5476607a19a005b944b'
CONTROL='02cd65fb559daf00ef263b3dfe318817c4c07e80ffe5fd66d428f9e9782fd12f'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*args):
    return subprocess.check_output(args,text=True).strip()


def load_recipe(rec14,rec13,variant):
    if sha(rec14)!=REC014_BUILD:
        raise ValueError('Unexpected REC014 recipe')
    spec=importlib.util.spec_from_file_location('rec014_build',rec14)
    r=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r)
    original,live=r.transport(rec13)
    if hashlib.sha256(live.encode()).hexdigest()!=REC014_LIVE:
        raise ValueError('PR118 transport did not reproduce')
    typ='true' if variant=='b' else 'false'
    live=r.replace(live,'BehavioralRat<4>','BehavioralMuff<'+typ+'>')
    live=r.replace(live,'.prepare({drives[i],.5f,.7f})','.prepare({false,drives[i],.5f,.61f})')
    if variant=='b':
        live=r.replace(live,'#include "behavior.h"','#include "behavior.h"\n#include <new>')
        live=r.replace(live,'BehavioralMuff<true> presets[3];',
            'BehavioralMuff<true> presets[3] __attribute__((section(".dtcmram_bss"),aligned(32)));')
        live=r.replace(live,'        prepared = true;',
            '        for (auto& preset : presets) ::new (&preset) parable::dsp::BehavioralMuff<true>{};\n'
            '        prepared = true;')
    return original,live


def build(src,sdk,arm,rec14,rec13,out,variant):
    recipe,live=load_recipe(rec14,rec13,variant)
    compiler=arm/'arm-none-eabi-g++'
    linker=sdk/'core/STM32H750IB_flash.lds'
    archive=sdk/'build/libdaisy.a'
    if run('git','-C',str(sdk),'rev-parse','HEAD')!=recipe.SDK or (sha(compiler),sha(linker),sha(archive))!=(
            recipe.GCC,recipe.LINKER,recipe.SDK_ARCHIVE):
        raise ValueError('Unexpected pinned toolchain')
    dependencies=json.loads((src/'firmware/dependencies.json').read_text())
    for name,pin in dependencies['libdaisy']['submodules'].items():
        if run('git','-C',str(sdk/name),'rev-parse','HEAD')!=pin:
            raise ValueError('Unpinned libDaisy submodule '+name)
    head=src/'include/parable_muff.h'
    if sha(head)!=CONTROL:
        raise ValueError('Unexpected Muff interface')
    out.mkdir()
    (out/'generated').mkdir()
    for p in (HERE/'Makefile',HERE/'fixture.cpp',rec13/'fixture.h',head,HERE.parent/'behavior.h',
              HERE.parent/'behavior.cpp'):
        shutil.copyfile(p,out/p.name)
    shutil.copyfile(HERE.parent/'generated/identified.h',out/'generated/identified.h')
    (out/'live.cpp').write_text(live)
    native=['-DREC015_CORRECTION'] if variant=='b' else []
    subprocess.run(['c++','-O3','-DNDEBUG','-std=c++17','-ffp-contract=off','-I.',*native,
                    'fixture.cpp','behavior.cpp','-o','fixture'],cwd=out,check=True)
    (out/'expected.inc').write_text(run(str(out/'fixture'))+'\n')
    files={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='fixture'}
    m=dict(candidate=MAIN,profile='behavioral-big-muff-rec015-'+variant,
           layout='BOOT_NONE',origin='0x08000000',flash_bytes=131072,rate_hz=48000,nonlinear_hz=192000,
           libdaisy=recipe.SDK,compiler_sha256=sha(compiler),linker_sha256=sha(linker),
           libdaisy_archive=sha(archive),files=files)
    m['build_id']=hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()
    (out/'identity.h').write_text('#define BUILD_ID "'+m['build_id']+'"\n#define CANDIDATE_REV "'+MAIN+'"\n')
    with (out/'build.log').open('w') as log:
        subprocess.run(['make','-j2',f'GCC_PATH={arm}',f'LIBDAISY_DIR={sdk}',
                        'REC015_VARIANT='+' '.join(native)],cwd=out,stdout=log,stderr=subprocess.STDOUT,check=True)
    image=out/'build/muff_behavior_seed3.bin'
    elf=out/'build/muff_behavior_seed3.elf'
    b=image.read_bytes()
    sp,pc=struct.unpack_from('<II',b)
    if not (8<len(b)<=131072 and 0x20000000<sp<=0x20020000 and not sp%8 and
            pc&1 and 0x08000000<=pc<0x08000000+len(b)):
        raise ValueError('Invalid image layout or vectors')
    symbols={r.split()[-1]:int(r.split()[0],16) for r in run(str(arm/'arm-none-eabi-nm'),'-n',str(elf)).splitlines()
             if r.endswith((' _estack',' _edtcmram_bss'))}
    stack=symbols['_estack']-symbols['_edtcmram_bss']
    if stack<65536:raise ValueError('Insufficient DTCM stack')
    (out/'sections.txt').write_text('\n'.join(run(str(arm/'arm-none-eabi-size'),'-Ax',str(elf)).splitlines()[1:])+'\n')
    if variant=='b':
        mapped=run(str(arm/'arm-none-eabi-nm'),'-nS',str(elf))
        row=next(r.split() for r in mapped.splitlines() if r.endswith('7presetsE'))
        address,length=int(row[0],16),int(row[1],16)
        if not 0x20000000<=address<address+length<=0x20010000 or address%32:
            raise ValueError('Preset DTCM placement failed')
        m.update(preset_address=hex(address),preset_bytes=length)
    m.update(bin_bytes=len(b),bin_sha256=sha(image),vector_msp=hex(sp),vector_pc=hex(pc),dtcm_stack_bytes=stack)
    (out/'build.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    names=('source','sdk','arm','rec14','rec13','out')
    for name in names:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--variant',choices=('a','b'),required=True)
    a=p.parse_args()
    build(*(getattr(a,n).resolve() for n in names),a.variant)
