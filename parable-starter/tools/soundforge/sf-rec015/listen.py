"""Build WAV auditions and the separate reference key."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCES=('f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc',
         '75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52')
KEY=('pair,source,sustain,tone,volume,start_frame,input_gain,bypass_raw_RMS,reference_raw_RMS,'
     'candidate_raw_RMS,A_match_gain,B_match_gain,raw_window_worst_dB,raw_pass,peak_residual_FS,'
     'relative_residual_dB,tail_delta_dB,reference_side\n')
README='''Six blind healthy Big Muff pairs, with raw and RMS-matched WAVs.
Start with the matched pairs. Raw tracks retain the actual output levels.
Four seconds of guitar and .75 seconds of tail. No cabinet or amplifier.
The side assignments are in the separate key. Listen before looking.

1  Low Sustain, take11
2  Mid Sustain, take11
3  High Sustain, darker Tone, take11
4  High Sustain, brighter Tone, take11
5  Sweeter mid Sustain, warmer Tone, hotter take03 phrase
6  High Sustain, darker Tone, hotter take03 phrase
'''


def sha(b):
    return hashlib.sha256(b).hexdigest()


def package(render,sources,notice,out,key_out):
    for p,digest in zip(sources,SOURCES):
        if sha(p.read_bytes())!=digest:raise ValueError('Unexpected DI source')
    files={}
    key=[]
    for i in range(1,7):
        row=(render/f'item-{i-1}.csv').read_text().strip()
        data=next(csv.reader([row]))
        if data[0]!=str(i) or data[-1] not in ('A','B'):raise ValueError('Bad render receipt')
        key.append(row)
        for mode in ('raw','matched'):
            for side in ('A','B'):
                name=f'{i}-{mode}-{side}.wav'
                b=(render/name).read_bytes()
                with wave.open(io.BytesIO(b),'rb') as f:
                    if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(1,2,48000,228000):
                        raise ValueError('Unexpected WAV spec')
                files[name]=b
    key_out.write_text(KEY+'\n'.join(key)+'\n')
    files['START-HERE.txt']=README.encode()
    files['SOURCE.md']=notice.read_bytes()
    files['SHA256SUMS']=''.join(sha(v)+'  '+n+'\n' for n,v in sorted(files.items())).encode()
    with ZipFile(out,'w') as z:
        for name,b in sorted(files.items()):
            item=ZipInfo('Parable-Big-Muff-REC015-Audition-v1/'+name,(2026,11,30,0,0,0))
            item.compress_type=ZIP_DEFLATED
            item.create_system=3
            item.external_attr=0o100644<<16
            z.writestr(item,b)
    with ZipFile(out) as z:
        if z.testzip():raise ValueError('Bad WAV ZIP')
    print(sha(out.read_bytes()),out.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('render','take11','take03','notice','wav_zip','key_out'):p.add_argument(key,type=Path)
    a=p.parse_args()
    package(a.render,(a.take11,a.take03),a.notice,a.wav_zip,a.key_out)
