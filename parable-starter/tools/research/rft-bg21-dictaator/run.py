#!/usr/bin/env python3
"""Offline electrical scenarios for the BG 21. Source boundaries are in README.md."""
import argparse
import concurrent.futures
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import wave
import zipfile

import numpy as np
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
RATE = 48_000
INPUT_RATE = 24_000
IBM_ZIP_HASH = "4cf55fee809ed4088dafc8379dc56c52e3ee4aea2620ea06794a318d82691997"
INPUT_MANIFEST_HASH = "617c3c7d8968ecd7c875b77b316347cf74b94c0f720ab34f71513bf449ae0bb7"
EXCERPTS = ("sustained-chords", "palm-muted-low-notes", "low-register-riff", "dynamic-picking")
IBM_WAVS = {
    "03-refined-30mV-fixed.wav": "6be705ff69e710724ced4f618d2dba8d7c84f0007b05a4f418e3ae998dcce7fe",
    "03-refined-30mV-matched.wav": "bfb94d74532983b654c510419f8506d90750c4ecd9d91981b86fd4a2d21c0300",
    "04-lower-stress-0p3mV-fixed.wav": "a016da8839ba1b37840b3df629bc62499be9a07ba0aa81845a9b224ccff20385",
    "04-lower-stress-0p3mV-matched.wav": "1df2283941d89a1a664e8537f0254ea771eb8c27a110c2b80ed79a08f6107383",
}
FILE_SOURCE = """A_SRC %vd([src 0]) INPUT_AUDIO
.model INPUT_AUDIO filesource(file="drive.dat" amploffset=[0] amplscale=[1] amplstep=false)
"""
NODES = ("g1 k1 a1 g2 k2 a2 g3 k3 a3 bias detector mon_tap rec_tap head_bus "
         "pot_top wiper").split()
CURRENTS = "v_ia1 v_ia2 v_ia3 v_ik1 v_ik2 v_ik3 v_head".split()
TRACE = " ".join([*(f"v({v})" for v in NODES), *(f"i({v})" for v in CURRENTS)])
PARAMS = dict(ht_v=300, wiper=0.25, w7=1e6, grid_rs=1e5, ge_is=2e-7,
              tr3_lp=24, tr3_dcr=2500, tr3_k=0.995, rec_ratio=8, mon_ratio=50,
              mon_dcr=0.4, rec_dcr=4, head_r=100, head_l=0.04, trap_dcr=10,
              mic_c=1e-9, tr2_lp=0.2, tr2_ratio=18, speaker_r=4)

