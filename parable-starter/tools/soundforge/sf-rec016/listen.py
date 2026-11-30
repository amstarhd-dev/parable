"""Archive five raw/matched blind comparisons with a separate key."""
import argparse
import hashlib
import io
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

KEY='''pair,setting,A,B
1,diagnostic_pair4,REC015_B,original
2,diagnostic_pair4,original,REC016
3,diagnostic_pair4,REC016,REC015_B
4,fresh_take11,REC016,original
5,fresh_take03,original,REC016
'''
INTRO='''SF-REC-016 blind Big Muff checks

Pairs 1–3 use the originally flagged phrase and bright high-Sustain setting.
Pairs 4–5 are fresh phrases/settings. Listen to level-matched pairs first.
The raw files retain circuit level. No cabinet, EQ, or dynamics were added.
The complete side key is a separate file.
'''
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def build(render,source11,source03,notice,out,key):
    if sha(source11)!='f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc':
        raise ValueError('Wrong take11')
    if sha(source03)!='75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52':
        raise ValueError('Wrong take03')
    data={'START-HERE.txt':INTRO.encode(),'SOURCE.md':notice.read_bytes()}
    for j in range(1,6):
        for lev in ('raw','matched'):
            for side in ('A','B'):
                name=f'{j}-{lev}-{side}.wav'
                b=(render/name).read_bytes()
                with wave.open(io.BytesIO(b)) as w:
                    if (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())!=(48000,1,2,228000 if j<=3 else 180000):
                        raise ValueError('Unexpected PCM fixture')
                data[name]=b
    key.write_text(KEY)
    data['SHA256SUMS']=''.join(hashlib.sha256(b).hexdigest()+'  '+n+'\n' for n,b in sorted(data.items())).encode()
    with ZipFile(out,'w') as z:
        for n,b in sorted(data.items()):
            item=ZipInfo('Parable-Big-Muff-REC016-Audition-v1/'+n,(2026,11,30,0,0,0))
            item.compress_type=ZIP_DEFLATED
            z.writestr(item,b)
    with ZipFile(out) as z:
        if z.testzip():raise ValueError('ZIP CRC')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    keys=('render','source11','source03','notice','out','key')
    for n in keys:p.add_argument(n,type=Path)
    a=p.parse_args()
    build(*(getattr(a,k) for k in keys))
