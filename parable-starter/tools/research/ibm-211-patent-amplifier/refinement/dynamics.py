"""Resolve the leading edge of strong notes and evaluate magnetic memory on DI."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from lab import Case, INPUT_RATE, Lab, PLAY_RATE, rms, select, tone, write_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ngspice", default="ngspice")
    args = parser.parse_args()
    lab = Lab(args.frozen, args.ngspice, args.out)
    long = tone(440, round(.61*INPUT_RATE))
    mask = (np.arange(len(long)) >= round(.22*INPUT_RATE)) & (np.arange(len(long)) < round(.37*INPUT_RATE))
    jobs = []
    for strength in (3, 30, 300):
        src = np.where(mask, strength*.001, .0003) * long
        jobs.append(Case(f"attack-{strength}mV", src))
    rate, low = wavfile.read(args.inputs/"low-register-riff.wav")
    assert rate == PLAY_RATE
    low = resample_poly(low[:round(.98*rate)].astype(float), 1, 2)
    src = np.pad(low*.030/rms(low), (round(.08*INPUT_RATE), round(.20*INPUT_RATE)))
    jobs.extend((Case("magnetic-memory-off", src), Case("magnetic-memory-on", src, hysteresis=1, loss=1)))
    with ThreadPoolExecutor(max_workers=3) as pool:
        runs = list(pool.map(lab.run, jobs))
    result = {}
    for case,d in zip(jobs[:3],runs[:3]):
        base = select(d, .15,.20)
        base_bias = np.mean((d["e3"]-d["interref"])[base])
        windows = []
        for start, stop in ((0,5),(5,15),(15,35),(35,70),(100,150),(150,175),
                            (175,200),(200,250),(300,350)):
            where = select(d, .22+start/1000,.22+stop/1000)
            windows.append(dict(start_ms=start, stop_ms=stop,
                                output_rms_V=rms(d["tap"][where]),
                                T3_bias_cap_shift_V=float(np.mean(
                                    (d["e3"]-d["interref"])[where])-base_bias),
                                T2_emitter_bias_shift_V=float(np.mean(
                                    d["e2"][where])-np.mean(d["e2"][base]))))
        result[case.label] = dict(pre_RMS_V=rms(d["tap"][base]), windows=windows)
    a,b = [run["tap"] for run in runs[-2:]]
    result["memory_and_loss"] = dict(
        relative_error=rms(a-b)/rms(a), RMS_change_dB=float(20*np.log10(rms(b)/rms(a))),
        RMS_equalized_relative_error=rms(a/rms(a)-b/rms(b)),
        input="first .98 s of the low-register riff at 30 mV RMS")
    responses = []
    for position in (.2,.5,.8):
        case = Case(f"ac-{position}", np.zeros(10), gain=position)
        netlist, _ = lab.netlist(case)
        header = netlist.split(".control\n")[0].replace(
            'Ainput %vd([source 0]) drive\n.model drive filesource(file="guitar.dat" amploffset=[0] amplscale=[1])',
            "Vinput source 0 DC 0 AC 1")
        control = """ .control
set noaskquit
ac dec 50 20 20000
let gain = db(v(tap)/v(source))
let headgain = db(v(head)/v(source))
let zin = mag(v(mic)/((v(source)-v(mic))/180))
set numdgt=15
set wr_singlescale
wrdata response.dat gain headgain zin
quit
.endc
.end
""".lstrip()
        job = lab.out/"scratch"/case.label
        lab.execute(job, header+control)
        data = np.loadtxt(job/"response.dat")
        assert np.isfinite(data).all() and len(data) > 100
        responses.extend(dict(record_control=position,frequency_Hz=f,tap_gain_dB=g,
                              head_gain_dB=h,input_Z_ohm=z) for f,g,h,z in data)
    write_csv(lab.out/"small-signal-ac.csv",responses)
    (lab.out/"dynamics.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result["memory_and_loss"],indent=2),flush=True)


if __name__ == "__main__":
    main()
