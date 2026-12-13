"""Render all structural gauges from one loaded frame solve."""
from pathlib import Path
import argparse
import json
import numpy as np
from scipy import fft
from scipy.io import wavfile
from span import solve
from array2018 import quarter_volts, STRUCTURAL
from render import FS, DRIVE_PEAK_V, loaded_response, filter_audio, read_input
from structure import GLOBAL_HZ


def responses(s, omega, drive, gauge):
    # Local damping is a listening assumption, decreasing toward global modes.
    damping = .006 + .009*omega/(omega+2*np.pi*125)
    residues = np.column_stack((drive,gauge))*drive[:,None]
    for i in range(0,len(s),256):
        z = s[i:i+256,None]
        modal = 1/(z*z+2*damping*omega*z+omega**2)
        yield modal@residues


def render(source,out,modes):
    out.mkdir(exist_ok=True,parents=True)
    x = read_input(source)
    if not np.isfinite(x).all() or not np.any(x):
        raise ValueError('Expected finite audio with signal')
    x = np.pad(x,(FS//4,FS*5))
    u = filter_audio(x,[5,4000],'bandpass')
    u *= DRIVE_PEAK_V/np.max(abs(u))
    omega,drive,gauge = modes
    # Positive Laplace shift suppresses periodic wrap of the slowest modes.
    size = fft.next_fast_len(len(x)+64*FS)
    shift = .24
    window = np.exp(-shift*np.arange(len(x))/FS)
    voltage = fft.rfft(u*window,size)
    f = fft.rfftfreq(size,1/FS)
    grid = np.r_[0,np.geomspace(.001,FS/2,36000)]
    s = shift+2j*np.pi*grid
    transfer = np.vstack(list(responses(s,omega,drive,gauge)))
    load = loaded_response(s,transfer[:,0],1.)
    force = np.interp(f,grid,load['force_N'])*voltage
    def to_time(spectrum):
        return fft.irfft(spectrum,size)[:len(x)]/window
    strains = np.column_stack([to_time(force*np.interp(f,grid,column))
                               for column in transfer[:,1:].T])
    volts = quarter_volts(strains)
    assert np.isfinite(volts).all()
    peaks = np.max(abs(volts),axis=0)
    assert np.all(peaks>0)
    def write(name,audio):
        pcm = np.rint(audio*(29000/np.max(abs(audio)))).astype(np.int16)
        wavfile.write(out/(name+'.wav'),FS,pcm)
    for label,channel in zip(STRUCTURAL,volts.T):
        write(label,channel)
    write('all-gauges',volts)
    # A and C views at corresponding girder stations, common gain.
    write('girder-pair',volts[:,[2,3]])
    write('diagonal-pair',volts[:,[8,9]])
    write('bending',volts[:,[8,10]]-volts[:,[9,11]])
    np.savez_compressed(out/'signals.npz',fs=FS,labels=STRUCTURAL,strain=strains,
                        force_N=to_time(force),bridge_V=volts)
    hz = omega/(2*np.pi)
    metrics = dict(dof=len(hz), modes_below_4k=int(sum(hz<4000)),
                   first_20_Hz=hz[:20].tolist(), tracked_Hz=GLOBAL_HZ,
                   peak_uV=dict(zip(STRUCTURAL,peaks*1e6)))
    (out/'results.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(metrics)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--cache',type=Path,help='Previously solved span.npz')
    args = parser.parse_args()
    if args.cache:
        data = np.load(args.cache)
        modes = data['omega'],data['drive'],data['gauge']
    else:
        modes = solve()
    render(args.input,args.output,modes)
