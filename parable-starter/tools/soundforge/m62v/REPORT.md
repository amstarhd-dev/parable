# Shure M62V circuit and overload

The stock AUX circuit develops substantial asymmetric distortion when
overdriven. The separate MIC output stays much cleaner. A native
offline model reproduces the overload and the detector recovery
against ngspice. The full circuit solver misses the Daisy runtime
budget by a wide margin, including at 48 kHz with no resampling.

## Specimen

The netlist transcribes the active circuit in Figure 6 of Shure's M62V
manual. It keeps Q9 shunt attenuation, the Q1/Q2 follower, the Q3/Q4
gain stages, Q5 and the Q6/Q7 detector charging its 2 µF capacitor,
and the independent Q8 AUX output stage. The configuration is
engaged with a 9 V supply, input level 10, 18-inch Distance,
high-impedance winding boundaries, a 150 Ω source and 47 kΩ loads.
The nominal device parameters, ideal source and transformer port
assumptions define this specimen. Physical unit tolerances,
transformer parasitics and converter calibration remain unmeasured.
The interrupted implementation was unavailable in this workspace and
repository. The data below come from the new model. The manual PDF
used here has SHA-256
`b2388a1d69bae3ff179dd72a34cc9207a74941e79f950c0f9f6b074c14a54f7d`.
[Shure Figure 6](https://pubs.shure.com/view/guide/M62V/en-US.pdf#page=6) · [Netlist](m62v.cir)

The native solver generates a sparse LU schedule from the passive
graph and device connectivity. It uses the published circuit's
capacitors, smooth exponential junction laws with nominal Early
effect and current roll-off, constant junction capacitances, and
the nominal JFET's channel and gate conduction. ngspice also models
junction charge effects. The generator resets the native state to
its own DC solution. The offline BDF2 build uses Float64, forward
junction damping and up to 24 Newton iterations per tick.
[Generator](generate.py) · [Native model](model.h)

## Stock overload and frequency response

The ngspice grid covers 18 frequencies from 40 Hz to 20 kHz and
five levels from 0.1 to 400 mV RMS, with both jack outputs and
internal nodes recorded. The source level is measured ahead of
the 150 Ω series resistor. THD in the analog table uses H2–H16.

| At 997 Hz | AUX H1 RMS | AUX THD | MIC H1 RMS | MIC THD |
| --- | ---: | ---: | ---: | ---: |
| 0.1 mV RMS input | 0.1374 V | 0.0035% | 0.0808 mV | 0.000058% |
| 2 mV RMS input | 1.4427 V | 1.35% | 0.8516 mV | 1.24% |
| 20 mV RMS input | 1.4496 V | 0.289% | 0.8558 mV | 0.124% |
| 100 mV RMS input | 1.4710 V | 0.233% | 0.8686 mV | 0.025% |
| 400 mV RMS input | 2.6637 V | 24.07% | 2.4028 mV | 0.0087% |

Across the 400 mV sweep, AUX THD ranges from 23.5% to 31.5%. At
997 Hz the detector approaches 8.99 V, Q4 collector THD is 7.61%,
and Q8 collector THD is 24.07%. The measured stock overload grows
substantially in the AUX section after the MIC tap. The overloaded
AUX remains a direct circuit output.

![AUX level and AUX/MIC distortion across frequency](data/spice-sweep.png)

Measurements begin on a full input period at or after 1.1 seconds.
Some low-frequency cases still carry startup detector charge. At
40 Hz and 20 mV, the SPICE AUX fundamental rises from 0.495 V RMS
in the 1.1 s window to 1.451 V RMS in the 2.1 s window. Matched
native windows agree within 0.02 dB for both the 40 and 140 Hz
checks at that level. Halving the SPICE step from 5 to 2.5 µs at
997 Hz and 400 mV changes AUX THD by less than 0.02 percentage
points at either measurement time.
[Analog node sweep](data/spice/sweep.csv) · [Window and step refinement](data/convergence.csv)

## Native comparison, recovery and audition

The 384 kHz offline build passes 178 of 180 MIC/AUX comparisons
under the preset H1 and strong-harmonic gates, with zero rejected
ticks in the sweep. The two misses are the MIC and AUX tests at
40 Hz and 2 mV RMS near the initial limiting threshold. At 997 Hz
and 400 mV RMS it reproduces the change from a clean MIC output
to a heavily distorted AUX output. With a 1 kHz carrier, a 20 dB
step from 2 to 20 mV RMS and back settles within 2 dB in 1 ms at
the experiment's window resolution and recovers in **138 ms**.
Both jack outputs and both simulators agree on the recovery. The
384 kHz build also passes the quiet, DC, nonfinite, clamping, reset
and overload fixtures, including an ASan/UBSan build.
[Native sweep](data/bdf384/sweep.csv) · [Recovery and gate summary](data/summary.json)

In the separate 21-case alias diagnostic, the 400 mV, 2.221 kHz AUX
nonharmonic residual below 24 kHz is −27.93 dBV at 48 kHz and
−44.04 dBV at 96 kHz against the 384 kHz model. At 4.343 kHz the
48 kHz solver also rejects steps. Cases with rejected steps include
solver errors in their residual and cannot isolate folding.
[48 kHz diagnostic](data/reuse48/alias.csv) · [96 kHz diagnostic](data/reuse96/alias.csv)

The audition ZIP contains the common dry DI and the same
performance at .004 and 1 V peak into the circuit. The AUX raw
copies use the same volts-to-full-scale conversion. The matched
copies let the listener judge texture with one RMS gain per file.
Audition clips use the 384 kHz model and offline conversion to
48 kHz. Founder listening and comparison with a physical M62V
remain pending. [Audition ZIP](downloads/m62v-aux-audition.zip) · [Credits and calibration](AUDIO_NOTICE.md)

### Audition noise and crackle check

The first ZIP reused a DI WAV exported at about −49 dBFS peak.
That export had 123 PCM steps from zero to peak. The corrected ZIP
uses the same performance prepared from the original recording,
with 8,705 steps from zero to peak, and tapers the excerpt boundaries
over 10 ms. After matching playback RMS, energy above 6 kHz in
11 quiet guitar windows fell by 10.4 dB in both AUX renders.
The dry WAV's abrupt jump to zero at eight seconds is gone. The
old and new WAVs both have digital headroom.

The SPICE and native models also saw the same un-faded, clean
120 ms guitar passage as a piecewise-linear input. The overload
case had about 23.5 dB more AUX energy above 6 kHz than the nominal
case in SPICE. Native and SPICE agreed within 0.10 dB on the
overload band level. Their high-band waveform residual was
21.6 dB below the SPICE overload signal in that same band. This
supports an electrical origin in the modeled circuit for the
sharp overload attack in that passage. The deterministic transient
renders contain no modeled component hiss, and the noise of a
physical unit remains unmeasured.
[Diagnostic measurements](data/audition-noise-check.json)

## Daisy feasibility

The resource target is a peak of 120,000–144,000 cycles per
48-frame callback at 480 MHz and 48 kHz. The ARM measurements
count linked Cortex-M7-targeted instructions for one millisecond
of the circuit in Thumb/VFP replay. Six signal/level cases each
measure eight blocks after 48 ms of warmup. The ideal lower bound
grants two instructions per cycle and excludes audio I/O and
resampling. The actual board would also incur floating-point
division, memory and interrupt costs.

| Diagnostic build | Peak instructions | Ideal minimum cycles | Linked text / static model |
| --- | ---: | ---: | ---: |
| 96 kHz Float64 trapezoidal | 2,079,741 | 1,039,871 | 23,016 B / 824 B |
| 96 kHz with predictor and factor reuse | 1,713,897 | 856,949 | 34,808 B / 1,088 B |
| 48 kHz with predictor and factor reuse | 1,054,689 | 527,345 | 34,808 B / 1,088 B |
| 96 kHz Float32 with predictor and factor reuse | 2,941,139 | 1,470,570 | 26,072 B / 548 B |

The 96 kHz optimization saves 17.6% of peak instructions by
extrapolating the prior nodal displacement and reusing the local
LU factors on small Newton corrections. Float32 incurs more
corrections and has containment misses on the guard inputs. The
48 and 96 kHz variants both reject steps on parts of the spectral
grid and overload fixtures. Those cases are recorded alongside the
spectral measurements. The 48 kHz version already exceeds the
entire callback even at the ideal issue rate. Section sizes are
for the circuit-only link. The three Float64 ARM builds reproduced
their binaries on a rebuild and agreed with host AUX to within
1.2e−7 V peak across nine short startup tone renders. Physical
DWT timing, firmware integration and board tests remain open.
[ARM profiles](data/arm) · [Guard results](data) · [Reproduce](REPRODUCE.md)

A solver-free reduction is the next experiment supported by these
results. The causal split is Q9 attenuation driven by the Q5–Q7
charge loop, followed by the loaded Q3/Q4 stages and Q8 output.
Identify those ports and retain their measured coupling and detector
memory. Put the reduced candidate through the same AUX/MIC, step,
overload and holdout checks before spending time on a Seed3 kit.
