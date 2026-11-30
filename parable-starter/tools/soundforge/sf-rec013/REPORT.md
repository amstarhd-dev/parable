# SF-REC-013 · Identified TS808 behavioral model

Take candidate B to independent blind listening and a guarded Seed3 trial.
It passes the host output gates and links with enough instruction-count
margin to justify a physical measurement. The 16× SF-010 simulator remains
the offline reference. Production DSP, patch and firmware sources are
unchanged. No TS808 voice has founder approval from this study.

[Blind WAV ZIP](downloads/parable-ts808-rec013-blind-ab-v1.zip?raw=1) ·
[Separate listening key](downloads/parable-ts808-rec013-key-v1.csv?raw=1) ·
[Virtual laboratory CSV ZIP](downloads/parable-ts808-rec013-virtual-lab-v1.zip?raw=1) ·
[Seed3 and Intel Mac kit](downloads/parable-ts808-seed3-rec013-v1-c141683d.zip?raw=1) ·
[SHA-256](data/artifacts.sha256) · [Reproduction](REPRODUCE.md)

## Reference and identified behavior

The SF-010 implementation, device, interface and original netlists/fixtures
on pinned main `767a3c4` are byte-identical to the PR #52 source. The earlier
REC-012 10× candidate reached **402,227 profiled cycles** in its first physical
calibration and aborted at the 380,000-cycle soft guard. That report contains
no completed unprofiled peak. Its linked kernel had reached 451,049 ISA
steps in a 48-frame block. A faster circuit solver was outside this study.
[PR #52](https://github.com/amstarhd-dev/parable/pull/52) ·
[REC-012 report](https://github.com/amstarhd-dev/parable/blob/16ab294977063619613e2706324e21b8ddea5d02/parable-starter/tools/soundforge/sf-rec012/REPORT.md) ·
[Physical report](https://github.com/amstarhd-dev/parable/issues/115)

The virtual specimen was exercised directly at 768 kHz. The archive
contains 450 low-level complex rows over controls and frequencies, 456
amplitude-sweep/harmonic/intermodulation rows, 1,026 multilevel logarithmic
tone-sweep rows, 3,840 loaded feedback-port samples and 9,600 sampled burst/step
observations. Drive, Tone and Level were varied separately. Complex values
preserve harmonic phase and the responses of Plus, Minus, clip, Tone and
jack, with loaded branch current and diode current exposed separately.
[Plan](PLAN.md) · [Source](probe.cpp) · [Measured harmonics](data/harmonic-gain.csv)

- The input needs two DC-blocking poles at 73.079 and 151.579 rad/s and a
  measured gain of 0.9800. The loaded selective branch fits one high-pass
  pole at 4,449.0 rad/s with 210.14 µS asymptotic conductance. Worst
  low-level complex errors were 0.00030 dB/0.002° at the input and
  0.212 dB/5.154° at the selective branch.
- A two-pole, one-zero active Tone response obeys the measured control
  relation to 0.055 dB/1.409°. The Level output stage uses one pole and
  a gain, interpolated between nine measured anchors with exact mute.
  The two-pole Level fit is available in the data. The cheaper one-pole
  model kept measured anchor error under 0.117 dB and 0.182°.
- The compression is frequency-selective feedback. At Drive .45, 719 Hz,
  Tone .56 and Level .57, input peaks of .001/.065/.65 V produce jack
  fundamentals of .00701/.17441/.41694 V and H3 of .000000307/.01713/.02990 V.
  Corresponding jack H1 phases are −84.87/−87.61/−104.90° relative to the
  probe's cosine basis. The diode law was fitted from current and voltage
  measured in the working port. Healthy conduction is modeled as
  `2 Is sinh(v/nV)` in parallel with Drive-dependent feedback resistance.
  `Is = 2.520 nA`, `nV = 45.293 mV`. Resistance is
  `50,999.15 + 500,016.01 * (20^Drive - 1)/19` ohms. A local KCL
  derivative fit gives 51.70 pF of effective feedback memory. It
  includes the phase behavior visible at the port.
- The weak probe's conditioned jack onset/sustain RMS moves at most
  about 0.006 dB across the training cases, although the saved traces
  show a visible waveform residual and release energy
  that the linear network already carries. An extra slow nonlinear
  envelope has no measured justification.
- Opening D2 in the frozen specimen sets that branch current to zero
  and raises peak measured port gap from 0.414 to 3.370 V. A future
  fault candidate can remove its diode term from the load and use
  separate signed inverse/area tables. The surviving branch, controls
  and unrelated transfer functions should stay fixed. Rail interaction
  and the signed map range would need validation. This study implements
  the healthy, symmetric operating case.
  [Fitted coefficients and residuals](generated/fit.json) ·
  [Conditioning traces by stage](data/memory-by-stage.csv)

The fit is constrained complex relative least squares for the linear stages.
Dynamic feedback is fit from measured loaded current minus resistor and
diode currents. A 512-cell monotone current-to-voltage inverse and its
signed first antiderivative are prepared ahead of audio; cell widths grow
quadratically to resolve the knee. Interpolated response and AA1 run in
FP32. The callback uses six one-pole sections, two inverse/AA1 evaluations
per base-rate sample and fixed-size resampling. There is no device iteration,
or nonlinear transcendental evaluation in the callback. [Implementation](behavior.cpp)

## Cheapest first, then one correction

A used the earlier AA1 probe's 31-tap halfband concept with the newly
identified controls and loaded port. It passed the prospective hard
jack-output transient. It missed high-Drive, low-amplitude phase at 7.3 kHz
and passed too much energy above the reference passband. B adds the measured
effective feedback conductance `96 kHz × 51.70 pF` and feeds back the
previous AA1 endpoint (one already stored value). Its 97-tap Blackman
resampler uses the reference's physical 19.2 kHz cutoff at the 96 kHz
operating rate. The two changes were screened together against the same gates. Their
separate contributions were estimated from the port and passband measurements. The selected model is 2× from 48 kHz and has 48.25 samples of known
transport, about 1.01 ms.

| Held-out check | A | B | B with FMA |
| --- | ---: | ---: | ---: |
| Fundamental and strong harmonics/IM | 131/153 | 153/153 | 153/153 |
| Coherent alias | 155/162 | 162/162 | 162/162 |
| Attack/decay windows | 36/36 | 36/36 | 36/36 |
| Conditioning/recovery | 6/6 | 6/6 | 6/6 |
| Hard 0.8 V, 10 kHz jack transient | Pass | Pass | Pass |

Among meaningful cases B's worst fundamental difference is 0.884 dB and
11.31°, its worst strong harmonic/IM difference is 1.362 dB, and its largest
nonharmonic RMS is −72.70 dBFS. Its worst meaningful attack-window difference
is 0.050 dB and its recovery differences stay within 0.102 dB. The frozen oracle also stayed under all absolute alias ceilings. The hard case
is −0.649 dB and +2.01°, with 0.001308 FS peak residual against a limit of
0.005360 FS. Six raw guitar pairs pass with a worst 1.5-second RMS window
delta of 0.029 dB. All 45 B guard configurations pass under plain Release
and ASan/UBSan, including deterministic reset, zero Level, stopped silence,
overload bounds and invalid-input state isolation.
[Per-case results and summaries](data/) · [Qualification](data/qualification.json)

A separate continuous hard 0.8 V/10 kHz run uses the original independent
ngspice deck (44.2, 0.125 µs ceiling, jack output). B is −0.694 dB in the
first 5 ms and −0.663 dB in 5–20 ms relative to sampled SPICE. Residual
RMS is 3.50 mV and 3.28 mV; peak is 10.08 mV and 7.24 mV. The frozen
band-limited DSP itself has up to 14.98 mV peak discrepancy at onset
relative to sampled, unfiltered SPICE. The SPICE comparison is direct and
retains that bandwidth difference. The behavioral admission gate is the
separately preregistered playback jack comparison above. It makes no
claim of internal device-state equivalence or of the old 1 mV terminal
gate.
[SPICE comparison](data/hard-spice.csv) · [Replay](spice.py)

The previous fixed-control AA1 and AA2 models are useful low-cost
comparators. Both pass their 12 tone/IM, 18 alias and 4 attack cases in
this replay at Drive 1, Tone .5 and Level .5. Historical muted hardware
measurements were 12.28% and 15.97% respectively. Their results do
not characterize B or the full control space. B's additional response
cost buys adjustable controls and evidence over that wider space.
[Historical measurements](https://github.com/amstarhd-dev/parable/blob/16ab294977063619613e2706324e21b8ddea5d02/parable-starter/tools/soundforge/sf-rec012/REPORT.md) ·
[AA1/AA2 replay rows](data/)

## Cost and next decision

On the x86-64 host with GCC 14.2.0, candidate B processed at 129–153 ns per
sample versus 18.60–20.02 µs for the frozen SF-010 across the measured drives
(median of five runs per setting). The captured input is guitar. Each B
instance is 5,792 bytes including state, coefficients and tables. The
off-callback preparation uses a fixed-count bisection. The linked kernel
uses native FP32 steps for up to two divisions in the inverse/AA1 path and
square root per inner sample. See the disassembly notes for instruction
counts and the measured stack frames.
[Host timings](data/host-timing.csv)

The official BOOT_NONE image links at 0x08000000 with 107,640 bytes of flash,
45,648 bytes of AXI SRAM, 16 KiB of DMA SRAM, 12 bytes of backup SRAM and a
128 KiB DTCM stack address range. The programmed image is identical across
two clean staging builds. Actual linked-kernel probes peak at 50,519 M7
instructions per 48 frames across nine representative cases. Even perfect
two-wide issue would need at least 25,260 issue cycles for that sampled kernel.
The 20% and exceptional 33% targets are 96,000 and 158,400 peak callback cycles
respectively. Neither the lower bound nor the host result predicts physical
utilization, including under live input, cache effects or ISR load. The
native preparation fixture agrees with host within 4.20e−8 FS over 672
samples in ARM emulation, with zero recorded faults.
[Link and ISA evidence](data/) · [Bench protocol](bench/BENCH.md)

The one-flash kit reuses the verified PR #114 transport, backups, image
allowlist, readback, nonce identity and manual ROM recovery. It enables wet
audio only after nine muted timing cases clear the experimental ceiling.
Nine mocked transport/budget tests pass. The kit, actual callback latency
and resource ceiling remain unverified on physical Seed3 in this increment.
Founder listening and independent review remain pending. The next smallest
experiment is the nine-case physical timing run and blind/live guitar
comparison. Chain headroom, fault admission, live knob interpolation and
sample rates other than 48 kHz are future experiments.

## Work record

Active work resumed at approximately 12:52 UTC. Source audit and plan took
about three minutes. Virtual identification and A took about five minutes.
B, held-out screening and the first ARM audit took about six minutes.
Focused replay, verified packaging and reporting took about twelve more
minutes before publication, within the first-iteration timebox. An earlier workspace outage
was outside the active timing. The first SPICE export exhausted workspace
storage; the repeat exported only the jack trace relevant to this gate.
