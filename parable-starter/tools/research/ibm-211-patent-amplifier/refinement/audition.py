"""Render fixed-gain and RMS-matched joint guitar auditions from all model cases."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from lab import Case, INPUT_RATE, PLAY_RATE, Lab, dc_stats, rms, select, thermal_label

ORDER = ("sustained-chords", "palm-muted-low-notes", "low-register-riff", "dynamic-picking")
CASES = {
    "01-frozen-original": (30, dict(model="original")),
    "02-frozen-v2": (30, dict(model="v2")),
    "03-refined-30mV": (30, dict()),
    "04-lower-stress-0p3mV": (.3, dict(gain=.2)),
    "05-extreme-300mV-stress": (300, dict(gain=.8)),
    "06-transformer-only": (30, dict(ce=0, cb=0, eb=0)),
    "07-breakdown-only": (30, dict(sat=0)),
    "08-lower-stress-1mV": (1., dict(gain=.2)),
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frozen", type=Path, required=True)
    p.add_argument("--inputs", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--ngspice", default="ngspice")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    lab = Lab(args.frozen.resolve(), args.ngspice, args.out.resolve())
    inputs = json.loads((args.inputs / "input_manifest.json").read_text())
    items = [np.zeros(round(.16*INPUT_RATE))]
    cursor = len(items[0])
    timeline = []
    for label in ORDER:
        path = args.inputs / f"{label}.wav"
        if hashlib.sha256(path.read_bytes()).hexdigest() != inputs[label]["pcm_sha256"]:
            raise ValueError(f"Unexpected input hash {label}")
        rate, raw = wavfile.read(path)
        if rate != PLAY_RATE or raw.ndim != 1 or raw.dtype != np.int16:
            raise ValueError(f"Unexpected audio format {label}")
        clip = resample_poly(raw.astype(float), 1, 2)
        clip /= rms(clip)
        items.append(clip)
        timeline.append(dict(excerpt=label, start_s=cursor/INPUT_RATE, end_s=(cursor+len(clip))/INPUT_RATE))
        gap = np.zeros(round(.50*INPUT_RATE))
        items.append(gap)
        cursor += len(clip)+len(gap)
    drive = np.concatenate(items)
    root = lab.out / "audition"
    root.mkdir(parents=True, exist_ok=True)

    def do(item):
        label, (level, kw) = item
        case = Case(label, level*.001*drive, **kw)
        d = lab.run(case)
        x = resample_poly(d["tap"], 1, 2)
        # Start at zero to preserve the same timing and decay across cases.
        selected = np.zeros(len(x), dtype=bool)
        for t in timeline:
            selected[round(t["start_s"]*PLAY_RATE):round(t["end_s"]*PLAY_RATE)] = True
        stats = dict(record_control=case.gain, drive_mV_RMS_per_excerpt=level, rms_V=rms(x[selected]),
                     peak_V=float(max(abs(x))), DC_V=float(np.mean(x)), source="record-mode transformer tap")
        if case.model == "refined":
            for t in timeline:
                sel = select(d, t["start_s"], t["end_s"])
                details = dc_stats(d, sel, case.out_rate, case)
                flange, screen = thermal_label(details, ambient=25, theta=15)
                details.update(estimated_flange_C_25C_15C_per_W=flange, screen=screen)
                stats[t["excerpt"]] = details
        print(f"rendered {label}", flush=True)
        return label,x,stats

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        result = list(pool.map(do, CASES.items()))
    common_gain = .85/max(x[2]["peak_V"] for x in result)
    matched_rms = min(.085, min(.85*x[2]["rms_V"]/x[2]["peak_V"] for x in result))
    details = {}
    for label, x, stats in result:
        stats["fixed_pcm_per_V"] = common_gain
        stats["matched_pcm_per_V"] = matched_rms/stats["rms_V"]
        details[label] = stats
        for mode, gain in (("fixed", common_gain), ("matched", stats["matched_pcm_per_V"])):
            peak = np.max(np.abs(x*gain))
            if peak > .850001 or not np.isfinite(peak):
                raise ValueError(f"PCM headroom gate: {label}, {mode}, {peak}")
            pcm = np.rint(x*gain*32767).astype(np.int16)
            wavfile.write(root / f"{label}-{mode}.wav", PLAY_RATE, pcm)
    model_wave = {label:x for label,x,_ in result}
    base = model_wave["03-refined-30mV"]
    distances = {}
    for label in ("01-frozen-original", "02-frozen-v2", "06-transformer-only", "07-breakdown-only"):
        other = model_wave[label]
        y, ref = other[:len(base)], base[:len(other)]
        distances[label] = rms(y/rms(y)-ref/rms(ref))
    (root / "audition.json").write_text(json.dumps(
        dict(timeline=timeline, comparisons=details, matched_distances_to_refined=distances),indent=2)+"\n")
    for name in ("ibm-211-patent-probe/ibm-patent-amplifier-original.wav",
                 "ibm-211-patent-probe-v2/ibm-patent-amplifier-germanium-and-transformers.wav"):
        shutil.copyfile(args.frozen/name, root/Path(name).name)


if __name__ == "__main__":
    main()
