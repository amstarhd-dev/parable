"""Matched-window low-frequency and frozen-detector probes of the stock specimen."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from characterize import NODES, measurements, simulate
from compare import tone, PORTS


def run(ngspice, native, directory, jobs, part="all"):
    directory.mkdir(parents=True, exist_ok=True)

    def low_case(case):
        f, level, step = case
        times = [np.ceil(edge*f)/f for edge in (1.1, 2.1, 3.1)]
        duration = times[-1]+8/f+.001
        raw = simulate(ngspice, f"Vsig src 0 SIN(0 {np.sqrt(2)*level} {f})",
                       duration, times[0]-.001, step)
        wave, _, receipt = tone(native, 384000, f, level, duration) if step==10e-6 else (None, None, None)
        rows = []
        traces=[("spice",raw[:,1:],raw[:,0],NODES,step)]
        if wave is not None:
            traces.append(("native384",wave,np.arange(len(wave))/384000,PORTS,1/384000))
        for source, values, time, names, time_step in traces:
            for seconds in times:
                t = seconds + np.arange(2048)/(256*f)
                w = np.column_stack([np.interp(t, time, values[:, names.index(n)])
                                     for n in ("mic", "aux", "control")])
                dc, _, harmonics, thd = measurements(w, 8)
                rows.append((source, f, level, time_step, seconds, dc[2], abs(harmonics[0, 0])/np.sqrt(2),
                             abs(harmonics[0, 1])/np.sqrt(2), thd[1],
                             receipt["rejected"] if source=="native384" else 0))
        return rows

    def clamp_case(case):
        control, level, f = case
        window = 12/f
        end = .25+window
        extra = f"Vclamp control 0 {control}"
        raw = simulate(ngspice, f"Vsig src 0 SIN(0 {np.sqrt(2)*level} {f})",
                       end, .2499, min(7e-6, 1/(128*f)), extra)
        time = .25+np.arange(3072)/(256*f)
        w = np.column_stack([np.interp(time, raw[:, 0], col) for col in raw[:, 1:].T])
        dc, _, harmonics, thd = measurements(w, 12)
        rows = []
        for node in ("fet_d", "fet_g", "fet_s", "mic", "q3c", "q4c", "q5c", "q5e", "q8c", "aux"):
            i = NODES.index(node)
            h1 = harmonics[0,i]
            rows.append((control, level, f, node, dc[i], abs(h1)/np.sqrt(2),
                         np.angle(h1/harmonics[0,0], deg=True), thd[i],
                         abs(harmonics[1,i]), np.angle(harmonics[1,i]/harmonics[0,0]**2, deg=True)))
        return rows

    def aux_case(case):
        level,f=case
        window=12/f
        start=np.ceil(.65*f)/f
        extra=f"Vq4 q4c 0 SIN(4.002738 {np.sqrt(2)*level} {f})"
        raw=simulate(ngspice,"Vsrc src 0 0",start+window,start-.001,
                     min(8e-6,1/(128*f)),extra)
        time=start+np.arange(3072)/(256*f)
        y=np.column_stack([np.interp(time,raw[:,0],col) for col in raw[:,1:].T])
        dc,_,h,thd=measurements(y,12)
        k=NODES.index("aux")
        upstream=NODES.index("q4c")
        return [(f,level,dc[NODES.index("q8c")],abs(h[0,k])/np.sqrt(2),
                 thd[k],*(abs(h[n,k]) for n in range(1,6)),
                 *(np.angle(h[n,k]/h[0,upstream]**(n+1),deg=True) for n in range(1,6)))]

    with ThreadPoolExecutor(jobs) as pool:
        for name, cases, header, evaluate in (
            ("low-windows.csv", [(f,v,10e-6) for f,v in ((40,.002),(40,.02),(60,.002),(140,.02),(220,.02))]
             + [(40,v,dt) for v in (.002,.02) for dt in (5e-6,2.5e-6)],
             ("specimen","frequency_hz","input_rms_v","max_step_s","start_s","control_mean_v",
              "mic_h1_rms_v","aux_h1_rms_v","aux_thd_pct","rejected"), low_case),
            ("clamped.csv", [(cv,level,f) for cv in (0.,3.94,3.95,3.965,4.05,4.25,5.6,6.5,8.99)
                             for level,f in ((.0001,997),(.002,997),(.1,997),(.4,997))]
                             + [(cv,.002,f) for cv in (0.,3.965,4.25,8.99) for f in (80,4800)],
             ("control_v","input_rms_v","frequency_hz","node","mean_v","h1_rms_v",
              "h1_phase_deg","thd_pct","h2_peak_v","h2_phase_relative_deg"), clamp_case),
            ("aux-isolated.csv",[(level,f) for level in (.04,.4,.8,1.08,1.4)
                                 for f in (90,997,6800)],
             ("frequency_hz","driven_q4_rms_v","q8_mean_v","aux_h1_rms_v","aux_thd_pct",
              *(f"h{i}_peak_v" for i in range(2,7)),
              *(f"h{i}_relative_phase_deg" for i in range(2,7))),aux_case)):
            if part!="all" and not name.startswith(part):
                continue
            with (directory/name).open("w",newline="") as stream:
                writer = csv.writer(stream,lineterminator="\n")
                writer.writerow(header)
                for rows in pool.map(evaluate, cases):
                    writer.writerows(rows)
                    stream.flush()


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ngspice",type=lambda s:str(Path(s).resolve()))
    p.add_argument("native",type=Path)
    p.add_argument("directory",type=Path)
    p.add_argument("--jobs",type=int,default=3)
    p.add_argument("--part",choices=("all","low","clamped","aux"),default="all")
    a=p.parse_args()
    run(a.ngspice,a.native,a.directory,a.jobs,a.part)
