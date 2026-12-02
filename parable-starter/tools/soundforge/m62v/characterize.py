"""Step the nominal Shure M62V in ngspice and measure settled output and recovery."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import itertools
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
NETLIST = (HERE / "m62v.cir").read_text()
NODES = ("src", "in", "fet_d", "fet_s", "fet_g", "distance", "mic",
         "q3b", "q3c", "q4b", "q4c", "q5c", "q5e", "control", "q8b", "q8c", "aux", "b")
FREQUENCIES = (40, 60, 90, 140, 220, 330, 500, 700, 997, 1500, 2200,
               3300, 4800, 6800, 9800, 14000, 18000, 20000)
LEVELS = (.0001, .002, .02, .1, .4)


def simulate(executable, stimulus, duration, start=0, max_step=5e-6, extra=""):
    with TemporaryDirectory(prefix="m62v-") as directory:
        path = Path(directory)
        output = path / "samples.txt"
        circuit = path / "experiment.cir"
        nodes = " ".join(f"v({node})" for node in NODES)
        circuit.write_text(f"""M62V controlled test
.param source_ohms=150
{stimulus}
Rload_aux aux 0 47k
Rload_mic mic 0 47k
{NETLIST}
{extra}
.options reltol=1e-5 abstol=1e-12 vntol=1e-8
.control
set wr_singlescale
set wr_vecnames
set numdgt=14
tran {max_step:.10g} {duration:.10g} {start:.10g} {max_step:.10g}
wrdata {output} {nodes}
quit
.endc
.end
""")
        result = subprocess.run([executable, "-n", "-b", str(circuit)], cwd=path,
                                capture_output=True, text=True)
        if result.returncode or not output.exists():
            raise RuntimeError(result.stdout + result.stderr)
        samples = np.loadtxt(output, skiprows=1)
        if samples[-1, 0] < duration - 1e-7 or not np.isfinite(samples).all():
            raise RuntimeError("Truncated or nonfinite transient")
        return samples


def analysis_window(frequency):
    # A fixed-time comparison preserves real detector transients. Some strong
    # low tones are still recovering here, so check later windows separately.
    periods = max(12, round(.06 * frequency))
    start = np.ceil(1.1 * frequency) / frequency
    time = start + np.arange(periods*256)*(1/frequency)/256
    return time, periods


def tone(executable, frequency, level, max_step=None, extra=""):
    time, window_periods = analysis_window(frequency)
    start = time[0]
    period = 1 / frequency
    stop = start + window_periods * period
    step = max_step or min(8e-6, period / 160)
    raw = simulate(executable, f"Vsig src 0 SIN(0 {np.sqrt(2)*level:.15g} {frequency})",
                   stop, start - 2 * step, step, extra)
    wave = np.column_stack([np.interp(time, raw[:, 0], col) for col in raw[:, 1:].T])
    return wave, window_periods


def measurements(wave, periods, harmonic_limit=16):
    dc = wave.mean(axis=0)
    rms = np.sqrt(np.mean((wave - dc)**2, axis=0))
    fft = np.fft.rfft(wave, axis=0) / len(wave)
    partials = 2 * fft[periods:periods*(harmonic_limit+1):periods]
    thd = 100 * np.linalg.norm(np.abs(partials[1:]), axis=0) / np.abs(partials[0]).clip(1e-20)
    return dc, rms, partials, thd


def write_sweep(executable, output, jobs, diagnostics):
    def point(case):
        frequency, level = case
        wave, periods = tone(executable, frequency, level)
        dc, rms, partials, thd = measurements(wave, periods)
        return [(frequency, level, node, dc[i], rms[i], abs(partials[0, i])/np.sqrt(2),
                 np.angle(partials[0, i]/partials[0, 0], deg=True), thd[i],
                 *np.abs(partials[1:, i])) for i, node in enumerate(NODES)
                if diagnostics or node in ("mic", "aux", "control")]
    with output.open("w", newline="") as stream, ThreadPoolExecutor(jobs) as pool:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("frequency_hz", "input_v_rms", "node", "dc_v", "ac_v_rms", "h1_v_rms",
                         "h1_phase_deg", "thd_percent_h2_to_h16",
                         *(f"h{i}_v_peak" for i in range(2, 17))))
        for rows in pool.map(point, itertools.product(FREQUENCIES, LEVELS)):
            writer.writerows(rows)


def write_recovery(executable, output):
    # Envelope points and attack/release times use a coherent 1 kHz carrier.
    stimulus = """Vsignal carrier 0 SIN(0 1 1000)
Venv env 0 PWL(0 .002828427124746 1 .002828427124746 1.000001 .02828427124746
+ 1.3 .02828427124746 1.300001 .002828427124746)
Esig src 0 value={v(carrier)*v(env)}
"""
    raw = simulate(executable, stimulus, 2.301, .79998, 4e-6)
    time = .8 + np.arange(1500*192)/192000
    wave = np.column_stack([np.interp(time, raw[:, 0], col) for col in raw[:, 1:].T])
    with output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("start_s", "input_v_rms", "mic_v_rms", "aux_v_rms", "control_v_mean"))
        for index, frame in enumerate(wave.reshape(-1, 192, len(NODES))):
            writer.writerow((.8+index/1000, *(np.std(frame[:, NODES.index(n)])
                            for n in ("src", "mic", "aux")), frame[:, NODES.index("control")].mean()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ngspice", type=lambda p: str(Path(p).resolve()))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--diagnostics", action="store_true")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    write_sweep(args.ngspice, args.directory / "spice-sweep.csv", args.jobs, args.diagnostics)
    write_recovery(args.ngspice, args.directory / "spice-recovery.csv")
