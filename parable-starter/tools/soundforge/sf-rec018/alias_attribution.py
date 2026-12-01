"""Attribute steady-tone aliasing in the frozen Level-Loc on the REC-018 grid."""
import argparse
import csv
from itertools import product
from pathlib import Path

import numpy as np

from characterize import ALIAS_BINS, ANCHORS, FIR, FREQ, FS, H, N, Lab
from characterize import alias_metrics, db, hp, oscillator, rms, spectrum


# Zero-phase response on the full 96 kHz halfband, including the image band.
TAPS = H.astype(np.float32).astype(np.float64)
FREQ_2X = np.fft.rfftfreq(2 * N, d=1 / (2 * FS))
FIR_2X = np.cos(2 * np.pi * np.outer(FREQ_2X / (2 * FS), np.arange(17) - 8)) @ TAPS
OUTPUT_HP = hp(.00261, FREQ)
DELAY = np.exp(-2j * np.pi * FREQ * 7.5 / FS)


def cell_spectrum(lab, k, peak, register, leaky, factor, include_images=False):
    size = N * factor
    input_bin = spectrum(oscillator(k, peak))[k] * hp(.00457, FREQ[k])
    if include_images:
        # Zero insertion copies the positive and negative input tone into the
        # image band. The kernel's gain of two cancels zero-insertion loss.
        bins = np.zeros(N + 1, dtype=np.complex128)
        bins[k] = input_bin * FIR_2X[k]
        bins[N - k] = input_bin.conjugate() * FIR_2X[N - k]
        audio = np.fft.irfft(bins * size)
    else:
        phase = 2 * np.pi * k * np.arange(size) / size
        audio = 2 * np.real(input_bin * FIR[k] * np.exp(1j * phase))
    output = np.empty_like(audio)
    lab.library.loc_high(register, leaky, FS * factor, audio, output, size, 7)
    return np.fft.rfft(output) / size


def reconstruct(bins, include_folds=False):
    if include_folds:
        # Input and output FIR group delays sum to 16 internal ticks. The
        # real output takes the odd phase, giving 15 ticks net. Delay before
        # decimation so the out-of-band terms fold with the correct phase.
        filtered = np.fft.irfft(bins * FIR_2X * (2 * N))
        base = spectrum(np.roll(filtered, 15)[::2])
        return np.fft.irfft(base * OUTPUT_HP * N)

    base = bins[:len(FREQ)] * FIR * OUTPUT_HP * DELAY
    base[-1] = 2 * base[-1].real
    return np.fft.irfft(base * N)


def measure(lab, directory):
    directory.mkdir(parents=True, exist_ok=True)
    variants = ('frozen', 'reconstructed_2x', 'ideal_input_2x',
                'ideal_output_2x', 'ideal_both_2x', 'ideal_both_4x',
                'ideal_both_8x', 'ideal_both_8x_pre_bound', 'diagnostic')
    with (directory / 'alias-attribution.csv').open('w', newline='') as fp:
        writer = csv.writer(fp, lineterminator='\n')
        writer.writerow(('leaky', 'register', 'input_peak_FS', 'tone_bin', 'frequency_Hz',
                         'absolute_ceiling_dBFS', 'variant', 'alias_rms_dBFS',
                         'absolute_miss', 'new_absolute_miss', 'relative_frozen_miss',
                         'relative_diagnostic_miss', 'H1_delta_dB', 'H1_delta_deg',
                         'waveform_residual_dBFS', 'peak_alias_Hz'))
        for leaky, register, peak, k in product((0, 1), ANCHORS, (.025, .2, .4), ALIAS_BINS):
            audio = np.tile(oscillator(k, peak), 8)
            frozen = lab.render(audio, register, leaky, frozen=True)[-N:]
            frozen_bins = spectrum(frozen.astype(np.float64))
            two_with_images = cell_spectrum(lab, k, peak, register, leaky, 2, True)
            two_clean = cell_spectrum(lab, k, peak, register, leaky, 2)
            four_clean = cell_spectrum(lab, k, peak, register, leaky, 4)
            eight_clean = cell_spectrum(lab, k, peak, register, leaky, 8)
            eight_base = reconstruct(eight_clean)
            converted = (reconstruct(two_with_images, True), reconstruct(two_clean, True),
                         reconstruct(two_with_images), reconstruct(two_clean),
                         reconstruct(four_clean), eight_base)
            if rms(np.clip(converted[0], -1, 1) - frozen) > 1e-6:
                raise ValueError(f'2x reconstruction exceeded −120 dBFS RMS at bin {k}')
            spectra = [frozen_bins, *(spectrum(np.clip(wave, -1, 1)) for wave in converted),
                       spectrum(eight_base)]
            low_alias = alias_metrics(lab.high(k, peak, register, leaky, 16), k)[0]
            for factor in (32, 64):
                high = lab.high(k, peak, register, leaky, factor)
                high_alias = alias_metrics(high, k)[0]
                if abs(max(low_alias, -90) - max(high_alias, -90)) <= 1.5:
                    break
                low_alias = high_alias
            else:
                raise ValueError(f'Alias diagnostic did not converge at bin {k}')
            frozen_alias = alias_metrics(frozen_bins, k)[0]
            ceiling = -60 if FREQ[k] <= 4400 else -45
            for name, bins in zip(variants, [*spectra, high], strict=True):
                alias, _, peak_hz = alias_metrics(bins, k)
                h1 = bins[k] / frozen_bins[k]
                residual = np.fft.irfft((bins - frozen_bins) * N)
                writer.writerow((leaky, register, peak, k, FREQ[k], ceiling, name, alias,
                                 int(alias > ceiling), int(alias > ceiling >= frozen_alias),
                                 int(alias > max(frozen_alias, -75) + 6),
                                 int(alias > max(high_alias, -75) + 6),
                                 db(h1), np.degrees(np.angle(h1)),
                                 db(rms(residual)), peak_hz))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('library', type=Path)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    measure(Lab(args.library), args.directory)
