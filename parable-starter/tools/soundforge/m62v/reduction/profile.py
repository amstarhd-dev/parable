"""Run linked M7-targeted code with both output ports and the full resampler."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import struct
import sys

import numpy as np
from elftools.elf.elffile import ELFFile
from unicorn import UC_HOOK_CODE

from validate import candidate
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from replay import Replay, IN, OUT


def render(replay, inputs):
    replay.cpu.mem_write(IN,inputs.astype("<f4").tobytes())
    replay.call("render_block",IN,OUT,len(inputs))
    return np.array(struct.unpack(f"<{2*len(inputs)}f",replay.cpu.mem_read(OUT,8*len(inputs)))).reshape(-1,2)


def run(build, output):
    with output.open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(("factor","stimulus","peak_input_v","blocks","peak_instructions",
                        "ideal_2issue_floor_cycles","peak_vdiv_in_same_block","linked_flash_b",
                        "static_ram_b","host_arm_peak_delta_v","physical_cycles"))
        for factor in (1,2,4):
            path=build/f"reduced{factor}.elf"
            replay=Replay(path)
            with path.open("rb") as stream:
                elf=ELFFile(stream)
                flash=sum(s["sh_size"] for s in elf.iter_sections() if s["sh_name"] and
                          s.name in (".text",".data"))
                ram=sum(s["sh_size"] for s in elf.iter_sections() if s.name in (".bss",".data"))
            t=np.arange(48*90)/48000
            base=np.sin(2*np.pi*997*t)
            mix=.65*np.sin(2*np.pi*137*t)+.35*np.sin(2*np.pi*7300*t)
            cases=[("quiet",np.zeros_like(t)),("linear",.000141421*base),
                   ("limit",.028284*base),("clip",.565685*base),
                   ("two-tone",1.5*mix),("repeated",np.where((t<.01)|((t>.025)&(t<.046)),1,.001)*base)]
            # M7 VDIV.F32 Thumb-2 low byte varies with register allocation.
            # Count by the VDIV coprocessor opcode masks in the linked code.
            instructions=Counter()
            divide={}
            def count(cpu,address,size,user):
                instructions["all"]+=1
                if size==4:
                    if address not in divide:
                        hi,lo=struct.unpack("<HH",cpu.mem_read(address,4))
                        divide[address]=(hi&0xffb0)==0xee80 and (lo&0x0e50)==0x0a00
                    instructions["vdiv"]+=divide[address]
            hook=replay.cpu.hook_add(UC_HOOK_CODE,count)
            for label,x in cases:
                replay.call("reset_circuit")
                observed=[]
                y=[]
                for block in x.reshape(-1,48):
                    instructions.clear()
                    y.append(render(replay,block))
                    observed.append((instructions["all"],instructions["vdiv"]))
                y=np.concatenate(y)
                host=candidate(build/f"host{factor}",x.astype(np.float32))[:,:2]
                delta=float(np.max(abs(y-host)))
                if not np.isfinite(y).all():
                    raise ValueError("Nonfinite linked output")
                n,d=max(observed)
                writer.writerow((factor,label,max(abs(x)),len(observed),n,(n+1)//2,d,flash,ram,delta,""))
            replay.cpu.hook_del(hook)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("build",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    run(a.build,a.output)
