"""Measure the two original PR120 excerpts using exact committed windows."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import sys
import wave
from zipfile import ZipFile

import numpy as np
from scipy.signal import find_peaks, stft

AUDIO='e575592a7196b564b1a6db4f1cce7d3490477a0cc5d7435ee095c53e18ae8606'
SOURCE='f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc'
KEY='5b8e2b12efcfccab6f837eddc924a1734ee6d1285e0a7896a58f1959bc5659ea'
RATE=48000
BANDS=((80,400),(400,1200),(1200,3600),(3600,10000),(10000,18000))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def samples(w):
    assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(RATE,1,2)
    return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)/32768
def rms(x):return np.sqrt(np.mean(x*x))
def db(r):return 20*np.log10(max(1e-15,r))
def start(dry):
    # Detect candidate attacks from the independent dry source.
    _,_,d=stft(dry,RATE,nperseg=384,noverlap=288)
    flux=np.sum(np.maximum(0,np.diff(abs(d),axis=1)),axis=0)
    picks,_=find_peaks(flux,prominence=.04*max(flux),distance=55)
    return np.int64((picks+1)*96)

def main(audio,source,key):
    if (sha(audio),sha(source),sha(key))!=(AUDIO,SOURCE,KEY):raise ValueError('Unrecognized release bytes')
    roles={int(r['pair']):r for r in csv.DictReader(key.open())}
    with wave.open(str(source)) as w: di=samples(w)
    output=csv.writer(sys.stdout,lineterminator='\n')
    output.writerow(['pair','event','time_s','window','ref_rms_FS','B_delta_dB','residual_dB',
        'ref_crest_dB','B_crest_delta_dB',*[f'B_delta_{lo}_{hi}_Hz_dB' for lo,hi in BANDS]])
    with ZipFile(audio) as z:
        for i in (2,4):
            row=roles[i]
            a=int(row['start_frame'])
            x=di[a:a+192000]*float(row['input_gain'])
            def load(side):
                name=next(n for n in z.namelist() if n.endswith(f'/{i}-raw-{side}.wav'))
                with wave.open(io.BytesIO(z.read(name))) as w:return samples(w)
            ref=load(row['reference_side'])
            b=load('B' if row['reference_side']=='A' else 'A')
            def window(label,n,p,q):
                r,c=ref[p:q],b[p:q]
                def crest(a):return db(max(abs(a))/max(1e-15,rms(a)))
                def power(x):
                    f=np.fft.rfftfreq(len(x),1/RATE)
                    s=abs(np.fft.rfft(x*np.hanning(len(x))))**2
                    return np.array([max(1e-24,sum(s[(f>=l)&(f<h)])) for l,h in BANDS])
                output.writerow((i,label,n/RATE,p/RATE,rms(r),db(rms(c)/rms(r)),
                                 db(rms(c-r)/rms(r)),crest(r),crest(c)-crest(r),
                                 *list(10*np.log10(power(c)/power(r)))))
            window('whole',0,0,len(ref))
            for n in start(x):
                for name,p,q in (('attack',0,960),('body',960,3360),('sustain',3360,5760)):
                    if n+q<=len(x):
                        window(name,n,n+p,n+q)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('audio','source','key'):p.add_argument(name,type=Path)
    a=p.parse_args()
    main(a.audio,a.source,a.key)
