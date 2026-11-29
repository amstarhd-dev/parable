"""Count executed linked ARM instructions and data accesses. No timing model."""
import argparse
from collections import Counter
import csv
import math
from pathlib import Path
import struct
import sys

from elftools.elf.elffile import ELFFile
from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_MCLASS, UC_MODE_THUMB, UC_HOOK_CODE,
                     UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ)
from unicorn.arm_const import (UC_CPU_ARM_CORTEX_M7, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_S0)

FLASH = 0x08000000
STACK = 0x20000000
SRAM = 0x24000000
RETURN = FLASH + 0x20000
EFFECT, NET, FIR = SRAM + 0x30000, SRAM + 0x34000, SRAM + 0x36000
COUNTERS = ('instructions', 'stack_reads', 'stack_writes', 'axi_reads', 'axi_writes')


def bits(value):
    return struct.unpack('<I', struct.pack('<f', value))[0]


class Image:
    def __init__(self, path, optimized):
        self.em = Uc(UC_ARCH_ARM, UC_MODE_MCLASS | UC_MODE_THUMB)
        self.em.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M7)
        self.em.mem_map(FLASH, 0x21000)
        self.em.mem_map(STACK, 0x20000)
        self.em.mem_map(SRAM, 0x80000)
        self.em.mem_map(0xe000e000, 0x1000)
        # Enable floating-point access in the emulated System Control Block.
        self.em.mem_write(0xe000ed88, struct.pack('<I', 0x00f00000))
        # Write CPACR from an executing instruction to affect the M-class model.
        self.em.mem_write(RETURN + 8, bytes.fromhex('0148024901607047 88ed00e0 0000f000'))
        self.call(RETURN + 8)
        with path.open('rb') as stream:
            elf = ELFFile(stream)
            for segment in elf.iter_segments(type='PT_LOAD'):
                address = segment['p_vaddr']
                if (FLASH <= address < RETURN or SRAM <= address < SRAM + 0x80000) and segment['p_filesz']:
                    self.em.mem_write(address, segment.data())
            self.symbols = {s.name: s['st_value']
                            for s in elf.get_section_by_name('.symtab').iter_symbols()}
        prefix = '14processCircuit' if optimized else '10processFir'
        self.process = self.symbols['_ZN10soundforge11KlonGraybox' + prefix +
                                    'EfRKNS_13KlonStructureERNS_7KlonFirE']

    def call(self, address, integer=(), sample=None):
        for reg, val in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2), integer):
            self.em.reg_write(reg, val)
        if sample is not None:
            self.em.reg_write(UC_ARM_REG_S0, bits(sample))
        self.em.reg_write(UC_ARM_REG_SP, STACK + 0x20000)
        self.em.reg_write(UC_ARM_REG_LR, RETURN | 1)
        try:
            self.em.emu_start(address | 1, RETURN, count=4_000_000)
        except Exception as error:
            raise RuntimeError(hex(self.em.reg_read(UC_ARM_REG_PC))) from error
        if self.em.reg_read(UC_ARM_REG_PC) != RETURN:
            raise RuntimeError('Call did not return')

    def measure(self, prepared, peak):
        # The emulator's M7 model has single-precision VFP. Preparation's
        # binary64 operations were run off the audio thread on the host.
        self.em.mem_write(EFFECT, bytes(0x8000))
        self.em.mem_write(EFFECT, prepared[:7900])
        self.em.mem_write(NET, prepared[7900:])
        values = [peak * (.65 * math.sin(2 * math.pi * 700 * n / 48000) +
                          .35 * math.sin(2 * math.pi * 7300 * n / 48000)) for n in range(720)]
        for val in values[:480]:
            self.call(self.process, (EFFECT, NET, FIR), val)

        count = Counter()

        def memory(_uc, access, address, size, _value, _user):
            area = ('stack' if STACK <= address < STACK + 0x20000 else
                    'axi' if SRAM <= address < SRAM + 0x80000 else None)
            if area:
                count[area + ('_reads' if access == UC_MEM_READ else '_writes')] += size

        handles = (self.em.hook_add(UC_HOOK_CODE, lambda *_: count.update(('instructions',))),
                   self.em.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memory))
        self.em.ctl_flush_tb()
        outputs = []
        for val in values[480:]:
            self.call(self.process, (EFFECT, NET, FIR), val)
            outputs.append(struct.unpack('<f', struct.pack('<I', self.em.reg_read(UC_ARM_REG_S0)))[0])
        for h in handles:
            self.em.hook_del(h)
        self.em.ctl_flush_tb()
        if not all(math.isfinite(x) for x in outputs) or max(map(abs, outputs)) == 0:
            raise RuntimeError('Wrong emulated output')
        return count, outputs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('prepared', type=Path)
    a = p.parse_args()
    data = a.prepared.read_bytes()
    span = 7900 + 408
    if len(data) != 3 * span:
        raise ValueError('Wrong prepared object fixture')
    b, c = Image(a.baseline, False), Image(a.candidate, True)
    w = csv.writer(sys.stdout)
    w.writerow(['gain', 'peak_V', 'sampled_blocks', 'path', *COUNTERS, 'pair_peak_error'])
    for index, gain in enumerate((0., .5, .95)):
        prepared = data[index * span:(index + 1) * span]
        for peak in (.025, .2, .4):
            before, ref = b.measure(prepared, peak)
            after, optimized = c.measure(prepared, peak)
            error = max(abs(x-y) for x,y in zip(ref, optimized))
            if error > 1e-5:
                raise RuntimeError('Linked arithmetic differs')
            for name, count in (('baseline', before), ('candidate', after)):
                w.writerow([gain, peak, 5, name, *(count[key] // 5 for key in COUNTERS), error])


if __name__ == '__main__':
    main()
