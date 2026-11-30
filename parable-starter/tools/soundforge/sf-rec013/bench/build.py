"""Link only the identified TS808 model with the proven Seed3 measurement transport."""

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
PR114_STAGE='d8b93e5b71aa0ba5e90b852518e85850a85dc394e6f663bd1375aa816c79e079'
PR114_FIXTURE='4c91f920514aac8ff870c1adc9483c4ee154945afcaa7c71632384c1aef1ca08'
GCC='45b67f0cb647f69b0fbd0512b43f7d257458916ca77c8fd538708309845ff76c'
LINKER='d45452b0f9f5b722b16e3a8fc168a76e2a5022d46a4efd10054880dcc5a87e8d'
SDK='1289a000bc29dae1bc0ed4129cfa2df40ef71574'
SDK_ARCHIVE='c4c68a4cc668610bd5c46613d1b859903fc81d0ab267e6d02c019b867fbc071e'
CONTROLS_HEADER='dd610004fc3506671e53ffe351777285fe7aebd10b80d6bf28d75ec49d312e38'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(*args):
    return subprocess.check_output(args,text=True).strip()


def derive(prior,transport):
    path=prior/'stage.py'
    if sha(path)!=PR114_STAGE or sha(prior/'fixture.h')!=PR114_FIXTURE:
        raise ValueError('Unexpected PR114 transport sources')
    spec=importlib.util.spec_from_file_location('pr114_stage',path)
    src=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(src)
    s=src.derive(transport.read_bytes())
    s=src.one(s,'#include "port.h"','#include "behavior.h"')
    s=src.one(s,'parable::dsp::TsPort<10> presets[3];',
              'parable::dsp::BehavioralTs808<true> presets[3];')
    s=src.one(s,'wet ? presets[selectedGain].railSamples() : 0','0')
    s=src.one(s,' foreground=0 mode_counts=%lu max_trials=%lu slew_ticks=%lu',' foreground=0')
    old='''(unsigned long)(m.sampledCallback/groups), (unsigned long)(m.sampledKernel/groups),
             (unsigned long)presets[selectedGain].regionTrials(),
             (unsigned long)presets[selectedGain].maximumTrials(),
             (unsigned long)presets[selectedGain].slewSamples()'''
    s=src.one(s,old,'(unsigned long)(m.sampledCallback/groups), (unsigned long)(m.sampledKernel/groups)')
    s=src.one(s,'unsigned targetSamples, targetFaults;',
              'unsigned targetSamples, targetFaults, trialPeak;\nbool liveGate;')
    s=src.one(s,'        caseNumber = 0;', '        caseNumber = 0;trialPeak=0;liveGate=false;')
    s=src.one(s,"        start(false, unsigned(line[5] - '0'), line[7] == '2');",
              "        if(line[7]=='2' && !liveGate) return;\n"
              "        start(false, unsigned(line[5] - '0'), line[7] == '2');")
    s=src.one(s,'''                    if (!fatal && ++caseNumber < 9) start(true, caseNumber);
                    else send("TS808_END nonce=%s rows=%lu fatal=%lu\\n", nonce,
                              (unsigned long)(fatal ? caseNumber+1 : caseNumber), (unsigned long)fatal);''',
              '''                    trialPeak=std::max(trialPeak,unsigned(m.plainPeak));
                    if (!fatal && ++caseNumber < 9) start(true, caseNumber);
                    else {
                        liveGate=!fatal && caseNumber==9 && trialPeak>0 && trialPeak<=158400;
                        send("TS808_END nonce=%s rows=%lu fatal=%lu\\n", nonce,
                             (unsigned long)(fatal ? caseNumber+1 : caseNumber), (unsigned long)fatal);
                    }''')
    return s


def build(source,sdk,arm,transport,prior,out):
    pins=json.loads((source/'firmware/dependencies.json').read_text())
    gcc=arm/'arm-none-eabi-g++'
    linker=sdk/'core/STM32H750IB_flash.lds'
    if command('git','-C',str(sdk),'rev-parse','HEAD')!=SDK or sha(gcc)!=GCC or sha(linker)!=LINKER or sha(sdk/'build/libdaisy.a')!=SDK_ARCHIVE:
        raise ValueError('Unexpected SDK, compiler, linker or built archive')
    for name, rev in pins['libdaisy']['submodules'].items():
        if command('git','-C',str(sdk/name),'rev-parse','HEAD')!=rev:
            raise ValueError('Unexpected libDaisy dependency '+name)
    controls=source/'include/parable_ts808.h'
    if sha(controls)!=CONTROLS_HEADER:
        raise ValueError('Unexpected SF010 control declaration')
    live=derive(prior,transport)
    out.mkdir()
    (out/'generated').mkdir()
    for path in (HERE/'Makefile', prior/'fixture.h',controls,HERE.parent/'behavior.h',HERE.parent/'behavior.cpp'):
        shutil.copyfile(path,out/path.name)
    shutil.copyfile(HERE.parent/'generated/identified.h',out/'generated/identified.h')
    shutil.copyfile(HERE/'fixture.cpp',out/'fixture.cpp')
    (out/'live.cpp').write_text(live)
    subprocess.run(['c++','-O3','-DNDEBUG','-std=c++17','-I.', '-o','fixture','fixture.cpp','behavior.cpp'],
                   check=True,cwd=out)
    (out/'expected.inc').write_text(command(str(out/'fixture'))+'\n')
    closure={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='fixture'}
    m=dict(candidate=MAIN, layout='BOOT_NONE',origin='0x08000000',flash_bytes=131072,
           rate_hz=48000, nonlinear_hz=96000,libdaisy=SDK,compiler_sha256=GCC,linker_sha256=LINKER,
           libdaisy_archive=SDK_ARCHIVE,files=closure)
    build_id=hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()
    (out/'identity.h').write_text(f'#define BUILD_ID "{build_id}"\n#define CANDIDATE_REV "{MAIN}"\n')
    with (out/'build.log').open('w') as log:
        subprocess.run(['make','-j2',f'GCC_PATH={arm}',f'LIBDAISY_DIR={sdk}'],cwd=out,
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    image=out/'build/ts808_behavior_seed3.bin'
    sp,pc=struct.unpack_from('<II',image.read_bytes())
    if not (8<image.stat().st_size<=131072 and 0x20000000<sp<=0x20020000 and sp%8==0 and
            pc&1 and 0x08000000<=pc<0x08000000+image.stat().st_size):
        raise ValueError('Wrong BOOT_NONE bounds or vectors')
    elf=out/'build/ts808_behavior_seed3.elf'
    syms={r.split()[-1]:int(r.split()[0],16) for r in
          command(str(arm/'arm-none-eabi-nm'),'-n',str(elf)).splitlines()
          if r.endswith((' _estack',' _edtcmram_bss'))}
    stack=syms['_estack']-syms['_edtcmram_bss']
    if stack<65536:
        raise ValueError('Insufficient DTCM stack address range')
    (out/'sections.txt').write_text('\n'.join(command(str(arm/'arm-none-eabi-size'),'-Ax',str(elf)).splitlines()[1:])+'\n')
    m.update(build_id=build_id,bin_bytes=image.stat().st_size,bin_sha256=sha(image),
             vector_msp=hex(sp),vector_pc=hex(pc),dtcm_stack_bytes=stack)
    (out/'build.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    names=('source','sdk','arm','transport','prior','out')
    for k in names:
        p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    build(*(getattr(a,k).resolve() for k in names))
