"""Package six blind raw/matched guitar pairs with a separate signing key."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCE='75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52'
KEY=('pair,distortion,filter,volume,source_frame,input_gain,A_raw_rms,B_raw_rms,'
     'A_match_gain,B_match_gain,raw_worst_original_dB,raw_worst_approved_dB,raw_pass,reference,reference_side\n')
START='''Six blind pairs comparing the same recorded guitar through the behavioral LabRAT
and either the original or approved recovered RAT. Start with the matched versions.
Raw versions retain the actual output levels. Each file is 5 seconds of guitar and
0.5 seconds of tail. There is no cabinet, EQ, or compressor in this comparison.

1  Low Distortion, brighter Filter
2  Middle Distortion and Filter
3  High Distortion, brighter Filter
4  Higher Distortion, darker Filter
5  Hotter input, dark high Distortion
6  Hotter input, brighter mid-high Distortion

The side assignments and choice of reference are in the separate key.
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def package(render,source,notice,out):
    if sha(source.read_bytes())!=SOURCE:raise ValueError('Wrong Guitar-TECHS take')
    files={}
    key=[]
    for i in range(1,7):
        line=(render/f'item-{i-1}.csv').read_text().strip()
        row=next(csv.reader([line]))
        if len(row)!=15 or row[0]!=str(i) or row[-1] not in ('A','B'):
            raise ValueError('Unexpected render receipt')
        key.append(line)
        for mode in ('raw','matched'):
            for side in ('A','B'):
                name=f'{i}-{mode}-{side}.wav'
                b=(render/name).read_bytes()
                with wave.open(io.BytesIO(b),'rb') as f:
                    if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(1,2,48000,264000):
                        raise ValueError('Wrong recording shape')
                files[name]=b
    (out/'parable-labrat-rec014-key-v1.csv').write_text(KEY+'\n'.join(key)+'\n')
    files['SOURCE.md']=notice.read_bytes()
    files['START-HERE.txt']=START.encode()
    files['SHA256SUMS']=''.join(sha(b)+'  '+name+'\n' for name,b in sorted(files.items())).encode()
    path=out/'parable-labrat-rec014-blind-ab-v1.zip'
    with ZipFile(path,'w') as z:
        for name,b in sorted(files.items()):
            item=ZipInfo('Parable-LabRAT-REC014-Audition-v1/'+name,(2026,11,30,0,0,0))
            item.create_system=3
            item.external_attr=0o100644<<16
            item.compress_type=ZIP_DEFLATED
            z.writestr(item,b)
    with ZipFile(path) as z:
        if z.testzip():raise ValueError('Invalid audition ZIP')
    print(sha(path.read_bytes()),path.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('render','source','notice','out'):p.add_argument(name,type=Path)
    a=p.parse_args()
    package(a.render,a.source,a.notice,a.out)
