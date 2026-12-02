"""Summarize the archived spectral gate and carrier-step recovery."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def step(path, node):
    rows = read(path)
    start = np.array([float(row["start_s"]) for row in rows])
    rms = np.array([float(row[f"{node}_v_rms"]) for row in rows])

    def settle(edge, end, threshold):
        t = (start >= edge) & (start < end)
        lo = np.median(rms[(start >= end-.2) & (start < end)])
        within = abs(20*np.log10(np.maximum(rms[t], 1e-20)/lo)) <= threshold
        candidates = np.flatnonzero(np.logical_and.accumulate(within[::-1])[::-1])
        return round((start[t][candidates[0]]-edge)*1000) if candidates.size else None

    return dict(attack_at_1ms_resolution=settle(1, 1.3, 2),
                recovery_at_1ms_resolution=settle(1.3, 2.3, 2))


def spectrum(path):
    rows = read(path)
    return dict(ports=len(rows), spectral_passes=sum(int(row["spectral_gate"]) for row in rows),
                spectral_passes_without_rejection=sum(
                    int(row["spectral_gate"]) and not int(row["rejected"]) for row in rows),
                unique_cases_with_rejection=sum(
                    int(row["rejected"]) > 0 for row in rows if row["node"] == "aux"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    summary = {}
    for recovery in sorted(args.directory.glob("*/recovery.csv")):
        fields = {node: step(recovery, node) for node in ("mic", "aux")}
        if recovery.parent.name != "spice":
            fields.update(spectrum(recovery.with_name("sweep.csv")))
        summary[recovery.parent.name] = fields
    print(json.dumps(summary, indent=2))
