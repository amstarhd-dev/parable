"""Count instructions for a linked standalone TS808 kernel. No M7 cycle model."""
import argparse
from collections import Counter
import importlib.util
import math
from pathlib import Path
import struct

from elftools.elf.elffile import ELFFile
from unicorn import UC_HOOK_CODE


def trace(image_class, elf, state, drive, firmware=False):
    loaded = image_class(elf)
    with elf.open('rb') as file:
        symbols = {s.name: s for s in ELFFile(file).get_section_by_name('.symtab').iter_symbols()}
    storage='bench_storage' if not firmware else '_ZN12_GLOBAL__N_17presetsE'
    record_count=3 if firmware else 1
    if len(state)*record_count != symbols[storage]['st_size']:
        raise ValueError('Host/ARM layout size mismatch')
    model=loaded.symbols[storage]
    loaded.cpu.mem_write(model,state)
    function='_ZN7parable3dsp6TsPortILj10EE7processEf'
    if firmware:
        from unicorn.arm_const import UC_ARM_REG_S0
    categories = {}
    for name, symbol in symbols.items():
        label = 'linear_and_port' if '4tickEd' in name or "3Map7voltageEd" in name or "8unloadedEd" in name else ''
        if name == "ts808_block" or "7processEf" in name or "9innerRateEf" in name:
            label = 'outer_fir_and_block'
        if label:
            lo = symbol['st_value'] & ~1
            for i in range(lo, lo + symbol['st_size'], 2):
                categories[i] = label
    counts = Counter()
    loaded.cpu.hook_add(UC_HOOK_CODE, lambda _, address, __, ___:
                        counts.update([categories.get(address, 'helpers')]))
    for stimulus in ('silence', 'guitar_band', 'overdrive'):
        results = []
        parts = Counter()
        for block in range(12):
            frame = [0.0 if stimulus == 'silence' else
                     .2*math.sin(2*math.pi*997*n/48000) if stimulus == 'guitar_band' else
                     1.9*math.sin(2*math.pi*7900*n/48000)
                     for n in range(block * 48, (block + 1) * 48)]
            counts.clear()
            if firmware:
                y=[]
                for sample in frame:
                    loaded.call(function,[model],[sample])
                    bits=loaded.cpu.reg_read(UC_ARM_REG_S0)
                    y.append(struct.unpack('<f', struct.pack('<I',bits))[0])
            else:
                loaded.cpu.mem_write(loaded.symbols['bench_input'], struct.pack('<48f', *frame))
                loaded.call('ts808_block', [], [])
                y = struct.unpack('<48f', loaded.cpu.mem_read(loaded.symbols['bench_output'], 192))
            if not all(math.isfinite(x) and abs(x) <= 1 for x in y):
                raise ValueError('Invalid ARM output')
            results.append(sum(counts.values()))
            parts.update(counts)
        faults='unread' if firmware else struct.unpack('<I', loaded.cpu.mem_read(loaded.symbols['bench_faults'], 4))[0]
        print(drive, stimulus, max(results), int(sum(results)/len(results)),
              int(parts['outer_fir_and_block']/len(results)),
              int(parts['linear_and_port']/len(results)),
              int(parts['helpers']/len(results)), faults, sep=',')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('prior_trace', type=Path)
    p.add_argument('elf', type=Path)
    p.add_argument('state', type=Path)
    p.add_argument('drive', type=float)
    p.add_argument('--firmware',action='store_true')
    a = p.parse_args()
    spec = importlib.util.spec_from_file_location('prior', a.prior_trace)
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
    trace(prior.Image, a.elf, a.state.read_bytes(), a.drive, a.firmware)
