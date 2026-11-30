# SF-REC-017 · Big Muff selective multirate recovery

The split-rate prototype passes the original SF009 and approved REC016
host output gates. Peak linked kernel instructions fell from **123,143
to 97,822** per 48-frame block, a **20.6%** reduction. The two clipping
cells and shared C13 history remain at 192 kHz. The end transistor cells
run at 96 kHz. The full 96 kHz cascade with first-order antialiasing
missed the alias and high-frequency fundamental gates. The split is
eligible for an isolated physical trial and still needs its own timing
receipt, blind listening decision and chain evaluation. [Issue #123](https://github.com/amstarhd-dev/parable/issues/123)

## Frozen reference and experiment boundary

Main was `767a3c402b972fc20df8aea0729adf794f4b7a38`. Founder-approved
REC016 is PR122 head `dee222361d33d8e126d461fb5c7c77e26f280083`. Its
exact 120,480-byte application SHA-256 is
`8750f4e351311955fafd936ef4748c06c221465c898d8c598d57b6d12f7f78e2`.
The reported physical maximum was **172,309 cycles / 35.90%** across
nine muted cases with zero aborts. Wet gating held. REC015 was
184,299 cycles on the physical board. The prior approval covers the
REC016 blind audition. Live wet approval and chain admission are pending.
[REC016 report](https://github.com/amstarhd-dev/parable/blob/dee222361d33d8e126d461fb5c7c77e26f280083/parable-starter/tools/soundforge/sf-rec016/REPORT.md)

The original SF009 circuit and SPICE fixtures at
`bdecc9db45806db6befcb34fbc064671e5146788` match the main source inputs.
Pinned regeneration recovers REC016 exactly. The experimental driver
compares through the same stopped preparation and processing entry
points and uses the separate frozen copy for a bit-pattern check.
Mode 0 in the staged copy matched all 1,327,104 Float32 samples from
the exact prior implementation across 27 control sets and three levels.
The preregistration was hashed before candidate staging.
[Preregistered gates](PLAN.md) · [Exact reference replay](data/freeze.txt)

## Two bounded rate experiments

**96 kHz with antialiased loaded diode maps.** Reprepare all companions
at 96 kHz. Keep Q4's Q3 load estimate, both state-dependent diode ports,
both C13 projections at 100 nF and the joint Q2/Tone network. Apply the
integral of the piecewise-linear map to the nonlinear voltage
correction in Q3 and Q2. The correction equals the interval mean minus
the endpoint average, added to the instantaneous map. An affine map
therefore retains its original timing. Predictor reads leave the
previous-input history alone and each committed tick advances it
once. The LUT integral and its extension are generated at preparation.
The ordinary 96 kHz lookup is a diagnostic ablation. This derives from
published first-order antiderivative antialiasing. The implementation
operates on Parable's maps and uses no third-party code.
[Parker, Zavalishin and Le Bivic, DAFx 2016](https://www.dafx.de/paper-archive/details/vem_XXF5qBbfiWOH2RVVAA)

**Split 96/192 kHz.** The isolated REC016 Q1 test used a frozen Q1 input
and omitted Q1 loading at the rate boundary. This candidate includes
it. Q4 at 96 kHz sees the last committed high-rate C5 charge and uses
the existing predicted Q3 load at the endpoint. A causal quadratic
recovers the midpoint using that endpoint and the two earlier Q4
values. Q3 and Q2 then each take two 192 kHz steps. Their clipping,
two blocking histories, C13 projections and loaded Tone path keep
their original rate. A 192 kHz C3 companion returns the fitted
linear Q1 load to Tone at the correct rate. A 17-tap halfband carries
the loaded wiper to the 96 kHz Q1 recovery cell. That cell retains its
own input history and saturation. C5 endpoint prediction and the
linear C3 load are explicit approximations.
[Split decision](PARTITION.md) · [Prior Q1 probe](https://github.com/amstarhd-dev/parable/blob/dee222361d33d8e126d461fb5c7c77e26f280083/parable-starter/tools/soundforge/sf-rec016/data/q1-rate-probe.csv)

The split's bridge adds eight 192 kHz ticks, or two 48 kHz frames,
to the common 97-tap input/output transport. Fixed alignment used
48 frames for SF009 and the full 96 kHz modes, 50 for the split and
52 for REC016. The midpoint image estimates are −49.47 dBc at
7.295 kHz and −36.59 dBc at 12.029 kHz. The stage trace sees those
images at the Q4 wiper and much smaller levels after the loaded
Tone network. This is a specific risk of the short interpolation,
measured separately from the downstream nonlinear response.
[Bridge analysis](data/bridge.csv) · [Stage traces](data/nodes.csv)

## Fidelity and cause

Under a .4 V, Sustain .96, Tone .5, 7.295 kHz stress, bypassing the
outer transport for the node diagnostic, Q3 collector in-band
nonharmonic energy rose from −80.85 dBV at 192 kHz to −50.91 dBV
with AA1 at 96 kHz. Q2/Tone rose from −75.17 to −51.38 dBV. The
split measured −81.34 and −75.23 dBV at those same nodes. At 12.029 kHz
and Tone zero, Q3 third harmonic was −29.85 dBV frozen, −34.38 dBV
with AA1 and −30.86 dBV split. C13 history and the later output are in
the same trace. These two traces localize the tested reduction's
first large error at Q3. They leave open whether different
antialiasing can treat Q3 and Q2 independently. [Stage data](data/nodes.csv)

At 12.029 kHz, .4 V, Sustain .96 and Tone 1, full processor alias
RMS was −78.07 dBFS frozen, −49.97 dBFS with AA1 and −79.27 dBFS
split. AA1 removes four plain relative misses and the one absolute
miss of the instantaneous 96 kHz ablation. Twelve relative misses
remain per reference. There are four approved H1 misses, shared
with the instantaneous ablation. The shared change includes the
96 kHz companion response and outer transport. Those H1 results
cannot be recovered simply by refining the integral.

The original Muff regression passed 7,689,437 checks, and the offline
Soundforge registry validated 13 assets. The split clears 135 tone/IM,
180 envelope, 189 alias and 45 control and
safety cases per reference in both plain and FMA builds. The alias
checks include absolute limits, no new relative misses and meaningful
H1 level and phase. Both candidates also completed 45 ASan/UBSan
guard configurations. All six DI profiles and all 180 fresh coherent
measurements per reference/build passed for the split. Those profiles
include attacks, conditioned sustain, release and recovery, intermediate
controls, quiet input, high-level containment, invalid input and
deterministic reset. Across the plain
tone/IM screen against REC016, maximum meaningful H1 differences
were 0.334 dB and 1.565°, with 0.170 dB maximum strong-product
magnitude error. The worst meaningful envelope error was 0.840 dB.
The closest relative alias margin was 10.27 dB. Case-level numerical
receipts are downloadable.
[Gate totals](data/gates.csv) · [Reproduction](REPRODUCE.md)

| Aligned guitar passage vs. approved REC016 | AA1 waveform residual | Split waveform residual | Split worst raw 0.5 s level error |
| --- | ---: | ---: | ---: |
| Flagged pair 4 | −49.12 dB | −38.45 dB | 0.017 dB |
| Same guitar phrase, pair 2 controls | −61.30 dB | −44.87 dB | 0.003 dB |
| Fresh take 11 | −51.57 dB | −38.76 dB | 0.017 dB |
| Fresh take 03 | −40.28 dB | −39.66 dB | 0.008 dB |

The recorded guitar comparison uses no gain, EQ or fitted delay for
those metrics. Matched WAVs use one RMS gain per output. The archive
includes raw and matched versions of six blind comparisons across
pair 4 and two fresh settings. A separate key identifies sides.
Founder listening approval for the split remains pending. The SPICE
transient is an independent diagnostic. Split RMS error is 5.34 mV
and 14.46 mV in the two histories, versus 5.80 and 21.70 mV for
REC016. Individual peak errors still reach 32.1 and 174.2 mV.
[Guitar data](data/guitar.csv) · [Fresh coherent data](data/coherent.csv) · [Audio provenance](AUDIO_NOTICE.md)

## Resource decision

All three new comparison images link for the pinned STM32H750 BOOT_NONE
layout, with internal execution at `0x08000000`. No linker region changed.
The isolated native replay uses the 48-frame block at three Sustain
values and three input peaks. Counts below are observed executed
instructions. The ideal two-issued-per-cycle number is an optimistic
lower bound. The application measures DWT callback cycles physically.

| Closure | Nonlinear rates in Q4/Q3/Q2/Q1 order | Peak linked kernel instructions | Ideal minimum cycles | Flash BIN | One preset | DTCM stack space after static allocations |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Frozen REC016 | 192/192/192/192 kHz | 123,143 | 61,572 | 120,480 B | 10,496 B | 99,584 B |
| Plain 96 kHz diagnostic | 96/96/96/96 kHz | 69,525 | 34,763 | 119,176 B | 10,308 B | 100,148 B |
| 96 kHz AA1 | 96/96/96/96 kHz | 86,181 | 43,091 | 120,328 B | 14,428 B | 87,788 B |
| Split | 96/192/192/96 kHz | 97,822 | 48,911 | 119,632 B | 10,464 B | 99,680 B |

The split ELF map shows 117,340 B of `.text`, 1,568 B of `.data`,
26,704 B of AXI `.bss`, 31,392 B of DTCM presets and 16,384 B of
SRAM1 buffers. There are no external SDRAM sections. The available DTCM
stack figure comes from the linker bounds. It is distinct from peak
measured call-stack usage. [Split sections](data/sections-3.txt) · [Build identity](data/arm-3.json)

In the representative Sustain .95 / .4 V traversal, linked callback
instructions including wrapper/guards dropped from 126,984 to 101,632,
logical reads from 171,784 to 137,267 B, and writes from 34,832 to
30,032 B. Q4 plus prediction fell from 36,744 to 18,761 instructions
plus 1,440 for the new bridge. Q1 fell from 13,632 to 9,696 including
the output bridge. The 192 kHz clipping cells and loaded Tone/charge
work now account for roughly 43,000 instructions in that traversal.
The new wrapper omits intra-callback profiling. GCC DWARF inline
boundaries can assign fused operations to adjacent
groups. Logical traffic excludes caches, wait states and bus timing.
[Split attribution](data/profile-3.csv) · [Frozen attribution](https://github.com/amstarhd-dev/parable/blob/dee222361d33d8e126d461fb5c7c77e26f280083/parable-starter/tools/soundforge/sf-rec016/data/profile-revised.csv)

At 480 MHz, 48 kHz and 48 frames, the 96,000-cycle goal needs a 44.3%
physical improvement over the observed 172,309-cycle baseline. The
20.6% instruction reduction and lower logical traffic justify a
guarded single-effect experiment. The gap to 96,000 cycles remains
material. The 158,400-cycle ceiling applies only to this muted-to-live
bench transition. Whole-chain admission at that ceiling requires
ensemble evidence. The baseline physical timing and new linked
counts do not provide a candidate utilization estimate.

## Review disposition

Two independent builds of the split firmware were byte-identical. Independent
ARM startup replay passed all three 224-sample fixtures, with zero faults
and a maximum normalized peak error of 5.41e−7. The kit carries the
pinned REC016 flash transport and predecessor allowlist, the exact
REC016 application added to the list, and the same identity, backup
and readback procedure. It starts in bypass after nine muted cases
of 3,000 unprofiled callbacks and retains the 33% wet gate. All eleven
mocked transport and protocol tests passed, including the five exact
prior binaries and rejection of a short timing receipt. Physical flash,
live timing, founder approval of the split, and complete-chain operation
remain unverified. [Bench procedure](BENCH.md) · [Startup data](data/startup.csv) · [Download checksums](data/artifacts.sha256)

The next smallest experiment is to measure the split's nine muted
cases before attempting another model change. A miss at 96,000 cycles
would focus the next architectural trial on selectively antialiasing
the Q3 clipper with its measured loaded drive, C5 and C13 reactions.
The present node trace gives a concrete stress stimulus for that trial.
Keep the approved REC016 image as the sound baseline.

All additions are under `tools/soundforge/sf-rec017`. The staged native
sources and probes encode the two experiments, the reports and CSVs
retain evidence, and the ZIPs share the measured audio and gated kit.
The original circuit, production engine, firmware, fault model and
correspondence rules were outside the change set.
