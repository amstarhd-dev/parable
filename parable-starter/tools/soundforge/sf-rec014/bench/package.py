"""Package the qualified firmware with the hash-verified REC013 Mac transport."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT='Parable-LabRAT-Seed3-REC014-v1/'
PREDECESSOR='Parable-TS808-Seed3-REC013-v1/'
REC013_ZIP='35e534b58b9c7f512b442c12a0760b947423288b021ef33a8313cdd30cb6ce5c'
REC013_ID='c141683d9c295afb34246345efeb452ed1fa61313800a03f1e908b1173b226f1'
REC013_BIN='2aa9403132243441f59f0a8b09fad131c12b5262fabd01c3c496f185ba73e619'
REC012_ZIP='59da68df3cb470bde630385d8ecb0fd59aec9ef38e53d02d57d56a55a437a536'
REC012_BIN='66c9100a0afc011e94d8cc034697196669b96a2c7ea730593502e3acad700eb0'
NEW_BIN='rat_behavior_seed3.bin'
EXCEPTIONAL=158400


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fixture_ok(path):
    with path.open() as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=3 or not all(int(r['samples'])==224 and int(r['faults'])==0 and
        float(r['peak_normalized'])<=1e-5 and float(r['relative_rms_db'])<=-80 for r in rows):
        raise ValueError('Missing or failing native startup fixture')


def package(board,prior,older,qualification,cost,fixture,out):
    gate=json.loads(qualification.read_text())
    if gate['candidate']!='b' or gate['host_output_pass'] is not True:
        raise ValueError('Host output gate failed')
    with cost.open() as f:
        audit=list(csv.DictReader(f))
    if len(audit)!=9 or max(int(r['peak_kernel_isa_steps']) for r in audit)>2*EXCEPTIONAL:
        raise ValueError('Missing native cost or excessive ideal lower bound')
    fixture_ok(fixture)
    if sha(prior.read_bytes())!=REC013_ZIP or sha(older.read_bytes())!=REC012_ZIP:
        raise ValueError('Predecessor ZIP hashes mismatch')
    with ZipFile(prior) as z:
        names=('manifest.json','ts808_behavior_seed3.bin','RUN_TS808.command','transport.py',
               'runner.py','seed3_runner.py','hardware.py')
        files={n:z.read(PREDECESSOR+n) for n in names}
    old_raw=files.pop('manifest.json')
    old=json.loads(old_raw)
    previous=files.pop('ts808_behavior_seed3.bin')
    if old['build_id']!=REC013_ID or old['bin_sha256']!=REC013_BIN or len(previous)!=107640 or sha(previous)!=REC013_BIN:
        raise ValueError('Exact PR116 firmware missing')
    with ZipFile(older) as z:
        older_bin=[n for n in z.namelist() if n.endswith('/ts808_seed3.bin')]
        if len(older_bin)!=1:raise ValueError('Ambiguous PR114 ZIP')
        older_image=z.read(older_bin[0])
    if len(older_image)!=130720 or sha(older_image)!=REC012_BIN:
        raise ValueError('Exact PR114 firmware missing')
    old_allow=dict(name='exact PR114 TS808 comparison',bytes=len(older_image),sha256=REC012_BIN)
    if old['allowed_prior_apps']!=[old_allow]:
        raise ValueError('Unexpected old flash allowlist')
    helper_names=('seed3_runner.py','hardware.py')
    helpers={n:sha(files[n]) for n in helper_names}
    if helpers!=old['host_helpers_sha256']:
        raise ValueError('Prior helper checksum mismatch')

    image=(board/'build'/NEW_BIN).read_bytes()
    info=json.loads((board/'build.json').read_text())
    if info['bin_bytes']!=len(image) or info['bin_sha256']!=sha(image) or len(image)>131072:
        raise ValueError('Unexpected LabRAT binary')
    info.update(dfu_serial=old['dfu_serial'],host_helpers_sha256=helpers,
          allowed_prior_apps=[dict(name='exact PR116 TS808 behavioral',bytes=len(previous),sha256=REC013_BIN),old_allow],
          predecessor_build_id=REC013_ID,predecessor_kit_sha256=REC013_ZIP,
          qualification_sha256=sha(qualification.read_bytes()),cost_sha256=sha(cost.read_bytes()),
          fixture_sha256=sha(fixture.read_bytes()))
    manifest=(json.dumps(info,indent=2,sort_keys=True)+'\n').encode()
    launch=files.pop('RUN_TS808.command').decode()
    if launch.count(sha(old_raw))!=1:
        raise ValueError('No pinned manifest in predecessor launcher')
    files['RUN_LABRAT.command']=launch.replace(sha(old_raw),sha(manifest)).encode()
    files['transport.py']=files['transport.py'].decode().replace('ts808_behavior_seed3.bin',NEW_BIN).replace(
        'Wrong behavioral TS808 build or board readiness','Wrong behavioral LabRAT build or board readiness').encode()
    # Wire labels remain byte-compatible with the bench protocol. Only visible
    # effect labels and archive names change.
    files['runner.py']=files['runner.py'].decode().replace(
        'RUN_TS808.command','RUN_LABRAT.command').replace("'TS808-Seed3-'","'LabRAT-Seed3-'").replace(
        "else 'TS808'", "else 'LabRAT'").replace('bypass/TS808','bypass/LabRAT').replace(
        'for Drive','for Distortion').replace('live, Drive','live, Distortion').encode()
    files.update({'manifest.json':manifest,NEW_BIN:image,
                  'README.md':Path(__file__).with_name('BENCH.md').read_bytes(),
                  'sections.txt':(board/'sections.txt').read_bytes(),
                  'kernel-isa.csv':cost.read_bytes(),'startup.csv':fixture.read_bytes()})
    files['SHA256SUMS']=''.join(sha(b)+'  '+k+'\n' for k,b in sorted(files.items())).encode()
    path=out/('parable-labrat-seed3-rec014-v1-'+info['build_id'][:8]+'.zip')
    with ZipFile(path,'w') as z:
        for name,data in sorted(files.items()):
            item=ZipInfo(ROOT+name,(2026,11,30,0,0,0))
            item.create_system=3
            item.external_attr=(0o100755 if name.endswith('.command') else 0o100644)<<16
            item.compress_type=ZIP_DEFLATED
            z.writestr(item,data)
    with ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError('ZIP CRC failure')
    print(sha(path.read_bytes()),path.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    names=('board','prior','older','qualification','cost','fixture','out')
    for name in names:p.add_argument(name,type=Path)
    a=p.parse_args()
    package(*(getattr(a,n) for n in names))
