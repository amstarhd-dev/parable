"""Compare the native circuit with the nominal SPICE sweep in voltage units."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import product
from pathlib import Path
import re
import subprocess

import numpy as np
from scipy.signal import resample

from characterize import FREQUENCIES, LEVELS, analysis_window

PORTS = ("mic", "aux", "control", "q4c", "q8c")


def render(host, input_volts):
    process = subprocess.run([str(host.resolve())], input=input_volts.astype("<f8").tobytes(),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    wave = np.frombuffer(process.stdout, dtype="<f8").reshape(-1, len(PORTS))
    receipt = {key: int(value) for key, value in re.findall(r"(\w+)=(\d+)", process.stderr.decode())}
    if len(wave) != len(input_volts) or not np.isfinite(wave).all() or len(receipt) != 3:
        raise ValueError("Invalid host render")
    return wave, receipt


def db(x):
    return 20*np.log10(np.maximum(np.abs(x), 1e-20))


def tone(host, fs, frequency, level, duration=2.2):
    time = np.arange(round(fs*duration))/fs
    source = np.sqrt(2)*level*np.sin(2*np.pi*frequency*time)
    wave, receipt = render(host, source)
    return wave, source, receipt


def sweep(host, fs, reference, output, jobs):
    with reference.open() as stream:
        spice = {(int(row["frequency_hz"]), float(row["input_v_rms"]), row["node"]): row
                 for row in csv.DictReader(stream)}

    def one(case):
        frequency, level = case
        time, periods = analysis_window(frequency)
        pad = fs//20
        start = round(fs*time[0])-pad
        stop = round(fs*time[-1])+pad
        wave, _, receipt = tone(host, fs, frequency, level, stop/fs)
        # FFT interpolation of the padded native segment avoids rolling off the
        # high tones during conversion onto the coherent SPICE measurement grid.
        z = resample(wave[start:stop, :2], 16*(stop-start), axis=0)
        grid = (start+np.arange(len(z))/16)/fs
        segment = np.column_stack([np.interp(time, grid, col) for col in z.T])
        spec = 2*np.fft.rfft(segment, axis=0)/len(time)
        harmonic_orders = np.arange(1, min(16, 23999//frequency)+1)
        lines = spec[periods*harmonic_orders]
        phase = np.angle(lines[0]*1j, deg=True)
        thd = 100*np.linalg.norm(lines[1:], axis=0)/np.abs(lines[0]).clip(1e-20)
        for i, node in enumerate(PORTS[:2]):
            ref = spice[frequency, level, node]
            ref_h1 = float(ref["h1_v_rms"])
            harmonics = np.array([float(ref[f"h{k}_v_peak"]) for k in harmonic_orders[1:]])
            ref_thd = 100*np.linalg.norm(harmonics)/(ref_h1*np.sqrt(2))
            strong = harmonics >= ref_h1*np.sqrt(2)/100
            deltas = db(lines[1:, i])-db(harmonics)
            h1 = abs(lines[0, i])/np.sqrt(2)
            gain_error = db(h1/ref_h1)
            phase_error = (phase[i]-float(ref["h1_phase_deg"])+180)%360-180
            strong_delta = max(np.abs(deltas[strong]), default=0.)
            yield (frequency, level, node, h1, ref_h1, gain_error, phase_error, thd[i], ref_thd,
                   int(np.sum(strong)), strong_delta, len(harmonics),
                   int(abs(gain_error)<=2 and abs(phase_error)<=20 and strong_delta<=6),
                   *(receipt[key] for key in ("iterations", "unsettled", "rejected")))

    with output.open("w", newline="") as stream, ThreadPoolExecutor(jobs) as pool:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("frequency_hz", "input_v_rms", "node", "native_h1_v_rms",
                         "spice_h1_v_rms", "h1_delta_db", "h1_delta_deg", "native_thd_pct",
                         "spice_thd_pct", "strong_harmonics", "max_strong_harmonic_delta_db",
                         "harmonics_compared", "spectral_gate", "iterations", "unsettled", "rejected"))
        for rows in pool.map(lambda case: tuple(one(case)), product(FREQUENCIES, LEVELS)):
            writer.writerows(rows)


def recovery(host, fs, output):
    time = np.arange(round(2.301*fs))/fs
    source = np.sqrt(2)*np.where((time > 1) & (time <= 1.3), .02, .002)*np.sin(2*np.pi*1000*time)
    wave, _ = render(host, source)
    frames_ms = fs//1000
    wave = wave[800*frames_ms:2300*frames_ms].reshape(-1, frames_ms, len(PORTS))
    with output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("start_s", "mic_v_rms", "aux_v_rms", "control_v_mean"))
        for index, frame in enumerate(wave):
            writer.writerow((.8+index/1000, *frame[:, :2].std(axis=0), frame[:, 2].mean()))


def alias(host, fs, high_host, high_fs, output):
    # One-second integer-tone FFT. Compare only below the 48 kHz output Nyquist.
    # The converged-cell comparison isolates solver-rate effects from practical SRC.
    with output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("frequency_hz", "input_v_rms", "node", "native_nonharmonic_rms_dbv",
                         "high_nonharmonic_rms_dbv", "nonharmonic_residual_rms_dbv",
                         "native_unsettled", "native_rejected", "high_unsettled", "high_rejected"))
        for f, level in product((311, 743, 2221, 4343, 7297, 12031, 20003), (.02, .1, .4)):
            wave, _, native_receipt = tone(host, fs, f, level)
            high, _, high_receipt = tone(high_host, high_fs, f, level)
            fft = np.fft.rfft(wave[-fs:, :2], axis=0)[1:24000]/fs
            ref = np.fft.rfft(high[-high_fs:, :2], axis=0)[1:24000]/high_fs
            mask = np.arange(1, 24000) % f != 0
            norms = [db(np.linalg.norm(x[mask], axis=0)*np.sqrt(2)) for x in (fft, ref, fft-ref)]
            for i, name in enumerate(PORTS[:2]):
                writer.writerow((f, level, name, *(metric[i] for metric in norms),
                                 *(receipt[key] for receipt in (native_receipt, high_receipt)
                                   for key in ("unsettled", "rejected"))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", type=Path)
    parser.add_argument("rate", type=int)
    parser.add_argument("spice_sweep", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--high-host", type=Path)
    parser.add_argument("--high-rate", type=int, default=192000)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    sweep(args.host, args.rate, args.spice_sweep, args.directory/"native-sweep.csv", args.jobs)
    recovery(args.host, args.rate, args.directory/"native-recovery.csv")
    if args.high_host:
        alias(args.host, args.rate, args.high_host, args.high_rate, args.directory/"native-alias.csv")
