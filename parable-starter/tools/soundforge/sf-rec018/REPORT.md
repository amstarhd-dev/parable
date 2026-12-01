# SF-REC-018 · Capricorn Level-Loc qualification

The existing voice qualifies for an **isolated, guarded audition**. Both
detector modes retain their original sound for valid controls. The sole
kernel change prevents a NaN Register at construction from poisoning
subsequent samples. The leaky mode largely removes the healthy voice's
suppression of the next weak note. Inherited aliasing misses the
unrestricted output screen. Physical timing and founder listening
approval for this build remain open. [Issue #125](https://github.com/amstarhd-dev/parable/issues/125)

## Provenance and sole correction

Main was `767a3c402b972fc20df8aea0729adf794f4b7a38`. The specimen is
the PR87 header at `787bedd4ab190f8ffa9d5ecfd15ca7743742d600`.
This is original behavioral DSP with Level-Loc-inspired gain reduction.
Its leakage label describes an effective detector release law. Electrical
equivalence with a Shure unit was outside the evidence. The stacked
resource branch and the separate SF018 Capricorn distortion were
outside this change set. [Frozen header](frozen/capricorn_loc.h) · [PR87](https://github.com/amstarhd-dev/parable/pull/87)

The exact archived PR87 artifact was recovered. Its 90,764-byte
internal-flash image matched its manifest, and the manifest's four
source fingerprints matched the pinned GitHub files. The artifact
contains the app, runner and manifest. I found no raw physical
timing receipt in it or the PR discussion. The reported 51.7–52k
cycles, about 10.8% on Seed3, remain an unverified handoff. The old
firmware ran three cases and could start wet automatically. The new
kit uses the guarded flash transport and nine muted cases.
[Artifact receipt](data/pr87-provenance.json) · [Historical workflow](https://github.com/amstarhd-dev/parable/actions/runs/44983134729)

I compiled and exercised the original host program before the repair.
Hostile audio inputs stayed finite at valid Register settings, but
construction with NaN produced six NaN outputs from six finite
samples in each mode. The staged header selects the existing default
Register of 1 for NaN. Infinity still follows the original endpoint
clamp. The live setter already ignores nonfinite requests.
[Prospective gates](PLAN.md) · [Targeted repair](stage.py)

## What the model does

The 48 kHz input coupling feeds a 17-tap halfband around a 96 kHz
FP32 cell. Register changes the gain into the rectified detector and
into the second asymmetric bend. At Register 1 healthy, a 310.55 Hz
input at .025 FS yielded −4.09 dBFS output RMS. Increasing the input
to .8 FS yielded −24.08 dBFS RMS. At Register .42, the same two
measurements were −5.51 and −16.69 dBFS. That decrease under
harder sustained input is part of the voice.

In the strong-hit trace at Register 1, the first bend reached
−0.885 and +1.282 internal units. Detector charge reached 32.84
and gain reduction reached 0.0067×, about −43.5 dB. With .025 FS
at 310.55 Hz, Register 1 healthy produced H1 −1.37, H2 −25.24,
and H3 −13.84 dBFS peak. For the .11 FS total two-tone input at
486.33/1,154.30 Hz, the third-order product at 1,822.27 Hz was
−21.23 dBFS peak healthy and −19.16 dBFS leaky. These intended
products were measured separately from aliases. The frozen final
full-scale bound engages on some DI peaks.

The archive contains 846 coherent sweeps, including held-out
control and level combinations, 1,440 IM product rows, 108
weak-probe observations and 16,800 node snapshots. In the motion
fixture, Register steps from 0 to 1 and from 1 to .42. Both
detector modes reach 63.2% of the step in 10.02 ms, retain
detector history and give finite outputs.
[Motion data](data/motion.csv) · [Raw data archive](downloads/parable-capricorn-loc-rec018-measurements-v1.zip)

## Detector fault and listening

At 96 kHz the discrete laws correspond to **0.119 ms attack**,
**278.5 ms healthy release**, and **3.01 ms leaky release** for
a fixed target. In the probe, the input coupling continues to
drive the detector during the gap and the weak note has its own
attack. The incremental measurement subtracts a separate hit-only
render before comparing the weak note to its isolated onset.

| Gap at Register 1 | Healthy charge | Leaky charge | Healthy onset vs isolated | Leaky onset vs isolated |
| --- | ---: | ---: | ---: | ---: |
| 20 ms | 24.745 | .0382 | −24.21 dB | +0.003 dB |
| 35 ms | 23.448 | .00130 | −23.74 dB | +0.00008 dB |
| 80 ms | 19.949 | 0.000000065 | −22.35 dB | approximately 0 dB |

The 20 and 80 ms probes both cleared the 3 dB criterion by over
19 dB. On the guitar note-after-hit render, the soft note's onset
separates by **26.19 dB raw** and about **17.47 dB after
whole-excerpt matching**. The data support an audible return of the
soft note. Preference for either texture remains a listening decision.
[Recovery data](data/recovery.csv) · [Guitar metrics](data/guitar.csv)

Four blind raw and matched pairs are provided. Pair 1 compares two
healthy Register settings. Pairs 2 and 3 compare the detector modes
on different guitar performances. Pair 4 is the hard-hit/weak-note
diagnostic. The side key is separate.
[Audio provenance](AUDIO_NOTICE.md)

## Fidelity, safeguards and alias limits

The valid-control comparisons were identical to the frozen
reference, including raw DI and the guard suite's live Register
and fault transitions. The plain, contracted FMA and ASan/UBSan
builds each passed **1,675,936 checks**. These cover nonfinite
audio and controls, independent instances, stopped reset, repeated
motion, overload, DC rejection and silence.

The independent Float64 alias diagnostic uses ideal conversion,
frozen FIR baseband gain, the same detector time constants, 7.5
frames of known transport and the frozen final base-rate output
bound. Internal 16× and 32× results were compared with a
−90 dBFS convergence floor. Three cases per mode triggered a
64× comparison and converged. Intended integer harmonics were
excluded from alias RMS.

| REC014-style seven-frequency grid | Healthy | Leaky |
| --- | ---: | ---: |
| Cases | 63 | 63 |
| Inherited absolute misses | 22 | 23 |
| New absolute or frozen-relative misses | 0 | 0 |
| Higher-rate-relative misses | 32 | 34 |
| Converged alias diagnostic | 63 | 63 |

The absolute limits are −60 dBFS through 4.4 kHz and −45 dBFS
above. The relative limit is 6 dB above the greater of the reference
and −75 dBFS. At 2.221 kHz, Register 1, .2 FS, the leaky case
reaches −44.38 dBFS nonharmonic RMS, concentrated near 23.57 kHz.
At 4.342 kHz and .4 FS it reaches −42.02 dBFS with its strongest
folded bin near 13.51 kHz. The worst near-Nyquist input reaches
−26.59 dBFS. Both modes cleared the absolute ceilings at 311
and 744 Hz. This experiment measures the combined effect of the
rate and short conversion filters. It leaves their individual
contributions unresolved and unrestricted alias qualification unmet.
[Gate summary](data/qualification.json)

## ARM evidence and guarded audition

The actual ARM build uses xPack GCC 14.2.1-1.1 and pinned libDaisy
with the stock STM32H750 BOOT_NONE linker. Two builds yielded the
same binary SHA-256. The image is **108,184 B** at `0x08000000`,
leaving 22,888 B of flash. Linked `.text` is 105,884 B, AXI
`.data` 1,572 B, AXI `.bss` 47,160 B, SRAM1 buffers 16,384 B,
and static DTCM zero bytes. The 128 KiB remaining DTCM stack
region is a linker bound. No external SDRAM is required.

Nine linked stress profiles reached **21,986 kernel instructions**
and **25,313 full callback instructions** per 48-frame block. Ideal
dual issue gives an optimistic lower bound of 12,657 cycles. This
is linked Thumb/VFP replay evidence. It supplies no cache, ISR
or physical cycle measurement. The 480 MHz/48 kHz/48-frame board
deadline is 480,000 cycles and the preferred target is 96,000.
[ARM receipts](data/isa.csv) · [Linker sections](data/sections.txt)

The target fixture passed 768 samples for each of three modes.
Its worst peak mismatch against host was 2.99e−7 FS. The linked
wet guard held both modes running at 158,400 and muted them at
158,401 and 480,000 in scripted-counter replay. Twelve mocked
runner tests covered the exact REC017 and PR87 allowlist entries,
identity, single write/readback, unknown-image refusal, short or
aborted receipts, and mode control. Physical programming and
live timing for this build remain unverified.
[Startup data](data/startup.csv) · [Linked guard replay](data/arm-safety.csv)

The kit saves a backup, verifies one confirmed flash by readback,
and supports reconnect. It takes 3,000 unprofiled callbacks in each
of nine muted calibration cases before live starts in bypass. The
host and target hold wet above 33%. Raw level and timing are logged.
The physical DWT window covers processing from callback entry to its
output barrier. It excludes the libDaisy ISR overhead and final receipt
bookkeeping.
The founder can finish the current Muff audition before flashing.
[Bench guide](BENCH.md) · [Checksums](data/artifacts.sha256)

## Review disposition

All changes are standalone under `tools/soundforge/sf-rec018`.
The staged header carries the safety correction, the host tools
and ZIPs carry measured and listening evidence, and the bench
directory carries the isolated firmware and runner. The next
test is the nine muted Seed3 cases followed by explicit healthy
and leaky auditions. Production, chain admission and founder
approval remain pending. If aliasing matters in live playing,
the present measurements identify fixed stress cases for the next
rate-aware experiment. [Exact reproduction](REPRODUCE.md)
