"""Replay the actual linked M7 processing symbol. Counts are ISA steps, not cycles."""

import argparse
import importlib.util
import math
import re
from pathlib import Path
import struct
import subprocess

from elftools.elf.elffile import ELFFile
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_S0


def run(legacy_trace, elf, setup):
    spec=importlib.util.spec_from_file_location('pinned_trace',legacy_trace)
    p=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p)
    with elf.open('rb') as f:
        symbols={s.name:s for s in ELFFile(f).get_section_by_name('.symtab').iter_symbols()}
    engine=next(s for s in symbols if re.search('BehavioralMuffILb[01]EE7processEf',s))
    presets=next(s for s in symbols if s.endswith('7presetsE'))
    print('sustain,input_peak_V,frames,blocks,peak_kernel_isa_steps,mean_kernel_isa_steps,instance_bytes',flush=True)
    for drive in (.05,.5,.95):
        bits=subprocess.check_output([str(setup),str(drive)])
        if len(bits)*3!=symbols[presets]['st_size']:
            raise ValueError('ARM model layout mismatch')
        emu=p.Image(elf)
        storage=emu.symbols[presets]
        count=0

        def add(*_):
            nonlocal count
            count+=1

        emu.cpu.hook_add(UC_HOOK_CODE,add)
        for amplitude in (.025,.2,.4):
            emu.cpu.mem_write(storage,bits)
            peaks=[]
            for group in range(24):
                count=0
                for n in range(48):
                    t=2*math.pi*((n+48*group)%480)/48000
                    x=amplitude*(.65*math.sin(700*t)+.35*math.sin(7300*t))
                    emu.call(engine,[storage],[x])
                    y,=struct.unpack('<f',struct.pack('<I',emu.cpu.reg_read(UC_ARM_REG_S0)))
                    if not math.isfinite(y) or abs(y)>1:
                        raise ValueError('ARM output containment')
                peaks.append(count)
            print(drive,amplitude,48,len(peaks),max(peaks),sum(peaks)//len(peaks),len(bits),sep=',',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('old_trace','elf','setup'):p.add_argument(name,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    run(a.old_trace,a.elf,a.setup)
