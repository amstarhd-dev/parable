"""Attribute the exact linked callback in an ISA interpreter, with no cycle model."""
import argparse

from collections import Counter, defaultdict
import csv
import importlib.util
import math
from pathlib import Path
import re
import struct
import subprocess
import sys

from elftools.elf.elffile import ELFFile
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ


def labels(elf, arm, source):
    lines=source.read_text().splitlines()
    def line(text):
        return next(i for i,s in enumerate(lines,1) if text in s)
    predict=(line('auto q4=input_'),line('wiper=input_.commit'))
    split_labels = {}
    if 'split_.tone.push' in source.read_text():
        try:
            bridge_start=line('const float midpoint=.375f')
        except StopIteration:
            pass
        else:
            for a,b,group in [
                (line('    // Q4 steps at'),bridge_start-1,'Q4 and Q3 load prediction'),
                (bridge_start,line('    // C3 load remains')-1,'Q4 bridge'),
                (line('const float clipped=first_.advanceSample(w,'),line('const float clipped=first_.advanceSample(w,'),'Q3'),
                (line('const float tone=second_.advanceSample(clipped,split_.c3)'),line('split_.tone.push(tone);'),'Q2 and Tone'),
                (line('return recovery_.advanceSample(halfDown(split_.tone.read()));'),line('return recovery_.advanceSample(halfDown(split_.tone.read()));'),'Q1 bridge / Q1'),
            ]:
                split_labels.update((n,group) for n in range(a,b+1))
    q3=line('clipped=first_.advanceSample(wiper')
    q2=line('const float tone=second_.advanceSample')
    q1=line('return recovery_.advanceSample(tone)')
    share=next(((i,line('clipped=first_.commit(wiper')) for i,s in enumerate(lines,1)
                if 'auto actual=q3' in s),(-1,-1))
    original_up=(line('float p0=0,p1=0'),line('p0+=s[24]'))
    low_up=next(((i,line('bridge_.midInput.push(2*even)')) for i,s in enumerate(lines,1)
                 if 'float even=0,odd=0' in s),(-1,-1))
    direct_up=(line('float even=0,odd=0'),line('odd+=s[24]')) if any('odd+=s[24]' in s for s in lines) else (-1,-1)
    # GCC may attribute fused or hoisted instructions to an adjacent line.
    # Read its whole inline chain and retain an explicit misc category.
    listing=subprocess.check_output([str(arm/'arm-none-eabi-objdump'),'-d',str(elf)],text=True)
    addresses=re.findall(r'^\s+([0-9a-f]+):\s+[0-9a-f]{4}',listing,re.M)
    proc=subprocess.run([str(arm/'arm-none-eabi-addr2line'),'-e',str(elf),'-a','-f','-i','-C'],
                        input='\n'.join(addresses),text=True,capture_output=True,check=True)
    result={}
    chains={}
    current=None
    for line in proc.stdout.splitlines():
        if re.fullmatch(r'0x[0-9a-f]+',line):
            current=int(line,16)
            chains[current]=[]
        elif current is not None:chains[current].append(line)
    for address,chain in chains.items():
        region='callback / other'
        operation='other'
        stage=None
        for line in chain:
            m=re.search(r'Cell<\d+u, \d+u, ([0-3])u>',line)
            if m:stage=int(m[1]);break
        stage_line=None
        for func,at in zip(chain[::2],chain[1::2]):
            m=re.search(r'/behavior\.cpp:(\d+)',at)
            if '::stage(float)' in func and m: stage_line=int(m[1])
        split_line=next((int(m[1]) for f,at in zip(chain[::2],chain[1::2])
                         if '::splitStage(' in f and (m:=re.search(r'/behavior\.cpp:(\d+)',at))),None)
        if split_line is not None and split_line in split_labels:
            region=split_labels[split_line]
        elif stage_line is not None:
            if predict[0]<=stage_line<=predict[1]:region='Q4 and Q3 load prediction'
            elif stage_line==q3 or share[0]<=stage_line<=share[1]:region='Q3'
            elif stage_line==q2:region='Q2 and Tone'
            elif stage_line==q1:region='Q1'
            else:region='stage boundary / other'
        elif stage is not None:region=('Q4 and Q3 load prediction','Q3','Q2 and Tone','Q1')[stage]
        elif any('::decimate()' in s or 'halfDown' in s for s in chain):region='output FIR'
        elif any('halfUpOdd' in s for s in chain):region='input FIR'
        elif any('::process(float)' in s for s in chain):
            region='kernel guards and rings'
            for at in chain[1::2]:
                m=re.search(r'/behavior\.cpp:(\d+)',at)
                if m and any(a<=int(m[1])<=b for a,b in (original_up,low_up,direct_up)):
                    region='input FIR'
        if region in ('Q4 and Q3 load prediction','Q3','Q2 and Tone','Q1'):
            if any('lookup<' in s or '::branchCurrent(' in s or 'averaged' in s or 'primitive' in s for s in chain):operation='lookup'
            elif any('::commit(' in s for s in chain):operation='state / observation'
            elif any('::open(' in s for s in chain):operation='linear projection'
        result[address]=(region,operation)
    return result


