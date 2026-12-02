"""Summarize the registered spectral, dynamics and linked instruction measurements."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np


def read(p):
    with p.open() as stream:
        return list(csv.DictReader(stream))


def steady_state(t, y, start, end):
    select=(t>=start)&(t<end)
    plateau=np.median(y[(t>=end-.13)&(t<end)]) if end-start>.13 else np.median(y[select])
    err=abs(20*np.log10(np.maximum(y[select],1e-20)/max(plateau,1e-20)))
    within=np.flatnonzero(np.logical_and.accumulate((err<=2)[::-1])[::-1])
    return round(float((t[select][within[0]]-start)*1000)) if len(within) else None


def summarize(data):
    sweep=read(data/"sweep.csv")
    dynam=read(data/"transients.csv")
    arm=read(data/"profile.csv")
    alias=read(data/"alias.csv")
    intermod=read(data/"intermod.csv")
    result={}
    for fac in ("1","2","4"):
        stage={}
        for subset in ("stock","held"):
            stage[subset]={}
            for ref in ("native384","spice_archive" if subset=="stock" else "spice"):
                subset_summary={}
                for node in ("mic","aux"):
                    group=[r for r in sweep if r["grid"]==subset and r["reference"]==ref
                           and r["node"]==node and r["rate_factor"]==fac]
                    h1=[abs(float(r["h1_db"])) for r in group]
                    harmonics=[float(r["max_strong_harmonic_db"]) for r in group]
                    phase=[abs(float(r["h1_deg"])) for r in group]
                    subset_summary[node]=dict(total=len(group),passing=sum(int(r["pass"]) for r in group),
                            median_abs_h1_db=float(np.median(h1)),
                            max_abs_h1_db=max(h1),max_abs_h1_deg=max(phase),
                            max_strong_harmonic_error_db=max(harmonics))
                stage[subset][ref]=subset_summary
        stage["step"]={}
        for ref in ("native384","spice"):
            rows=[r for r in dynam if r["rate_factor"]==fac and r["reference"]==ref
                  and r["stimulus"]=="step20"]
            t=np.array([float(r["start_s"]) for r in rows])
            out={}
            for port in ("mic","aux"):
                z=[np.array([float(r[f"{side}_{port}_rms_v"]) for r in rows])
                   for side in ("candidate","reference")]
                out[port]=dict(attack_ms_candidate_reference=[steady_state(t,y,1.,1.3) for y in z],
                        recovery_ms_candidate_reference=[steady_state(t,y,1.3,1.799) for y in z])
            err=[float(r["candidate_control_v"])-float(r["reference_control_v"]) for r in rows]
            out["control_rms_error_v"]=float(np.sqrt(np.mean(np.square(err))))
            stage["step"][ref]=out
        stage["im"]={}
        for ref in ("native384","spice"):
            out={}
            rows=[r for r in intermod if r["rate_factor"]==fac and r["reference"]==ref]
            for node in ("mic","aux"):
                errors=[]
                for r in rows:
                    if r["node"]!=node or r["product_hz"] in (r["tone_a_hz"],r["tone_b_hz"]):
                        continue
                    anchor=max(float(q["reference_peak_dbv"]) for q in rows if q["node"]==node
                               and q["tone_a_hz"]==r["tone_a_hz"]
                               and q["product_hz"] in (r["tone_a_hz"],r["tone_b_hz"]))
                    if float(r["reference_peak_dbv"])>=anchor-40:
                        errors.append(abs(float(r["delta_db"])))
                out[node]=dict(strong_products=len(errors),
                               median_abs_error_db=float(np.median(errors)) if errors else None,
                               worst_abs_error_db=max(errors,default=None))
            stage["im"][ref]=out
        peak=max((r for r in arm if r["factor"]==fac),key=lambda r:int(r["peak_instructions"]))
        stage["profile"]={k:int(peak[k]) for k in
                          ("peak_instructions","ideal_2issue_floor_cycles","peak_vdiv_in_same_block",
                           "linked_flash_b","static_ram_b")}
        stage["profile"]["host_arm_max_delta_v"]=max(float(r["host_arm_peak_delta_v"]) for r in arm if r["factor"]==fac)
        aval=[r for r in alias if r["rate_factor"]==fac and r["node"]=="aux"
              and not int(r["reference_rejected"])]
        stage["alias_aux"]=dict(reference_valid_cases=len(aval),
                    median_nonharmonic_residual_dbv=float(np.median([float(r["residual_dbv"]) for r in aval])),
                    worst_nonharmonic_residual_dbv=max(float(r["residual_dbv"]) for r in aval))
        result[fac]=stage
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    a=p.parse_args()
    print(json.dumps(summarize(a.data),indent=2))
