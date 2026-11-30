"""Create a blind listening ZIP and a separate key from the verified native renders."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DI = '75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52'
SETTINGS = ('low Drive', 'mid Drive', 'high Drive', 'darker Tone', 'brighter Tone')
KEY_HEADER = ('pair,drive,tone,level,input_gain,A_rms,B_rms,A_peak,B_peak,'
              'A_match_gain,B_match_gain,max_raw_window_delta_dB,SF010_reference_side\n')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def audio(path):
    data=path.read_bytes()
    with wave.open(io.BytesIO(data),'rb') as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes()) != (1,2,48000,312000):
            raise ValueError('Unexpected listening format: ' + path.name)
    return data


def make(folder, di, source_notice, out, key):
    if sha(di.read_bytes()) != DI:
        raise ValueError('Wrong Guitar-TECHS take03')
    files={}
    lines=[]
    for i in range(5):
        line=(folder/('item-{}.csv'.format(i))).read_text().strip()
        row=next(csv.reader([line]))
        if row[0]!=str(i+1) or row[-1] not in ('A','B') or not 0<=float(row[-2])<=2:
            raise ValueError('Render acceptance or key invalid')
        lines.append(line)
        for mode in ('raw','matched'):
            for side in ('A','B'):
                name='{}-{}-{}.wav'.format(i+1,mode,side)
                files[name]=audio(folder/name)
    key.write_text(KEY_HEADER+'\n'.join(lines)+'\n')
    files['SOURCE.md']=source_notice.read_bytes()
    files['START-HERE.txt']=('Parable TS808. Use headphones or a familiar guitar playback system.\n'
        'The order of SF-010 and the compact 10x candidate varies by pair.\n'
        'Start with the matched pair. Raw corresponds to the unadjusted digital model output.\n'
        'No cab, amp, EQ or dynamic treatment. Each is 6 seconds of guitar plus 0.5 seconds of tail.\n'
        'Answers are in a separate key.\n\n'+'\n'.join('{}: {}'.format(i+1,s) for i,s in enumerate(SETTINGS))+'\n').encode()
    files['SHA256SUMS']=''.join(sha(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode()
    with ZipFile(out,'w') as z:
        for item, raw in sorted(files.items()):
            info=ZipInfo('Parable-TS808-REC012-Audition-v1/'+item,(2026,11,29,0,0,0))
            info.compress_type=ZIP_DEFLATED
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,raw)
    with ZipFile(out) as z:
        if z.testzip() is not None:
            raise ValueError('Bad audition CRC')
    print(sha(out.read_bytes()), out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('folder','di','source_notice','out','key'):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    make(a.folder,a.di,a.source_notice,a.out,a.key)
