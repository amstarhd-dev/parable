"""Build the versioned bench ZIP using the byte-verified, currently installed prior kit."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
OLD_ROOT='Parable-TS808-Seed3-REC012-v1/'
ROOT='Parable-TS808-Seed3-REC013-v1/'
OLD_ZIP='59da68df3cb470bde630385d8ecb0fd59aec9ef38e53d02d57d56a55a437a536'
OLD_BIN='66c9100a0afc011e94d8cc034697196669b96a2c7ea730593502e3acad700eb0'
OLD_ID='92eb6af024c235c8faafdbcb53fe2c6a802a3f81a60ed559c6367520b393a1e1'
NEW_BIN='ts808_behavior_seed3.bin'
EXCEPTIONAL=158400


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(text,old,new):
    if text.count(old)!=1:
        raise ValueError('Unexpected pinned runner source: '+old[:75])
    return text.replace(old,new,1)


def package(build,prior,qualification,cost,out):
    verdict=json.loads(qualification.read_text())
    if verdict.get('candidate')!='b' or verdict.get('host_output_pass') is not True:
        raise ValueError('Host fidelity qualification is absent')
    rows=list(csv.DictReader(cost.open()))
    if len(rows)!=9 or max(int(r['peak_kernel_isa_steps']) for r in rows)>2*EXCEPTIONAL:
        raise ValueError('Incomplete cost evidence or ideal M7 lower bound exceeds the exceptional budget')
    if sha(prior.read_bytes())!=OLD_ZIP:
        raise ValueError('Wrong PR114 ZIP')
    names=('manifest.json','ts808_seed3.bin','RUN_TS808.command','transport.py',
           'runner.py','seed3_runner.py','hardware.py')
    with ZipFile(prior) as z:
        files={n:z.read(OLD_ROOT+n) for n in names}
    old_bytes=files.pop('manifest.json')
    old=json.loads(old_bytes)
    previous=files.pop('ts808_seed3.bin')
    if len(previous)!=130720 or old['bin_bytes']!=len(previous) or old['bin_sha256']!=OLD_BIN or \
            sha(previous)!=OLD_BIN or old['build_id']!=OLD_ID:
        raise ValueError('Exact PR114 previous image missing')
    image=(build/'build'/NEW_BIN).read_bytes()
    m=json.loads((build/'build.json').read_text())
    if sha(image)!=m['bin_sha256'] or len(image)!=m['bin_bytes'] or len(image)>131072:
        raise ValueError('Wrong native candidate')
    m.update(dfu_serial=old['dfu_serial'],
             allowed_prior_apps=[dict(name='exact PR114 TS808 comparison',bytes=len(previous),sha256=OLD_BIN)],
             previous_build_id=OLD_ID, previous_kit_sha256=OLD_ZIP,
             host_helpers_sha256={n:sha(files[n]) for n in ('hardware.py','seed3_runner.py')},
             cost_evidence_sha256=sha(cost.read_bytes()), qualification_sha256=sha(qualification.read_bytes()))
    manifest=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    files['RUN_TS808.command']=replace_once(files['RUN_TS808.command'].decode(),sha(old_bytes),sha(manifest)).encode()
    files['transport.py']=replace_once(files['transport.py'].decode().replace(
        "'ts808_seed3.bin'","'ts808_behavior_seed3.bin'"),
        'Wrong build or unsafe board/clock/preparation status','Wrong behavioral TS808 build or board readiness').encode()
    runner=replace_once(files['runner.py'].decode(),'def stop(port, nonce, log):','''def budget_gate(peak):
    shared.require(0 < peak <= 158400,
                   'Experimental 33% ceiling exceeded. Diagnostics saved and wet audio held.')
    if peak > 96000:
        print('Preferred 20% target missed. Live measurement is isolated. Chain approval is pending.')


def stop(port, nonce, log):''')
    runner=replace_once(runner,'                diag(port, nonce, log, out)',
                       '                budget_gate(diag(port, nonce, log, out))')
    files.update({'runner.py':runner.encode(),NEW_BIN:image,'manifest.json':manifest,
                  'README.md':(HERE/'BENCH.md').read_bytes(),'sections.txt':(build/'sections.txt').read_bytes(),
                  'kernel-isa.csv':cost.read_bytes()})
    files['SHA256SUMS']=''.join(sha(b)+'  '+n+'\n' for n,b in sorted(files.items())).encode()
    with ZipFile(out,'w') as z:
        for name,data in sorted(files.items()):
            item=ZipInfo(ROOT+name,(2026,11,30,0,0,0))
            item.create_system=3
            item.external_attr=(0o100755 if name.endswith('.command') else 0o100644)<<16
            item.compress_type=ZIP_DEFLATED
            z.writestr(item,data)
    with ZipFile(out) as z:
        if z.testzip() is not None:
            raise ValueError('Archive CRC failure')
    print(sha(out.read_bytes()),out.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    keys=('build','prior','qualification','cost','out')
    for k in keys:p.add_argument(k,type=Path)
    a=p.parse_args()
    package(*(getattr(a,k) for k in keys))
