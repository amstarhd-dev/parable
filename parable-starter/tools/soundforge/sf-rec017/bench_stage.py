"""Stage a native comparison image using the exact REC016 bench closure."""
import argparse
import hashlib
from pathlib import Path
from stage import stage,one

PINS={'build.py':'62ebb40e9462040eacce4e567387a38289cffa9495b9fefc42d17d6bdd8a75ea','fixture.cpp':'d97709eefe8382e5a527b333af78046906ceb45ebc1c20a8e32bbc18750ea0d0','audit.cpp':'734feabfbd5a806992b28307587b6e3a10f401d45e64da95427b465d4c15b9ed',
      'Makefile':'12a4225d125e5dc7c6d6362133e2577fa9cd513917669c1782a0909583d2b9f6','audit.py':'de9cc7b069e6afd21e5b690fb74323bbcccb9a0eccb9800c0409236209c112b8','audit.ld':'29363940a2433ccab5c1872d044cb119dcbee99d267675f71fb545c82fd1be74'}


def prepare(frozen,out,mode):
    stage(frozen,out)
    bench=out/'bench'
    bench.mkdir(exist_ok=True)
    model='true,true,true,'+str(mode)
    for n,d in PINS.items():
        b=(frozen/'bench'/n).read_bytes()
        if hashlib.sha256(b).hexdigest()!=d:raise ValueError('Wrong bench pin '+n)
        s=b.decode()
        if n in ('fixture.cpp','audit.cpp'):
            s=one(s,'BehavioralMuff<true,true,true>','BehavioralMuff<'+model+'>')
        if n=='audit.py':
            s=one(s,'BehavioralMuffILb1ELb1ELb1EE7processEf',
                  'BehavioralMuffILb1ELb1ELb1ELj'+str(mode)+'EE7processEf')
        if n=='build.py':
            # Every physical diagnostic callback must be unprofiled. Keep
            # the pinned callback-wide DWT, containment and live gate.
            anchor='    return original,live'
            unprofiled=r'''    live=r.replace(live,'    const bool profile = synthetic && stats.blocks % 32 == 0;',
                   '    constexpr bool profile = false;')
    profile_report=live.index('    if (test) {\n        const auto groups =')
    report_end=live.index('\n}',profile_report)
    live=live[:profile_report]+live[report_end+1:]
'''
            s=one(s,anchor,unprofiled+anchor)
            s=one(s,'"BehavioralMuff<true,true,true>"','"BehavioralMuff<'+model+'>"')
            s=one(s,'behavioral-big-muff-rec016-','behavioral-big-muff-rec017-mode'+str(mode)+'-')
            rate = '192000' if mode == 3 else '96000'
            s=one(s,'nonlinear_hz=192000','nonlinear_hz='+rate+
                  ',stage_rates_hz='+('[96000,192000,192000,96000]' if mode==3 else '[96000]*4'))
            if mode==3:
                s=one(s,"['-DREC015_CORRECTION']","['-DREC015_CORRECTION','-DREC017_CORRECTION']")
        (bench/n).write_text(s)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('frozen','out'):p.add_argument(k,type=Path)
    p.add_argument('mode',type=int,choices=(1,2,3))
    a=p.parse_args();prepare(a.frozen,a.out,a.mode)
