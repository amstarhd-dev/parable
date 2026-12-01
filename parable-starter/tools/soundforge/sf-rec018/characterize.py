"""Measure the frozen-output-compatible kernel and a higher-rate diagnostic."""
import argparse
import csv
import ctypes as ct
from pathlib import Path

import numpy as np

FS = 48000
N = 8192
ANCHORS = (0., .42, 1.)
ALIAS_BINS = (53, 127, 379, 741, 1245, 2053, 3931)
MEASURE_BINS = (4, 9, 17, 31, 53, 127, 257, 379, 741, 1091, 1245, 1657, 2053, 2569, 3200)
H = np.array([-2.898498961e-19, -.003056490721, 3.188365547e-18, .01946494363,
              -9.411783740e-18, -.07126149452, 1.638316841e-17, .3048911786, .4999237261])
H = np.r_[H, H[-2::-1]]
BINS = np.arange(N//2+1)
FREQ = FS*BINS/N
FIR = np.real(np.exp(-2j*np.pi*np.outer(FREQ/96000, np.arange(17)-8)) @ H)


def hp(alpha, frequency):
    return 1-alpha/(1-(1-alpha)*np.exp(-2j*np.pi*frequency/FS))


class Lab:
    def __init__(self, library):
        self.library = ct.CDLL(str(library.resolve()))
        f32 = np.ctypeslib.ndpointer(dtype=np.float32, flags='C_CONTIGUOUS')
        f64 = np.ctypeslib.ndpointer(dtype=np.float64, flags='C_CONTIGUOUS')
        u, f = ct.c_uint, ct.c_float
        for name, args in (
            ('loc_render', [u,f,u,f32,f32,u]),
            ('loc_trace', [f,u,f32,f32,u]),
            ('loc_high', [f,u,u,f64,f64,u,u]),
            ('loc_motion', [u,f32,f32,u]),
        ):
            fn = getattr(self.library,name)
            fn.argtypes, fn.restype = args,None

    def render(self, audio, register, fault, frozen=False):
        x = np.ascontiguousarray(audio,dtype=np.float32)
        y = np.empty_like(x)
        self.library.loc_render(frozen,register,fault,x,y,len(x))
        if not np.isfinite(y).all() or np.max(np.abs(y))>1:
            raise ValueError('Output containment')
        return y

    def trace(self, audio, register, fault):
        x = np.ascontiguousarray(audio,dtype=np.float32)
        data = np.empty((len(x),9),np.float32)
        self.library.loc_trace(register,fault,x,data,len(x))
        return data

    def high(self, k, amplitude, register, fault, factor):
        size = N*factor
        phase = 2*np.pi*k*np.arange(size)/size
        input_gain = amplitude*FIR[k]*hp(.00457,FREQ[k])
        x = np.ascontiguousarray(np.imag(input_gain*np.exp(1j*phase)))
        y = np.empty_like(x)
        self.library.loc_high(register,fault,FS*factor,x,y,size,7)
        bins = np.fft.rfft(y)[:len(FREQ)]/size
        # The original two 17-tap filters delay by 16 internal ticks.
        # Taking the odd output phase advances one tick (7.5 base frames).
        delay = np.exp(-2j*np.pi*FREQ*7.5/FS)
        bins *= FIR*hp(.00261,FREQ)*delay
        bins[-1] = 2*bins[-1].real
        at_base_rate = np.fft.irfft(bins*N)
        # Keep the original final limiter at base rate. Its own folding
        # is present in the diagnostic when the hard bound engages.
        return spectrum(np.clip(at_base_rate,-1,1))


def db(x):
    return 20*np.log10(np.maximum(np.abs(x),1e-15))


def rms(x):
    return np.sqrt(np.mean(np.square(x,dtype=np.float64)))


def oscillator(k, amplitude):
    return amplitude*np.sin(2*np.pi*k*np.arange(N)/N)


def spectrum(x):
    return np.fft.rfft(x)/len(x)


def harmonic_fields(y, k):
    out = []
    for h in range(1,10):
        i = h*k
        out.extend((float(db(2*y[i])), np.degrees(np.angle(1j*y[i]))) if i<N//2 else ('',''))
    return out


def measure_tones(lab, directory):
    names = ['set','register','leaky','input_peak_FS','frequency_Hz','raw_gain_dB','output_rms_dBFS']
    for h in range(1,10):
        names.extend((f'H{h}_peak_dBFS',f'H{h}_phase_deg_vs_sine'))
    sets = (
        ('characterization',(*ANCHORS,.23,.63,.81),(.003,.025,.2,.8),MEASURE_BINS),
        ('holdout',(.17,.68,.93),(.011,.11,.55),(13,73,171,541,1019,1831,3017)),
    )
    with (directory/'tones.csv').open('w',newline='') as fp:
        writer = csv.writer(fp)
        writer.writerow(names)
        for group, registers, amplitudes, bins in sets:
            for fault in (0,1):
                for register in registers:
                    for amplitude in amplitudes:
                        for k in bins:
                            audio = np.tile(oscillator(k,amplitude),8)
                            wave = lab.render(audio,register,fault)[-N:]
                            y = spectrum(wave)
                            writer.writerow([group,register,fault,amplitude,FREQ[k],db(2*y[k]/amplitude),
                                             db(rms(wave)),*harmonic_fields(y,k)])


def measure_im(lab, directory):
    with (directory/'im.csv').open('w',newline='') as fp:
        writer = csv.writer(fp)
        writer.writerow(('register','leaky','sum_input_peaks_FS','input_a_Hz','input_b_Hz',
                         'product','frequency_Hz','amplitude_peak_dBFS','phase_deg_vs_sine'))
        for a,b in ((83,197),(137,401),(769,941)):
            products = {'f1':a,'f2':b,'2f1':2*a,'2f2':2*b,'f2-f1':b-a,'f1+f2':a+b,
                        '2f1-f2':abs(2*a-b),'2f2-f1':2*b-a,'2f1+f2':2*a+b,'2f2+f1':2*b+a}
            for register in (*ANCHORS,.17,.68,.93):
                for fault in (0,1):
                    for level in (.025,.11,.55,.8):
                        x = np.tile(oscillator(a,level/2)+oscillator(b,level/2),8)
                        y = spectrum(lab.render(x,register,fault)[-N:])
                        for name,k in products.items():
                            writer.writerow((register,fault,level,FREQ[a],FREQ[b],name,FREQ[k],
                                             db(2*y[k]),np.degrees(np.angle(1j*y[k]))))


def alias_metrics(y,k):
    mask = (BINS%k!=0)
    a = np.abs(y[mask])
    power = 2*a*a
    if mask[-1]:
        power[-1] *= .5
    peak = np.argmax(a)
    return float(db(np.sqrt(np.sum(power)))), float(db(2*a[peak])), FREQ[mask][peak]


def measure_alias(lab, directory):
    with (directory/'alias.csv').open('w',newline='') as fp:
        writer = csv.writer(fp)
        writer.writerow(('register','leaky','input_peak_FS','frequency_Hz','original_alias_rms_dBFS',
                         'candidate_alias_rms_dBFS','high16_alias_rms_dBFS','high32_alias_rms_dBFS',
                         'high64_if_needed_alias_rms_dBFS','convergence_delta_floored_dB','converges',
                         'absolute_ceiling_dBFS','relative_frozen_ceiling_dBFS','relative_higher_ceiling_dBFS',
                         'new_absolute_miss','absolute_miss','relative_frozen_miss','relative_higher_miss',
                         'candidate_peak_alias_dBFS','candidate_peak_alias_Hz','candidate_H1_dBFS','higher_H1_dBFS'))
        for fault in (0,1):
            for register in ANCHORS:
                for amplitude in (.025,.2,.4):
                    for k in ALIAS_BINS:
                        x = np.tile(oscillator(k,amplitude),8)
                        y0 = spectrum(lab.render(x,register,fault,True)[-N:])
                        y1 = spectrum(lab.render(x,register,fault)[-N:])
                        y16,y32 = [lab.high(k,amplitude,register,fault,m) for m in (16,32)]
                        a0, _, _ = alias_metrics(y0,k)
                        a1, p, f = alias_metrics(y1,k)
                        h16, _, _ = alias_metrics(y16,k)
                        h32, _, _ = alias_metrics(y32,k)
                        high, h64, hRef = h32, '', y32
                        delta = abs(max(h16,-90)-max(h32,-90))
                        if delta>1.5:
                            hRef = lab.high(k,amplitude,register,fault,64)
                            h64, _, _ = alias_metrics(hRef,k)
                            high = h64
                            delta = abs(max(h32,-90)-max(h64,-90))
                        cap = -60 if FREQ[k]<=4400 else -45
                        rel0, relH = max(a0,-75)+6, max(high,-75)+6
                        writer.writerow((register,fault,amplitude,FREQ[k],a0,a1,h16,h32,h64,
                                         delta,int(delta<=1.5),cap,rel0,relH,int(a1>cap>=a0),
                                         int(a1>cap),int(a1>rel0),int(a1>relH),
                                         p,f,db(2*y1[k]),db(2*hRef[k])))


def measure_recovery(lab, directory):
    def tone(frames, hz, peak, decay):
        t = np.arange(frames)/FS
        return peak*np.sin(2*np.pi*hz*t)*np.exp(-t/decay)

    hit = tone(4320,137,.72,.05)
    probe = tone(9120,220,.015,.1)
    rest = (1,5,10,20,35,80,160,320,600)
    with (directory/'recovery.csv').open('w',newline='') as fp:
        writer = csv.writer(fp)
        writer.writerow(('register','leaky','gap_ms','probe_starting_charge','isolated_onset_dBFS',
                         'conditioned_onset_dBFS','incremental_onset_vs_isolated_dB',
                         'incremental_body_vs_isolated_dB','conditioned_tail_only_dBFS'))
        for r in (*ANCHORS,.17,.68,.93):
            for fault in (0,1):
                for gap in rest:
                    start = len(hit)+round(gap*FS/1000)
                    direct = np.r_[np.zeros(start),probe]
                    excite = direct.copy()
                    excite[:len(hit)] = hit
                    hit_only = np.r_[hit,np.zeros(len(direct)-len(hit))]
                    bare = lab.render(direct,r,fault)
                    after = lab.render(excite,r,fault)
                    tail = lab.trace(hit_only,r,fault)
                    first = slice(start+200,start+1160)
                    body = slice(start+2880,start+4800)
                    writer.writerow((r,fault,gap,tail[start-1,4],db(rms(bare[first])),db(rms(after[first])),
                                     db(rms((after-tail[:,0])[first])/rms(bare[first])),
                                     db(rms((after-tail[:,0])[body])/rms(bare[body])),db(rms(tail[first,0]))))

    columns = ('sample','register','leaky','input_FS','output_FS','smoothed_register',
               'cell_input_FS','driven','detector_charge','preamp','reduced_gain','clip_input','clip_output')
    with (directory/'nodes.csv').open('w',newline='') as fp:
        writer = csv.writer(fp)
        writer.writerow(columns)
        burst = np.r_[np.zeros(480),hit,np.zeros(1680),probe,np.zeros(18000)]
        for r in (*ANCHORS,.68):
            for f in (0,1):
                y = lab.trace(burst,r,f)
                same = lab.render(burst,r,f)
                if not np.array_equal(y[:,0],same):
                    raise ValueError('Trace changed output')
                for i in range(0,len(y),16):
                    writer.writerow((i,r,f,burst[i],*y[i]))


def measure_motion(lab, directory):
    count=14400
    x=np.ascontiguousarray(.025*np.sin(2*np.pi*223*np.arange(count)/FS),dtype=np.float32)
    with (directory/'motion.csv').open('w',newline='') as fp:
        writer=csv.writer(fp)
        writer.writerow(('leaky','at_frame','start_register','target_register','time_to_63_percent_ms',
                         'peak_during_transition_FS','detector_before','detector_after_10ms'))
        for fault in (0,1):
            trace=np.empty((count,3),np.float32)
            lab.library.loc_motion(fault,x,trace,count)
            if not np.isfinite(trace).all() or np.max(np.abs(trace[:,0]))>1:
                raise ValueError('Invalid live-control result')
            for start,target in ((4800,1.),(9600,.42)):
                old=trace[start-1,1]
                y=trace[start:start+4800,1]
                reached=np.flatnonzero(np.abs(y-target)<=abs(old-target)/np.e)
                if reached.size==0:
                    raise ValueError('Register did not settle')
                writer.writerow((fault,start,old,target,1000*(1+reached[0])/FS,
                                 np.max(np.abs(trace[start:start+480,0])),trace[start-1,2],trace[start+479,2]))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('library',type=Path)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--part',choices=('other','alias','all'),default='all')
    args=parser.parse_args()
    args.directory.mkdir(parents=True,exist_ok=True)
    lab=Lab(args.library)
    if args.part!='alias':
        measure_tones(lab,args.directory)
        measure_im(lab,args.directory)
        measure_recovery(lab,args.directory)
        measure_motion(lab,args.directory)
    if args.part!='other':
        measure_alias(lab,args.directory)
