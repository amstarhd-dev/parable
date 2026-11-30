# SF-REC-015 · Behavioral V3 Big Muff

Advance the corrected 4× behavioral candidate to blind listening and a
guarded Seed3 trial. It passed the preregistered host output gates,
including the independent alias grid and raw guitar windows. The
original V3 is the only output reference. Neither the original healthy
voice nor this candidate has documented founder approval.

[Blind guitar WAVs](downloads/parable-big-muff-rec015-blind-ab-v1.zip?raw=1) ·
[Separate A/B key](downloads/parable-big-muff-rec015-key-v1.csv?raw=1) ·
[Virtual laboratory ZIP](downloads/parable-big-muff-rec015-virtual-lab-v1.zip?raw=1) ·
[Seed3 and Intel Mac kit](downloads/parable-big-muff-seed3-rec015-v1-f5b10145.zip?raw=1) ·
[SHA-256 checksums](data/artifacts.sha256) · [Exact commands](REPRODUCE.md)

## Frozen specimen and independent evidence

Current main `767a3c402b972fc20df8aea0729adf794f4b7a38` has byte-identical
Muff public headers, implementation, device laws, and SPICE fixtures
from merged PR #50 `bdecc9db45806db6befcb34fbc064671e5146788`. The focused
original regression passed 7,689,437 checks before synthesis. It includes
the independent SPICE device, AC, bias and transient comparisons and
real-time safety wrappers. The inherited reference uses a nominal
American V3 drawing and generic silicon parameters. Actual EHX or BC239
device calibration remains open. The original protected sources,
fixtures and notices stay intact. All new code and evidence are in the
standalone lab, with a link in the corrected college note.
[SF-009 report](../../../docs/SF009_REPORT.md) ·
[ADR-009](../../../docs/adr/ADR-009-big-muff-bias.md) ·
[REC-013 method](https://github.com/amstarhd-dev/parable/pull/116) ·
[REC-014 precedent](https://github.com/amstarhd-dev/parable/pull/118)

The playback oracle is the full 48 kHz processor with four inner
circuit samples per frame and 193-tap up/down FIRs. The internal
diagnostics use the same C++ circuit directly at 384 kHz. The
192→384 kHz convergence probes differ by at most 0.331 dB and 1.580°
at the jack fundamental. The greatest collector-level difference
grows across the stages from 0.113 dB at Q4 to 0.335 dB at Q2 on that
grid. This quantifies the high-rate diagnostic's limits. The frozen
4× output remains the audible target. The isolated linear FIR pair has
48 base-frame group delay, about −0.00187 dB at 16 kHz and −12.041 dB
at 19.2 kHz. Known transport is the only alignment applied to audio.
[Convergence and memory](data/training-summary.json) ·
[FIR response rows](data/linear-transport.csv)

## What the virtual lab found

The measured order is Q4 input → Q3 clip → Q2 clip → loaded passive
Tone → Q1 recovery. There are 555 low-level complex rows across
independent Sustain, Tone and Volume anchors, 1,998 multilevel sweep
rows (37 stepped frequencies, 30 Hz–18 kHz including extra points),
1,053 amplitude, harmonic and IM rows, and 7,200 time samples of the
loaded ports. The archive also contains 29,280 conditioning/step
samples, 24,000 long-note/decay samples, 84 fault phasors, 20,800 fault
history samples and 72 convergence phasors. It retains the resolved
coherent frequencies, complex amplitudes, DC operating points, mean,
extrema and solver failure counts.

Input and node quantities are model volts. Playback divides the jack
by nine. The requested input is measured before the original ±1 V
containment. Two-tone inputs give amplitude per component. Base,
collector, emitter and diode node voltages are native observations.
Transistor forward and reverse currents come from those node voltages
and the frozen device law. Diode currents, input current, loaded Tone,
jack and the relevant capacitor voltages are exposed by the specimen.
The original SPICE fixtures are the independent circuit evidence.
[Manifest](data/lab-manifest.json) · [Byte-for-byte replay](data/lab-repeat.txt) · [Probe source](probe.cpp) ·
[Preregistration](PLAN.md)

The 967 Hz example at Sustain .55, Tone .47 and Volume .61 shows
how the two stages turn an attack into sustain. Collector values are
fundamentals in peak volts around the DC operating point.

| Input peak V | Q4 | Q3 | Q2 | Loaded Tone | Jack |
| ---: | ---: | ---: | ---: | ---: | ---: |
| .00011 | .000551 | .001659 | .023375 | .003456 | .007867 |
| .013 | .06518 | .17457 | .45716 | .06760 | .15385 |
| .14 | .69463 | .42498 | .51547 | .07622 | .17347 |
| .41 | 1.79511 | .48477 | .52245 | .07725 | .17581 |

Q4 still changes substantially when Q2's fundamental is almost flat.
Both clip stages separately introduce frequency-dependent feedback and
compression, and their loaded measurements retain the harmonics and
phase. In the saturation training series the minimum collectors were
about 0.821, 4.107, 4.116 and 3.738 V for Q4/Q3/Q2/Q1. Reverse transport
never became conductive in those samples. Q4/Q1 retain a measured
soft forward curve and collector floor for overload containment.
For Q3/Q2, the retained diode feedback is the main nonlinear mechanism.
The forward emitter slope is linearized at the measured operating
point. That approximation is tested at holdout amplitudes and permits
the measured cascade to compress without a transistor solver.

A preceding strong burst perturbed Q3/Q2 blocking-capacitor voltage by
as much as 16.6/12.4 mV RMS in the early probe window, interstage C13 by
102.4 mV RMS and early jack output by 66.0 mV RMS. The later probe
has nonzero blocking-capacitor and jack residual. The model retains
effective blocking charge and coupling memory, plus the measured
frequency-selective feedback and passive Tone states. The interstage
caps each have a single history, owned by the receiving stage. There is
no gating or envelope generator.
[Stage, conditioning and sustain rows](data/training-summary.json)

The 2.2 MΩ R15 fault moved original Q2 collector bias from about 4.58 V
to 8.44 V. With the same original .02 V weak probe at 90–110 ms,
the new 384 kHz capture gives **1.216× enhancement** after the attack.
The frozen SF-009 captures reported roughly 1.23–1.24× enhancement and
a **13.28 dB raw level loss** on the original guitar comparison.
The proposed choking failed. A future fault experiment could change Q2
bias and rebuild its conductive map and coupling relationship while
retaining fixed Q3, Tone and output controls. The present candidate is
healthy only. [Original result](../../../docs/SF009_REPORT.md) ·
[New fault recovery windows](data/training-summary.json)

## Fitted structure and correction

Input and collector feedback admittance were computed from independent
loaded voltage/current channels across the complex training sweeps.
They recover ~40.000 kΩ and ~1.000 µF at the input, and ~470.000 kΩ
plus ~470.000 pF at the Q4, Q3 and Q2 base–collector paths. Their
absolute component coordinates are preserved in the realized local
filters. The passive Tone model solves the two loaded nodes jointly with
Q2, with a fitted ~75.15 kΩ recovery input and ~100 nF tone coupling.
The worst complex Tone fit is 0.000008 dB and 0.000156°, and the loaded
Volume pole fit is 0.000027 dB and 0.000075° on its own stage-to-stage
training ratios. A positive-parameter relative complex least-squares
fit corrects the diagnostic's bilinear frequency mapping. The fixed
Q2 and Q3 upstream load estimates are approximations. In A the first
two lumped loads show up to 3.38/3.50 dB impedance error over the
training bandwidth. [Input/feedback identification](data/rc-identification.json) ·
[Full fits](generated/fit.json)

Loaded forward conduction fits 25.852 mV thermal voltage and about
10 fA transport scale. Effective measured emitter resistances are
100.33, 150.50, 150.50 and 3,311 Ω in stage order. The two diode pairs
fit 2.52 nA and 45.293 mV in a signed sinh law. The 513-point local maps
invert the loaded relation at preparation, using a fine diode grid near
the knee and a coarser outer grid. The diode lookup yields current through
its own blocking charge and actual local linear load. Q4 and Q1 use
separate inverse forward maps indexed by the loaded drive. These are
four distinct, causally connected stages with different source, load,
bias and transfer functions. Each uses only small prepared linear
projections, one table evaluation, and direct local state updates.
The prepared model runs without a nodal solver in audio.
[Runtime and state updates](behavior.cpp)

The first candidate retained 4× because it faced two cascaded nonlinear
stages already measured at 192 kHz and strong spectral changes near
overload. It passed alias, strong harmonics and IM. It missed five
tonal fundamentals, nine H1 comparisons on the alias grid and one
conditioned release window. At 7,613 Hz and .047 V, feeding the
original signals into each cell found the Q4 Sustain wiper 29.6%
high at Sustain .55. The isolated Q3 error was 2.7% in level. Q2/loaded
Tone and Q1 were much closer.

B restores the C4/C5 charge scales measured independently at those
ports (1.000 µF and 100.000 nF) and predicts the Q3 base from the same
tick. Q4 uses the difference from its previous constant-load
prediction to correct its current once. The block still commits its
histories once, with no iteration. This is the single measured model
correction. Subsequent arithmetic specialization removes explicit
zero/±1 incidence multiplications in those same state updates without
changing the model, rate or controls. [Correction log](CORRECTION.md) ·
[Local source exchange](data/a-local.csv)

## Held-out results

| Check | A | B, plain | B, FMA |
| --- | ---: | ---: | ---: |
| H1 and strong harmonics/IM from 135 tone cases | 130/135 | 135/135 | 135/135 |
| Attack, sustain, decay and bias recovery windows | 179/180 | 180/180 | 180/180 |
| H1 on separate alias grid | 180/189 | 189/189 | 189/189 |
| New absolute alias misses | 0 | 0 | 0 |
| Relative alias misses | 0 | 0 | 0 |

The original had zero inherited absolute misses on this grid. B's
worst nonharmonic RMS is −78.07 dBFS. Worst meaningful H1 differences
are 0.579 dB and 4.50°. Worst strong-harmonic/IM magnitude difference
is 3.05 dB and measured strong-bin phase difference reaches 28.19°.
The maximum qualifying envelope-window difference is 1.886 dB.
Both arithmetic builds pass 45 control/safety cases, including exact
Volume zero, failed-preparation state isolation, stopped/reset silence,
overload containment and quiet playback. All 45 guard cases also
passed ASan/UBSan.

The six blind pairs include the licensed original take11 and separate
held-out take03. The largest meaningful raw half-second RMS difference
is 0.629 dB. Worst relative waveform RMS residual is **−15.27 dB** and
maximum sample difference is **0.0247 FS**. Those differences remain
available for listening. Quiet raw levels are reported with bypass in
the separate key. For instance the hotter take03 pair 5 is .04568 FS
bypass RMS, .01225 FS original Muff and .01223 FS candidate. Matching
the audio does not hide the raw output result.
[Qualification](data/qualification.json) · [WAV source and levels](AUDIO_NOTICE.md)

The independent SPICE output comparison samples the existing healthy
weak-probe/attack fixture at its supplied 345 points per condition,
with known 48-frame delay removed from digital output. Those SPICE
nodes precede any digital reconstruction filter. B versus SPICE shows
14.66/24.11 mV jack RMS error without/with the preceding attacks, and
72.43/235.48 mV peak error. The original 4× output versus the same
fixture is 0.113/0.358 mV RMS and 1.365/5.650 mV peak. Bandwidth
differs, and the larger B residual is real evidence of an
approximation. The preregistered audible output gates are separate
from the original microvolt circuit comparison.
[Independent output rows](data/b-spice.csv)

## ARM and bench decision

The official BOOT_NONE image at 0x08000000 rebuilds byte-for-byte at
118,624 B. It reserves 34,320 B for three prepared preset instances in
DTCM, 28,272 B AXI SRAM, 16 KiB DMA SRAM and 12 B backup SRAM. Each
model instance is 11,440 B. DTCM stack address range is 96,752 B.
The prescribed SDK startup clears ordinary BSS, so the standalone
bench constructs the DTCM presets explicitly before preparation. No
DMA buffers or linker regions move. The compiled model frames are
48 B for processing, 80 B for the inner stage, and 8 B for its retained
out-of-line cell helper. Interrupt and library frames and actual stack
high water remain unknown. The native fixture in ARM emulation
matches all 672 stopped host samples within 2.05e−7 FS.

Hosted processing took 539–572 ns per sample versus 5.83–6.84 µs
for original at three Sustain positions. Those are medians of five
one-second guitar passes, excluding preparation.

The linked kernel peaks at **146,976 executed instructions** per
48-frame block in nine emulated cases. Specializing the fixed state
updates reduced the same B model's count from 182,928, about 19.6%.
Moving the presets from AXI to DTCM leaves instruction counts unchanged
and changes physical memory placement only. Ideal two-wide issue for
those samples would still need at least **73,488 cycles**, or 15.31%
of the callback deadline. This rules out the lower part of the
10–15% target for the measured block. Real callback cycles include
scheduling, dependencies, memory behavior and SDK overhead. The bound
supports the guarded trial, with the preferred **96,000-cycle** and
exceptional **158,400-cycle** ceilings both unverified. The report uses
host timing as separate evidence.
[Actual linked replay](data/arm-isa-dtcm.csv) · [Host timing](data/host-timing.csv) ·
[ARM layout](data/arm-build.json) · [Native startup fixture](data/arm-start.csv)

The ZIP reuses the exact PR #118 transport, including the verified
prior firmware allowlist, backup, readback, nonce/native timing
checks, abort receipt, manual ROM recovery and reconnect. The kit
also accepts the two previously verified TS808 images from that
allowlist. It starts in bypass after nine muted timing cases clear
158,400 cycles. Use **o** to engage the candidate. The 96,000-cycle
preferred target is reported separately. **l/m/h** are Sustain.
Tone and Volume stay fixed. Ten mocked runner tests pass. Physical
boot, USB/audio operation, callback utilization and whole-chain
admission remain unmeasured. The next experiment is a single
guarded flash and blind audition, with physical callback and live
playing receipts. [Bench instructions](bench/BENCH.md)

## Work record

Approximately four minutes went to source audit, baseline and plan.
Initial acquisition, fitting and archive verification took about seven
minutes. The first model, source exchange, one correction, fresh
host screens and native build took about twelve minutes. Audition
verification, packaging and reporting took the balance. The study
took about 30 active minutes through verification, inside the
45–60 minute cap. An initial probe call
reversed its amplitude and frequency argument names, so its partial
captures were discarded. The deliverable contains complete,
gzip-verified reacquisitions. Disk pressure required deleting only
reproducible ARM listings, HEX files and map intermediates. No original
fixtures, published artifacts or source files were removed.
