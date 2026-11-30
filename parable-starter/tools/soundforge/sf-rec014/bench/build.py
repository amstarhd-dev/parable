"""Link the behavioral LabRAT with the verified REC013 Seed3 transport."""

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
REC013_BUILD='daf26a99c6a734c1416a5e83ed6343acd0b954dbec07111481830853810ec98c'
REC013_LIVE='70d89227647bf607b0b27f1e3332fc8ecfe7c5c0da13059f44a3941c6229b6fe'
REC004_LIVE='2e71bde65a23b129c4ae7e6d334812558ae1461b7db7ebe5650a05fb60a5bf48'
CONTROL='3959350952136fedd276b0590851e022ee32b1cb081bd26729ec4481dff87979'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(*args):
    return subprocess.check_output(args,text=True).strip()


def replace(s,a,b,n=1):
    if s.count(a)!=n:
        raise ValueError('Changed predecessor source: '+a)
    return s.replace(a,b)


def transport(prior):
    build=prior/'build.py'
    if sha(build)!=REC013_BUILD or sha(prior/'live.cpp')!=REC004_LIVE:
        raise ValueError('Unexpected input from REC013/REC004')
    spec=importlib.util.spec_from_file_location('rec013_build',build)
    old=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    live=old.derive(prior,prior/'live.cpp')
    if hashlib.sha256(live.encode()).hexdigest()!=REC013_LIVE:
        raise ValueError('PR116 transport did not reproduce')
    live=replace(live,'BehavioralTs808<true>','BehavioralRat<4>')
    live=replace(live,'.prepare(sampleRate,{drives[i],.5f,.5f,false})','.prepare({drives[i],.5f,.7f})')
    live=replace(live,'.failures()','.counts().resets',3)
    live=replace(live,'.outputClamps()','.counts().clamps',3)
    live=replace(live,'.inputClamps()','.counts().overload')
    live=replace(live,'.invalidInputs()','.counts().invalid')
    return old,live


def build(src,sdk,arm,prior,out):
    predecessor,live=transport(prior)
    gcc=arm/'arm-none-eabi-g++'
    linker=sdk/'core/STM32H750IB_flash.lds'
    archive=sdk/'build/libdaisy.a'
    dependencies=json.loads((src/'firmware/dependencies.json').read_text())
    if run('git','-C',str(sdk),'rev-parse','HEAD')!=predecessor.SDK or (sha(gcc),sha(linker),sha(archive))!=(
            predecessor.GCC,predecessor.LINKER,predecessor.SDK_ARCHIVE):
        raise ValueError('Unexpected official BOOT_NONE toolchain')
    for name,pin in dependencies['libdaisy']['submodules'].items():
        if run('git','-C',str(sdk/name),'rev-parse','HEAD')!=pin:
            raise ValueError('Unpinned libDaisy submodule '+name)
    header=src/'include/parable_rat.h'
    if sha(header)!=CONTROL:
        raise ValueError('Unexpected LabRAT controls')
    out.mkdir()
    (out/'generated').mkdir()
    for p in (HERE/'Makefile', HERE/'fixture.cpp', prior/'fixture.h', header,
              HERE.parent/'behavior.h', HERE.parent/'behavior.cpp'):
        shutil.copyfile(p,out/p.name)
    shutil.copyfile(HERE.parent/'generated/identified.h',out/'generated/identified.h')
    (out/'live.cpp').write_text(live)
    subprocess.run(['c++','-O3','-DNDEBUG','-std=c++17','-DREC014_CORRECTION','-ffp-contract=off','-I.',
                    'fixture.cpp','behavior.cpp','-o','fixture'],cwd=out,check=True)
    (out/'expected.inc').write_text(run(str(out/'fixture'))+'\n')
    files={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='fixture'}
    m=dict(candidate=MAIN,profile='behavioral-labrat-rec014',layout='BOOT_NONE',origin='0x08000000',
           flash_bytes=131072,rate_hz=48000,nonlinear_hz=192000,libdaisy=predecessor.SDK,
           compiler_sha256=sha(gcc),linker_sha256=sha(linker),libdaisy_archive=sha(archive),files=files)
    m['build_id']=hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()
    (out/'identity.h').write_text('#define BUILD_ID "'+m['build_id']+'"\n#define CANDIDATE_REV "'+MAIN+'"\n')
    with (out/'build.log').open('w') as log:
        subprocess.run(['make','-j2',f'GCC_PATH={arm}',f'LIBDAISY_DIR={sdk}'],cwd=out,
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    image=out/'build/rat_behavior_seed3.bin'
    elf=out/'build/rat_behavior_seed3.elf'
    binary=image.read_bytes()
    sp,pc=struct.unpack_from('<II',binary)
    if not (8<len(binary)<=131072 and 0x20000000<sp<=0x20020000 and not sp%8 and
            pc&1 and 0x08000000<=pc<0x08000000+len(binary)):
        raise ValueError('Invalid internal-flash vectors or footprint')
    symbols={r.split()[-1]:int(r.split()[0],16) for r in
             run(str(arm/'arm-none-eabi-nm'),'-n',str(elf)).splitlines()
             if r.endswith((' _estack',' _edtcmram_bss'))}
    stack=symbols['_estack']-symbols['_edtcmram_bss']
    if stack<65536: raise ValueError('Insufficient DTCM stack range')
    (out/'sections.txt').write_text('\n'.join(run(str(arm/'arm-none-eabi-size'),'-Ax',str(elf)).splitlines()[1:])+'\n')
    m.update(bin_bytes=len(binary),bin_sha256=sha(image),vector_msp=hex(sp),vector_pc=hex(pc),dtcm_stack_bytes=stack)
    (out/'build.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','sdk','arm','prior','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    build(*(getattr(a,n).resolve() for n in ('source','sdk','arm','prior','out')))
