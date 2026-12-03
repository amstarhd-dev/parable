"""Prepare the pinned PCM input set. The audition ZIP includes these exact WAVs."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.request import urlopen

import numpy as np
from scipy.io import wavfile

RATE = 48000
MIRROR_COMMIT = "228b801ccc8b518d0a1fb53a8e63355a2fbd153f"
MIRROR = f"https://raw.githubusercontent.com/hartmamt/riffsmith/{MIRROR_COMMIT}/public/samples/gtechs"
SLICES = {
    "sustained-chords": ("directinput_03.wav", 9.28, 11.53, 14.48,
                         "ringing polyphonic excerpt"),
    "low-register-riff": ("directinput_11.wav", 0, .06, 3.28,
                          "lower-register musical phrase"),
    "dynamic-picking": ("directinput_06.wav", 0, 0, 3.12,
                        "naturally varied picked phrase"),
}
PALM = ("pm40_s6.mp3", "pm43_s6.mp3", "pm45_s6.mp3")
SHA_PREPARED = {
    "sustained-chords": "e6f6c8736d2cf31b11bf3c37a14fad47f4d5a40a8b28e0c7cb6f7bbe7afe63a4",
    "low-register-riff": "f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc",
    "dynamic-picking": "b1162cf7dfdd5921638e403581541c36c2de73022f3bffd0e111e66302048364",
}
SHA_PALM = {
    "pm40_s6.mp3": "30bed18651e3fd2ca57a8f24cdf1acc4e13bce36fa5f2b7623ef5f60a58077ed",
    "pm43_s6.mp3": "ff83b87121af7b6d3441c6f3c5a61dbd07519174102d561a892fdb39d492ca0a",
    "pm45_s6.mp3": "fe30da0122c915cdf1fbd1cf725fe213876c096492f0683b4c11b2dead43f75c",
}
PALM_PATTERN = ((0, 0., .36), (0, .39, .22), (1, .64, .32), (0, 1.02, .23),
                (0, 1.28, .24), (2, 1.55, .44), (1, 2.07, .37), (0, 2.52, .52))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, x):
    if np.max(abs(x.astype(np.int64))) > 32767:
        raise ValueError("PCM extraction exceeded int16 range")
    wavfile.write(path, RATE, x.astype(np.int16))
    return sha(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--take03-late", type=Path, required=True)
    parser.add_argument("--take11", type=Path, required=True)
    parser.add_argument("--take06", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for (label, (member, offset, start, end, desc)), path in zip(
            SLICES.items(), (a.take03_late, a.take11, a.take06)):
        source_hash = sha(path.read_bytes())
        if source_hash != SHA_PREPARED[label]:
            raise ValueError(f"Wrong prepared Guitar-TECHS input for {label}")
        rate, raw = wavfile.read(path)
        if rate != RATE or raw.ndim != 1 or raw.dtype != np.int16:
            raise ValueError(f"Unexpected PCM: {path}")
        portion = raw[round(start*RATE):round(end*RATE)]
        if len(portion) != round(end*RATE)-round(start*RATE):
            raise ValueError(f"Input shortened: {path}")
        checksum = dump(a.out / f"{label}.wav", portion)
        manifest[label] = dict(description=desc, player="P3", dataset_member="P3_music/audio/directinput/"+member,
                               source_prepared_sha256=source_hash,
                               start_s=start+offset, stop_s=end+offset, pcm_sha256=checksum)
    def download(name):
        with urlopen(f"{MIRROR}/{name}", timeout=20) as stream:
            data = stream.read()
        digest = sha(data)
        if digest != SHA_PALM[name]:
            raise ValueError(f"Palm note differs from the pinned mirror: {name}")
        process = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0",
                                  "-f", "s16le", "-ac", "1", "-ar", str(RATE), "pipe:1"],
                                 input=data, capture_output=True, check=True)
        return np.frombuffer(process.stdout, dtype="<i2"), digest
    with ThreadPoolExecutor(max_workers=3) as pool:
        samples = list(pool.map(download, PALM))
    x = np.zeros(round(3.15*RATE), dtype=np.int16)
    for idx, start, duration in PALM_PATTERN:
        raw = samples[idx][0]
        start_frame = round(start*RATE)
        piece = raw[:round(duration*RATE)]
        x[start_frame:start_frame+len(piece)] = piece
    checksum = dump(a.out / "palm-muted-low-notes.wav", x)
    manifest["palm-muted-low-notes"] = dict(
        description="Arrangement of three recorded palm-muted DI notes, cut and placed in time",
        player="P1", mirror=MIRROR, files={n:s[1] for n,s in zip(PALM,samples)},
        pattern=PALM_PATTERN, pcm_sha256=checksum,
        upstream_edits="Hartman cut, RMS-normalized and MP3 encoded the DI clips",
        excluded="Mirror's harmonic-restored sustained low E note bank was not used")
    (a.out / "input_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")


if __name__ == "__main__":
    main()
