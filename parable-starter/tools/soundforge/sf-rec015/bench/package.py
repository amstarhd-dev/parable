"""Keep the exact REC014 flash safety checks and qualify the standalone Muff."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

PREVIOUS='Parable-LabRAT-Seed3-REC014-v1/'
ROOT='Parable-Big-Muff-Seed3-REC015-v1/'
OLD_ZIP='8dd4083d74299ec66705d45df634488e73daec1f30076fa1f1bfaa527bfe5cc4'
OLD_BUILD='5799c9a7abf9756b762ba4939ec7cae165f84b0d4abd9d579e7a1ccc3f8a6430'
OLD_BIN='23a3b1e83911efcf769a611327ba9a3f79d0f0071331d6a768f5ebea7636f166'
OLDER=[
    dict(name='exact PR116 TS808 behavioral',bytes=107640,
         sha256='2aa9403132243441f59f0a8b09fad131c12b5262fabd01c3c496f185ba73e619'),
    dict(name='exact PR114 TS808 comparison',bytes=130720,
         sha256='66c9100a0afc011e94d8cc034697196669b96a2c7ea730593502e3acad700eb0'),
]
NEW='muff_behavior_seed3.bin'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def qualifier(qualification,cost,fixture):
    q=json.loads(qualification.read_text())
    if q['candidate']!='b' or q['host_output_pass'] is not True:
        raise ValueError('Host fidelity gate failed')
    c=rows(cost)
    if len(c)!=9 or any(not 0<int(r['peak_kernel_isa_steps'])<=2*158400 for r in c):
        raise ValueError('Missing native cost evidence or excessive ideal issue lower bound')
    startup=rows(fixture)
    if len(startup)!=3 or any(int(r['samples'])!=224 or int(r['faults']) or
            not 0<=float(r['peak_normalized'])<=1e-5 or not float(r['relative_rms_db'])<=-80
            for r in startup):
        raise ValueError('Native startup gate failed')


def package(board,prior,qualification,cost,fixture,out):
    qualifier(qualification,cost,fixture)
    if sha(prior.read_bytes())!=OLD_ZIP:
        raise ValueError('Wrong PR118 bench kit')
    with ZipFile(prior) as z:
        names=('manifest.json','rat_behavior_seed3.bin','RUN_LABRAT.command','transport.py',
               'runner.py','seed3_runner.py','hardware.py')
        files={n:z.read(PREVIOUS+n) for n in names}
    old_manifest=files.pop('manifest.json')
    old=json.loads(old_manifest)
    previous=files.pop('rat_behavior_seed3.bin')
    if (old['build_id']!=OLD_BUILD or old['allowed_prior_apps']!=OLDER or
            old['bin_sha256']!=OLD_BIN or len(previous)!=108624 or sha(previous)!=OLD_BIN):
        raise ValueError('Wrong prior installed-application allowlist')
    helpers={k:sha(files[k]) for k in ('seed3_runner.py','hardware.py')}
    if helpers!=old['host_helpers_sha256']:
        raise ValueError('Predecessor helper checksums mismatch')
    current=(board/'build'/NEW).read_bytes()
    m=json.loads((board/'build.json').read_text())
    if len(current)!=m['bin_bytes'] or not 8<len(current)<=131072 or sha(current)!=m['bin_sha256']:
        raise ValueError('Wrong native image')
    if m['profile']!='behavioral-big-muff-rec015-b' or m['preset_address']!='0x20000000':
        raise ValueError('Unexpected boot layout or candidate')
    m.update(dfu_serial=old['dfu_serial'],host_helpers_sha256=helpers,predecessor_build_id=OLD_BUILD,
             predecessor_kit_sha256=OLD_ZIP,
             allowed_prior_apps=[dict(name='exact PR118 behavioral LabRAT',bytes=len(previous),sha256=OLD_BIN),*OLDER],
             qualification_sha256=sha(qualification.read_bytes()),cost_sha256=sha(cost.read_bytes()),
             fixture_sha256=sha(fixture.read_bytes()))
    manifest=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    launch=files.pop('RUN_LABRAT.command').decode()
    if launch.count(sha(old_manifest))!=1:raise ValueError('Missing previous manifest pin')
    files['RUN_BIG_MUFF.command']=launch.replace(sha(old_manifest),sha(manifest)).encode()
    files['transport.py']=files['transport.py'].decode().replace('rat_behavior_seed3.bin',NEW).replace(
        'Wrong behavioral LabRAT build or board readiness','Wrong behavioral Big Muff build or board readiness').encode()
    files['runner.py']=files['runner.py'].decode().replace('RUN_LABRAT.command','RUN_BIG_MUFF.command').replace(
        "'LabRAT-Seed3-'", "'Big-Muff-Seed3-'").replace("else 'LabRAT'", "else 'Big Muff'").replace(
        'bypass/LabRAT','bypass/Big Muff').replace('for Distortion','for Sustain').replace(
        'live, Distortion','live, Sustain').replace('or q/Q to stop audio.', 'or q/Q to stop audio. Enter o for wet audio.').encode()
    files.update({'manifest.json':manifest,NEW:current,'README.md':Path(__file__).with_name('BENCH.md').read_bytes(),
                  'sections.txt':(board/'sections.txt').read_bytes(),'kernel-isa.csv':cost.read_bytes(),
                  'startup.csv':fixture.read_bytes()})
    files['SHA256SUMS']=''.join(sha(x)+'  '+k+'\n' for k,x in sorted(files.items())).encode()
    dest=out/('parable-big-muff-seed3-rec015-v1-'+m['build_id'][:8]+'.zip')
    with ZipFile(dest,'w') as z:
        for name,b in sorted(files.items()):
            item=ZipInfo(ROOT+name,(2026,11,30,0,0,0))
            item.compress_type=ZIP_DEFLATED
            item.create_system=3
            item.external_attr=(0o100755 if name.endswith('.command') else 0o100644)<<16
            z.writestr(item,b)
    with ZipFile(dest) as z:
        if z.testzip():raise ValueError('CRC failure')
    print(sha(dest.read_bytes()),dest.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    names=('board','prior','qualification','cost','fixture','out')
    for name in names:p.add_argument(name,type=Path)
    a=p.parse_args()
    package(*(getattr(a,n) for n in names))
