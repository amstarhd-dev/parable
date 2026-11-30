"""Compare native stopped prepare and processing against the actual host fixture."""
import argparse
import importlib.util
import math
from pathlib import Path
import re
import struct

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('prior','elf','fixture'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    spec=importlib.util.spec_from_file_location('prior',a.prior)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    arm=module.Image(a.elf)
    expected=[float.fromhex(v) for v in re.findall(r'(-?0x[\da-f.]+p[+-]\d+)f',a.fixture.read_text())]
    frames=224
    if len(expected)!=frames*3:
        raise ValueError('Fixture length differed')
    peak=square=energy=0.
    print('gain_index,samples,peak_normalized,relative_rms_db,faults',flush=True)
    for i in range(3):
        arm.cpu.reg_write(UC_ARM_REG_R0,i)
        arm.cpu.reg_write(UC_ARM_REG_SP,module.STACK+0x20000)
        arm.cpu.reg_write(UC_ARM_REG_LR,module.STOP|1)
        arm.cpu.emu_start(arm.symbols['ts808_prepare_fixture']|1,module.STOP,count=800_000_000)
        if arm.cpu.reg_read(UC_ARM_REG_PC)!=module.STOP:
            raise RuntimeError('ARM fixture did not return')
        actual=struct.unpack('<'+str(frames)+'f',arm.cpu.mem_read(arm.symbols['startup_output'],4*frames))
        faults,=struct.unpack('<I',arm.cpu.mem_read(arm.symbols['startup_faults'],4))
        signal=expected[i*frames:(i+1)*frames]
        errors=[x-y for x,y in zip(actual,signal)]
        error=max(map(abs,errors))
        ee=sum(x*x for x in errors)
        ss=sum(x*x for x in signal)
        rho=math.sqrt(ee/ss)
        print(i,frames,error,20*math.log10(max(rho,1e-15)),faults,sep=',',flush=True)
        if not all(math.isfinite(x) for x in actual) or faults:
            raise ValueError('Invalid ARM fixture')
        peak=max(peak,error);square+=ee;energy+=ss
    if not (peak<=1e-5 and square<=1e-8*energy):
        raise ValueError('ARM startup differs from host fixture')


if __name__=='__main__':
    main()
