"""Plot detector and jack trajectories for the 20 dB step and held-out hits."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot(source,target):
    with source.open() as stream:
        all_rows=list(csv.DictReader(stream))
    fig,axes=plt.subplots(3,2,figsize=(11,7.5),sharex="col")
    for col,(stim,title) in enumerate((("step20","1 kHz, 20 dB step"),
                                       ("weak_after_hits","Held-out weak note after two hits"))):
        rows=[r for r in all_rows if r["stimulus"]==stim
              and r["rate_factor"]=="2" and r["reference"]=="spice"]
        t=np.array([float(r["start_s"]) for r in rows])
        for i,(field,ylabel) in enumerate((("control_v","Detector (V)"),
                       ("mic_rms_v","MIC (dBV)"),("aux_rms_v","AUX (dBV)"))):
            ax=axes[i,col]
            for name,series in (("reference","SPICE"),("candidate","2× reduction")):
                y=np.array([float(r[f"{name}_{field}"]) for r in rows])
                if i:
                    y=20*np.log10(np.maximum(y,1e-8))
                ax.plot(t,y,label=series,lw=1.45)
            ax.set_ylabel(ylabel)
            ax.grid(alpha=.2)
            if i==0:
                ax.set_title(title)
                ax.legend(loc="best")
            if i==2:
                ax.set_xlabel("Seconds")
        if col==0:
            axes[0,col].set_xlim(.95,1.56)
        else:
            axes[0,col].set_xlim(.05,1.18)
    fig.tight_layout()
    fig.savefig(target,dpi=135)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("transients",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    plot(a.transients,a.output)
