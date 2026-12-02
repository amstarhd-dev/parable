"""Validate AUX, MIC and detector against the frozen nonlinear circuit."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import product
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.signal import resample, resample_poly

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from characterize import FREQUENCIES, LEVELS, NODES, analysis_window, simulate, tone as spice_tone
from compare import render as native_render

FS, NATIVE = 48000, 384000
PORTS = ("mic","aux","control")
LATENCY = {1:0., 2:15., 4:22.5}
STATE_LATENCY = {1:0., 2:7., 4:10.5}
HOLD = ((173,.0053),(1373,.043),(5693,.270))
MULTITONE = ((353,1901,.005),(661,2083,.24))
FILES = {
    "sweep": ("grid","rate_factor","reference","frequency_hz","input_v_rms","node",
              "candidate_h1_rms_v","reference_h1_rms_v","h1_db","h1_deg",
              "max_strong_harmonic_db","waveform_residual_db","pass"),
    "harmonics": ("grid","rate_factor","reference","frequency_hz","input_v_rms","node",
                  "harmonic","candidate_peak_v","reference_peak_v","delta_db","delta_deg"),
}


def candidate(host, x):
    data = subprocess.check_output([str(host.resolve())],input=np.asarray(x,dtype="<f8").tobytes())
    y = np.frombuffer(data,dtype="<f8").reshape(-1,11)
    if len(y)!=len(x) or not np.isfinite(y).all():
        raise ValueError("Invalid reduced output")
    return y


def db(x):
    return 20*np.log10(np.maximum(abs(x),1e-20))


def relative(a,b):
    return float(db(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-20)))


def align(y, delay):
    # Use the declared transport only. A half-frame shift is interpolated
    # with a padded FFT, with no estimated gain or phase compensation.
    whole = int(delay)
    y = np.pad(y,((64,64),(0,0)))
    if delay == whole:
        return y[64+whole:len(y)-64+whole]
    z = resample(y,len(y)*2,axis=0)
    begin = 128+round(2*delay)
    return z[begin:begin+2*(len(y)-128):2]


def full(native, x):
    output, receipt = native_render(native,x)
    return resample_poly(output[:,:3],1,8,axis=0,window=("kaiser",9)),receipt


def coherent(wave, time):
    # Padding avoids a discontinuity at the measurement window boundary.
    i = round(time[0]*FS)-FS//20
    j = min(len(wave),round(time[-1]*FS)+FS//20)
    z = resample(wave[i:j],16*(j-i),axis=0)
    grid = (i+np.arange(len(z))/16)/FS
    return np.column_stack([np.interp(time,grid,col) for col in z.T])


def limits(y, r, periods, f):
    harmonics = np.arange(1,min(16,23999//f)+1)
    c = (2*np.fft.rfft(y,axis=0)/len(y))[periods*harmonics]
    g = (2*np.fft.rfft(r,axis=0)/len(r))[periods*harmonics]
    return harmonics,c,g


def sine_case(case, hosts, native, ng, spy):
    group,freq,level = case
    time,periods = analysis_window(freq)
    duration = time[-1]+.075
    x = lambda rate: np.sqrt(2)*level*np.sin(2*np.pi*freq*np.arange(int(duration*rate))/rate)
    native_signal, receipt = full(native,x(NATIVE))
    if group=="held":
        s, _ = spice_tone(ng, freq,level)
        spice = s[:,[NODES.index(n) for n in PORTS]]
    else:
        spice = None
    references = [("native384",coherent(native_signal,time))]
    if spice is not None:
        references.append(("spice",spice))
    summary,records,detectors = [],[],[]
    for factor,host in hosts.items():
        render = candidate(host,x(FS))
        y = coherent(align(render[:,:2], LATENCY[factor]),time)
        ctl = coherent(align(render[:,2:3],STATE_LATENCY[factor]),time)[:,0]
        for refname, ref in references:
            orders,c,g = limits(y,ref[:,:2],periods,freq)
            detectors.append((group,factor,refname,freq,level,float(ctl.mean()),
                        float(ref[:,2].mean()),float(np.sqrt(np.mean((ctl-ref[:,2])**2))),
                        receipt["rejected"]))
            for port,node in enumerate(PORTS[:2]):
                delta = db(c[:,port])-db(g[:,port])
                phase = np.angle(c[:,port]/np.where(abs(g[:,port])>1e-22,g[:,port],1e-22),deg=True)
                mask = abs(g[1:,port])>=abs(g[0,port])*.01
                worst = max(abs(delta[1:][mask]),default=0)
                ok = int(abs(delta[0])<=2 and abs(phase[0])<=20 and worst<=6
                         and (refname!="native384" or receipt["rejected"]==0))
                summary.append((group,factor,refname,freq,level,PORTS[port],abs(c[0,port])/np.sqrt(2),
                                abs(g[0,port])/np.sqrt(2),delta[0],phase[0],worst,
                                relative(y[:,port],ref[:,port]),ok))
                for k, xval, refval, dv, ph in zip(orders,c[:,port],g[:,port],delta,phase):
                    records.append((group,factor,refname,freq,level,PORTS[port],k,
                                    abs(xval),abs(refval),dv,ph))
        if group=="stock":
            # The archived SPICE grid contains complex H1 and H2–H16
            # magnitudes. Phase and residuals for those products live in
            # the separate full native comparison.
            orders,c,_ = limits(y,y,periods,freq)
            for port,node in enumerate(PORTS[:2]):
                row = spy[freq,level,node]
                ref1 = float(row["h1_v_rms"])
                g = np.array([ref1*np.sqrt(2),*(float(row[f"h{k}_v_peak"]) for k in orders[1:])])
                d = db(c[:,port])-db(g)
                phase = (np.angle(c[0,port]*1j,deg=True)-float(row["h1_phase_deg"])+180)%360-180
                worst = max(abs(d[1:][g[1:]>=g[0]*.01]),default=0)
                summary.append((group,factor,"spice_archive",freq,level,node,abs(c[0,port])/np.sqrt(2),
                                ref1,d[0],phase,worst,"",
                                int(abs(d[0])<=2 and abs(phase)<=20 and worst<=6)))
                for k,c0,g0,d0 in zip(orders,c[:,port],g,d):
                    records.append((group,factor,"spice_archive",freq,level,node,k,
                                    abs(c0),g0,d0,phase if k==1 else ""))
            row = spy[freq,level,"control"]
            detectors.append((group,factor,"spice_archive",freq,level,float(ctl.mean()),
                              float(row["dc_v"]),"",""))
    return summary,records,detectors


def writer(path,fields,rows):
    with path.open("w",newline="") as sink:
        w=csv.writer(sink,lineterminator="\n")
        w.writerow(fields)
        w.writerows(rows)


def sweep(hosts,native,ng,directory,jobs):
    with (Path(__file__).resolve().parents[1]/"data/spice/sweep.csv").open() as stream:
        spy={(int(r["frequency_hz"]),float(r["input_v_rms"]),r["node"]):r for r in csv.DictReader(stream)}
    cases = [("stock",f,a) for f,a in product(FREQUENCIES,LEVELS)] + [("held",f,a) for f,a in HOLD]
    with ThreadPoolExecutor(jobs) as pool:
        data=list(pool.map(lambda c:sine_case(c,hosts,native,ng,spy),cases))
    for key,i in (("sweep",0),("harmonics",1)):
        writer(directory/f"{key}.csv",FILES[key],(row for item in data for row in item[i]))
    writer(directory/"detector-sweep.csv",("grid","rate_factor","reference","frequency_hz",
           "input_v_rms","candidate_mean_v","reference_mean_v","rms_delta_v","native_rejected"),
           (row for item in data for row in item[2]))


def psine(t, f):
    return np.sin(2*np.pi*f*t)


def aliases(hosts,native,directory):
    rows=[]
    for f,level in product((311,743,2221,4343,7297,12031,20003),(.02,.1,.4)):
        n = int(1.75*FS)
        x = lambda rate: np.sqrt(2)*level*psine(np.arange(n*rate//FS)/rate,f)
        reference, receipt=full(native,x(NATIVE))
        window=slice(n-FS-1000,n-1000)
        g=np.fft.rfft(reference[window,:2],axis=0)/FS
        nonharmonic=(np.arange(len(g))%f!=0)
        nonharmonic[-1]=False
        for factor,host in hosts.items():
            y=align(candidate(host,x(FS))[:,:2],LATENCY[factor])
            c=np.fft.rfft(y[window],axis=0)/FS
            for port,node in enumerate(PORTS[:2]):
                vals=[db(np.linalg.norm(p[nonharmonic,port])*np.sqrt(2))
                      for p in (c,g,c-g)]
                rows.append((factor,f,level,node,*vals,receipt["unsettled"],receipt["rejected"]))
    writer(directory/"alias.csv",("rate_factor","frequency_hz","input_v_rms","node",
           "nonharmonic_candidate_dbv","nonharmonic_reference_dbv","residual_dbv",
           "reference_unsettled","reference_rejected"),rows)


def multitone(hosts,native,ng,directory):
    rows=[]
    for a,b,peak in MULTITONE:
        end=1.3
        x=lambda rate:peak/2*(psine(np.arange(round(end*rate))/rate,a)+psine(np.arange(round(end*rate))/rate,b))
        ref,n=full(native,x(NATIVE))
        seed = "Bsrc src 0 v={" + f"{peak/2}*(sin({2*np.pi*a}*time)+sin({2*np.pi*b}*time))" + "}"
        raw=simulate(ng,seed,end+.001,.19,min(5e-6,1/(128*b)))
        window=slice(FS//4,5*FS//4)
        grid=np.arange(FS//4,5*FS//4)/FS
        s=np.column_stack([np.interp(grid,raw[:,0],raw[:,1+NODES.index(k)]) for k in PORTS[:2]])
        spectra = {"spice":2*np.fft.rfft(s,axis=0)/FS,
                   "native384":2*np.fft.rfft(ref[window,:2],axis=0)/FS}
        products = (a,b,2*a,2*b,b-a,a+b,abs(2*a-b),abs(2*b-a),2*a+b,2*b+a)
        for factor,host in hosts.items():
            y=align(candidate(host,x(FS))[:,:2],LATENCY[factor])[window]
            c=2*np.fft.rfft(y,axis=0)/FS
            for label,g in spectra.items():
                for port,node in enumerate(PORTS[:2]):
                    for product_hz in products:
                        u,v=c[product_hz,port],g[product_hz,port]
                        rows.append((factor,label,a,b,peak,node,product_hz,db(u),db(v),
                                     db(u)-db(v),np.angle(u/(v if abs(v)>1e-22 else 1e-22),deg=True),
                                     n["rejected"]))
    writer(directory/"intermod.csv",("rate_factor","reference","tone_a_hz","tone_b_hz",
           "input_total_peak_v","node","product_hz","candidate_peak_dbv","reference_peak_dbv",
           "delta_db","delta_deg","native_rejected"),rows)


def stimuli():
    # Linear envelope knots are shared by the digital and SPICE renderers.
    yield ("step20",1.8,1000,[(0,.002),(1,.002),(1.000001,.02),(1.3,.02),(1.300001,.002)],(1.,1.3))
    yield ("weak_after_hits",1.45,233,[(0,.0011),(.1,.0011),(.1001,.24),(.115,.24),
          (.1151,.0011),(.42,.0011),(.4201,.24),(.65,.24),(.6501,.0011)],(.1,.115,.42,.65))
    yield ("decay_and_attack",1.35,877,[(0,0),(.025,.003),(.1,.10),(.3,.016),(.39,.0003),
          (.51,.0003),(.5101,.38),(.531,.08),(.75,.004),(.9,.004),(.9001,.006),(.952,.002)],(.51,.9))


def transients(hosts,native,ng,directory):
    rows=[]; summaries=[]
    for name,duration,freq,knots,edges in stimuli():
        x=lambda rate:np.sqrt(2)*psine(np.arange(round(duration*rate))/rate,freq)*np.interp(
                  np.arange(round(duration*rate))/rate,*np.asarray(knots).T)
        ref,n=full(native,x(NATIVE))
        env=" ".join(f"{t} {np.sqrt(2)*v:.13g}" for t,v in knots)
        seed=f"Vcarrier carrier 0 SIN(0 1 {freq})\nVenv env 0 PWL({env})\nBsrc src 0 v={{v(carrier)*v(env)}}"
        cause=simulate(ng,seed,duration,0,5e-6)
        grid=np.arange(round(duration*FS))/FS
        s=np.column_stack([np.interp(grid,cause[:,0],cause[:,1+NODES.index(k)]) for k in PORTS])
        for factor,host in hosts.items():
            entire=candidate(host,x(FS))
            m=np.c_[align(entire[:,:2],LATENCY[factor]),
                    align(entire[:,2:3],STATE_LATENCY[factor])]
            for label,ref_y in (("native384",ref),("spice",s)):
                for idx in range(0,len(m)-48,48):
                    u=m[idx:idx+48]
                    g=ref_y[idx:idx+48]
                    rows.append((name,factor,label,idx/FS,*u[:,:2].std(axis=0),float(u[:,2].mean()),
                                 *g[:,:2].std(axis=0),float(g[:,2].mean())))
                for edge in edges:
                    begin=round(edge*FS)
                    length=min(2400,len(m)-begin)
                    sl=slice(begin,begin+length)
                    for i,node in enumerate(PORTS):
                        summaries.append((name, factor,label,edge,node,
                                          relative(m[sl,i],ref_y[sl,i]),
                                          float(np.sqrt(np.mean((m[sl,i]-ref_y[sl,i])**2))),
                                          n["rejected"]))
    writer(directory/"transients.csv",("stimulus","rate_factor","reference","start_s","candidate_mic_rms_v",
           "candidate_aux_rms_v","candidate_control_v","reference_mic_rms_v",
           "reference_aux_rms_v","reference_control_v"),rows)
    writer(directory/"edge-residuals.csv",("stimulus","rate_factor","reference","edge_s","node",
           "waveform_residual_db","waveform_error_rms_v","reference_rejected"),summaries)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("build",type=Path)
    p.add_argument("native",type=Path)
    p.add_argument("ngspice",type=lambda x:str(Path(x).resolve()))
    p.add_argument("directory",type=Path)
    p.add_argument("--part",choices=("sweep","dynamics","alias","all"),default="all")
    p.add_argument("--jobs",type=int,default=2)
    a=p.parse_args()
    a.directory.mkdir(parents=True,exist_ok=True)
    hosts={f:a.build/f"host{f}" for f in LATENCY}
    if a.part in ("sweep","all"): sweep(hosts,a.native,a.ngspice,a.directory,a.jobs)
    if a.part in ("dynamics","all"):
        multitone(hosts,a.native,a.ngspice,a.directory)
        transients(hosts,a.native,a.ngspice,a.directory)
    if a.part in ("alias","all"): aliases(hosts,a.native,a.directory)