def profile(elf, setup, arm, legacy, source):
    import_spec=importlib.util.spec_from_file_location('trace',legacy)
    p=importlib.util.module_from_spec(import_spec)
    import_spec.loader.exec_module(p)
    regions=labels(elf,arm,source)
    with elf.open('rb') as f:
        symbols={s.name:s for s in ELFFile(f).get_section_by_name('.symtab').iter_symbols()}
    pick=lambda suffix:next(s for s in symbols if s.endswith(suffix))
    callback=next(s for s in symbols if re.search(r'_15audioEP',s))
    presets=pick('7presetsE')
    signal, synth, wet, stats=[pick(s) for s in ('8stimulusE','9syntheticE','3wetE','5statsE')]
    gain,index=[pick(s) for s in ('12selectedGainE','13stimulusIndexE')]
    emit=csv.writer(sys.stdout,lineterminator='\n')
    emit.writerow(('sustain','input_V','frames','region','operation','instructions','read_bytes',
                   'write_bytes','preset_read_bytes','preset_write_bytes'))
    for pos,knob in enumerate((.05,.5,.95)):
        bits=subprocess.check_output([str(setup),str(knob)])
        if len(bits)*3!=symbols[presets]['st_size']:raise ValueError('Preset layout')
        for peak in (.025,.2,.4):
            m=p.Image(elf)
            m.cpu.mem_map(0xe0001000,0x1000)
            storage=m.symbols[presets]
            def put(name, data):m.cpu.mem_write(m.symbols[name],data)
            m.cpu.mem_write(storage+pos*len(bits),bits)
            put(wet,b'\1'); put(synth,b'\1')
            put(stats,struct.pack('<I',1)) # unprofiled path
            put(pick('8deadlineE'),struct.pack('<I',480000))
            put(gain,struct.pack('<I',pos));put(index,bytes(4))
            x=[peak*(.65*math.sin(2*math.pi*700*n/48000)+.35*math.sin(2*math.pi*7300*n/48000)) for n in range(480)]
            put(signal,struct.pack('<480f',*x))
            output=0x24030000
            m.cpu.mem_write(output,struct.pack('<II',output+16,output+256))
            for _ in range(10): m.call(callback,[output,output,48],[])
            c=defaultdict(Counter)
            current=None
            def code(cpu,pc,size,user):
                nonlocal current
                current=c[regions.get(pc,('callback / other','other'))]
                current['instructions']+=1
            def memory(cpu,access,addr,size,value,user):
                k='read_bytes' if access==UC_MEM_READ else 'write_bytes'
                current[k]+=size
                if storage<=addr<storage+3*len(bits):current['preset_'+k]+=size
            m.cpu.hook_add(UC_HOOK_CODE,code)
            m.cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,memory)
            m.cpu.ctl_flush_tb()
            m.call(callback,[output,output,48],[])
            for group,r in sorted(c.items()):
                emit.writerow((knob,peak,48,*group,*(r[k] for k in ('instructions','read_bytes',
                                     'write_bytes','preset_read_bytes','preset_write_bytes'))))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('elf','setup','arm','legacy','source'):parser.add_argument(k,type=lambda s:Path(s).resolve())
    a=parser.parse_args()
    profile(a.elf,a.setup,a.arm,a.legacy,a.source)
