"""Create a deterministic archive and manifest from offline oracle captures."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

NAMES=('linear','sweep','amplitude','port','memory','fault','intervention',
       'convergence-192000','convergence-384000','convergence-768000')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def archive(capture,lab,out):
    manifest = {'reference':'0a8e5a598fb34682771a0e645fdc7b225a7b8c90',
                'main':'767a3c402b972fc20df8aea0729adf794f4b7a38',
                'training_internal_hz':384000,'playback_hz':48000,'playback_inner_hz':192000,
                'units':'Centered model volts and amperes. Op-amp physical midpoint 4.5 V; clip/Filter/jack ground referenced. Playback jack = V / 4. Input is commanded V before the original ±4 V containment.',
                'phasor':'peak, cosine basis; resampled-to-coherent frequency recorded. Zero-phase sine stimulus.',
                'calibration':'model input V peak, per declared sine component, and signed source samples in time-series',
                'cases':{}}
    files={}
    for stem in NAMES:
        name=stem+'.csv'
        b=(capture/name).read_bytes()
        if b.count(b'\n')<2: raise ValueError('Missing '+name)
        files[name]=b
        manifest['cases'][name]=dict(rows=b.count(b'\n')-1,sha256=sha(b))
    for source in ('probe.cpp','PLAN.md'):
        files[source]=(lab/source).read_bytes()
    files['manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    with ZipFile(out,'w') as z:
        for name,data in sorted(files.items()):
            info=ZipInfo('Parable-LabRAT-REC014-Virtual-Lab-v1/'+name,(2026,11,30,0,0,0))
            info.compress_type=ZIP_DEFLATED
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data)
    with ZipFile(out) as z:
        if z.testzip(): raise ValueError('Bad ZIP')
    print(sha(out.read_bytes()),out.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','lab','out'):p.add_argument(name,type=Path)
    a=p.parse_args()
    archive(a.capture,a.lab,a.out)
