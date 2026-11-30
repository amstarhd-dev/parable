"""Build separate blind guitar and reference-characterization archives."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DI='75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52'
LABELS=('low Drive','mid Drive','high Drive','darker Tone','brighter Tone','later phrase, hotter input')
KEY=('pair,drive,tone,level,source_frame,input_gain,A_raw_rms,B_raw_rms,A_match_gain,B_match_gain,'
     'max_raw_window_delta_dB,raw_pass,SF010_reference_side\n')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def zip_files(path,root,files):
    files['SHA256SUMS']=''.join(sha(x)+'  '+n+'\n' for n,x in sorted(files.items())).encode()
    with ZipFile(path,'w') as z:
        for name,data in sorted(files.items()):
            row=ZipInfo(root+'/'+name,(2026,11,30,0,0,0))
            row.create_system=3
            row.external_attr=0o100644<<16
            row.compress_type=ZIP_DEFLATED
            z.writestr(row,data)
    with ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError('Bad archive CRC')
    print(sha(path.read_bytes()),path.name)


def blind(rendered,di,notice,out):
    if sha(di.read_bytes())!=DI:
        raise ValueError('Wrong Guitar-TECHS take')
    files={}
    key=[]
    for i,label in enumerate(LABELS,1):
        line=(rendered/f'item-{i-1}.csv').read_text().strip()
        row=next(csv.reader([line]))
        if row[0]!=str(i) or row[-1] not in ('A','B') or row[-2] not in ('0','1'):
            raise ValueError('Unexpected listening receipt')
        key.append(line)
        for mode in ('raw','matched'):
            for side in ('A','B'):
                name=f'{i}-{mode}-{side}.wav'
                b=(rendered/name).read_bytes()
                with wave.open(io.BytesIO(b),'rb') as f:
                    if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(1,2,48000,312000):
                        raise ValueError('Incorrect listening WAV')
                files[name]=b
    (out/'parable-ts808-rec013-key-v1.csv').write_text(KEY+'\n'.join(key)+'\n')
    files['SOURCE.md']=notice.read_bytes()
    files['START-HERE.txt']=('Six blind pairs comparing SF-010 and the SF-REC-013 behavioral TS808.\n'
        'Start with the matched versions. Raw files retain the model output levels.\n'
        'Each clip includes 6 seconds of guitar and 0.5 seconds of tail. Try a familiar\n'
        'playback setup. There is no cabinet, EQ, compressor or level fit on the raw files.\n\n'+
        '\n'.join(f'{i}: {label}' for i,label in enumerate(LABELS,1))+
        '\n\nThe model identity key is a separate download.\n').encode()
    zip_files(out/'parable-ts808-rec013-blind-ab-v1.zip','Parable-TS808-REC013-Audition-v1',files)


def training(folder,generated,out):
    files={name+'.csv':(folder/(name+'.csv')).read_bytes() for name in ('linear','amplitude','sweep','port','memory')}
    files['fit.json']=(generated/'fit.json').read_bytes()
    zip_files(out/'parable-ts808-rec013-virtual-lab-v1.zip','Parable-TS808-REC013-Virtual-Lab-v1',files)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('rendered','di','notice','training','generated','out'):p.add_argument(arg,type=Path)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True)
    blind(a.rendered,a.di,a.notice,a.out)
    training(a.training,a.generated,a.out)
