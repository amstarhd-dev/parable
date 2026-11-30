"""Check actual linked DWT boundaries with an instruction-count test clock."""
import argparse
from pathlib import Path
import struct

from trace import generate

DWT=0xe0001004
TIMING=0x24037000


def test(image, optimized):
    cpu=image.cpu
    effect=0x24030000
    prefix='_ZN7parable3dsp12RecoveredRat'
    proc=prefix+('12processTunedEf' if optimized else '7processEf')
    prof=prefix+('19processTunedProfileEfRNS0_14RecoveryTimingE' if optimized else
                 '14processProfileEfRNS0_14RecoveryTimingE')
    cfg=prefix+'9configureEfNS0_11RatControlsE'
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_S0

    def prepare():
        cpu.mem_write(effect,bytes(0x4000))
        image.call(cfg,(effect,),(48000,.35,.5,.7))
        if cpu.reg_read(UC_ARM_REG_R0)!=1:
            raise RuntimeError('Prepare failed')

    signal=[.2*(1 if n%11<5 else -1) for n in range(480+48)]
    prepare()
    expected=[]
    for x in signal:
        image.call(proc,(effect,),(x,))
        expected.append(cpu.reg_read(UC_ARM_REG_S0))

    prepare()
    for x in signal[:480]:
        image.call(proc,(effect,),(x,))
    cpu.mem_map(DWT & ~0xfff,0x1000)
    steps=0
    reads=0

    def step(*_):
        nonlocal steps
        steps+=1

    def clock(uc,_kind,address,size,_value,_user):
        nonlocal reads
        if size!=4 or address!=DWT:
            raise RuntimeError('Wrong clock read')
        reads+=1
        uc.mem_write(address,struct.pack('<I',steps))

    hooks=[cpu.hook_add(UC_HOOK_CODE,step),
           cpu.hook_add(UC_HOOK_MEM_READ,clock,begin=DWT,end=DWT+3)]
    cpu.ctl_flush_tb()
    for x,y in zip(signal[480:],expected[480:]):
        image.call(prof,(effect,TIMING),(x,))
        if cpu.reg_read(UC_ARM_REG_S0)!=y:
            raise RuntimeError('Profiling changed output arithmetic')
    up,pre,clip,down,pairs=struct.unpack('<5I',bytes(cpu.mem_read(TIMING,20)))
    if reads!=960 or pairs!=480 or up+pre+clip+down>steps:
        raise RuntimeError('Clock accounting failed')
    return up,pre,clip,down,steps-(up+pre+clip+down),steps,pairs


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace',type=Path)
    p.add_argument('frozen',type=Path)
    p.add_argument('comparison',type=Path)
    a=p.parse_args()
    scope={'__name__':'trace_generated'}
    exec(compile(generate(a.trace),str(a.trace),'exec'),scope)
    Image=scope['Image']
    print('path,up,preamp,clip,down,residual,total,pairs')
    for name,path,optimized in (('published_PR108',a.frozen,False),
                                ('corrected_PR108',a.comparison,False),
                                ('corrected_optimized',a.comparison,True)):
        print(name+','+','.join(map(str,test(Image(path),optimized))))
