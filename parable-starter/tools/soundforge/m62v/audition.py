"""Render a common licensed DI at nominal and overload input voltages."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
from scipy.signal import resample_poly

from compare import render

FS = 48000
RATE = 384000
SOURCE = "take03-20s-mono16.wav"
SOURCE_SHA256 = "75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52"
FADE_MS = 10


def read_source(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, FS):
            raise ValueError("Expected mono PCM16 at 48 kHz")
        return np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2") / 32768.


def pcm16(signal):
    if not np.isfinite(signal).all() or max(abs(signal)) >= 1.:
        raise ValueError("PCM would clip")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setparams((1, 2, FS, len(signal), "NONE", "not compressed"))
        wav.writeframes(np.round(signal*32767).astype("<i2").tobytes())
    return buffer.getvalue()


def main(host, source, output):
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        raise ValueError("Unexpected dry DI")
    excerpt = read_source(source)[:8*FS]
    fade_frames = FS * FADE_MS // 1000
    fade_in = np.sin(np.linspace(0, np.pi / 2, fade_frames))**2
    excerpt[:fade_frames] *= fade_in
    excerpt[-fade_frames:] *= fade_in[::-1]
    dry = np.r_[excerpt, np.zeros(FS)]
    dry = dry / max(abs(dry))
    oversampled = resample_poly(dry, RATE//FS, 1, window=("kaiser", 8.6))
    signals = {"dry": dry}
    cases = {}
    for name, peak_v in (("nominal", .004), ("overload", 1.)):
        x = peak_v * oversampled / max(abs(oversampled))
        wave_out, receipt = render(host, x)
        if receipt["rejected"]:
            raise ValueError(f"Rejected circuit tick in {name}")
        volts = resample_poly(wave_out[:, 1], 1, RATE//FS, window=("kaiser", 8.6))
        cases[name] = dict(input_peak_v=peak_v, aux_peak_v=float(max(abs(volts))),
                           aux_rms_v=float(np.sqrt(np.mean(volts*volts))), **receipt)
        signals[name] = volts

    rms = {key: np.sqrt(np.mean(value*value)) for key, value in signals.items()}
    target = min(.12, *(rms[key]*.85/max(abs(value)) for key, value in signals.items()))
    gains = {key: float(target/rms[key]) for key in signals}
    files = {f"{key}-matched.wav": pcm16(gains[key]*value) for key, value in signals.items()}
    files.update({f"{key}-raw.wav": pcm16(signals[key]/8) for key in cases})
    files["manifest.json"] = json.dumps(dict(source=SOURCE, source_sha256=digest,
        chosen_first_seconds=8, fade_ms=FADE_MS, tail_seconds=1, fixture_rate=RATE, playback_rate=FS,
        raw_volts_per_full_scale=8, matching_gains=gains, cases=cases), indent=2).encode()
    files["AUDIO_NOTICE.md"] = (Path(__file__).with_name("AUDIO_NOTICE.md")).read_bytes()
    with ZipFile(output, "w") as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name, date_time=(2026, 12, 1, 0, 0, 0)), data, ZIP_DEFLATED)
    print(files["manifest.json"].decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.host, args.source, args.output)
