"""Generate a standalone engineering summary from the CSV produced by lab.py."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.input.open() as f:
        rows = list(csv.DictReader(f))
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2,2,figsize=(11,7.5),sharex=True,layout="constrained")
    fields = ("gain_dB","THD_pct","CE_A","Q3_avg_W")
    labels = ("Fundamental gain (dB)","THD, harmonics 2–8 (%)",
              "Output C–E breakdown current (mA)","Mean output transistor dissipation (W)")
    for idx, (ax, field, label) in enumerate(zip(axes.flat, fields, labels)):
        for fraction, color in ((.2,"#277893"),(.5,"#a64928"),(.8,"#533e86")):
            records = [r for r in rows if r["group"]=="sweep" and float(r["gain"])==fraction
                       and float(r["frequency_Hz"])==440]
            values = [float(r[field])*(1000 if field=="CE_A" else 1) for r in records]
            ax.semilogx([float(r["source_RMS_mV"]) for r in records],values,"o-",
                        color=color,linewidth=1.5,label=f"{fraction:.0%} electrical")
        ax.set_ylabel(label)
        ax.grid(True,alpha=.25,color="#76808a")
        if idx>=2:
            ax.set_xlabel("Source voltage (mV RMS)")
    axes[0,0].legend(title="10 kΩ record control")
    fig.suptitle("IBM patent amplifier · 440 Hz operating envelope",fontsize=17)
    fig.savefig(args.output,dpi=150,facecolor="white")


if __name__ == "__main__":
    main()
