"""Render IBM patent Fig. 4 voice-record trial with Python/NumPy/SciPy/ngspice.

Usage: python3 probe.py INPUT.wav SCRATCH_DIRECTORY [NGSPICE]
INPUT is Parable's 48 kHz mono Guitar-TECHS take03-late20s.wav.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

RATE = 48000
DURATION = 4.0
FRAMES = round(DURATION * RATE)
LEAD = 5760
MAX_STEP = 1 / 96000
# Sensitivity cases. These are guessed device parameters and transformer values.
CORNERS = {
    "nominal": dict(INTER_LP=0.8, INTER_N=4, OUT_LP=0.17, OUT_N=3,
                    SMALL_IS=2e-7, SMALL_BF=55, OUT_IS=8e-7, OUT_BF=30),
    "alternate": dict(INTER_LP=0.4, INTER_N=3, OUT_LP=0.08, OUT_N=2.5,
                      SMALL_IS=1e-7, SMALL_BF=38, OUT_IS=4e-7, OUT_BF=24),
}


def rms(signal):
    return float(np.sqrt(np.mean(signal ** 2)))


def run(path, executable, template, source, millivolts, corner, step=MAX_STEP):
    path.mkdir(parents=True, exist_ok=True)
    volts = np.pad(source * (millivolts / 1000.0), (LEAD, 4))
    # Use the equivalent PWL input at 24 kHz for the brief discovery run.
    # The input is bandwidth-limited before downsampling in main().
    grid = np.arange(0, len(volts), 2) / RATE
    np.savetxt(path / "guitar.dat", np.column_stack((grid, volts[::2])), fmt="%.12g")
    params = "".join(f".param {key}={value}\n" for key, value in corner.items())
    title, rest = template.split("\n", 1)
    netlist = rest.replace("STOP_TIME", f"{(len(volts) - 2) / RATE:.11f}").replace("MAX_STEP", str(step))
    (path / "probe.cir").write_text(title + "\n" + params + netlist)
    env = dict(os.environ)
    if model := env.get("NGSPICE_ANALOG_MODEL"):
        (path / "spinit").write_text(f"codemodel {Path(model).resolve()}\nset num_threads=1\n")
        env["SPICE_SCRIPTS"] = str(path.resolve())
    with (path / "ngspice.log").open("w") as log:
        subprocess.run([executable, "-n", "-b", "probe.cir"], cwd=path, env=env,
                       stdout=log, stderr=subprocess.STDOUT, timeout=120, check=True)
    samples = np.loadtxt(path / "result.dat")
    if samples.shape[0] < LEAD + FRAMES or not np.isfinite(samples).all():
        raise RuntimeError(f"Incomplete or nonfinite playback in {path}")
    if not np.allclose(np.diff(samples[:, 0]), 1 / RATE, atol=3e-9, rtol=0):
        raise RuntimeError(f"Unexpected output timebase in {path}")
    samples = samples[LEAD:LEAD + FRAMES, 1:]
    return samples[:, 0], {
        "input_rms_mV": millivolts,
        "input_peak_mV": float(np.max(np.abs(source[::2])) * millivolts),
        "tap_rms_V": rms(samples[:, 0]),
        "tap_peak_V": float(np.max(np.abs(samples[:, 0]))),
        "head_rms_V": rms(samples[:, 1]),
        "collector_min_max_V": np.column_stack((samples[:, 2:].min(0),
                                                 samples[:, 2:].max(0))).tolist(),
    }


def main():
    from scipy.signal import resample_poly

    input_path, output = map(Path, sys.argv[1:3])
    executable = sys.argv[3] if len(sys.argv) > 3 else "ngspice"
    template = Path(__file__).with_name("record-path.cir").read_text()
    rate, source = wavfile.read(input_path)
    if rate != RATE or source.ndim != 1 or source.size < FRAMES:
        raise ValueError("Expected at least four seconds of mono 48 kHz guitar")
    lowrate = resample_poly(source[:FRAMES].astype(float), 1, 2)
    source = np.zeros(FRAMES)
    source[::2] = lowrate / rms(lowrate)
    jobs = [(name, level, corner) for name, corner in CORNERS.items()
            for level in ((.3, 1, 3, 10, 30, 100) if name == "nominal" else (.3, 30))]
    with ThreadPoolExecutor(max_workers=5) as executor:
        tasks = {
            (name, level): executor.submit(run, output / name / str(level),
                                          executable, template, source, level, corner)
            for name, level, corner in jobs
        }
        ref = executor.submit(run, output / "fine30", executable, template, source,
                              30, CORNERS["nominal"], MAX_STEP / 2)
        results = {key: future.result() for key, future in tasks.items()}
        fine, _ = ref.result()
    delta = rms(results["nominal", 30][0] - fine) / rms(fine)
    metrics = {"timestep_repeat_relative_rms_at_30mV": delta, "runs": {}}
    for (name, level), (signal, summary) in results.items():
        summary["gain_vs_0p3mV_dB"] = float(20 * np.log10(
            rms(signal) * .3 / rms(results[name, .3][0]) / level))
        metrics["runs"][f"{name}-{level:g}mV"] = summary
    order = [("nominal", .3), ("nominal", 3), ("nominal", 30), ("alternate", 30)]
    metrics["audition_order"] = [f"{name}-{level:g}mV" for name, level in order]
    signals = [results[key][0] for key in order]
    target = min(.085, min(.8 * rms(x) / np.max(np.abs(x)) for x in signals))
    fade = np.linspace(0, 1, 120)
    tracks = []
    for signal in signals:
        clip = signal * (target / rms(signal))
        clip[:fade.size] *= fade
        clip[-fade.size:] *= fade[::-1]
        tracks.append(np.r_[clip, np.zeros(RATE // 2)])
    wavfile.write(output / "guitar-rms-matched.wav", RATE,
                  np.rint(32767 * np.concatenate(tracks)).astype(np.int16))
    (output / "measurements.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
