"""Render the voltage-driven KW51 chain to mono WAVs, with physical stage data."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import fft, signal
from scipy.io import wavfile

from excitation import riff
from structure import member_modes, response

FS = 48000
RATINGS = dict(mass=2.24, stiffness=15800, flex_hz=3800)
COIL_R, COIL_L, BL, SOURCE_R = 2.0, .0004, 25., .08
ATTACH_K, ATTACH_C = 1.2e8, 80.
DRIVE_PEAK_V, EXCITATION_V, GAUGE_FACTOR, READOUT_GAIN = 20., 5., 2.16, 40.


def shaker_parameters():
    mass = RATINGS["mass"]/2
    stiffness = RATINGS["stiffness"]
    omega = 2*np.pi*RATINGS["flex_hz"]
    # Place the high undamped eigenvalue at 3800 Hz including the suspension.
    inertial = mass*omega**2
    flex_k = inertial*(inertial-stiffness)/(2*inertial-stiffness)
    return dict(coil_mass=mass, table_mass=mass, suspension_k=stiffness,
                suspension_c=2*.12*np.sqrt(2*mass*stiffness),
                flex_k=flex_k, flex_c=2*.03*(mass/2)*omega, bl=BL)


def transfer(hz, modes, member_damping=.006):
    """Deliver force through the series attachment with reciprocal coil loading."""
    s = 2j*np.pi*hz
    deck_flexibility, strain_per_newton = response(s, modes, member_damping)
    return loaded_response(s, deck_flexibility, strain_per_newton)


def loaded_response(s, deck_flexibility, strain_per_newton):
    """Apply the reciprocal shaker and mount to a supplied structural response."""
    attachment = ATTACH_K + s*ATTACH_C
    load_stiffness = 1/(deck_flexibility + 1/attachment)

    p = shaker_parameters()
    flex = p["flex_k"] + s*p["flex_c"]
    coil = s*s*p["coil_mass"] + s*p["suspension_c"] + p["suspension_k"] + flex
    table = s*s*p["table_mass"] + load_stiffness + flex
    # Unit coil force gives the two displacements. Back EMF is Bl * coil velocity.
    determinant = coil*table - flex**2
    coil_compliance, table_compliance = table/determinant, flex/determinant
    current = 1/(SOURCE_R + COIL_R + s*COIL_L + BL**2*s*coil_compliance)
    table_x = BL*current*table_compliance
    force = load_stiffness*table_x
    return dict(current_A=current, displacement_m=table_x, velocity_m_s=s*table_x,
                acceleration_m_s2=s*s*table_x, force_N=force,
                strain=force*strain_per_newton)


def filter_audio(audio, corner, kind):
    sos = signal.butter(2, corner, btype=kind, fs=FS, output="sos")
    return signal.sosfilt(sos, audio)


def read_input(path):
    if path is None:
        return riff(FS)
    rate, audio = wavfile.read(path)
    is_unsigned = audio.dtype == np.uint8
    audio = audio.astype(float)
    if is_unsigned:
        audio -= 128
    if audio.ndim == 2:
        audio = audio.mean(axis=1)
    original_rate_gcd = np.gcd(rate, FS)
    return signal.resample_poly(audio, FS//original_rate_gcd, rate//original_rate_gcd)


def render(path, output, *, member_damping=.006, listen_highpass=20, gauge_fraction=.57):
    if not np.isfinite(member_damping) or not 0 < member_damping < 1:
        raise ValueError("Member damping ratio must be greater than zero and less than one")
    if not 0 < listen_highpass < FS/2:
        raise ValueError("Listening high-pass frequency must lie between zero and Nyquist")
    source = read_input(path)
    if len(source) == 0 or not np.isfinite(source).all() or not np.any(source):
        raise ValueError("Expected nonempty finite audio with signal")
    # Playback normalization of the input feed, followed by a small-signal
    # voltage amplifier with assumed band edges. No cabinet or drive clipping.
    source = np.pad(source, (FS//4, 3*FS))
    voltage = filter_audio(source/np.max(abs(source)), [5, 4000], "bandpass")
    voltage *= DRIVE_PEAK_V/np.max(abs(voltage))
    # Strong low-band rejection makes the discarded global sub-Hz tail quiet.
    # Padding keeps residual circular tail outside the listening window.
    size = fft.next_fast_len(len(source) + 45*FS)
    hz = fft.rfftfreq(size, 1/FS)
    drive = fft.rfft(voltage, size)
    modes = member_modes(gauge_fraction=gauge_fraction)
    stages = transfer(hz, modes, member_damping)
    traces = {key: fft.irfft(drive*value, size)[:len(source)]
              for key, value in stages.items()}
    strain = traces["strain"]
    delta = GAUGE_FACTOR*strain
    bridge_volts = EXCITATION_V*delta/(2*(2+delta))
    readout = READOUT_GAIN*filter_audio(bridge_volts, 6500, "lowpass")
    listen = {label: filter_audio(x, listen_highpass, "highpass")
              for label, x in [("kw51", readout), ("drive", voltage)]}
    # Fade at the file boundary, centered after the last picked note.
    for x in listen.values():
        x[-FS//2:] *= np.linspace(1, 0, FS//2)
    rms = {label: np.sqrt(np.mean(x*x)) for label, x in listen.items()}
    paired = {label: x/rms[label] for label, x in listen.items()}
    scale = .78/max(np.max(abs(x)) for x in paired.values())
    output.mkdir(parents=True, exist_ok=True)
    for label, x in paired.items():
        wavfile.write(output/f"mars-{label}.wav", FS, np.rint(x*scale*32767).astype(np.int16))
    np.savez_compressed(output/"mars-physical.npz", fs=FS, source_V=voltage,
                        bridge_V=bridge_volts, readout_V=readout, **traces)
    report = dict(seconds=len(source)/FS, local_modes=len(modes[0]),
                  member_damping_ratio=member_damping, listen_highpass_Hz=listen_highpass, gauge_fraction=gauge_fraction,
                  first_local_modes_Hz=(modes[0][:6]/(2*np.pi)).tolist(),
                  peak={key: float(np.max(abs(x))) for key, x in
                        dict(source_V=voltage, bridge_V=bridge_volts,
                             readout_V=readout, **traces).items()},
                  listening_gain={label: scale/value for label, value in rms.items()})
    (output/"mars-render.json").write_text(json.dumps(report, indent=2)+"\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Guitar DI or amp line-out WAV. Defaults to synth riff.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--member-damping", type=float, default=.006, help="Local modal damping ratio.")
    parser.add_argument("--listen-highpass", type=float, default=20, help="Listening high-pass corner in Hz.")
    parser.add_argument("--gauge-fraction", type=float, default=.57, help="Gauge position as a fraction of the beam span.")
    args = parser.parse_args()
    print(json.dumps(render(args.input, args.output, member_damping=args.member_damping,
                            listen_highpass=args.listen_highpass, gauge_fraction=args.gauge_fraction), indent=2))
