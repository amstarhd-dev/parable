"""Package a gated traceable bench kit using the exact PR122 transport."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

ROOT='Parable-Big-Muff-Seed3-REC017-v1/'
OLD='Parable-Big-Muff-Seed3-REC016-v1/'
PREVIOUS='29051d66c38598ad28c78621276da6e0405fc69949a0297dadca176841b6e18d'
PREVIOUS_BIN='8750f4e351311955fafd936ef4748c06c221465c898d8c598d57b6d12f7f78e2'
PREVIOUS_BUILD='5582bfe655912b79e78a468c236fd8001f627f9b41ed20c53b6bdddd290371b1'
IMAGE='muff_behavior_seed3.bin'
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))

def unprofiled_runner(source):
    # Transport, manifest identity and flash sequencing remain pinned.
    for before,after in (
        ("PROFILE_BLOCKS = (BLOCKS - 1) // 32 + 1\n",""),
        ("rows = profiles = maximum = 0","rows = maximum = 0"),
        ("'TS808_ROW ', 'TS808_PROFILE ', 'TS808_END '","'TS808_ROW ', 'TS808_END '"),
        ("rows == profiles == 9","rows == 9"),
        ("rows < 9 and rows == profiles and","rows < 9 and"),
        ("BLOCKS - PROFILE_BLOCKS","BLOCKS"),
    ):
        if source.count(before)!=1:
            raise ValueError('Changed pinned runner anchor '+before)
        source=source.replace(before,after)
    start=source.index("        if line.startswith('TS808_PROFILE '):")
    end=source.index("        if f['mode'] != 'diag':",start)
    return source[:start]+source[end:]


def package(image,data,prior,out):
    qual=data/'qualification.json'
    native=data/'arm-3.json'
    cost=data/'isa-3.csv'
    fixture=data/'startup.csv'
    results=json.loads(qual.read_text())
    if not (results['mode']=='split' and results['host_output_pass'] is True):
        raise ValueError('Split candidate host gates')
    if results['peak_kernel_isa_steps']!=max(int(x['peak_kernel_isa_steps']) for x in rows(cost)):
        raise ValueError('Mismatched ARM evidence')
    r=rows(cost)
    if len(r)!=9 or any(not 0<int(x['peak_kernel_isa_steps'])<=100000 for x in r):
        raise ValueError('Incomplete or too expensive ARM evidence')
    f=rows(fixture)
    if len(f)!=3 or any(int(x['samples'])!=224 or int(x['faults']) or
                        not 0<=float(x['peak_normalized'])<=1e-5 or
                        not float(x['relative_rms_db'])<=-80 for x in f):
        raise ValueError('Native fixture gate')
    if sha(prior.read_bytes())!=PREVIOUS:raise ValueError('Wrong PR122 kit')
    with ZipFile(prior) as z:
        files={name:z.read(OLD+name) for name in ('manifest.json',IMAGE,'RUN_BIG_MUFF_REC016.command',
             'seed3_runner.py','hardware.py','runner.py','transport.py')}
    old_manifest=files.pop('manifest.json')
    m=json.loads(old_manifest)
    b=files.pop(IMAGE)
    if m['build_id']!=PREVIOUS_BUILD or m['bin_sha256']!=PREVIOUS_BIN or len(b)!=120480 or sha(b)!=PREVIOUS_BIN:
        raise ValueError('Wrong exact installed PR122 application')
    helpers={n:sha(files[n]) for n in ('seed3_runner.py','hardware.py')}
    if m['host_helpers_sha256']!=helpers:raise ValueError('Changed transport helper')
    o=json.loads(native.read_text())
    new=image.read_bytes()
    if o['profile']!='behavioral-big-muff-rec017-mode3-b' or o['layout']!='BOOT_NONE' or o['origin']!='0x08000000' or (
            not 8<len(new)<=131072 or o['bin_bytes']!=len(new) or sha(new)!=o['bin_sha256']):
        raise ValueError('Wrong native binary')
    o.update(allowed_prior_apps=[dict(name='exact PR122 REC016 Big Muff',bytes=len(b),sha256=PREVIOUS_BIN),
                                *m['allowed_prior_apps']],dfu_serial=m['dfu_serial'],
             predecessor_build_id=PREVIOUS_BUILD,predecessor_kit_sha256=PREVIOUS,
             host_helpers_sha256=helpers,qualification_sha256=sha(qual.read_bytes()),
             cost_sha256=sha(cost.read_bytes()),fixture_sha256=sha(fixture.read_bytes()))
    manifest=(json.dumps(o,indent=2,sort_keys=True)+'\n').encode()
    old_launch=files.pop('RUN_BIG_MUFF_REC016.command').decode()
    if old_launch.count(sha(old_manifest))!=1:raise ValueError('Manifest pin missing')
    files['RUN_BIG_MUFF_REC017.command']=old_launch.replace(sha(old_manifest),sha(manifest)).encode()
    files['runner.py']=unprofiled_runner(files['runner.py'].decode()).replace('RUN_BIG_MUFF_REC016.command','RUN_BIG_MUFF_REC017.command').replace(
        "'Big-Muff-REC016-Seed3-'","'Big-Muff-REC017-Seed3-'").encode()
    files.update({'manifest.json':manifest,IMAGE:new,'README.md':Path(__file__).with_name('BENCH.md').read_bytes(),
                 'sections.txt':(data/'sections-3.txt').read_bytes(),'startup.csv':fixture.read_bytes(),
                 'kernel-isa.csv':cost.read_bytes()})
    files['SHA256SUMS']=''.join(sha(b)+'  '+n+'\n' for n,b in sorted(files.items())).encode()
    destination=out/('parable-big-muff-seed3-rec017-v1-'+o['build_id'][:8]+'.zip')
    with ZipFile(destination,'w') as z:
        for n,b in sorted(files.items()):
            item=ZipInfo(ROOT+n,(2026,11,30,0,0,0))
            item.create_system=3
            item.external_attr=(0o100755 if n.endswith('.command') else 0o100644)<<16
            item.compress_type=ZIP_DEFLATED
            z.writestr(item,b)
    with ZipFile(destination) as z:
        if z.testzip():raise ValueError('CRC')
    print(sha(destination.read_bytes()),destination.name)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    keys=('image','data','prior','out')
    for k in keys:p.add_argument(k,type=Path)
    a=p.parse_args()
    package(*(getattr(a,k) for k in keys))
