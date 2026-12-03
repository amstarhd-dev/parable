"""IBM patent amplifier, offline physical-sensitivity laboratory.

Use a pinned checkout or an unpacked original experiment for --frozen.
The exact audition input PCM files and input_manifest.json ship in the archive.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
INPUT_RATE = 24000
PLAY_RATE = 48000
MEASURE_RATE = 96000
LEVELS = (.1, .3, 1, 3, 10, 30, 100, 300)
GAINS = (.2, .5, .8)
FREQS = (120, 440, 1760, 3520)
FIELDS = ("tap", "head", "mic", "source", "c1", "b1", "e1", "c2", "b2", "e2",
          "c3", "b3", "e3", "fp2", "fp3", "interref")
SENSE = ("vc1", "vb1", "vc2", "vb2", "vc3", "vb3", "vce", "vcb", "veb")
BASE = dict(INTER_LP=.8, INTER_N=4, OUT_LP=.17, OUT_N=3, K=.994,
            LS_LEAK2=0., LS_LEAK3=0., RPD=50, RSD=3, RPO=11, RSO=.25,
            KNEE2=.005, KNEE3=.024, IS_FACTOR=1, BF_FACTOR=1, LEAK_FACTOR=1,
            STORAGE=1, VCE_KNEE=30, VCB_KNEE=40, VEB_KNEE=12)
CORNERS = {
    "devices_low": dict(IS_FACTOR=.55, BF_FACTOR=.72, LEAK_FACTOR=.5),
    "devices_high": dict(IS_FACTOR=1.65, BF_FACTOR=1.32, LEAK_FACTOR=2.5),
    "turns_low": dict(INTER_N=3.08, OUT_N=2.5),
    "turns_high": dict(INTER_N=5, OUT_N=4.5),
    "inductance_low": dict(INTER_LP=.4, OUT_LP=.085),
    "inductance_high": dict(INTER_LP=1.4, OUT_LP=.30),
    "lossy_windings": dict(RPD=136, RSD=7.9, RPO=34, RSO=1.45,
                         K=.98, LS_LEAK2=.00025, LS_LEAK3=.00012),
    "saturation_early": dict(KNEE2=.0037, KNEE3=.018),
    "saturation_late": dict(KNEE2=.008, KNEE3=.039),
    "breakdown_low": dict(VCE_KNEE=28, VCB_KNEE=38, VEB_KNEE=11),
    "breakdown_high": dict(VCE_KNEE=36, VCB_KNEE=48, VEB_KNEE=16),
    "combined_low": dict(IS_FACTOR=.55, BF_FACTOR=.72, LEAK_FACTOR=.5,
                         INTER_N=3.08, OUT_N=2.5, INTER_LP=.4, OUT_LP=.085,
                         VCE_KNEE=28, VCB_KNEE=38, VEB_KNEE=11),
    "combined_high": dict(IS_FACTOR=1.65, BF_FACTOR=1.32, LEAK_FACTOR=2.5,
                          INTER_N=5, OUT_N=4.5, INTER_LP=1.4, OUT_LP=.30,
                          VCE_KNEE=36, VCB_KNEE=48, VEB_KNEE=16),
    "storage_low": dict(STORAGE=.1),
    "storage_high": dict(STORAGE=4),
}


@dataclass
class Case:
    label: str
    input_signal: np.ndarray
    gain: float = .5
    model: str = "refined"
    sat: int = 1
    ce: int = 1
    cb: int = 1
    eb: int = 1
    hysteresis: int = 0
    loss: int = 0
    temp: float = 25
    resistance: float = 180
    out_rate: int = MEASURE_RATE
    step_divisor: int = 2
    params: dict = field(default_factory=dict)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def safe_replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Frozen reference changed or missing: {old!r}")
    return text.replace(old, new)


def include(path):
    return f'.include "{path.resolve()}"\n'


class Lab:
    def __init__(self, frozen, ngspice, out):
        self.frozen = frozen
        self.ngspice = ngspice
        self.out = out
        self.orig = (frozen / "ibm-211-patent-probe/record-path.cir").read_text()
        v2_root = frozen / "ibm-211-patent-probe-v2"
        self.v2_devices = v2_root / "devices.lib"
        spec = importlib.util.spec_from_file_location("frozen_v2", v2_root / "probe_v2.py")
        v2 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(v2)
        self.v2 = v2

    def netlist(self, case):
        stop = (len(case.input_signal) - 1) / INPUT_RATE
        if case.model in ("original", "v2"):
            template = self.v2.circuit(self.orig, "baseline" if case.model == "original" else "combined",
                                       stop, 1 / (case.out_rate * case.step_divisor))
            # Leave the frozen constants and original temperature untouched.
            title, data = template.split("\n", 1)
            data = "\n".join(f'.include "{line[9:]}"' if line.startswith(".include /") else line
                             for line in data.split("\n"))
            data = safe_replace(data, "tran 20.833333u", f"tran {1 / case.out_rate:.15g}")
            return title + "\n" + data, ("tap",)
        title, data = self.orig.split("\n", 1)
        data = data.split(".control\n", 1)[0]
        parameters = dict(BASE, **case.params)
        header = include(self.v2_devices) + include(HERE / "core.lib") + include(HERE / "power.lib")
        header += "".join(f".param {k}={v}\n" for k, v in parameters.items())
        header += ".param SMALL_IS=2e-7 SMALL_BF=55 OUT_IS=8e-7 OUT_BF=30\n"
        header += f".temp {case.temp}\n"
        data = safe_replace(data, "Rsource source mic 180", f"Rsource source mic {case.resistance}")
        data = safe_replace(data, "Rrecord_upper pots rec 5k", f"Rrecord_upper pots rec {1e4*(1-case.gain):.9g}")
        data = safe_replace(data, "Rrecord_lower rec 0 5k", f"Rrecord_lower rec 0 {1e4*case.gain:.9g}")
        data = safe_replace(data, "Rinterpri v10 interpri 50", "Rinterpri v10 interpri {RPD}")
        data = safe_replace(data, "Routpri v11 outpri 11", "Routpri v11 outpri {RPO}")
        for first, p, pn, s, sn, fp, number in (
            ("inter", "interpri", "c2", "intersec", "interref", "fp2", 2),
            ("out", "outpri", "c3", "outsec", "0", "fp3", 3),
        ):
            stem = "INTER" if number == 2 else "OUT"
            end = "Kinter" if number == 2 else "Koutput"
            width = .00018 if number == 2 else .0009
            ratio = .10 if number == 2 else .14
            branch = (f"X{first} {p} {pn} {s} {sn} {fp} core211 "
                      f"lp={{{stem}_LP}} n={{{stem}_N}} k={{K}} knee={{KNEE{number}}} "
                      f"width={width} ratio={ratio} sat={case.sat} hyst={case.hysteresis} loss={case.loss}\n"
                      f"Ladd{number} {s} l{number} {{LS_LEAK{number}+1e-12}}\n")
            res = "Rintersec l2 b3 {RSD}" if number == 2 else "Routsec l3 tap {RSO}"
            data, count = re.subn(rf"^L{first}pri .*?^{end} [^\n]+", branch + res, data, flags=re.M | re.S)
            assert count == 1
        data = safe_replace(data, "Q1 c1 b1 e1 PNPsmall",
                            "Q1 qc1 qb1 e1 small_ge\nBcb1 qb1 qc1 I={%s*20u*revlim(v(qb1,qc1),30,.7,1)}" % case.cb)
        data = safe_replace(data, "Q2 c2 b2 e2 PNPsmall",
                            "Q2 qc2 qb2 e2 driver_ge\nBcb2 qb2 qc2 I={%s*100u*revlim(v(qb2,qc2),25,.8,1)}" % case.cb)
        data = safe_replace(data, "Q3 c3 b3 e3 PNPout",
                            f"Xq3 qc3 qb3 e3 ice icb ieb p176_v3 ce={case.ce} cb={case.cb} eb={case.eb}")
        for number in range(1, 4):
            data += f"Vc{number} qc{number} c{number} 0\nVb{number} qb{number} b{number} 0\n"
        current_names = [f"i({s})" for s in SENSE[:6]] + [f"i(v.xq3.{s})" for s in SENSE[6:]]
        vars_ = " ".join([f"v({name})" for name in FIELDS] + current_names)
        dt = 1 / case.out_rate
        control = (f".control\nset noaskquit\ntran {dt:.15g} {stop:.15g} 0 "
                   f"{dt/case.step_divisor:.15g}\nlinearize {vars_}\nset wr_singlescale\n"
                   f"set numdgt=15\nwrdata result.dat {vars_}\nquit\n.endc\n.end\n")
        return title + "\n" + header + data + control, FIELDS + SENSE

    def execute(self, directory, netlist, excitation=None):
        directory.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ)
        if model := env.get("NGSPICE_ANALOG_MODEL"):
            code_model = directory / "analog.cm"
            if not code_model.exists():
                code_model.symlink_to(Path(model).resolve(strict=True))
            (directory / "spinit").write_text("codemodel ./analog.cm\nset num_threads=1\n")
            env["SPICE_SCRIPTS"] = str(directory.resolve())
        if excitation is not None:
            t = np.arange(len(excitation)) / INPUT_RATE
            np.savetxt(directory / "guitar.dat", np.column_stack((t, excitation)), fmt="%.12g")
        (directory / "run.cir").write_text(netlist)
        run = subprocess.run([self.ngspice, "-n", "-b", "run.cir"], cwd=directory,
                             env=env, capture_output=True, text=True, timeout=420)
        log = run.stdout + "\n" + run.stderr
        (directory / "ngspice.log").write_text(log)
        if (run.returncode or "aborted" in log.lower() or "timestep too small" in log.lower()
                or "error" in run.stderr.lower()):
            raise RuntimeError(f"{directory.name}: {run.stderr[-1200:]}")

    def run(self, case):
        network, names = self.netlist(case)
        job = self.out / "scratch" / case.label
        self.execute(job, network, case.input_signal)
        result = np.loadtxt(job / "result.dat")
        # Preserve the exact network and simulator log. CSV summary and rerender
        # replace the voluminous solver samples.
        (job / "result.dat").unlink()
        expected = (len(case.input_signal)-1) * case.out_rate / INPUT_RATE
        if (len(result) < expected-1 or not np.isfinite(result).all() or
                not np.allclose(np.diff(result[:, 0]), 1/case.out_rate, atol=3e-11, rtol=0)):
            raise ValueError(f"Incomplete or nonfinite run: {case.label}, rows={len(result)}")
        return dict(zip(("time",) + names, result.T))


def tone(frequency, n):
    return np.sqrt(2)*np.sin(2*np.pi*frequency*np.arange(n)/INPUT_RATE)


def stimulus(millivolts):
    # Each isolated 150 ms tone has a coherent 50 ms measurement window.
    # A separate two-tone probe uses 400/540 Hz. A 150 ms strong burst occurs
    # between equal weak 440 Hz probes; 350 ms follows for recovery.
    scale = millivolts / 1000
    segments = [np.zeros(round(.08*INPUT_RATE))]
    marks = {}
    lengths = [(str(f), .15, f) for f in FREQS] + [("imd", .15, (400, 540))]
    for name, seconds, frequencies in lengths:
        start = sum(len(x) for x in segments) / INPUT_RATE
        n = round(seconds*INPUT_RATE)
        sig = (sum(tone(f, n) for f in frequencies)/np.sqrt(2)
               if isinstance(frequencies, tuple) else tone(frequencies, n))
        segments.append(scale*sig)
        marks[name] = (start+.10, start+.15)
    start = sum(len(x) for x in segments) / INPUT_RATE
    n = round(.62*INPUT_RATE)
    sig = tone(440, n) * .0003
    sig[round(.12*INPUT_RATE):round(.27*INPUT_RATE)] *= scale/.0003
    segments.append(sig)
    marks["weak"] = (start+.06, start+.11)
    marks["recovery"] = (start+.27, start+.62)
    segments.append(np.zeros(32))
    return np.concatenate(segments), marks


def select(d, a, b):
    return (d["time"] >= a-1e-10) & (d["time"] < b-1e-10)


def harmonic(y, frequency, rate):
    i = np.arange(len(y))
    return float(abs(np.dot(y, np.exp((-2j*np.pi*frequency/rate)*i))) * np.sqrt(2)/len(y))


def dc_stats(d, sel, rate, case):
    info = {}
    for n in (1, 2, 3):
        c, b, e = [d[f"{node}{n}"][sel] for node in "cbe"]
        ic, ib = [d[f"v{node}{n}"][sel] for node in "cb"]
        power = (e-c)*ic + (e-b)*ib
        tags = {
            "avg_W": np.mean(power), "positive_avg_W": np.mean(np.maximum(power, 0)),
            "peak_W": np.max(power), "Icollector_abs_peak_A": np.max(np.abs(ic)),
            "reverse_CE_peak_V": np.max(e-c), "reverse_CB_peak_V": np.max(b-c),
            "reverse_EB_peak_V": np.max(b-e), "terminal_base_V_mean": np.mean(b),
            "terminal_emitter_V_mean": np.mean(e),
            "forward_BC_fraction": np.mean(c-b > .13),
        }
        for name, value in tags.items():
            info[f"Q{n}_{name}"] = float(value)
    for n in (2, 3):
        phi = d[f"fp{n}"][sel]
        knee = case.params.get(f"KNEE{n}", BASE[f"KNEE{n}"])
        info[f"T{n}_flux_max_Vs"] = float(np.max(abs(phi)))
        info[f"T{n}_past_knee_fraction"] = float(case.sat*np.mean(abs(phi)>knee))
        info[f"T{n}_flux_average_Vs"] = float(np.mean(phi))
    for current, a, b in (("vce", "e3", "c3"), ("vcb", "b3", "c3"), ("veb", "b3", "e3")):
        values = d[current][sel]
        volts = d[a][sel]-d[b][sel]
        active = values > .001
        edges = np.flatnonzero(np.diff(np.r_[False, active, False]))
        intervals = edges[1::2]-edges[::2]
        energy = np.maximum(values*volts, 0)/rate
        cumulative = np.r_[0., np.cumsum(energy)]
        peak_energy = max(cumulative[edges[1::2]]-cumulative[edges[::2]], default=0.)
        info.update({f"{current}_peak_A": float(np.max(values)), f"{current}_frac_gt_1mA": float(np.mean(active)),
                     f"{current}_max_event_us": float(1e6*max(intervals, default=0)/rate),
                     f"{current}_max_event_mJ": float(1e3*peak_energy),
                     f"{current}_avg_W": float(np.mean(energy)*rate)})
    return info


def thermal_label(metrics, ambient=45., theta=40.):
    # A one-resistance steady-state scenario, with a source-defined flange
    # ceiling. No transient Ztheta or secondary-breakdown curve is available.
    p = metrics["Q3_positive_avg_W"]
    flange = ambient + theta*p
    if flange >= 80:
        return flange, "probable_thermal_overstress_in_scenario"
    if (metrics["Q3_reverse_CB_peak_V"] > 40 or metrics["Q3_reverse_CE_peak_V"] > 30 or
            metrics["Q3_reverse_EB_peak_V"] > 10 or
            any(metrics[f"{x}_frac_gt_1mA"] >= .001 for x in ("vce", "vcb", "veb"))):
        return flange, "repetitive_breakdown_or_voltage_stress_unqualified"
    return flange, "inside_screening_envelope_unqualified"


def characterize(d, marks, case):
    info = {}
    for f in FREQS:
        key = str(f)
        sel = select(d, *marks[key])
        y = d["tap"][sel]
        drive = d["source"][sel]
        fundamental = harmonic(y, f, case.out_rate)
        harm = [harmonic(y, n*f, case.out_rate) for n in range(2, 9) if n*f<min(24000,.5*case.out_rate)]
        series = d["mic"][sel]
        current = (drive-series)/case.resistance
        info[key] = dict(tap_rms_V=rms(y), drive_rms_V=rms(drive),
                         gain_dB=20*np.log10(fundamental/harmonic(drive, f, case.out_rate)),
                         input_Z_magnitude_ohm=harmonic(series, f, case.out_rate)/harmonic(current, f, case.out_rate),
                         H2_to_H8_rel=[float(x/fundamental) for x in harm],
                         THD_H2_H8_pct=100*rms(np.asarray(harm))*np.sqrt(len(harm))/fundamental)
        info[key].update(dc_stats(d, sel, case.out_rate, case))
    sel = select(d, *marks["imd"])
    y = d["tap"][sel]
    puts = {f: harmonic(y, f, case.out_rate) for f in (140, 260, 400, 540, 680, 940)}
    info["imd"] = dict(tones_V=puts, products_relative_dB={f: float(20*np.log10(puts[f]/max(puts[400], puts[540])))
                                                          for f in (140, 260, 680, 940)})
    info["stress"] = dc_stats(d, select(d, .08, marks["imd"][1]), case.out_rate, case)
    pre = select(d, *marks["weak"])
    weak_base = harmonic(d["tap"][pre], 440, case.out_rate)
    start, _ = marks["recovery"]
    recovery = []
    for delay in (0, .025, .050, .100, .200, .250):
        sel = select(d, start+delay, start+delay+.05)
        strength = harmonic(d["tap"][sel], 440, case.out_rate)
        recovery.append(dict(delay_ms=1000*delay, weak_vs_pre_dB=20*np.log10(strength/weak_base),
                             e2_bias_shift_V=float(np.mean(d["e2"][sel])-np.mean(d["e2"][pre])),
                             t3_bias_cap_shift_V=float(np.mean((d["e3"]-d["interref"])[sel]) -
                                                         np.mean((d["e3"]-d["interref"])[pre]))))
    info["weak_after_strong"] = recovery
    flange, label = thermal_label(info["stress"])
    info.update(flange_C_45C_40C_per_W=flange, physical_screen=label)
    return info


def write_csv(path, rows):
    with path.open("w") as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def qual(lab, workers, quick=False, resume=False):
    plan = []
    for gain in ((.5,) if quick else GAINS):
        for level in ((.3, 30) if quick else LEVELS):
            sig, marks = stimulus(level)
            fine = (gain, level) == (.5, 30)
            plan.append((Case(f"sweep-g{gain}-{level}mV", sig, gain=gain,
                              out_rate=MEASURE_RATE if fine else PLAY_RATE), marks, "sweep", level))
    sig, marks = stimulus(30)
    diagnoses = {
        "core_off": dict(sat=0), "ce_off": dict(ce=0), "cb_off": dict(cb=0),
        "eb_off": dict(eb=0), "all_breakdown_off": dict(ce=0, cb=0, eb=0),
        "core_only": dict(ce=0, cb=0, eb=0), "breakdown_only": dict(sat=0),
        "hysteresis_and_loss": dict(hysteresis=1, loss=1),
        "temperature_45C": dict(temp=45), "temperature_65C": dict(temp=65),
        "temperature_75C": dict(temp=75), "resistive_source_600": dict(resistance=600),
        "resistive_source_6k": dict(resistance=6000),
        "refined_halfstep": dict(step_divisor=4),
        "refined_highrate": dict(out_rate=192000, step_divisor=2),
    }
    if quick:
        diagnoses = {"refined_halfstep": diagnoses["refined_halfstep"]}
    else:
        diagnoses.update({name: dict(params=parameters) for name, parameters in CORNERS.items()})
    for name, kwargs in diagnoses.items():
        criteria = ("refined_halfstep", "refined_highrate")
        if name not in criteria:
            kwargs = dict(out_rate=PLAY_RATE, **kwargs)
        plan.append((Case(name, sig, **kwargs), marks, "mechanism", 30))
    waveforms = {"sweep-g0.5-30mV", "refined_halfstep", "refined_highrate"}
    def execute(job):
        case, marks, _, _ = job
        checkpoint = lab.out / "run-summaries"
        summary = checkpoint / f"{case.label}.json"
        saved = lab.out / "scratch" / case.label / "run.cir"
        if resume and case.label not in waveforms and summary.is_file() and saved.is_file():
            netlist, _ = lab.netlist(case)
            if saved.read_text() == netlist:
                return case.label, json.loads(summary.read_text()), None
        try:
            d = lab.run(case)
            info = characterize(d, marks, case)
            json.dumps(info, allow_nan=False)
        except (RuntimeError, ValueError, ZeroDivisionError, subprocess.TimeoutExpired) as exc:
            print(f"failed {case.label}: {exc}", flush=True)
            return case.label, {"error":str(exc)}, None
        print(f"finished {case.label}", flush=True)
        checkpoint.mkdir(exist_ok=True)
        summary.write_text(json.dumps(info)+"\n")
        y = d["tap"]
        if case.out_rate == 192000:
            y = resample_poly(y, 1, 2)
        return case.label, info, y if case.label in waveforms else None
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = {name:(info,y) for name,info,y in pool.map(execute, plan)}
    rejected = {name: info["error"] for name, (info, _) in results.items() if "error" in info}
    (lab.out / "failed-runs.json").write_text(json.dumps(rejected,indent=2)+"\n")
    required = [case.label for case, _, group, _ in plan if group=="sweep"]+["refined_halfstep"]
    if any(x in rejected for x in required):
        raise ValueError(f"Required run failed: {rejected}")
    reference = results["sweep-g0.5-30mV"][1]
    convergence = {}
    for label in ("refined_halfstep", "refined_highrate"):
        if label in results and label not in rejected:
            y = results[label][1]
            count = min(len(y), len(reference))
            convergence[label] = rms(y[:count]-reference[:count])/rms(reference[:count])
    if any(v > .04 for v in convergence.values()):
        raise ValueError(f"Convergence threshold exceeded: {convergence}")
    reports = {}
    table = []
    for case, _, group, level in plan:
        if case.label in rejected:
            continue
        info = results[case.label][0]
        reports[case.label] = dict(group=group, level_RMS_mV=level, record_fraction=case.gain,
                                   model=case.model, sat=case.sat, ce=case.ce, cb=case.cb,
                                   eb=case.eb, temp_C=case.temp, resistance_ohm=case.resistance,
                                   measurement_rate_Hz=case.out_rate, max_timestep_s=1/(case.out_rate*case.step_divisor),
                                   params=dict(BASE, **case.params), details=info)
        for f in FREQS:
            d = info[str(f)]
            anchor = results[f"sweep-g{case.gain}-{'0.3' if quick else '0.1'}mV"][0][str(f)]
            table.append(dict(run=case.label, group=group, source_RMS_mV=level, gain=case.gain,
                              frequency_Hz=f, gain_dB=d["gain_dB"], final_RMS_V=d["tap_rms_V"],
                              compression_dB=d["gain_dB"]-anchor["gain_dB"],
                              THD_pct=d["THD_H2_H8_pct"], input_Z_ohm=d["input_Z_magnitude_ohm"],
                              Q3_avg_W=d["Q3_avg_W"], Q3_peak_W=d["Q3_peak_W"],
                              Q3_VCE_V=d["Q3_reverse_CE_peak_V"], Q3_VCB_V=d["Q3_reverse_CB_peak_V"],
                              Q3_VEB_V=d["Q3_reverse_EB_peak_V"], CE_A=d["vce_peak_A"], CB_A=d["vcb_peak_A"],
                              EB_A=d["veb_peak_A"], T2_sat=d["T2_past_knee_fraction"],
                              T3_sat=d["T3_past_knee_fraction"], screening=info["physical_screen"]))
    write_csv(lab.out / "operating-envelope.csv", table)
    (lab.out / "measurements.json").write_text(json.dumps(dict(convergence=convergence, unsuccessful_runs=rejected, runs=reports), indent=2)+"\n")
    print("convergence", convergence)


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--resume", action="store_true", help="Reuse matching netlists from this same interrupted run")
    parser.add_argument("mode", choices=("smoke", "measure"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    lab = Lab(args.frozen.resolve(), args.ngspice, args.out.resolve())
    qual(lab, args.workers, args.mode == "smoke", args.resume)


if __name__ == "__main__":
    parse()
