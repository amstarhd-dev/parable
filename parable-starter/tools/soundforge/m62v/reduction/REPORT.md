# M62V solver-free reduction

The reduction retains the stock limiter feedback in a bounded C++
kernel. The 2× build is the listening candidate. The 384 kHz model
and ngspice deck from PR #127 remain the circuit reference. This
experiment uses the same engaged HI/18-inch/input-10 setup, 9 V
supply, 150 Ω source and 47 kΩ loads. The device parameters and
transformer boundaries remain nominal. [Frozen plan](PLAN.md) ·
[Reproduction](REPRODUCE.md) · [WAV comparisons](AUDITION.md)

## Circuit model

| Circuit section | Reduced model and evidence |
| --- | --- |
| Q9 JFET | A closed-form square-law shunt with separate cutoff, triode and saturation branches. A gate-current table covers the 1 MΩ drive and gate junction clamp. The input capacitor and the finite Q9 source bypass capacitor track their own currents. Frozen-control measurements show how the knee, input amplitude, and frequency alter the MIC signal. |
| Q1/Q2 Darlington | Loaded gain and coupling from the complex small-signal fit to the Distance tap. The MIC divider follows the documented load, and the MIC output is measured on every validation run. |
| Q3/Q4 amplifiers | Voltage and input-current tables from the biased BJT equations and measured small-signal loading. Coupling charge is integrated from the table currents. A fitted Q3 phase section captures the measured high-frequency lag of that stage. Same-tick loaded maps account for Q4 input current drawing from Q3 and Q8/Q5 drawing from Q4. |
| Q5–Q7 detector | Q5 is a loaded phase splitter. The two PNP ports use their own bias-coupling capacitors and signed charge-current tables. A bias-dependent emitter impedance and measured cross-loading term approximate the interaction of the two phases. Both paths charge the shared 2 µF capacitor against its 1 MΩ leak and the Q9 gate current. That voltage controls the next tick's Q9 calculation. |
| Q8 AUX | The independent asymmetric collector transfer uses nominal device equations, the 47 kΩ output load and the measured small-signal slope. The input and output coupling voltages retain the stage's bias movement. Forced-Q4 validation bypasses the detector and checks Q8 directly. |

The fit solves small DC circuits offline. Each real-time tick uses
bounded table interpolation, capacitor updates and arithmetic.
The source impedances between stages are local Thevenin
approximations. Q4's two loads are evaluated in one pass, with
the AUX load applied before the detector load. A subsequent port
cannot update the upstream device Jacobian in the current tick.
No global output gain, EQ, cabinet, noise or added clipping was fitted.
[Port fitting](data/fit.json) · [Phase-splitter loading](data/detector-fit.json) ·
[Frozen detector grid](data/clamped.csv)

Under forced Q4 drive at 997 Hz and 1.08 V RMS, isolated Q8 gives
29.49% THD in SPICE and 30.47% in the reduction. Its fundamental
differs by −0.18 dB and H2 level by +0.14 dB. The 15 isolated tests
place the largest fundamental error at 0.29 dB. Thus the large
whole-circuit residuals include the upstream signal and detector
trajectory delivered to Q8. [Isolated SPICE](data/aux-isolated.csv) ·
[Isolated comparison](data/aux-compare.csv)

## Low-frequency reference windows

A continuous run and a common coherent window distinguish
detector settling from frequency response. For 40 Hz / 20 mV RMS,
ngspice gives 0.4233 V AUX H1 in the 1.1 s window and 1.4513 V in
the 2.1 s window. The results agree at maximum steps of 10, 5 and
2.5 µs. The 384 kHz specimen agrees as well. At 40 Hz / 2 mV RMS,
the two references can recharge on different cycles, and even the
ngspice step refinement changes the window level substantially.
That threshold case remains visible in the archived grid and
the multi-window comparison. It was excluded from fitting.
[Matched-time step refinement](data/low-windows.csv)

## Spectral validation

| Rate | Stock vs ngspice, MIC / AUX | Stock vs native, MIC / AUX | Held-out tones vs each, MIC / AUX |
| --- | ---: | ---: | ---: |
| 1× | 88 / 86 of 90 | 88 / 87 of 90 | 3 / 3 of 3 |
| 2× | 88 / 86 of 90 | 87 / 86 of 90 | 3 / 3 of 3 |
| 4× | 88 / 86 of 90 | 88 / 87 of 90 | 3 / 3 of 3 |

The gates are 2 dB/20° for H1 and 6 dB for harmonics within
40 dB of reference H1. At 2×, median absolute H1 error versus
ngspice is 0.18 dB at MIC and 0.20 dB at AUX. At 997 Hz /
400 mV RMS, AUX H1, H2 and H3 differ from the native model by
−0.10, −0.06 and +0.25 dB. H2 and H3 phase errors are 0.92°
and 1.55°. The time-aligned AUX residual is −25.41 dB relative
to the reference waveform. The major low-frequency H1 miss is
40 Hz / 2 mV RMS (−9.40 dB AUX versus native in the fixed window).
Other misses include individual harmonics near the limiter
threshold on the 2 mV RMS grid.

