# SF-REC-014 · Behavioral LabRAT

Advance the 4× behavioral candidate to blind listening and a guarded single
Seed3 flash. It cleared the preregistered host fidelity gates against both
the original LabRAT and the approved recovery. The original's 21 absolute
alias misses are still present. Physical timing and founder listening for
this candidate remain open.

[Blind guitar WAV ZIP](downloads/parable-labrat-rec014-blind-ab-v1.zip?raw=1) ·
[Separate A/B key](downloads/parable-labrat-rec014-key-v1.csv?raw=1) ·
[Virtual laboratory ZIP](downloads/parable-labrat-rec014-virtual-lab-v1.zip?raw=1) ·
[Seed3 and Intel Mac kit](downloads/parable-labrat-seed3-rec014-v1-5799c9a7.zip?raw=1) ·
[Checksums](data/artifacts.sha256) · [Exact commands](REPRODUCE.md)

## Prior evidence and scope

Main `767a3c402b972fc20df8aea0729adf794f4b7a38` contains the same original
LabRAT source, public interface, fixtures, tests and source notices as
PR #13 `0a8e5a598fb34682771a0e645fdc7b225a7b8c90`. The existing focused
test passed 5,669,023 checks, with zero processing allocations. Its
independent ngspice result still measures 0.495 mV RMS and 0.903 mV peak
on its reduced clip/Filter transient. No original source or fixture
changes enter this PR. The original 4× playback at 48 kHz and the tuned
4× PR #110 are separate output references. PR #110's reported hardware
peak was 185,236 cycles (38.59%). PR #112 quantified the failure of an
ordinary 2× realization under the previous circuit-preservation approach.
PR #116 established the behavioral approach and its TS808 timing is
63,413 live peak cycles as reported in issue #117. Those measurements are
context for the bench trial. Only the new study, evidence and a link in the
college are added to main. [PR #13](https://github.com/amstarhd-dev/parable/pull/13) ·
[REC009](https://github.com/amstarhd-dev/parable/pull/108) ·
[REC010](https://github.com/amstarhd-dev/parable/pull/110) ·
[REC011](https://github.com/amstarhd-dev/parable/pull/112) ·
[REC013](https://github.com/amstarhd-dev/parable/pull/116) ·
[Assignment and hardware receipts](https://github.com/amstarhd-dev/parable/issues/117)

## Virtual laboratory

The probe uses the original C++ at 384 kHz internally. It exposes commanded
input, the conditioned input, unconstrained demand, bounded op-amp output,
diode port voltage and current, Filter and jack. KCL subtracts Filter
branch current from the source companion current using the clip and
Filter voltages and previous source coupling history. The op-amp signals
are centered about a nominal physical 4.5 V. The clip, Filter and jack
are ground-referenced. Raw jack units are volts, with a separate playback
scale of V/4. Requested overloads above 4 V encounter the original input
containment. Complex amplitudes use a peak cosine basis, a sine input
and actual coherent frequencies. Each tonal acquisition warms for at
least .19 seconds before counting whole cycles.

The archive contains 684 low-level complex samples over the separate
control sweeps, 2,052 multilevel harmonic sweep rows over 38 frequencies
from 7.27 Hz to 18 kHz, and 1,185 rows for the separate amplitude,
Filter loading and IM series. There are 23,040 loaded port samples,
76,320 samples of burst, step and high-frequency recovery, 108 fault
phasors, and 90 diagnostic interventions. The measured record retains
magnitude, phase, mean, peak, DC convention and limiter engagement.
All fitting used the prospective identification subset. The guitar and
validation grid were held out.
[Manifest](data/lab-manifest.json) · [Exact replay](data/lab-replay.txt) · [Pre-registration](PLAN.md) ·
[Probe](probe.cpp)

The 192→384 kHz internal convergence probe changes the jack H1 by as
much as .179 dB and 6.40° over selected excitation. The 384→768 kHz
change falls to .044 dB and 3.12°. The remaining phase spread appears
at the bounded op-amp and grows slightly at the clip node. This shows
a rate-sensitive hard boundary. The high-rate traces identify behavior
and convergence, while the two full band-limited 4× running effects
supply the frozen listening target.
[Training and convergence summaries](data/training-summary.json)

At the loaded healthy port the measured peak is .652 V and 4.46 mA.
Up to 99.1% of ticks in a sustained record touch ±4 V, and up to
72.5% engage the 0.3 V/µs slew limit. Removing only slew in an offline
high-frequency onset changes jack residual by up to 188 mV RMS.
Clearing only the measured Filter history changes the first .5 ms by
up to 130 mV RMS. Clearing coupling yields up to 29 mV residual and
a 2.28 dB early-window level change. The gate high-pass history keeps
up to 12 mV of early residual. Clearing only the final coupling pole
yields under .26 mV residual over those windows. It stays as a cheap
base-rate high-pass. The separately conditioned weak-burst run shows
up to 1.44 dB onset change. The results support a real drive limiter,
loaded coupling and Filter memory with an inexpensive output stage.
[Controlled interventions](data/intervention.csv)

| Frozen variant, 967 Hz | Op-amp demand H1 | Clip node peak | Jack H1 |
| --- | ---: | ---: | ---: |
| Healthy | 182.96 V | 0.640 V | 0.477 V |
| Positive diode open | 182.96 V | 7.646 V | 2.964 V |
| 47 Ω leg open (Ruetz) | 19.45 V | 0.640 V | 0.477 V |
| 100 pF → 100 nF feedback capacitor | 6.43 V | 0.640 V | 0.472 V |

Demand is a linear predictor upstream of the rail. The diode-open peak
also includes coupling charge and the frozen model's simplified output
headroom. A fault experiment could remove the positive diode term from a
signed inverse table, set the measured treble admittance to zero, or
increase the feedback pole's capacitance. The controls and surrounding
stages can be fixed during those tests. This candidate supports healthy
only. [Original circuit and limits](../../../docs/LABRAT_REPORT.md)

![Measured sweeps, diode port, attack history and alias grid](data/characterization.png)

## Identified behavioral structure

The input is one high-pass and one low-pass with 43.478 and 1,045,457
rad/s poles and 0.95652 gain. The preamp uses two measured admittance
shelves at 379.94 and 9,671.18 rad/s feeding a variable feedback impedance.
The pot taper is `(20^Distortion − 1)/19`, the feedback bandwidth is set
by that resistance and ~100 pF, and the finite amplifier gain and unity
bandwidth are ~200,017 and ~1 MHz. Complex relative least squares
fits stage-to-stage ratios, correcting the diagnostic rate's bilinear
frequency mapping. Absolute resistance scales of 100 kΩ and 1.5 kΩ
anchor products that complex response alone cannot identify. Worst
observed low-level fit errors are .000073 dB/.000031° for input,
.000065 dB/.000075° for demand, .000005 dB/.000056° for Filter and
.000033 dB/.000680° for jack.

The preamp realization eliminates the instantaneous feedback with a
prepared scalar. Two shelf histories, one feedback-capacitor history
and one effective finite amplifier history implement its fitted causal
linear transfer using FP32 one-pole updates. A separate bounded amplifier
output carries physical slew between inner samples. This avoids a
high-order direct form. The nonlinear stage fits a symmetric loaded
characteristic, `I = 2 Is sinh(V/nV)`, on the conductive region.
`Is = 2.530 nA`, `nV = 45.302 mV`. Coupling regression identifies
1,000.086 Ω and 4.699 µF. At preparation, one 513-entry positive inverse
table covers the nonnegative driving port, including actual Filter and
gate load. At audio rate the additive charge/history terms make the port
query dynamic, and the map uses local interpolation and restores sign.
Filter and gate state update from the same clipped node. Volume follows
the loaded divider and a post-decimator slow pole. A continuous control
law and direct coefficient preparation avoid per-knob LUT interpolation.
The callback performs fixed FIR/FP32 work and no allocation or iterative
solve. [Coefficients and residuals](generated/fit.json) · [Runtime](behavior.cpp)

## Independent validation

Candidate A used the 97-tap, 2× resampler with 19.2 kHz physical cutoff.
It matched the fundamental, meaningful harmonics and IM, attack and
recovery. It introduced 19 absolute alias misses and had 72 relative
misses. The sole correction moves the same limited, coupled nonlinear
model to 4×. The final 193-tap resampling pair has the same physical
cutoff and 48-frame transport. The independent FIR calculation puts
both paths at −0.00187 dB at 16 kHz and −12.041 dB at the cascade
cutoff point (19.2 kHz). The decimator omits only taps whose ideal
sinc value is zero. The final build also shares the preamp's common
feedback history term. This arithmetic change was re-screened in both
plain and FMA builds. [Evidence for the correction](CORRECTION.md)

Counts and errors below are per frozen reference. Both gave the same
pass totals and nearly identical residuals.

| Held-out test | A, 2× | B, 4× | B, 4× FMA |
| --- | ---: | ---: | ---: |
| Tone, H1 and strong IM | 135/135 | 135/135 | 135/135 |
| Attack/recovery windows | 168/168 | 168/168 | 168/168 |
| Relative alias misses, 189 cases | 72 | 0 | 0 |
| New absolute alias misses | 19 | 0 | 0 |
| Total absolute alias misses, 21 in both references | 40 | 21 | 21 |

B's worst meaningful H1 magnitude/phase differences across plain and
FMA are 0.00051 dB and 0.00146°. Its largest strong harmonic/IM and
time-window level differences are 0.00494 dB and 0.00350 dB.
The largest relative alias increase above the greater of reference and
−75 dBFS is 0.00088 dB. Its worst absolute nonharmonic residual is
−41.96 dBFS in a shared stress case. All threshold logic is per case.
The base-rate PCM16 raw WAVs differ by at most one quantization step
against the reference in each blind pair. All six excerpts are inside
0.00030 dB of both references on the raw window gate. The numerical
results support listening review.
[Qualification and per-case CSVs](data/) · [Source and attribution](AUDIO_NOTICE.md)

Each plain and FMA build passed 45 control/guard combinations. The
selected model also passed 45 sanitizer configurations. These covered
quiet/reset, stopped silence, exact mute, failed-preparation state
isolation, nonfinite samples and +11 V and −9 V overload. The firmware protocol and flash safeguards passed ten mocked USB/DFU tests. The full
unrelated CTest suite was outside this assignment's focused validation.

## ARM and hardware decision

The 4× candidate used 178–182 ns per 48 kHz base sample on x86-64,
versus 242–272 ns for the tuned reference and 510–536 ns for original.
These are medians of five one-second guitar runs at each of three
Distortion positions, with setup excluded. Instance size is 4,928 B
on ARM. The linked sample path has FP32 operations and no software
floating-point math or FP64 opcodes in ordinary processing.
[Host timings](data/host-timing.csv) · [Disassembly observations](data/arm-ops.txt)

The real M7 ELF executes the linked model in the ISA harness. The final
peak across nine cases is **87,207 steps per 48 frames**, down from
92,967 for the same architecture before sharing the feedback product and
folding the zero taps (6.2%). A purely ideal two-wide issue lower bound
is 43,604 cycles for that sampled kernel. This supports a bench trial
but cannot establish the preferred 48–96k physical cycles. Cache stalls,
flash timing, branch/FPU dependencies, interrupt overhead and input
can change that result. The 24 blocks per emulated case are an
instruction count, with physical coverage deferred to the 3,000-block
cases. [Linked ISA data](data/arm-isa.csv)

The official BOOT_NONE image links at 0x08000000 and uses 108,624 bytes
of internal flash, 43,056 B AXI SRAM, 16 KiB DMA SRAM and 12 B backup
SRAM. DTCM stack address range is 128 KiB. The two clean binaries are
byte-identical. The native stopped fixture matches all 672 host samples
within 1.16e−7 FS, with zero numerical faults in ARM emulation. Maximum
processed stack-frame estimate for the model is 152 B, before callees
or interrupt context. The inherited transport's frame is 64 B.
[Link receipts](data/arm-build.json) · [Startup](data/arm-start.csv) ·
[Bench controls and recovery](bench/BENCH.md)

The kit allows the exact PR #116 TS808 and its explicitly supported
PR #114 predecessor. Its existing identity, backup, readback, manual
recovery, diagnostic and bypass paths are reused. Live wet access requires
nine completed muted runs at no more than 158,400 peak unprofiled cycles.
The 96,000-cycle preferred budget is reported separately. Filter and
Volume stay fixed in this kit. Actual boot/USB, physical callback peak,
guitar audition, fault admission and whole-chain feasibility remain open.
The next smallest experiment is one guarded flash to capture muted and
live callback peaks, followed by the founder’s blind comparison.

## Active work record

The source audit and pre-registration took about two minutes, then
offline acquisition, fitting and the first candidate/screen took about
seven minutes. The targeted rate correction, hosted auditions and linked
ARM verification took about five minutes. Packaging, focused guards,
causal memory follow-up, reporting and delivery took the balance. Total
active time through verification was about 21 minutes, inside the
45–60 minute first-iteration cap. The first
baseline link command used unnecessary allocation wrapper flags. The
replay uses the original test's allocator instrumentation and passed.
