"""Archive six raw/matched blind comparisons with a separate key."""
import argparse
import hashlib
import io
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

KEY='''pair,setting,A,B
1,diagnostic_pair4,AA1_96,REC016
2,diagnostic_pair4,REC016,split
3,fresh_take11,REC016,AA1_96
4,fresh_take11,split,REC016
5,fresh_take03,AA1_96,REC016
6,fresh_take03,REC016,split
'''
INTRO='''SF-REC-017 Big Muff research auditions

Pairs 1–2 use the originally flagged phrase and bright high-Sustain setting.
Pairs 3–6 use two additional phrases/settings. Start with the matched files.
The raw files retain circuit level. These files are for listening review.
The side key is a separate file.
'''
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def build(render,source11,source03,notice,out,key):
    if sha(source11)!='f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc':
        raise ValueError('Wrong take11')
    if sha(source03)!='75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52':
        raise ValueError('Wrong take03')
    data={'START-HERE.txt':INTRO.encode(),'SOURCE.md':notice.read_bytes()}
    for j in range(1,7):
        for lev in ('raw','matched'):
            for side in ('A','B'):
                name=f'{j}-{lev}-{side}.wav'
                b=(render/name).read_bytes()
                with wave.open(io.BytesIO(b)) as w:
                    if (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())!=(48000,1,2,228000 if j<=2 else 180000):
                        raise ValueError('Unexpected PCM fixture')
                data[name]=b
    key.write_text(KEY)
    data['SHA256SUMS']=''.join(hashlib.sha256(b).hexdigest()+'  '+n+'\n' for n,b in sorted(data.items())).encode()
    with ZipFile(out,'w') as z:
        for n,b in sorted(data.items()):
            item=ZipInfo('Parable-Big-Muff-REC017-Audition-v1/'+n,(2026,11,30,0,0,0))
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
