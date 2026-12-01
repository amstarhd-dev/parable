"""Replay native fixture and actual linked callbacks with inert DWT."""
import argparse
import csv
import hashlib
import importlib.util
import math
from pathlib import Path
import re
import struct
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_S0

TRACE = '0c1754ed9208beb6594248d70132ffeeaf21f825110a9e902d4d404c56dc6bf9'
CASES = ((.42,0),(1.,0),(1.,1))
LEVELS = (.025,.2,.8)
N = 768
DWT = 0xe0001000


def load(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=TRACE:
        raise ValueError('Unexpected ARM replay helper')
    spec=importlib.util.spec_from_file_location('trace',path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.Image


def fixture(image, expected):
    rows = csv.writer(sys.stdout,lineterminator='\n')
    rows.writerow(('mode','register','leaky','samples','peak_error_FS','relative_RMS_dB','faults'))
    values = [float.fromhex(x) for x in re.findall(r'(-?0x[\da-f.]+p[+\-]\d+)f',expected.read_text())]
    if len(values)!=N*len(CASES):
        raise ValueError('Fixture length')
    for i,(r,f) in enumerate(CASES):
        image.call('loc_fixture',[i],[])
        samples = struct.unpack(f'<{N}f',image.cpu.mem_read(image.symbols['loc_fixture_output'],4*N))
        faults, = struct.unpack('<I',image.cpu.mem_read(image.symbols['loc_fixture_faults'],4))
        reference = values[i*N:(i+1)*N]
        if any(not math.isfinite(x) or abs(x)>1 for x in samples):
            raise ValueError('Fixture containment')
        diff = [a-b for a,b in zip(samples,reference)]
        peak = max(map(abs,diff))
        ratio = math.sqrt(sum(x*x for x in diff)/sum(x*x for x in reference))
        if faults or peak>1e-5 or ratio>1e-4:
            raise ValueError('Native fixture differs')
        rows.writerow((i,r,f,N,peak,20*math.log10(max(ratio,1e-15)),faults))


def stimulus(peak):
    points=[]
    for n in range(4800):
        t=2*math.pi*n/48000
        contour=1 if n<1920 else 0 if n<2880 else .035
        points.append(peak*contour*(.59*math.sin(170*t)+.34*math.sin(4340*t)+.07*math.sin(7300*t)))
    return points


def audit(klass, elf):
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(('mode','register','leaky','nominal_input_peak_FS','frames','blocks_in_replay',
                     'kernel_peak_instructions','callback_peak_instructions','callback_mean_instructions'))
    for i,(r,f) in enumerate(CASES):
        for amp in LEVELS:
            m=klass(elf)
            m.cpu.mem_map(DWT,0x1000)
            def sym(fragment):
                return next(s for s in m.symbols if fragment in s)
            def write(name,data):
                m.cpu.mem_write(m.symbols[sym(name)],data)
            def number(name,value):
                write(name,struct.pack('<I',value))
            proc=sym('5audioEP')
            write('9syntheticE',b'\x01')
            number('6engineE',2+f)
            number('8deadlineE',480000)
            number('12selectedGainE',i)
            points=stimulus(amp)
            write('8stimulusE',struct.pack('<4800f',*points))
            m.call('loc_prepare',[f],[r])
            base=0x24030000
            m.cpu.mem_write(base,struct.pack('<II',base+16,base+16+192))
            sequence=(base,base,48)
            for _ in range(100):
                m.call(proc,sequence,[])
            callback=[]
            count=0
            def step(*_):
                nonlocal count
                count+=1
            m.cpu.hook_add(UC_HOOK_CODE,step)
            m.cpu.ctl_flush_tb()
            for _ in range(100):
                count=0
                m.call(proc,sequence,[])
                callback.append(count)
            if any(m.cpu.mem_read(base+16,384)) or m.cpu.mem_read(m.symbols[sym('8finishedE')],1)!=b'\0':
                raise ValueError('Callback did not remain muted and running')
            m.call('loc_prepare',[f],[r])
            kernels=[]
            for a in range(0,len(points),48):
                count=0
                for x in points[a:a+48]:
                    m.call('loc_process',[],[x])
                    y,=struct.unpack('<f',struct.pack('<I',m.cpu.reg_read(UC_ARM_REG_S0)))
                    if not math.isfinite(y) or abs(y)>1:
                        raise ValueError('Kernel containment')
                kernels.append(count)
            if max(callback)>192000:
                raise ValueError('Ideal dual-issue lower bound exceeds preferred budget')
            writer.writerow((i,r,f,amp,48,100,max(kernels),max(callback),sum(callback)//len(callback)))


def safety(klass,elf):
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(('mode','scripted_elapsed_cycles','counter_reads','muted_output','finished'))
    for engine in (2,3):
        for elapsed in (158400,158401,480000):
            m=klass(elf)
            m.cpu.mem_map(DWT,0x1000)
            def address(fragment):
                return next(v for s,v in m.symbols.items() if fragment in s)
            m.cpu.mem_write(address('6engineE'),struct.pack('<I',engine))
            m.cpu.mem_write(address('8deadlineE'),struct.pack('<I',480000))
            m.cpu.mem_write(address('12selectedGainE'),struct.pack('<I',1))
            m.cpu.mem_write(address('13requestedGainE'),struct.pack('<I',1))
            m.call('loc_prepare',[int(engine==3)],[.42])
            inp,out=0x24030000,0x24030400
            m.cpu.mem_write(inp,struct.pack('<II48f',inp+8,inp+8,*[.35*math.sin(n*.19) for n in range(48)]))
            m.cpu.mem_write(out,struct.pack('<II',out+8,out+8+192))
            reads=0
            def counter(cpu,_kind,addr,_size,_value,_data):
                nonlocal reads
                reads+=1
                if reads==50:
                    cpu.mem_write(addr,struct.pack('<I',elapsed))
            m.cpu.hook_add(UC_HOOK_MEM_READ,counter,begin=DWT+4,end=DWT+7)
            name=next(s for s in m.symbols if '5audioEP' in s)
            m.call(name,[inp,out,48],[])
            muted=not any(m.cpu.mem_read(out+8,384))
            finished=m.cpu.mem_read(address('8finishedE'),1)==b'\x01'
            if reads!=50 or muted!=(elapsed>158400) or finished!=muted:
                raise ValueError('Linked wet guard did not match scripted counter: '+str((reads,muted,finished)))
            writer.writerow((engine,elapsed,reads,int(muted),int(finished)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace',type=Path)
    parser.add_argument('elf',type=Path)
    parser.add_argument('command',choices=('startup','isa','safety'))
    parser.add_argument('expected',type=Path,nargs='?')
    a=parser.parse_args()
    image=load(a.trace)
    if a.command=='startup':
        fixture(image(a.elf),a.expected)
    elif a.command=='safety':
        safety(image,a.elf)
    else:
        audit(image,a.elf)
