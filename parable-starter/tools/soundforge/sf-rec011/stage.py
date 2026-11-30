"""Add research-only rate variants to the byte-verified PR110 scratch build."""
import argparse
import hashlib
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent
BASE='406d9259cdda4be85b3b12b47f8945bcc5b48c76'
BIN='c1c6cd42601dc29c96b95167ffd9c30a1f980c4537e640876b7ec4a93af72112'


def stage(prior,out):
    if hashlib.sha256((prior/'build/rat_comp.bin').read_bytes()).hexdigest()!=BIN:
        raise ValueError('Frozen PR110 build did not reproduce')
    out.mkdir()
    for name in ('parable_rat.cpp','parable_rat.h','rat_circuit_math.h','recovered.h'):
        shutil.copyfile(prior/name,out/name)
    shutil.copyfile(HERE/'rate.h',out/'rate.h')
    with (out/'parable_rat_rate.cpp').open('wb') as f:
        f.write((prior/'parable_rat.cpp').read_bytes())
        f.write((HERE/'rate.inc').read_bytes())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pr110_build',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    stage(a.pr110_build,a.out)
