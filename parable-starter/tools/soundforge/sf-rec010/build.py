"""Build the exact PR108 closure, verify it, then link SF-REC-010 in BOOT_NONE."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

from bench import configure
from stage import stage

BASE='abb4204ef2dfcbf789431631f62d5ba09274e6ce'
BIN='bb2ea1a64520846771b57bbba1f9c78745b7db014a541b1990aae87a519620f9'
HERE=Path(__file__).resolve().parent


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build(sdk,arm,source,transport,prior,out,ordered,mixed):
    base=out.with_name(out.name+'-pr108')
    subprocess.run(['python3',str(prior/'build.py'),'--sdk',str(sdk),'--arm',str(arm),'--source',str(source),
                    '--transport',str(transport),'--out',str(base),'--pair'],check=True)
    if sha(base/'build/rat_recovery.bin')!=BIN:
        raise ValueError('PR108 binary mismatch')
    meta=json.loads((base/'build.json').read_text())
    stage(base,out)
    live=out/'live.cpp'
    live.write_text(configure(live.read_text()))
    makefile=out/'Makefile'
    text=makefile.read_text().replace('TARGET = rat_recovery','TARGET = rat_comp')
    opts=[f'-DRAT_REC010_{key}' for key,test in (('ORDERED',ordered),('MIXED',mixed)) if test]
    makefile.write_text(text+'CPPFLAGS += '+' '.join(opts)+'\n')
    meta.update(baseline=BASE, baseline_bin_sha256=BIN, ordered=ordered,mixed=mixed,
                experiment={f:sha(HERE/f) for f in ('build.py','stage.py','bench.py','tuned.inc')},
                generated={f.name:sha(f) for f in out.iterdir()})
    stamp=hashlib.sha256(json.dumps(meta,sort_keys=True).encode()).hexdigest()
    (out/'identity.h').write_text('#define BUILD_ID "{}"\n#define CANDIDATE_REV "{}"\n'.format(stamp,BASE))
    with (out/'build.log').open('wb') as log:
        subprocess.run(['make','-j2','GCC_PATH='+str(arm),'LIBDAISY_DIR='+str(sdk)],cwd=out,
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    image=out/'build/rat_comp.bin'
    blob=image.read_bytes()
    sp,pc=struct.unpack_from('<II',blob)
    if not (8<len(blob)<=131072 and sp==0x20020000 and pc&1 and 0x08000000<=pc<0x08000000+len(blob)):
        raise ValueError('Wrong BOOT_NONE image')
    nm=subprocess.check_output([str(arm/'arm-none-eabi-nm'),'-n',str(out/'build/rat_comp.elf')],text=True)
    addr={r.split()[-1]:int(r.split()[0],16) for r in nm.splitlines() if r.endswith((' _estack',' _edtcmram_bss'))}
    stack=addr['_estack']-addr['_edtcmram_bss']
    if stack<65536:
        raise ValueError('Insufficient startup stack')
    meta.update(candidate=BASE,build_id=stamp,bin_bytes=len(blob),bin_sha256=sha(image),
                vector_msp=hex(sp),vector_pc=hex(pc),dtcm_stack_bytes=stack)
    (out/'build.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(json.dumps(meta,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    names=('sdk','arm','source','transport','prior','out')
    for name in names: p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--ordered',action='store_true')
    p.add_argument('--mixed',action='store_true')
    a=p.parse_args()
    build(*(getattr(a,n).resolve() for n in names),a.ordered,a.mixed)