Clamping the detector at 0, 3.965, 4.25 and 8.99 V while
driving 997 Hz at 2 mV RMS gives MIC H1 of 1.615, 0.847,
0.087 and 0.012 mV RMS respectively. MIC THD peaks at the
knee across those four settings. The attenuation law is sharply
control dependent. As the control falls through this region,
a small voltage mismatch can dominate the weak-note error.

Two held-out tone pairs measure fundamentals, H2, sum/difference
and third-order intermodulation products. At the preregistered
−40 dBc significance threshold, one measured AUX product in
each reference is strong. At 2× it differs by 0.21 dB versus
native and 0.15 dB versus ngspice. Weaker products and their
phase errors are retained in the CSV.
[Gain and phase](data/sweep.csv) · [Individual harmonics](data/harmonics.csv) ·
[Detector voltage](data/detector-sweep.csv) · [Multitone products](data/intermod.csv)

## Dynamics and guitar

The standard 20 dB step reaches within 2 dB in the first
resolved millisecond in both the 2× model and ngspice.
Recovery on that fixture is 136 ms in the reduction and
138 ms in both references. Over the full fixture, the 2×
detector-voltage RMS error is 8.6 mV versus ngspice and
5.7 mV versus native.

The 233 Hz weak-note fixture exposes a different charge
history. At 150 ms after the sequence starts, shortly after
the first 15 ms conditioning hit, the 2× model gives 6.73 mV
AUX RMS versus 3.67 mV in ngspice. After the sustained hit,
at 700 ms, it gives 2.32 mV versus 2.50 mV. The same release
law can produce different recovery errors depending on the
conditioning pulse and how close the detector gets to its rail.
The 877 Hz decay-and-attack sequence is archived as a separate
holdout. [Paired trajectories](data/transients.csv) ·
[Attack and release window residuals](data/edge-residuals.csv)

![Detector voltage, MIC and AUX during the 20 dB step and held-out hits](data/trajectory.png)

The 2× AUX waveform residuals for the held-out take 11 are
−19.66, −18.06 and −16.41 dB at nominal, intermediate and overload.
Its simultaneous MIC and detector comparisons are in the guitar
receipt. A separate 180 ms SPICE render of that performance gives
AUX residuals of −24.03, −24.01 and −11.44 dB, respectively.
Neither the take 11 performance nor the multitones and held-out
transient sequences contributed to the fit.
[Guitar time-domain validation](data/guitar.json) ·
[Short SPICE guitar comparison](data/guitar-spice.csv) · [Listen](AUDITION.md)

## Rate comparison and Seed3 budget

The 2× and 4× paths use explicit 31-tap polyphase halfband conversion
for input and both output ports. Their known base-rate latencies
are 15 and 22.5 frames. At 7297 Hz / 400 mV RMS, total AUX
nonharmonic content changes from −15.05 dBV at 1× to −31.23 dBV
at 2× and −37.19 dBV at 4×. That diagnostic includes folding
and detector modulation. Across all 21 cases the worst complex
nonharmonic residual is −3.70 dBV at 1×, −17.24 dBV at 2×, and
−7.03 dBV at 4×. The 2× build preserves the 997 Hz overload
harmonics and has the best worst-case nonharmonic residual in
this grid. It costs less than half the 4× linked instruction count.
[Alias measurements](data/alias.csv)

| Rate | Peak linked instructions / 48 frames | Ideal 2-issue cycle floor | Linked flash | Static state | Static stack |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1× | 28,095 | 14,048 | 49,404 B | 748 B | 212 B |
| 2× | 66,358 | 33,179 | 50,304 B | 748 B | 292 B |
| 4× | 140,085 | 70,043 | 51,900 B | 748 B | 396 B |

Linked ARM replay includes input sanitation, both output stores,
both conversion stages where applicable, and all internal
state. Six stimuli each run 90 one-millisecond blocks. The 2×
peak includes 288 VDIV instructions. At the exact float inputs
used in the profiles, the 2× host/ARM peak delta is at most
22.7 µV. All three rates passed normal and ASan/UBSan tests
for silence, finite output, repeatable reset and hostile input.

These are instruction counts and a theoretical issue floor. The
96k, 120k and 144k thresholds are physical Seed3 cycles at
480 MHz / 48 kHz / 48 frames. Accelerator stalls, flash wait
states, interrupt overhead and libDaisy I/O are outside this
link. Physical DWT timing and complete firmware flash fit are
open. No board was flashed or approved in this experiment.
[Linked ARM profiles](data/profile.csv) · [Stack](data/stack.csv) ·
[Guard results](data/guard.json) · [Sanitizers](data/sanitizer-guard.json)

The smallest next fidelity test is to isolate the Q5–Q7 charge
packet around the slow near-threshold re-trigger and the short-hit
weak note. That will show whether the remaining errors need a
better coupled rectifier port or a finer map around the existing
conduction knee. Founder audition and hardware admission remain
pending.
