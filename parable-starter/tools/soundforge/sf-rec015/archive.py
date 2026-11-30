"""Build a deterministic machine-readable archive of the frozen observations."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

files=('linear','sweep','amplitude','port','memory','sustain','fault-tone','fault-time',
       'convergence-192000','convergence-384000')
prefix='Parable-Big-Muff-REC015-Virtual-Lab-v1/'


def zip_item(name):
    item=ZipInfo(prefix+name,(2026,11,30,0,0,0))
    item.compress_type=ZIP_DEFLATED
    item.create_system=3
    item.external_attr=0o100644<<16
    return item


def archive(data,source,out,receipt):
    manifest=dict(original='bdecc9db45806db6befcb34fbc064671e5146788',
                  main='767a3c402b972fc20df8aea0729adf794f4b7a38',sample_rate_hz=384000,
                  playback_rate_hz=48000,playback_solver_hz=192000,units='V, A, seconds',
                  calibration='Input is commanded volts before ±1 V input containment. Two-tone amplitude is per tone. Jack playback equals V/9.',
                  phasor='Peak, cosine basis. The actual coherent bin frequencies are in each row. Complex stage voltages subtract DC operating point.',
                  stage_order=['Q4','Q3','Q2','loaded tone','Q1','jack'],cases={})
    with ZipFile(out,'w') as z:
        for stem in files:
            name=stem+'.csv'
            checksum=hashlib.sha256()
            newlines=0
            with gzip.open(data/(name+'.gz'),'rb') as src,z.open(zip_item(name),'w') as dst:
                while b:=src.read(1<<20):
                    checksum.update(b)
                    newlines+=b.count(b'\n')
                    dst.write(b)
            if newlines<2:raise ValueError('Incomplete '+name)
            manifest['cases'][name]=dict(rows=newlines-1,sha256=checksum.hexdigest())
        for f in ('probe.cpp','PLAN.md'):
            z.writestr(zip_item(f),(source/f).read_bytes())
        b=(json.dumps(manifest,indent=2)+'\n').encode()
        z.writestr(zip_item('manifest.json'),b)
    with ZipFile(out) as z:
        if z.testzip():raise ValueError('Invalid ZIP')
    receipt.write_bytes(b)
    print(hashlib.sha256(out.read_bytes()).hexdigest(),out.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('data','source','out','receipt'):p.add_argument(k,type=Path)
    a=p.parse_args()
    archive(a.data,a.source,a.out,a.receipt)