RECORD = """C_MIC src g1 {mic_c}
V_HEAD head_bus head_top 0
R_SH1 head_top head_r_node {head_r}
L_SH1 head_r_node 0 {head_l}
"""
PLAYBACK = """R_SH1 src head_r_node {head_r}
L_SH1 head_r_node head_top {head_l}
V_HEAD head_top tr2_in 0
R_TR2P tr2_in tr2_p 30
L_TR2P tr2_p 0 {tr2_lp}
L_TR2S tr2_s 0 {tr2_lp*tr2_ratio^2}
K_TR2 L_TR2P L_TR2S 0.995
R_TR2S tr2_s g1 1000
R_LT1 mon_tap 0 {speaker_r}
V_RS1_II emphasis 0 0
"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def circuit(directory, source, analysis, control, *, mode="record", w19=None,
            detector=True, **changes):
    values = PARAMS | changes
    if not 0 < values["wiper"] < 1 or not 1 < values["rec_ratio"] < values["mon_ratio"]:
        raise ValueError("bad wiper fraction or TR3 tap ratios")
    directory.mkdir()
    deck = directory / "case.cir"
    model = (HERE / "amplifier.inc").read_text()
    if not detector:
        model = model.replace("D_GR1 detector rectify GE_PROXY", "* GR1 disconnected")
    deck.write_text(
        "BG21 hypotheses -- read README before interpreting outputs\n"
        + "".join(f".param {key}={value:.12g}\n" for key, value in values.items())
        + "V_HT ht 0 {ht_v}\n"
        + source + "\n" + model + "\n"
        + (RECORD if mode == "record" else PLAYBACK)
        + (f"R_W19 a2 a3 {w19}\n" if w19 else "")
        + ".options reltol=5e-5 abstol=1e-10 vntol=2e-6\n"
        + f".save {TRACE}\n"
        + ".control\nset wr_singlescale\nset wr_vecnames\nset numdgt=13\n"
        + analysis + "\n" + control + "\nquit\n.endc\n.end\n"
    )


def solve(spice, directory, columns):
    env = os.environ | {"OMP_NUM_THREADS": "1"}
    if model := env.get("NGSPICE_ANALOG_MODEL"):
        (directory / "analog.cm").symlink_to(Path(model).resolve(strict=True))
        (directory / "spinit").write_text("codemodel ./analog.cm\nset num_threads=1\n")
        env["SPICE_SCRIPTS"] = str(directory)
    result = subprocess.run([spice, "-n", "-b", "case.cir"], cwd=directory, text=True,
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
    (directory / "ngspice.log").write_text(result.stdout)
    path = directory / "trace.dat"
    lower = result.stdout.lower()
    if result.returncode or not path.is_file() or any(
        error in lower for error in ("error", "timestep too small", "simulation interrupted", "aborted")
    ):
        raise RuntimeError(f"ngspice failed in {directory}, see ngspice.log")
    data = np.loadtxt(path, skiprows=1, ndmin=2)
    if data.shape[1] != columns + 1 or not len(data) or not np.isfinite(data).all():
        raise ValueError(f"invalid simulator output in {directory}")
    path.unlink()
    return data


def op(spice, root, name, **changes):
    directory = root / name
    circuit(directory, "V_SRC src 0 0 AC 1", "op", f"wrdata trace.dat {TRACE}", **changes)
    row = solve(spice, directory, len(NODES) + len(CURRENTS))[0, 1:]
    points = dict(zip(NODES + CURRENTS, row.tolist()))
    for i, resistance in enumerate((3000, 3000, 300), start=1):
        if abs(points[f"v_ik{i}"] - points[f"k{i}"]/resistance) > 1e-8:
            raise RuntimeError(f"operating point fails cathode KCL in {directory}")
    points["anode_w"] = [points[f"v_ia{i}"] * (points[f"a{i}"] - points[f"k{i}"])
                         for i in (1, 2, 3)]
    return points


def ac(spice, root, name, **changes):
    directory = root / name
    circuit(directory, "V_SRC src 0 0 AC 1",
            "ac dec 24 40 16000",
            "wrdata trace.dat v(mon_tap) v(rec_tap) i(v_head)", **changes)
    data = solve(spice, directory, 6)
    return np.column_stack((data[:, 0], *(
        np.hypot(data[:, i], data[:, i+1]) for i in (1, 3, 5))))


def tran(spice, root, name, source, duration, step=8e-6, dt=1/RATE, audio=None, **changes):
    directory = root / name
    out = f"wrdata trace.dat {TRACE}"
    circuit(directory, source, f"tran {dt:.13g} {duration:.13g} 0 {step:.13g}",
            f"linearize {TRACE}\n{out}", **changes)
    if audio is not None:
        t = np.arange(len(audio))/INPUT_RATE
        np.savetxt(directory / "drive.dat", np.column_stack((t, audio)), fmt="%.12g")
    data = solve(spice, directory, len(NODES) + len(CURRENTS))
    if not np.allclose(np.diff(data[:, 0]), dt, rtol=0, atol=1e-10):
        raise ValueError(f"nonuniform output in {directory}")
    if abs(data[-1, 0] - duration) > 1.001 * dt:
        raise ValueError(f"truncated result in {directory}")
    return dict(zip(("time", *NODES, *CURRENTS), data.T))


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def amplitude(x, hz):
    angle = 2*np.pi*hz*np.arange(len(x))/RATE
    return float(2*abs(np.dot(x, np.exp(-1j*angle)))/len(x))


def db(value):
    return 20*math.log10(max(value, 1e-15))


def stress(d):
    ratings = (1.0, 1.0, 2.5)
    result = []
    for i, rating in enumerate(ratings, start=1):
        va = d[f"a{i}"] - d[f"k{i}"]
        ia = d[f"v_ia{i}"]
        power = va*ia
        result.append(dict(mean_plate_w=float(np.mean(power)), peak_plate_w=float(max(power)),
                           rating_plate_w=rating, min_plate_cathode_v=float(min(va)),
                           max_plate_cathode_v=float(max(va)), peak_plate_current_a=float(max(ia)),
                           peak_cathode_current_a=float(max(d[f"v_ik{i}"])),
                           max_grid_cathode_v=float(max(d[f"g{i}"]-d[f"k{i}"]))))
    return result


def tone_record(d, hz, level):
    selected = slice(-RATE//5, None)
    signal = d["mon_tap"][selected]
    harmonics = [amplitude(signal, hz*h) for h in range(1, min(10, (RATE//2-1)//hz)+1)]
    return dict(frequency_hz=hz, input_peak_v=level, monitor_fundamental_v=harmonics[0],
                gain_db=db(harmonics[0]/level), harmonics_peak_v=harmonics,
                thd_percent=100*np.linalg.norm(harmonics[1:])/harmonics[0],
                head_fundamental_a=amplitude(d["v_head"][selected], hz),
                bias_mean_v=float(np.mean(d["bias"][selected])),
                detector_mean_v=float(np.mean(d["detector"][selected])),
                monitor_dc_v=float(np.mean(signal)), stress=stress(d))


def input_audio(path):
    with zipfile.ZipFile(path) as archive:
        raw_manifest = archive.read("inputs/input_manifest.json")
        if hashlib.sha256(raw_manifest).hexdigest() != INPUT_MANIFEST_HASH:
            raise ValueError("unexpected pinned guitar-input manifest")
        manifest = json.loads(raw_manifest)
        segments = [np.zeros(round(0.16*INPUT_RATE))]
        position = len(segments[0])
        timeline = {}
        for name in EXCERPTS:
            content = archive.read(f"inputs/{name}.wav")
            if hashlib.sha256(content).hexdigest() != manifest[name]["pcm_sha256"]:
                raise ValueError(f"unexpected excerpt data: {name}")
            with wave.open(io.BytesIO(content), "rb") as wav:
                if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, RATE):
                    raise ValueError(f"unexpected excerpt encoding: {name}")
                pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
            clip = resample_poly(pcm.astype(float), 1, 2)
            segments += [clip/rms(clip), np.zeros(INPUT_RATE//2)]
            timeline[name] = [position/INPUT_RATE, (position+len(clip))/INPUT_RATE]
            position += len(clip)+INPUT_RATE//2
    return np.concatenate(segments), timeline


def wav_file(path, x):
    if not np.isfinite(x).all() or np.max(np.abs(x)) >= 1:
        raise ValueError(f"invalid or clipping audio at {path}")
    pcm = np.rint(x*32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())
    encoded = pcm.astype(float)/32768
    return dict(frames=len(x), peak=float(max(abs(encoded))), rms=rms(encoded),
                crest=float(max(abs(encoded))/rms(encoded)), dc=float(np.mean(encoded)),
                sha256=digest(path))


def write_audio(root, waves, timeline):
    listening = root / "listening"
    listening.mkdir()
    active = np.zeros(len(next(iter(waves.values()))), dtype=bool)
    for start, end in timeline.values():
        active[round(start*RATE):round(end*RATE)] = True
    fixed = 0.85/max(max(abs(x)) for x in waves.values())
    target = min(0.07, *(0.85*rms(x[active])/max(abs(x)) for x in waves.values()))
    evidence = {}
    for name, signal in waves.items():
        for variant, factor in (("fixed", fixed), ("matched", target/rms(signal[active]))):
            path = listening / f"{name}-{variant}.wav"
            evidence[path.name] = wav_file(path, signal*factor) | {"gain_per_v": factor, "unscaled_peak_v": float(max(abs(signal))),
                        "unscaled_active_rms_v": rms(signal[active]),
                        "active_pcm_rms": rms(signal[active]*factor)}
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for results")
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--measure-only", action="store_true")
    parser.add_argument("--input-zip", "--ibm-zip", type=Path,
                        help="pinned IBM archive or BG 21 archive with the same exact inputs")
    args = parser.parse_args()
    spice = shutil.which(args.ngspice)
    if not args.measure_only and not args.input_zip:
        parser.error("--input-zip is required for the same-input listening pack")
    if not spice or args.jobs < 1:
        parser.error("ngspice is required and --jobs must be positive")
    spice = str(Path(spice).resolve())
    root = args.output.resolve()
    root.mkdir()
    runs = root / "runs"
    runs.mkdir()

    modes = dict(record={}, playback={"mode": "playback"},
                 service_record={"w19": 2e6},
                 service_playback={"mode": "playback", "w19": 2e6},
                 service_change_record={"w19": 3e6, "w7": 3e6})
    points = {name: op(spice, runs, f"op_{name}", **params) for name, params in modes.items()}
    for name, params in modes.items():
        response = ac(spice, runs, f"ac_{name}", **params)
        np.savetxt(root / f"ac-{name}.csv", response, delimiter=",", fmt="%.9g",
                   header="Hz,monitor_V_per_V,record_tap_V_per_V,head_A_per_V", comments="")

    cases = {}
    for hz in (100, 500, 1000, 3500, 6000):
        for level in (0.003, 0.03, 0.3):
            cases[f"tone_{hz}_{level:g}"] = (f"V_SRC src 0 SIN(0 {level} {hz})", 1.4, {})
    for name, changes in {
        "avc_off": {"detector": False},
        "low_rail": {"ht_v": 270}, "high_rail": {"ht_v": 330},
        "low_head": {"head_r": 50, "head_l": 0.01},
        "high_head": {"head_r": 200, "head_l": 0.1},
        "low_magnetics": {"tr3_lp": 12, "tr3_dcr": 1100, "rec_ratio": 6},
        "high_magnetics": {"tr3_lp": 48, "tr3_dcr": 5000, "rec_ratio": 12},
        "low_wiper": {"wiper": 0.10}, "high_wiper": {"wiper": 0.55},
        "ge_low": {"ge_is": 2e-8}, "ge_high": {"ge_is": 2e-6},
        "mic_low": {"mic_c": 0.5e-9}, "mic_high": {"mic_c": 2e-9},
        "grid_low": {"grid_rs": 33000}, "grid_high": {"grid_rs": 330000},
        "service": {"w19": 2e6}, "service_change": {"w19": 3e6, "w7": 3e6},
        "fine": {"step": 4e-6},
    }.items():
        cases[name] = ("V_SRC src 0 SIN(0 0.03 1000)", 1.4, changes)
    cases["playback"] = ("V_SRC src 0 SIN(0 0.00003 1000)", 1.4,
                         {"mode": "playback", "ht_v": 270})
    cases["fine_driven"] = ("V_SRC src 0 SIN(0 0.3 1000)", 1.4, {"step": 4e-6})
    cases["imd"] = ("B_SRC src 0 V=0.015*(sin(6283.185307179586*time)"
                    "+sin(7539.822368615503*time))", 1.4, {})
    burst = ("V_ENV env 0 PWL(0 0 0.2 0 0.201 1 0.8 1 0.801 0 3 0)\n"
             "B_SRC src 0 V=(0.003+0.297*v(env))*sin(6283.185307179586*time)")
    cases["burst"] = (burst, 3, {})
    cases["burst_avc_off"] = (burst, 3, {"detector": False})

    if not args.measure_only:
        guitar, timeline = input_audio(args.input_zip)
        audio_settings = {}
        for name, level, changes in (
            ("record-low-rail", 0.0003, {"ht_v": 270}),
            ("record-low", 0.003, {}), ("record-30mV", 0.03, {}),
            ("record-driven", 0.3, {}),
            ("record-service-30mV", 0.03, {"w19": 2e6}),
            ("playback-head-emf", 0.00003, {"mode": "playback", "ht_v": 270}),
        ):
            cases[name] = (FILE_SOURCE, (len(guitar)-1)/INPUT_RATE,
                           changes | {"audio": guitar*level, "step": 8e-6})
            audio_settings[name] = {"input_rms_v_per_excerpt": level} | changes

    def run(item):
        name, (source, duration, changes) = item
        return tran(spice, runs, name, source, duration, **changes)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        # Start the longest cases first to avoid an idle worker near the end.
        ordered = sorted(cases.items(), key=lambda item: item[1][1], reverse=True)
        futures = {pool.submit(run, item): item[0] for item in ordered}
        traces = {}
        for future in concurrent.futures.as_completed(futures):
            name = futures[future]
            traces[name] = future.result()
            print(name, flush=True)

    tones = {}
    for name, data in traces.items():
        if name.startswith("tone_"):
            _, freq, level = name.split("_")
            tones[name] = tone_record(data, int(freq), float(level))
        elif name == "fine_driven":
            tones[name] = tone_record(data, 1000, 0.3)
        elif name == "playback":
            tones[name] = tone_record(data, 1000, 0.00003)
        elif name not in ("imd", "burst", "burst_avc_off") and not name.startswith(("record-", "playback-")):
            tones[name] = tone_record(data, 1000, 0.03)
    imd = traces["imd"]["mon_tap"][-RATE//5:]
    spectra = {str(f): amplitude(imd, f) for f in (200, 800, 1000, 1200, 1400, 2200)}
    recoveries = {}
    for name in ("burst", "burst_avc_off"):
        data = traces[name]
        recoveries[name] = []
        for t in (0.17, 0.23, 0.4, 0.77, 0.83, 0.90, 1.1, 1.3, 1.8, 2.8):
            sl = slice(round(t*RATE), round((t+0.02)*RATE))
            recoveries[name].append(dict(time_s=t, monitor_rms_v=rms(data["mon_tap"][sl]),
                                         bias_v=float(np.mean(data["bias"][sl])),
                                         detector_v=float(np.mean(data["detector"][sl])),
                                         c4_mean_v=float(np.mean((data["a1"]-data["pot_top"])[sl])),
                                         c5_mean_v=float(np.mean((data["wiper"]-data["g2"])[sl])),
                                         c8_mean_v=float(np.mean((data["a2"]-data["g3"])[sl]))))
    ref = traces["tone_1000_0.03"]["mon_tap"]
    fine = traces["fine"]["mon_tap"]
    convergence = rms((ref-fine)[-RATE//5:])/rms(fine[-RATE//5:])
    if convergence > 0.01:
        raise RuntimeError(f"nominal transient convergence failed ({convergence:.4g})")

    driven = traces["tone_1000_0.3"]["mon_tap"][-RATE//5:]
    driven_fine = traces["fine_driven"]["mon_tap"][-RATE//5:]
    driven_convergence = rms(driven-driven_fine)/rms(driven_fine)
    info = dict(spice=subprocess.check_output([spice, "-v"], text=True).splitlines()[1].strip(),
                parameters=PARAMS, operating_points=points, tones=tones,
                imd_monitor_peaks_v=spectra,
                imd3_percent=100*math.hypot(spectra["800"], spectra["1400"])
                /math.hypot(spectra["1000"], spectra["1200"]),
                burst=recoveries, timestep_relative_rms_delta=convergence,
                driven_timestep_relative_rms_delta=driven_convergence)
    if not args.measure_only:
        samples = len(guitar)*RATE//INPUT_RATE-1
        waves = {"dry-30mV": resample_poly(guitar*0.03, 2, 1)[:samples]}
        for name, data in traces.items():
            if name.startswith(("record-", "playback-")):
                waves[name] = data["mon_tap"][:samples]
        info["audio"] = write_audio(root, dict(sorted(waves.items())), timeline)
        info["audio_timeline_s"] = timeline
        info["audio_settings"] = audio_settings
        info["audio_stress"] = {name: stress(traces[name]) for name in waves if name != "dry-30mV"}
        info["ibm_reference_zip_sha256"] = IBM_ZIP_HASH
    (root / "measurements.json").write_text(json.dumps(info, indent=2, sort_keys=True,
                                                        allow_nan=False) + "\n")
    if not args.measure_only:
        package(root, args.input_zip)


def package(root, input_zip):
    files = {f"evidence/{p.name}": p for p in root.glob("ac-*.csv")}
    files["evidence/measurements.json"] = root / "measurements.json"
    figure = HERE / "evidence/response-recovery.png"
    if figure.is_file():
        files[f"evidence/{figure.name}"] = figure
    files.update({name: HERE / name for name in (
        "amplifier.inc", "run.py", "README.md", "SOURCES.md", "RESULTS.md", "AUDIO_NOTICE.md"
    )})
    files.update({f"netlists/{p.parent.name}.log": p
                  for p in (root / "runs").glob("*/ngspice.log")})
    files.update({f"listening/{p.name}": p for p in (root / "listening").glob("*.wav")})
    files.update({f"netlists/{p.parent.name}.cir": p for p in (root / "runs").glob("*/case.cir")})
    prepared = {name: path.read_bytes() for name, path in files.items()}
    with zipfile.ZipFile(input_zip) as original:
        for name in ("input_manifest.json", *(f"{part}.wav" for part in EXCERPTS)):
            member = f"inputs/{name}"
            prepared[member] = original.read(member)
        for name, checksum in IBM_WAVS.items():
            member = f"reference-ibm-211/{name}"
            archive_name = member if member in original.namelist() else f"listening/{name}"
            contents = original.read(archive_name)
            if hashlib.sha256(contents).hexdigest() != checksum:
                raise ValueError(f"unexpected IBM comparator data: {name}")
            prepared[member] = contents
    checksums = []
    with zipfile.ZipFile(root / "bg21-scenario-listening.zip", "w") as archive:
        for name, contents in sorted(prepared.items()):
            archive.writestr(zipfile.ZipInfo(name), contents, compress_type=zipfile.ZIP_DEFLATED)
            checksums.append(f"{hashlib.sha256(contents).hexdigest()}  {name}\n")
        archive.writestr(zipfile.ZipInfo("SHA256SUMS"), "".join(checksums))


if __name__ == "__main__":
    main()
