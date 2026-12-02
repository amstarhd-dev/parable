"""Measure Q8 independently with the same prescribed Q4 collector drive as SPICE."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from characterize import measurements


def compare(host, spice, output):
    with spice.open() as source, output.open("w",newline="") as sink:
        writer=csv.writer(sink,lineterminator="\n")
        writer.writerow(("frequency_hz","driven_q4_rms_v","h1_delta_db","spice_thd_pct",
                         "candidate_thd_pct","q8_collector_dc_delta_v","h2_delta_db",
                         "h2_phase_delta_deg","h3_delta_db","h3_phase_delta_deg"))
        for row in csv.DictReader(source):
            f=int(row["frequency_hz"])
            v=float(row["driven_q4_rms_v"])
            start=np.ceil(.65*f)/f
            grid=start+np.arange(3072)/(256*f)
            time=np.arange(int((start+12/f+.001)*192000))/192000
            x=v*np.sqrt(2)*np.sin(2*np.pi*f*time)
            wave=np.frombuffer(subprocess.check_output([str(host.resolve())],input=x.tobytes())).reshape(-1,2)
            to_measure=np.column_stack([np.interp(grid,time,z) for z in wave.T])
            mean,_,h,thd=measurements(to_measure,12)
            distortion=[]
            for k in (2,3):
                delta=20*np.log10(abs(h[k-1,0])/float(row[f"h{k}_peak_v"]))
                phase=np.angle(h[k-1,0]/(-1j)**k,deg=True)
                phase=(phase-float(row[f"h{k}_relative_phase_deg"])+180)%360-180
                distortion.extend((delta,phase))
            writer.writerow((f,v,20*np.log10(abs(h[0,0])/np.sqrt(2)/float(row["aux_h1_rms_v"])),
                             row["aux_thd_pct"],thd[0],mean[1]+4.909457143-float(row["q8_mean_v"]),
                             *distortion))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("host",type=Path)
    p.add_argument("spice",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    compare(a.host,a.spice,a.output)
