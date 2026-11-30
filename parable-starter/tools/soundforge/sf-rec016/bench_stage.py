"""Derive an experimental native image from the pinned REC015 bench closure."""
import argparse
from pathlib import Path

from stage import stage, one

PINS={'build.py':'e6255a7444e23c20b99ba3f0c76e710c63beb9357577188f216a6d77339d031b','fixture.cpp':'41a83922190b3ba647e16dc131d6e9510706091f312ca49ad411e112853130f2','audit.cpp':'4e57d5baf429d8b31e17da5edccf925ff4ef792d034ee57e9739118e7f2a30f6',
      'Makefile':'12a4225d125e5dc7c6d6362133e2577fa9cd513917669c1782a0909583d2b9f6','audit.py':'2185f674fda67646b16513868b035799a91d0dfdd1f3e763d11eb8189c77eb9e','audit.ld':'29363940a2433ccab5c1872d044cb119dcbee99d267675f71fb545c82fd1be74'}

def build_support(frozen,out,cost_only=False):
    import hashlib
    stage(frozen,out)
    bench=out/'bench'
    bench.mkdir(exist_ok=True)
    model='true,false,true' if cost_only else 'true,true,true'
    for name,expected in PINS.items():
        src=(frozen/'bench'/name).read_bytes()
        if hashlib.sha256(src).hexdigest()!=expected:raise ValueError('Wrong pin for '+name)
        s=src.decode()
        if name in ('fixture.cpp','audit.cpp'):
            s=one(s,'BehavioralMuff<true>','BehavioralMuff<'+model+'>')
        if name=='audit.py':
            s=one(s,'BehavioralMuffILb[01]EE7processEf',
                'BehavioralMuffILb1ELb'+('0' if cost_only else '1')+'ELb1EE7processEf')
        if name=='build.py':
            s=one(s,'    return original,live','    live=live.replace("BehavioralMuff<true>","BehavioralMuff<'+model+'>")\n    return original,live')
            s=one(s,'behavioral-big-muff-rec015-','behavioral-big-muff-rec016-')
        (bench/name).write_text(s)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('frozen',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--cost-only',action='store_true')
    a=p.parse_args()
    build_support(a.frozen,a.out,a.cost_only)
