"""Plot the analog AUX frequency sweep with a separate MIC distortion trace."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot(source, target):
    with source.open() as stream:
        rows = tuple(csv.DictReader(stream))
    fig, (output, distortion) = plt.subplots(2, 1, figsize=(10, 7.1), sharex=True)
    for level in (.0001, .002, .02, .1, .4):
        matching = [r for r in rows if r["node"] == "aux" and float(r["input_v_rms"]) == level]
        freq = [float(r["frequency_hz"]) for r in matching]
        h1 = [float(r["h1_v_rms"]) for r in matching]
        thd = [float(r["thd_percent_h2_to_h16"]) for r in matching]
        label = f"AUX, {1000*level:g} mV RMS input"
        line, = output.semilogx(freq, 20*np.log10(h1), ".-", label=label)
        distortion.loglog(freq, thd, ".-", color=line.get_color(), label=label)
    mic = [r for r in rows if r["node"] == "mic" and float(r["input_v_rms"]) == .4]
    distortion.loglog([float(r["frequency_hz"]) for r in mic],
                      [float(r["thd_percent_h2_to_h16"]) for r in mic],
                      "--", color="black", label="MIC, 400 mV RMS input")
    output.set_ylabel("Fundamental (dBV)")
    distortion.set_ylabel("THD, H2–H16 (%)")
    distortion.set_xlabel("Input frequency (Hz)")
    for ax in (output, distortion):
        ax.grid(visible=True, which="both", alpha=.2)
        ax.legend(loc="best", fontsize=8)
    fig.suptitle("Shure M62V nominal circuit • measurement windows start at ≈1.1 s")
    fig.tight_layout()
    fig.savefig(target, dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    plot(args.source, args.target)
