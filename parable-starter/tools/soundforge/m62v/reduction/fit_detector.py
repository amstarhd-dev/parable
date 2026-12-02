"""Measure the phase-splitter's loading resistance from capacitor branch currents."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

import numpy as np

from fit import NOMINAL, port_map
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import characterize


def fit(ngspice):
    # These are public fitting signals. The independent fixtures are in validate.py.
    cases=((997,.002),(997,.02),(997,.1),(997,.4),(140,.02))
    characterize.NODES=("q5b","q5c","q5e","q6b","q7b","control","fet_g")
    u=np.linspace(-4,4,513)
    unloaded = port_map("q5",0.,u,source_r=0)
    b0,c0,e0=NOMINAL["q5"]

    def one(case):
        f,a=case
        wave=characterize.simulate(ngspice,f"Vsig src 0 SIN(0 {a*np.sqrt(2)} {f})",.055,0,1.8e-6)
        time=np.arange(round(.055*384000))/384000
        b,c,e,b6,b7,ctl,gate=np.array([np.interp(time,wave[:,0],col) for col in wave[:,1:].T])
        ic = 2e-6*np.gradient(c-b6)*384000*1e6
        ie = 2e-6*np.gradient(e-b7)*384000*1e6
        y = np.c_[c-c0-np.interp(b-b0,u,unloaded[:,0]),e-e0-np.interp(b-b0,u,unloaded[:,1])]
        z = np.c_[-ic,-ie]*1e-6
        # The follower is active here. Record the regime that reaches
        # cutoff or saturation separately from the local impedance fit.
        mask=(np.abs(ic)+np.abs(ie)>1)&(c>e+.35)&(e>.15)&(np.abs(b-b0)<3)&(time>.0001)
        fit_z=z[mask]
        fit_y=y[mask]
        # Compute net rectifier current independently from the shared capacitor.
        pump = 2*np.gradient(ctl)*384000 + ctl + (ctl-gate)
        receipt=dict(frequency_hz=f,input_v_rms=a,active_rows=int(mask.sum()),
                     max_control_v=float(max(ctl)),max_net_pump_estimate_microamps=float(max(pump)),
                     q5c_max_v=float(max(c)),q5e_max_v=float(max(e)))
        return fit_z,fit_y,receipt

    with ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(one,cases))
    z=np.vstack([r[0] for r in rows])
    y=np.vstack([r[1] for r in rows])
    resistance=np.linalg.lstsq(z,y,rcond=None)[0].T
    return dict(active_fit_resistance_ohm=resistance.tolist(),
                rms_voltage_residual=np.sqrt(np.mean((y-z@resistance.T)**2,axis=0)).tolist(),
                observations=int(len(z)),cases=[r[2] for r in rows])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ngspice",type=lambda x:str(Path(x).resolve()))
    p.add_argument("output",type=Path)
    a=p.parse_args()
    a.output.write_text(json.dumps(fit(a.ngspice),indent=2)+"\n")
