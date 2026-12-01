"""Render four blind DI comparisons with a separate side key."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np

from characterize import FS, Lab, db, rms

PINS = (
    'f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc',
    '75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52',
)
START = b"""Parable Level-Loc blind comparisons, SF-REC-018

Listen to the matched A/B pairs first. The raw pairs show the actual gain.
Pairs 1, 2 and 3 use different guitar passages. Pair 4 has a hard hit
followed by a much softer note. The side key is a separate download.
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, pin):
    if sha(path.read_bytes()) != pin:
        raise ValueError('Wrong prepared DI')
    with wave.open(str(path),'rb') as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate()) != (1,2,FS):
            raise ValueError('Unexpected DI format')
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float64)/32768


def pcm(data):
    b = io.BytesIO()
    with wave.open(b,'wb') as f:
        f.setparams((1,2,FS,0,'NONE','not compressed'))
        f.writeframes(np.rint(np.clip(data*32768,-32768,32767)).astype('<i2').tobytes())
    return b.getvalue()


def build(lab, take11, take03, out, key, metrics):
    a,b = [read(path,pin) for path,pin in zip((take11,take03),PINS)]
    g11,g03 = .22/np.max(np.abs(a)),.35/np.max(np.abs(b))
    n = FS*7//2
    hit = a[57600:64800].copy()
    weak = a[528000:552000].copy()
    hit_gain,weak_gain = .55/np.max(np.abs(hit)),.012/np.max(np.abs(weak))
    weak_start = len(hit)+1680
    tests = [
        ('take11_1.2s',a[57600:57600+n]*g11,57600,g11,(1,False),(.42,False)),
        ('take11_11s',a[528000:528000+n]*g11,528000,g11,(1,False),(1,True)),
        ('take03_7.9s',b[379200:379200+n]*g03,379200,g03,(1,True),(1,False)),
        ('take11_hit_note',np.r_[hit*hit_gain,np.zeros(1680),weak*weak_gain],528000,weak_gain,(1,True),(1,False)),
    ]
    contents = {'START-HERE.txt':START,'SOURCE.md':Path(__file__).with_name('AUDIO_NOTICE.md').read_bytes()}
    with key.open('w',newline='') as k, metrics.open('w',newline='') as m:
        reveal = csv.writer(k,lineterminator='\n')
        writer = csv.writer(m,lineterminator='\n')
        reveal.writerow(('pair','setting_A','setting_B'))
        writer.writerow(('pair','fixture','offset_frame','input_gain','hit_offset_frame','hit_input_gain',
                         'second_note_frame','input_peak_FS','side','register','leaky','raw_RMS_dBFS',
                         'onset_24ms_dBFS','body_24_to_120ms_dBFS','tail_RMS_dBFS','raw_peak_FS','full_scale_frames','match_gain'))
        for pair,(name,signal,offset,input_gain,left,right) in enumerate(tests,1):
            x = np.r_[signal,np.zeros(round(.4*FS))]
            ys = [lab.render(x,*setting) for setting in (left,right)]
            for y,setting in zip(ys,(left,right)):
                if not np.array_equal(y,lab.render(x,*setting,frozen=True)):
                    raise ValueError('Audition waveform changed')
            values = [(rms(y),np.max(np.abs(y))) for y in ys]
            match = min(.12,*[.9*r/p for r,p in values])
            note = weak_start if pair==4 else 0
            for side,setting,y,(level,peak) in zip('AB',(left,right),ys,values):
                gain = match/level
                contents[f'{pair}-raw-{side}.wav'] = pcm(y)
                contents[f'{pair}-matched-{side}.wav'] = pcm(y*gain)
                writer.writerow((pair,name,offset,input_gain,57600 if pair==4 else '',
                                 hit_gain if pair==4 else '',note,np.max(np.abs(x)),side,*setting,
                                 db(level),db(rms(y[note+8:note+1152])),db(rms(y[note+1152:note+5760])),
                                 db(rms(y[-round(.2*FS):])),peak,np.count_nonzero(np.abs(y)==1),gain))
            reveal.writerow((pair,*[f'Register {r:g}, '+('leaky' if f else 'healthy') for r,f in (left,right)]))
    contents['SHA256SUMS'] = ''.join(f'{sha(data)}  {name}\n' for name,data in sorted(contents.items())).encode()
    with ZipFile(out,'w') as z:
        for name,data in sorted(contents.items()):
            info = ZipInfo('Parable-Capricorn-Level-Loc-REC018-Auditions/'+name,(2026,11,30,0,0,0))
            info.compress_type = ZIP_DEFLATED
            z.writestr(info,data)
    with ZipFile(out) as z:
        if z.testzip() or sum(name.endswith('.wav') for name in z.namelist())!=16:
            raise ValueError('Bad audio archive')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('library','take11','take03','out','key','metrics'):
        p.add_argument(name,type=Path)
    a = p.parse_args()
    build(Lab(a.library),a.take11,a.take03,a.out,a.key,a.metrics)
