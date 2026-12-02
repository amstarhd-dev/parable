"""Count linked Cortex-M7-targeted instructions in a Thumb/VFP ISA interpreter."""
import argparse
import csv
from pathlib import Path
import struct
import sys

from elftools.elf.elffile import ELFFile
import numpy as np
from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB
from unicorn.arm_const import (
    UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC, UC_ARM_REG_LR, UC_ARM_REG_PC,
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP, UC_CPU_ARM_MAX,
)

FLASH, STACK, SRAM = 0x08000000, 0x20000000, 0x24000000
STOP, IN, OUT = FLASH + 0x20000, SRAM + 0x10000, SRAM + 0x12000


class Replay:
    def __init__(self, path):
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        self.cpu.ctl_set_cpu_model(UC_CPU_ARM_MAX)
        for address, size in ((FLASH, 0x21000), (STACK, 0x20000), (SRAM, 0x20000)):
            self.cpu.mem_map(address, size)
        self.cpu.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
        self.cpu.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        with path.open("rb") as stream:
            elf = ELFFile(stream)
            for segment in elf.iter_segments(type="PT_LOAD"):
                if segment["p_filesz"]:
                    self.cpu.mem_write(segment["p_vaddr"], segment.data())
            self.symbols = {symbol.name: symbol["st_value"]
                            for symbol in elf.get_section_by_name(".symtab").iter_symbols()}

    def call(self, name, *args):
        for reg, val in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2), args):
            self.cpu.reg_write(reg, val)
        self.cpu.reg_write(UC_ARM_REG_SP, STACK+0x20000)
        self.cpu.reg_write(UC_ARM_REG_LR, STOP|1)
        self.cpu.emu_start(self.symbols[name]|1, STOP, count=20_000_000)
        if self.cpu.reg_read(UC_ARM_REG_PC) != STOP:
            raise ValueError(f"{name} did not return")
        return self.cpu.reg_read(UC_ARM_REG_R0)

    def render(self, wave):
        self.cpu.mem_write(IN, wave.astype("<f4").tobytes())
        self.call("render_block", IN, OUT, len(wave))
        return struct.unpack(f"<{len(wave)}f", self.cpu.mem_read(OUT, 4*len(wave)))

    def profile(self, rate, name, peak, blocks):
        self.call("reset_circuit")
        frames = rate // 1000
        t = np.arange(frames*(48+blocks))/rate
        if name == "997 Hz":
            audio = peak*np.sin(2*np.pi*997*t)
        else:
            audio = peak*(.65*np.sin(2*np.pi*137*t)+.35*np.sin(2*np.pi*7300*t))
        for frame in audio[:frames*48].reshape(-1, frames):
            self.render(frame)

        instructions = 0

        def count(_cpu, _address, _size, _user):
            nonlocal instructions
            instructions += 1

        before = [self.call(key) for key in ("iterations", "unsettled", "rejected")]
        hook = self.cpu.hook_add(UC_HOOK_CODE, count)
        # Previously translated warm-up blocks were built without the hook.
        self.cpu.ctl_flush_tb()
        peak_count = 0
        for frame in audio[frames*48:].reshape(-1, frames):
            instructions = 0
            values = self.render(frame)
            if not np.isfinite(values).all():
                raise ValueError("Nonfinite ARM output")
            peak_count = max(peak_count, instructions)
        self.cpu.hook_del(hook)
        self.cpu.ctl_flush_tb()
        after = [self.call(key) for key in ("iterations", "unsettled", "rejected")]
        return peak_count, (peak_count+1)//2, *(a-b for a, b in zip(after, before))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("rate", type=int)
    parser.add_argument("profile")
    parser.add_argument("--blocks", type=int, choices=(4, 8, 16), default=8)
    args = parser.parse_args()
    replay = Replay(args.elf)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("build", "internal_rate_hz", "input", "peak_v", "measured_blocks",
                     "peak_instructions_per_ms", "ideal_dual_issue_cycle_bound", "iterations",
                     "unsettled", "rejected"))
    for name in ("997 Hz", "137+7300 Hz"):
        for peak in (.00014142, .02828427, .56568542):
            writer.writerow((args.profile, args.rate, name, peak, args.blocks,
                             *replay.profile(args.rate, name, peak, args.blocks)))
