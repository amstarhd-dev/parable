"""Package the pinned PR108 transport with the same-image comparison."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build import BASE, BIN
from stage import one

HERE=Path(__file__).resolve().parent
OLD_ZIP='91669aac61c757d7cb86c23dec343d3ed3773244364eec1775995b9111328b9d'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def make_runner(s):
    s=s.replace('rat_recovery.bin','rat_comp.bin')
    s=one(s,"REVISION = '767a3c402b972fc20df8aea0729adf794f4b7a38'","REVISION = '{}'".format(BASE))
    s=one(s,"ENGINES = ('recovered RAT', 'RAT attribution', 'bypass')",
          "ENGINES = ('PR108 RAT', 'optimized RAT', 'PR108 attribution', 'optimized attribution')")
    s=one(s,'ids = list(range(18))','ids = list(range(36)) if fast_ok else list(range(9)) + list(range(18,27))')
    s=one(s,'time.monotonic() + 95','time.monotonic() + 155')
    s=one(s,'profiles == 9,','profiles == (18 if fast_ok else 9),')
    s=one(s,'ids[rows-1] == 9 + profiles','ids[rows-1] == 18 + profiles')
    s=one(s,"'Wrong profile block count')",''' 'Wrong profile block count')
                measured = sum(int(fields[name + '_mean']) for name in ('up','preamp','clip','down','other'))
                shared.require(int(fields['invalid']) == 0 and
                               0 <= int(fields['sampled_total_mean']) - measured <= 4,
                               'Attribution totals do not reconcile')''')
    s=one(s,'gain, engine = 1, 1 if fast_ok else 3','gain, engine = 1, 1')
    s=one(s,'Distortion, b/o for bypass/RAT','Distortion, b/o for PR108/optimized RAT')
    s=one(s,"if key == 'd' and fast_ok:", "if key == 'd':")
    s=one(s,"engine = 3 if key == 'b' else 1", "engine = 1 if key == 'b' else 2")
    s=one(s,'RAT held by the target null check.', 'Optimized RAT held by the target null check.')
    s=one(s,'RAT held by startup comparator. Bypass is available.',
          'Optimized RAT held by startup comparator. The PR108 baseline is available.')
    s=one(s,"if action == '1' and fast_ok:", "if action == '1':")
    return s


def package(root,prior,output):
    if digest(prior.read_bytes())!=OLD_ZIP:
        raise ValueError('Wrong PR108 ZIP')
    names=('manifest.json','RUN_RAT.command','run_rat.py','hardware.py','seed3_runner.py',
           'PiRAT-LICENSE.txt','Rodent-LICENSE.txt','provenance.json')
    with ZipFile(prior) as kit:
        files={name:kit.read('RAT-Seed3-Recovery-v1/'+name) for name in names}
    old=json.loads(files['manifest.json'])
    if old['bin_sha256']!=BIN or old['bin_bytes']!=124252:
        raise ValueError('Wrong prior image identity')
    m=json.loads((root/'build.json').read_text())
    image=(root/'build/rat_comp.bin').read_bytes()
    if m['baseline']!=BASE or m['bin_sha256']!=digest(image):
        raise ValueError('Image differs from build receipt')
    m.update(dfu_serial=old['dfu_serial'],helper_source=old['helper_source'],
             host_helpers_sha256=old['host_helpers_sha256'],
             allowed_prior_apps=old['allowed_prior_apps']+
                [dict(name='exact PR108 recovered RAT',bytes=124252,sha256=BIN)])
    manifest=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    files.update({'manifest.json':manifest,
                  'RUN_RAT.command':one(files['RUN_RAT.command'].decode(),
                                       digest(files['manifest.json']),digest(manifest)).encode(),
                  'run_rat.py':make_runner(files['run_rat.py'].decode()).encode(),
                  'rat_comp.bin':image,'README.md':(HERE/'BENCH.md').read_bytes()})
    files['SHA256SUMS']=''.join(digest(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode()
    with ZipFile(output,'w') as kit:
        for name,data in sorted(files.items()):
            info=ZipInfo('RAT-Seed3-Compare-v1/'+name,(2026,11,29,0,0,0))
            info.create_system=3
            info.external_attr=(0o100755 if name.endswith('.command') else 0o100644)<<16
            info.compress_type=ZIP_DEFLATED
            kit.writestr(info,data)
    with ZipFile(output) as kit:
        if kit.testzip() is not None:
            raise ValueError('Bad archive CRC')
    print(digest(output.read_bytes()),output.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('build','prior','zip'): p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    package(a.build,a.prior,a.zip)
