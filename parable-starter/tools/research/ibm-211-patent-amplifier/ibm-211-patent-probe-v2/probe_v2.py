"""Build and render IBM patent amplifier sensitivity comparisons.

Usage: python3 probe_v2.py ORIGINAL_PROBE_DIRECTORY INPUT.wav RESULTS [NGSPICE]
Requires NumPy, SciPy and ngspice/XSPICE. Set NGSPICE_ANALOG_MODEL if using
an unpacked lib directory rather than ngspice's system startup files.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
RATE = 48000
FRAMES = 3 * RATE
LEAD = 5760
KNEES = (0.005, 0.024)
NOMINAL = dict(INTER_LP=.8, INTER_N=4, OUT_LP=.17, OUT_N=3,
               SMALL_IS=2e-7, SMALL_BF=55, OUT_IS=8e-7, OUT_BF=30)
OUTPUTS = "v(tap) v(head) v(c1) v(c2) v(c3) v(b3) v(e3) v(fp2) v(fp3) v(av)"
CASES = {
    "baseline": (False, False, False),
    "linear_equivalent": (False, False, False),
    "iron": (True, False, False),
    "germanium": (False, True, False),
    "avalanche": (False, True, True),
    "combined": (True, True, True),
}


def rms(signal):
    return float(np.sqrt(np.mean(signal ** 2)))


def circuit(original, case, stop, max_step):
    core, ge, breakdown = CASES[case]
    title, body = original.split("\n", 1)
    parameters = dict(NOMINAL, CORE=int(core), AVALANCHE=int(breakdown))
    header = "".join(f".param {key}={value}\n" for key, value in parameters.items())
    header += f".include {HERE / 'devices.lib'}\n.include {HERE / 'magnetics.lib'}\n"
    if case != "baseline":
        body = re.sub(r"Linterpri .*?^Kinter [^\n]+",
                      ("Xinter interpri c2 interref intersec fp2 tcore "
                       f"lp={{INTER_LP}} n={{INTER_N}} knee={KNEES[0]} width=.00018 ratio=.10 sat={{CORE}}\n"
                       "Rintersec intersec b3 3"), body, flags=re.M | re.S)
        body = re.sub(r"Loutpri .*?^Koutput [^\n]+",
                      ("Xoutput outpri c3 0 outsec fp3 tcore "
                       f"lp={{OUT_LP}} n={{OUT_N}} knee={KNEES[1]} width=.0009 ratio=.14 sat={{CORE}}\n"
                       "Routsec outsec tap .25"), body, flags=re.M | re.S)
    else:
        header += "Vflux2 fp2 0 0\nVflux3 fp3 0 0\n"
    if ge:
        body = body.replace("Q1 c1 b1 e1 PNPsmall", "Q1 c1 b1 e1 small_ge")
        body = body.replace("Q2 c2 b2 e2 PNPsmall", "Q2 c2 b2 e2 driver_ge")
        body = body.replace("Q3 c3 b3 e3 PNPout", "Xq3 c3 b3 e3 av power176 breakdown={AVALANCHE}")
        header += (
            "Bcb1 b1 c1 I={AVALANCHE*20u*reverse_exp(v(b1,c1),30,.7)}\n"
            "Bcb2 b2 c2 I={AVALANCHE*100u*reverse_exp(v(b2,c2),25,.8)}\n"
        )
    else:
        header += "Vnoav av c3 0\n"
    body = re.sub(r"^linearize .*", f"linearize {OUTPUTS} i(v.xq3.vaval)" if ge else
                  f"linearize {OUTPUTS} i(vnoav)", body, flags=re.M)
    body = re.sub(r"^wrdata .*", f"wrdata result.dat {OUTPUTS} i(v.xq3.vaval)" if ge else
                  f"wrdata result.dat {OUTPUTS} i(vnoav)", body, flags=re.M)
    return (title + "\n" + header + body.replace("STOP_TIME", str(stop))
            .replace("MAX_STEP", str(max_step)))


def spice(directory, executable, netlist):
    directory.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    if model := env.get("NGSPICE_ANALOG_MODEL"):
        (directory / "spinit").write_text(f"codemodel {Path(model).resolve()}\nset num_threads=1\n")
        env["SPICE_SCRIPTS"] = str(directory.resolve())
    (directory / "probe.cir").write_text(netlist)
    result = subprocess.run([executable, "-n", "-b", "probe.cir"], cwd=directory,
                            env=env, capture_output=True, text=True, timeout=100)
    log = result.stdout + "\n" + result.stderr
    (directory / "ngspice.log").write_text(log)
    if result.returncode or "aborted" in log.lower() or "error" in result.stderr.lower():
        raise RuntimeError(f"{directory.name}: {result.stderr[-800:]}")


def run(directory, executable, original, source, case, millivolts, step=1/96000):
    directory.mkdir(parents=True, exist_ok=True)
    volts = np.pad(source * (millivolts / 1000), (LEAD // 2, 4))
    grid = np.arange(len(volts)) / (RATE / 2)
    np.savetxt(directory / "guitar.dat", np.column_stack((grid, volts)), fmt="%.12g")
    spice(directory, executable, circuit(original, case, grid[-1], step))
    arr = np.loadtxt(directory / "result.dat")
    if (len(arr) < LEAD + FRAMES or not np.isfinite(arr).all()
            or not np.allclose(np.diff(arr[:, 0]), 1 / RATE, atol=3e-9, rtol=0)):
        raise RuntimeError(f"Invalid time series in {directory}")
    data = arr[LEAD:LEAD + FRAMES]
    tap, head, c1, c2, c3, b3, e3, fp2, fp3, _, current = data[:, 1:].T
    v_ce = e3-c3
    v_cb = b3-c3
    stats = {
        "input_rms_mV": millivolts,
        "output_rms_V": rms(tap),
        "output_peak_V": float(np.max(np.abs(tap))),
        "head_rms_V": rms(head),
        "T3_reverse_VCE_peak_V": float(v_ce.max()),
        "T3_reverse_VCB_peak_V": float(v_cb.max()),
        "T3_CE_breakdown_peak_A": float(current.max()),
        "T3_CE_breakdown_fraction_over_1mA": float(np.mean(current > .001)),
        "primary_flux_linkage_abs_peak_Vs": [float(np.max(np.abs(fp))) for fp in (fp2, fp3)],
        "fraction_past_core_knee": [float(np.mean(np.abs(fp) > k)) for fp, k in zip((fp2, fp3), KNEES)],
    }
    return tap, stats


def fixtures(root, executable):
    # Published test points for 2N176 plus a 2N270 forward-voltage check.
    # Current is into the collector's external supply for these PNP devices.
    netlist = f"""RCA germanium surrogate checks
