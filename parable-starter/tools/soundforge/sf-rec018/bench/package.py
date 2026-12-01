"""Package the linked image with the exact prior guarded flash transport."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

PREVIOUS = '23da0e3059f33ac9b731767c46c2699c8a3923967409b9546d5eb75b70319360'
PREV_BIN = 'afafa235194db221fb85c03f8c6fd0c7cdde6f198d6ddc8473e164bd4bf810a1'
PREV_BUILD = 'f44a28c437d483421fd6cd37b0e881c953e0724e57402a417730bfc41e43d543'
PR87_BIN = '72bd2901597a108a5ecb5501096c26cb4a0e77d3eeddc0d54edb090b28279e88'
PRIOR = 'Parable-Big-Muff-Seed3-REC017-v1/'
ROOT = 'Parable-Capricorn-Level-Loc-REC018-v1/'
IMAGE = 'capricorn_loc_rec018.bin'
LAUNCHER = 'RUN_CAPRICORN_REC018.command'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def package(image, data, prior, directory):
    if sha(prior.read_bytes())!=PREVIOUS:
        raise ValueError('Unexpected PR124 kit')
    with ZipFile(prior) as z:
        old_manifest=z.read(PRIOR+'manifest.json')
        old=json.loads(old_manifest)
        old_binary=z.read(PRIOR+'muff_behavior_seed3.bin')
        launch=z.read(PRIOR+'RUN_BIG_MUFF_REC017.command').decode()
        files={name:z.read(PRIOR+name) for name in ('transport.py','hardware.py','seed3_runner.py')}
    if old['build_id']!=PREV_BUILD or sha(old_binary)!=PREV_BIN or len(old_binary)!=119632:
        raise ValueError('Wrong exact REC017 image')
    helpers={k:sha(files[k]) for k in ('hardware.py','seed3_runner.py')}
    if helpers!=old['host_helpers_sha256']:
        raise ValueError('Unexpected guarded host helpers')
    transported=files['transport.py'].decode()
    transported=transported.replace('muff_behavior_seed3.bin',IMAGE).replace('TS808_ID','LOC_ID')
    transported=transported.replace('Wrong behavioral Big Muff','Wrong Capricorn Level-Loc').replace('TS808 CDC','Level-Loc CDC')
    files['transport.py']=transported.encode()
    native=json.loads((data/'build.json').read_text())
    body=image.read_bytes()
    if not (native['profile']=='capricorn-level-loc-rec018' and native['layout']=='BOOT_NONE' and
            native['origin']=='0x08000000' and 8<len(body)<=131072 and native['bin_bytes']==len(body) and
            sha(body)==native['bin_sha256']):
        raise ValueError('Unexpected target application')
    qualification=json.loads((data/'qualification.json').read_text())
    if not qualification['restricted_audition_ready']:
        raise ValueError('Focused host gate')
    cost=rows(data/'isa.csv')
    if len(cost)!=9 or any(not 0<int(r['callback_peak_instructions'])<=192000 for r in cost):
        raise ValueError('Linked resource gate')
    startup=rows(data/'startup.csv')
    if len(startup)!=3 or any(int(r['samples'])!=768 or int(r['faults']) or
                              float(r['peak_error_FS'])>1e-5 or float(r['relative_RMS_dB'])>-80 for r in startup):
        raise ValueError('Native startup gate')
    safety=rows(data/'arm-safety.csv')
    if len(safety)!=6 or any((int(r['scripted_elapsed_cycles'])>158400)!=bool(int(r['muted_output']))
                             or r['muted_output']!=r['finished'] for r in safety):
        raise ValueError('Linked wet safety gate')
    proof=('qualification.json','startup.csv','isa.csv','arm-safety.csv','sections.txt')
    native.update(allowed_prior_apps=[
         dict(name='exact PR124 REC017 Big Muff',bytes=len(old_binary),sha256=PREV_BIN),
         dict(name='exact PR87 Level-Loc probe',bytes=90764,sha256=PR87_BIN),*old['allowed_prior_apps']],
         dfu_serial=old['dfu_serial'],predecessor_kit_sha256=PREVIOUS,host_helpers_sha256=helpers,
         proof_sha256={name:sha((data/name).read_bytes()) for name in proof})
    manifest=(json.dumps(native,indent=2,sort_keys=True)+'\n').encode()
    prior_hash=sha(old_manifest)
    if launch.count(prior_hash)!=1:
        raise ValueError('Unexpected launcher identity guard')
    files.update({'manifest.json':manifest,
                  LAUNCHER:launch.replace(prior_hash,sha(manifest)).encode(),
                  'README.md':Path(__file__).parents[1].joinpath('BENCH.md').read_bytes(),
                  'runner.py':Path(__file__).with_name('runner.py').read_bytes(),
                  IMAGE:body})
    files.update({name:(data/name).read_bytes() for name in proof})
    files['SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(files.items())).encode()
    dest=directory/f"parable-capricorn-loc-seed3-rec018-v1-{native['build_id'][:8]}.zip"
    with ZipFile(dest,'w') as z:
        for n,b in sorted(files.items()):
            item=ZipInfo(ROOT+n,(2026,11,30,0,0,0))
            item.create_system=3
            item.external_attr=(0o100755 if n==LAUNCHER else 0o100644)<<16
            item.compress_type=ZIP_DEFLATED
            z.writestr(item,b)
    with ZipFile(dest) as z:
        if z.testzip():
            raise ValueError('Archive CRC')
    print(sha(dest.read_bytes()),dest.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('image','data','prior','directory'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    package(a.image,a.data,a.prior,a.directory)
