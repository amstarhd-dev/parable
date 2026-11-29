"""Execute linked ARM32 processor instructions in an ISA model. No timing model."""
import argparse
from collections import Counter
import csv
import math
from pathlib import Path
import struct
import sys

from elftools.elf.elffile import ELFFile
from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE,
                     UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ)
from unicorn.arm_const import (UC_CPU_ARM_MAX, UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC,
                               UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_S0, UC_ARM_REG_S1, UC_ARM_REG_S2, UC_ARM_REG_S3, UC_ARM_REG_SP)

FLASH, STACK, SRAM = 0x08000000, 0x20000000, 0x24000000
STOP = FLASH + 0x20000
EFFECT, CIRCUIT = SRAM + 0x30000, SRAM + 0x34000
RAT = '_ZN7parable3dsp3Rat'
RECOVERED = '_ZN7parable3dsp12RecoveredRat'
COUNTERS = ('instructions', 'stack_reads', 'stack_writes', 'axi_reads', 'axi_writes',
            'resampler_instructions', 'preamp_guard_instructions', 'clip_instructions')


def bits(f):
    return struct.unpack('<I',struct.pack('<f',f))[0]


class Image:
    def __init__(self, path):
        self.cpu = Uc(UC_ARCH_ARM,UC_MODE_THUMB)
        # Generic ARM32 VFP model, including FP64. This selects an ISA
        # interpreter for the linked Thumb code, with no M7 timing model.
        self.cpu.ctl_set_cpu_model(UC_CPU_ARM_MAX)
        self.cpu.reg_write(UC_ARM_REG_C1_C0_2,0xf00000)
        self.cpu.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        self.cpu.mem_map(FLASH,0x21000)
        self.cpu.mem_map(STACK,0x20000)
        self.cpu.mem_map(SRAM,0x80000)
        with path.open('rb') as stream:
            elf=ELFFile(stream)
            for seg in elf.iter_segments(type='PT_LOAD'):
                addr=seg['p_vaddr']
                if seg['p_filesz'] and (FLASH<=addr<STOP or SRAM<=addr<SRAM+0x80000):
                    self.cpu.mem_write(addr,seg.data())
            symbols=elf.get_section_by_name('.symtab')
            self.symbols={s.name:s['st_value'] for s in symbols.iter_symbols()}
            self.ranges={}
            groups={
                'resampler_instructions': (RAT+'7processEf',RECOVERED+'7processEf',
                                           '_ZN7parable3dsp12_GLOBAL__N_111interpolateEPKfS3_'),
                'preamp_guard_instructions': (RAT+'13circuitSampleEd',),
                'clip_instructions': ('_ZN7parable3dsp10rat_detail9ClipStage7processEd',
                                      RECOVERED+'11coupledClipEd'),
            }
            for symbol in symbols.iter_symbols():
                start=symbol['st_value'] & ~1
                matching=[kind for kind,names in groups.items() if symbol.name in names]
                if symbol.name.startswith(RECOVERED+'4tickILb0'):
                    matching=['preamp_guard_instructions']
                for kind in matching:
                    for pc in range(start,start+symbol['st_size'],2):
                        self.ranges[pc]=kind

    def call(self,name,integer,floating):
        for r,v in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2),integer):
            self.cpu.reg_write(r,v)
        for r,v in zip((UC_ARM_REG_S0,UC_ARM_REG_S1,UC_ARM_REG_S2,UC_ARM_REG_S3),floating):
            self.cpu.reg_write(r,bits(v))
        self.cpu.reg_write(UC_ARM_REG_SP,STACK+0x20000)
        self.cpu.reg_write(UC_ARM_REG_LR,STOP|1)
        self.cpu.emu_start(self.symbols[name]|1,STOP,count=50_000_000)
        if self.cpu.reg_read(UC_ARM_REG_PC)!=STOP:
            raise RuntimeError('Function did not return: '+name)

    def measure(self,definition,g,peak,candidate):
        self.cpu.mem_write(EFFECT,bytes(0x4000))
        self.cpu.mem_write(CIRCUIT,definition)
        self.call(RAT+'C1Ev',(EFFECT,),())
        controls=(48000,g,.5,.7)
        if candidate:
            self.call(RECOVERED+'9configureEfNS0_11RatControlsE',(EFFECT,),controls)
        else:
            self.call(RAT+'9configureEfNS0_11RatControlsERKNS0_10RatCircuitENS0_7RatRateE',
                      (EFFECT,CIRCUIT,1),controls)
        if self.cpu.reg_read(UC_ARM_REG_R0)!=1:
            raise RuntimeError('Target prepare failed')
        proc=(RECOVERED if candidate else RAT)+'7processEf'
        data=[peak*(.65*math.sin(2*math.pi*700*n/48000)+.35*math.sin(2*math.pi*7300*n/48000))
              for n in range(576)]
        for val in data[:480]:
            self.call(proc,(EFFECT,),(val,))

        count=Counter()

        def memory(_cpu,access,address,size,_value,_userdata):
            area=('stack' if STACK<=address<STACK+0x20000 else
                  'axi' if SRAM<=address<SRAM+0x80000 else None)
            if area:
                count[area+('_reads' if access==UC_MEM_READ else '_writes')]+=size

        def code(_cpu,pc,_size,_userdata):
            count['instructions']+=1
            kind=self.ranges.get(pc)
            if kind:
                count[kind]+=1

        hooks=(self.cpu.hook_add(UC_HOOK_CODE,code),
               self.cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,memory))
        self.cpu.ctl_flush_tb()
        output=[]
        for val in data[480:]:
            self.call(proc,(EFFECT,),(val,))
            output.append(struct.unpack('<f',struct.pack('<I',self.cpu.reg_read(UC_ARM_REG_S0)))[0])
        for hook in hooks:
            self.cpu.hook_del(hook)
        self.cpu.ctl_flush_tb()
        if not all(map(math.isfinite,output)) or not max(map(abs,output)):
            raise RuntimeError('Invalid processor output')
        return count,output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('elf',type=Path)
    p.add_argument('circuit',type=Path)
    args=p.parse_args()
    circuit=args.circuit.read_bytes()
    if len(circuit)!=256:
        raise ValueError('Unexpected circuit ABI')
    image=Image(args.elf)
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(('distortion','peak_V','frames','path',*COUNTERS,'peak_null','relative_RMS_dB'))
    for g in (.02,.35,.9):
        for peak in (.025,.2,.4):
            ref,a=image.measure(circuit,g,peak,False)
            opt,b=image.measure(circuit,g,peak,True)
            delta=max(abs(x-y) for x,y in zip(a,b))
            ratio=math.sqrt(sum((x-y)**2 for x,y in zip(a,b))/sum(x*x for x in a))
            if delta>1e-5 or ratio>1e-4:
                raise RuntimeError('Target arithmetic exceeded the numerical limit')
            for mode,count in (('reference',ref),('candidate',opt)):
                writer.writerow((g,peak,96,mode,*(count[k]/2 for k in COUNTERS),
                                 delta,20*math.log10(max(ratio,1e-15))))


if __name__=='__main__':
    main()
