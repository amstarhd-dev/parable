"""Render fixed-gain and RMS-matched AUX pairs and measure two DI performances."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
from scipy.signal import resample_poly

from validate import (FS, LATENCY, STATE_LATENCY, NODES, align, candidate,
                      full, relative, simulate, writer)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audition import pcm16, read_source

LEVELS = {"nominal":.004,"intermediate":.100,"overload":1.}
DI03 = "75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52"
DI11 = "f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc"


def input_audio(source, sha, first, seconds):
    if hashlib.sha256(source.read_bytes()).hexdigest()!=sha:
        raise ValueError(f"Unexpected DI: {source}")
    wave=read_source(source)[first:first+round(seconds*FS)].copy()
    n=FS//100
    fade=np.sin(np.linspace(0,np.pi/2,n))**2
    wave[:n]*=fade
    wave[-n:]*=fade[::-1]
    d=np.r_[wave,np.zeros(FS//2)]
    # Peak calibration is set on one common reconstruction. The two
    # paths get the identical voltage scale and their natural input rates.
    hi=resample_poly(d,8,1,window=("kaiser",9))
    scale=max(abs(hi))
    return d/scale,hi/scale


def held_spice(build, source, ngspice, path):
    dry,_=input_audio(source,DI11,57600,3.)
    n=FS*180//1000
    time=np.arange(n+1)/FS
    rows=[]
    for level,volts in LEVELS.items():
        x=volts*dry[:n+1]
        stimulus="Vsig src 0 PWL(\n"+"\n".join(
            f"+ {t:.12g} {v:.12g}" for t,v in zip(time,x))+"\n+ )"
        raw=simulate(ngspice,stimulus,time[-1],0,3e-6)
        reference=np.column_stack([np.interp(time[:-1],raw[:,0],raw[:,1+NODES.index(node)])
                                   for node in ("mic","aux","control")])
        for factor in (1,2,4):
            u=candidate(build/f"host{factor}",volts*dry[:n+64])
            aligned=np.c_[align(u[:,:2],LATENCY[factor])[:n],
                          align(u[:,2:3],STATE_LATENCY[factor])[:n]]
            for i,node in enumerate(("mic","aux","control")):
                rows.append((level,volts,factor,node,relative(aligned[:,i],reference[:,i]),
                             np.sqrt(np.mean((aligned[:,i]-reference[:,i])**2))))
    writer(path,("drive","input_peak_v_calibration","factor","node",
                 "waveform_residual_db","absolute_rms_error_v"),rows)


def listen(build,native,t03,t11,output):
    output.mkdir(parents=True,exist_ok=True)
    files={}
    metrics={}
    manifest={"input_peak_v":LEVELS,"raw_volts_per_full_scale":8,
              "frame_rate":FS,"audition_factor":2,"transport_frames":LATENCY[2],
              "fade_ms":10,"end_silence_seconds":.5,
              "source_sha256":{"take03":DI03,"take11":DI11},
              "segments":{"take03":[0,168000],"take11":[57600,201600]},
              "audition":{}}
    for label,path,digest,first,seconds in (
        ("take03",t03,DI03,0,3.5),("take11",t11,DI11,57600,3.)):
        x,high = input_audio(path,digest,first,seconds)
        metrics[label]={}
        for name,volts in LEVELS.items():
            ref,receipt=full(native,high*volts)
            metrics[label][name]={}
            for factor in (1,2,4):
                output_candidate=candidate(build/f"host{factor}",x*volts)
                c=align(output_candidate[:,:2],LATENCY[factor])
                control=align(output_candidate[:,2:3],STATE_LATENCY[factor])[:,0]
                window=slice(0,round(seconds*FS))
                aux_peaks=[float(max(abs(z[:,1]))) for z in (ref,c)]
                metrics[label][name][factor]=dict(
                    waveform_residual_db={node:relative(c[window,i],ref[window,i])
                                          for i,node in enumerate(("mic","aux"))},
                    detector_rms_error_v=float(np.sqrt(np.mean((control[window]-ref[window,2])**2))),
                    detector_peak_v=[float(max(ref[:,2])), float(max(control))],
                    aux_peak_v=aux_peaks,native_solver=receipt)
                if label!="take03" or factor!=2:
                    continue
                # Common calibration for raw. One constant RMS gain per
                # complete file for the matched pair, with shared headroom.
                signals={"reference":ref[:,1],"reduced":c[:,1]}
                rms={key:float(np.sqrt(np.mean(z*z))) for key,z in signals.items()}
                target=min(.12,*(.85*rms[k]/max(abs(z)) for k,z in signals.items()))
                gains={key:target/rms[key] for key in signals}
                manifest["audition"][name]=dict(aux_raw_peaks_v=aux_peaks,
                                                 rms_matching_gains=gains,aux_rms_v=rms)
                for key,z in signals.items():
                    files[f"{name}-{key}-fixed.wav"]=pcm16(z/8)
                    files[f"{name}-{key}-matched.wav"]=pcm16(z*gains[key])
    files["manifest.json"]=(json.dumps(manifest,indent=2)+"\n").encode()
    files["AUDIO_NOTICE.md"]=(Path(__file__).with_name("AUDIO_NOTICE.md")).read_bytes()
    for name,data in files.items():
        (output/name).write_bytes(data)
    with ZipFile(output/"m62v-reduction-audition.zip","w") as zipfile:
        for name,data in files.items():
            zipfile.writestr(ZipInfo(name,date_time=(2026,12,2,0,0,0)),data,ZIP_DEFLATED)
    return metrics


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("build","native","take03","take11","output","receipt"):
        p.add_argument(name,type=Path)
    p.add_argument("--ngspice",type=lambda x:str(Path(x).resolve()))
    p.add_argument("--spice-receipt",type=Path)
    a=p.parse_args()
    if bool(a.ngspice)!=bool(a.spice_receipt):
        p.error("--ngspice and --spice-receipt go together")
    result=listen(a.build,a.native,a.take03,a.take11,a.output)
    a.receipt.write_text(json.dumps(result,indent=2)+"\n")
    if a.ngspice:
        held_spice(a.build,a.take11,a.ngspice,a.spice_receipt)