.include {HERE / 'devices.lib'}
Vfixed270 c270 0 -6.7
Icollector270 c270probe 0 0
Vmeter270 c270probe c270 0
Vbase270 b270 0 -.19
Q270 c270probe b270 0 driver_ge
Vfixed176 c176 0 -13.7
Vbase176 b176 0 -.24
X176 c176 b176 0 a176 power176 breakdown=0
Vtest cshort 0 -19
Xshort cshort 0 0 ashort power176 breakdown=1
.control
set noaskquit
op
set wr_singlescale
set numdgt=12
wrdata forward.dat i(Vfixed270) i(Vfixed176) i(Vbase176)
dc Vtest -18 -33 -.05
let collector = i(Vtest)
wrdata breakdown.dat collector
quit
.endc
.end
"""
    spice(root, executable, netlist)
    forward = np.loadtxt(root / "forward.dat")
    breakdown = np.loadtxt(root / "breakdown.dat")
    reached = np.flatnonzero(breakdown[:, 1] >= .330)
    return {
        "2N270_IC_at_VEB_0p19_VEC_6p7_A": float(forward[1]),
        "2N176_IC_at_VEB_0p24_VEC_13p7_A": float(forward[2]),
        "2N176_operating_point_DC_beta": float(forward[2] / forward[3]),
        "2N176_short_BE_breakdown_at_point_33A_V": float(-breakdown[reached[0], 0]) if len(reached) else None,
        "2N176_short_BE_current_at_30V_A": float(breakdown[np.argmin(abs(breakdown[:, 0]+30)), 1]),
    }


def main():
    original_root, input_path, target = map(Path, sys.argv[1:4])
    exe = sys.argv[4] if len(sys.argv) > 4 else "ngspice"
    original = (original_root / "record-path.cir").read_text()
    rate, sample = wavfile.read(input_path)
    if rate != RATE or sample.ndim != 1 or len(sample) < FRAMES:
        raise ValueError("Expected mono 48 kHz guitar with at least three seconds")
    src = resample_poly(sample[:FRAMES].astype(float), 1, 2)
    src /= rms(src)
    target.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 5 and sys.argv[5] == "--fixtures":
        print(json.dumps(fixtures(target / "fixtures", exe), indent=2))
        return
    tests = fixtures(target / "fixtures", exe)
    expected = [("2N270_IC_at_VEB_0p19_VEC_6p7_A", .019, .003),
                ("2N176_IC_at_VEB_0p24_VEC_13p7_A", .5, .06),
                ("2N176_short_BE_breakdown_at_point_33A_V", 30.0, 1.5)]
    for key, center, tolerance in expected:
        value = tests[key]
        if value is None or abs(value - center) > tolerance:
            raise ValueError(f"Surrogate fixture out of range: {key}={value}, all={tests}")
    plan = [(case, 30, 1/96000) for case in CASES]
    plan += [("baseline", 3, 1/96000), ("combined", 3, 1/96000)]
    plan += [("combined", 30, 1/192000)]
    def job(config):
        case, level, step = config
        label = f"{case}-{level}mV-{round(1/step)}Hzmax"
        return label, run(target / label, exe, original, src, case, level, step)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(pool.map(job, plan))
    def wave(case, level=30, max_rate=96000):
        return results[f"{case}-{level}mV-{max_rate}Hzmax"][0]
    linear_delta = rms(wave("linear_equivalent") - wave("baseline")) / rms(wave("baseline"))
    timestep_delta = rms(wave("combined") - wave("combined", max_rate=192000)) / rms(wave("combined", max_rate=192000))
    if linear_delta > .008 or timestep_delta > .01:
        raise RuntimeError(f"Numerical review failed: reference {linear_delta:.4%}, step {timestep_delta:.4%}")
    order = ["baseline", "iron", "germanium", "avalanche", "combined"]
    entries = [wave(case) for case in order] + [wave("combined", 3)]
    fade = np.linspace(0, 1, 120)
    encoded = []
    target_rms = min(.075, min(.8 * rms(x)/np.max(np.abs(x)) for x in entries))
    for signal in entries:
        clip = signal * (target_rms / rms(signal))
        clip[:len(fade)] *= fade
        clip[-len(fade):] *= fade[::-1]
        encoded.append(np.r_[clip, np.zeros(RATE // 2)])
    wavfile.write(target / "comparison.wav", RATE,
                  np.round(np.concatenate(encoded)*32767).astype(np.int16))
    metrics = {
        "fixtures": tests, "linear_reference_rms_delta": linear_delta,
        "halved_timestep_rms_delta": timestep_delta,
        "runs": {name: pair[1] for name, pair in results.items()},
        "audition_order": [f"{case}-30mV" for case in order] + ["combined-3mV"],
    }
    (target / "measurements.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
