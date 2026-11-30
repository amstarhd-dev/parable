# SF-REC-009 — LabRAT recovery, first iteration

[Issue #107](https://github.com/amstarhd-dev/parable/issues/107) · [Frozen gates](PLAN.md) · [Bench instructions](BENCH.md) · [SoundForge college](../../../docs/soundforge-college/DRIVE_RECOVERY.md)

- [Real-guitar raw and matched A/B ZIP](rat-take03-ab-v1-fb248a23.zip?raw=1). SHA-256 `8eafe63c43f67b1fe4142f44d1ed7920b723071303b41fad116dc1a028a3b811`. Six seconds at three Distortion settings, plus dry. No cab or amp is part of this comparison.
- [Single-flash Intel High Sierra ZIP](rat-seed3-recovery-v1-fb248a23.zip?raw=1). SHA-256 `91669aac61c757d7cb86c23dec343d3ed3773244364eec1775995b9111328b9d`. Recovered RAT and dry bypass with live controls and bounded callback diagnostics.

## Physical and listening follow-up

The founder reported the PR108 listening pairs indistinguishable. The Seed3 run at 480 MHz, 48 kHz and 48 frames recorded 222,827 diagnostic peak cycles, 222,376 midpoint mean and 223,116 live peak. It had zero faults over the reported 54,000 diagnostic blocks and 23,000 live blocks. The 18,432-sample startup null had zero mismatches, 7 ppb peak and RMS rounded to 0 ppm. These measurements and listening approval apply to this version. [Physical receipt](https://github.com/amstarhd-dev/parable/issues/109)

The follow-up linked audit found the shared interpolation call ahead of both DWT reads. Its work therefore contributes to the old residual. The [SF-REC-010 report](../sf-rec010/REPORT.md) explains the original 48-cycle reading and the corrected A/B. The optimized follow-up awaits its own Seed3 results.

## Reference and measured problem

Main `767a3c402b972fc20df8aea0729adf794f4b7a38` was the assignment base and current remote main at audit. All three frozen files match the merged [PR #13](https://github.com/amstarhd-dev/parable/pull/13) head `0a8e5a598fb34682771a0e645fdc7b225a7b8c90` byte for byte. No later merged RAT implementation appeared in the source history. `stage.py` pins those files. The scoped original Release suite passed **5,669,023 checks**, no audio allocations, maximum SPICE AC discrepancies 8.85e−7 dB and 5.53e−6 degrees, transient 0.495 mV RMS and 0.903 mV peak. The existing renderer also produced all eleven WAVs from take03. The reduced model and independent fixtures are documented in the [source audit](../../../docs/LABRAT_SOURCE_AUDIT.md), [model report](../../../docs/LABRAT_REPORT.md) and [ADR-003](../../../docs/adr/ADR-003-labrat-circuit-model.md). This is equivalence to the frozen software model.

Earlier physical captures reported 370,915 peak cycles for the 4×193 RAT composite and 270,757/235,475 for 4×97 with double/FP32 clipping at the same nominal 480 MHz, 48 kHz, 48 frames. These are historical captures with unconnected input, not a same-signal benchmark for this standalone candidate. PR #81 shortened transport by 24 frames. PR #86's original-RAT floor uses explicit `Reference1x`; its separate reduced-model configurations use 2× and 4×. Those cost controls cannot establish the 193-tap reference's fidelity. Neither draft superseded main. [PR #81](https://github.com/amstarhd-dev/parable/pull/81) · [PR #86 profile wiring](https://github.com/amstarhd-dev/parable/blob/4c42af33139337501696bad13c19e588624da2b3/parable-starter/tools/resources/workdown14/models.h)

## What gives this model its voice

The input RC, finite-gain feedback transfer for the two unequal feedback legs, op-amp rail and slew, scalar diode port with the attached Filter network, and passive output loading remain causal and in the original order. The two pot laws and nominal component values are preserved. The published circuit uses the PiRAT/Rodent equations and retains both upstream license notices. BYOD was source-audit prior art with a different idealization and GPL distribution terms. No external DSP was newly imported.

The reference grid covers 81 coherent tone cases across Distortion .02/.35/.9, Filter 0/.5/1, 10/150/400 mV and 200/1000/7300 Hz. The host receipts retain H1 phase and magnitude, harmonic and two-tone products, attack and tail levels, and peaks at the five observable internal nodes. Example, 1 kHz at .35/.5/.7:

| Input peak | Reference H1 normalized output/input | Reference H3 | Linear op-amp demand | Rail/slew-limited op-amp | Clip / Filter peak |
|---|---:|---:|---:|---:|---:|
| 10 mV | +19.62 dB | −16.78 dBc | 1.445 V | 1.445 V | .576 / .546 V |
| 150 mV | −2.33 dB | −12.87 dBc | 21.67 V | 4.00 V | .640 / .624 V |
| 400 mV | −10.85 dB | −12.81 dBc | 57.79 V | 4.00 V | .640 / .624 V |

The large linear demand is the virtual pre-limiter value. Its compression, even while the coupled Clip/Filter voltages settle well below 1 V, is why reproducing only the diode curve would lose the original input sensitivity. The 2,049-element inverse table is already a prepared scalar port calculation. The frozen core does no per-tick transcendental solve. The candidate preserves that lookup, finite/slew/rail checks and output volts/4.

## Selected changes and discarded experiments

- **Resampling.** Mirror 49 input and 193 output history slots so hot reads never wrap. Four independent ordered interpolation sums share the same 48 reads; phase zero alone consumes the last coefficient. The circuit still ticks in order and decimates after phase zero. At preparation, compare all 96 opposing tap pairs. When equal, decimation sums the two samples against the identical coefficient with 96 pair products plus the center, then accumulates in binary64. If they differ, all 193 stored products are evaluated. Pairing changes product rounding, and the measured null below gates it. The complete 4× filter and its 48-frame transport remain. Reset/containment clears both mirrored copies.
- **Circuit invariants.** Three series branch histories originally take the form `2*(u-R*G*(u-z))-z`. Prepare the two equivalent coefficients for `2*(1-R*G)*u+(2*R*G-1)*z`. Apply this to coupling, gate, and output. Keep all four histories, input to the loaded diode port, tone recurrence, and passive output current. Physical relations are unchanged. The gate voltage also uses its prepared branch ratio. Retain binary64 throughout this core; the small clip-only instruction savings below are secondary.
- **Floating-point boundaries.** The first contiguous interpolator let GCC vectorize rounded products under x86 FMA. It changed near-stopband behavior and the stage comparison. Explicit ordered scalar FMA on hardware-FMA builds restored the reference arithmetic there. A fixed-order hand-fused preamp still moved the raw linear demand by 30.5 µV at 44.1 and 96 kHz, over the added 10 µV node screen, even though the final audio stayed close. The shipping variant keeps the binary64 reference preamp. The unbounded-inlining version of grouped interpolation/tick overflowed 128 KiB by 1,348 B. Keeping the interpolation and tick helpers out of line recovered the fit without linker changes.
- **Historical float trial.** The actual PR81 FP32 clipping code, tested separately at 4×193 against main, crossed the peak gate in 4 of 18 DI/stress cases, worst 1.480e−5 normalized. Relative RMS stayed within the gate (worst −84.11 dB). The precision change stays out of the kit. Neither reduced taps nor 2× was advanced as a fidelity candidate. [FP32 receipt](fp32-analysis.csv)

The selected candidate is healthy-only. The frozen versions remain available for positive diode open, the Ruetz 47 Ω/2.2 µF leg opened, and the 100 pF→100 nF feedback-part experiment. Those faults affect table preparation, linear feedback, or both. The physical companion equations can carry these changes without a new algorithm, but each would need its own prepared configurations and full regression screen before the optimized path accepted it.

## Validation

| Check | Result |
|---|---|
| Release plain and hardware FMA | 120 cases and 5,824,800 samples each, 0 failures. Peak normalized error 1.491e−8, worst relative RMS −145.92 dB across both builds. |
| Full raw take03 at all three Distortion settings | 2.88 million samples per build, worst relative RMS −147.74 dB, max normalized error 1.491e−8. Hosted WAV clips use its first six seconds. |
| Internal observables and guarded paths | Linear/preamp demand and bounded op-amp outputs identical as reported float nodes, max other node delta 2.981e−8 V. Zero reset or clip count, 57,648 contained test inputs, zero final-phase rail classification and step-activity differences, identical profiled/unprofiled host outputs. Candidate records all internal rail/slew events; the frozen public nodes expose only the last phase. |
| Coherent harmonic/IM and hot alias checks | 7.295 and 23.033 kHz FFTs. Largest complex delta at any screened FFT bin ≤−99.01 dBc relative to the reference fundamental, even for the sharply attenuated upper tone. The receipt gives both models' nonharmonic power. Hot, quiet, invalid inputs, three other rates and stopped reset replay passed. |
| Linked ARM instruction replay | Nine same-image 4×193 comparisons; maximum normalized peak delta 7.451e-09, worst relative RMS -146.59 dB. Actual machine instructions and memory access counts below. |
| Audio artifacts | Raw/matched same take with 0.6461841846 model V per normalized source unit, no alignment or EQ. Six WAV pairs differ by 0–12 PCM samples per pair, at most one PCM16 count. Original CC BY 4.0 notice and changes included. |

### Cost evidence

| Standalone linked instructions / 48 frames, mid Distortion 0.2 V | Frozen | Recovered |
|---|---:|---:|
| Entire processor | 328,051 | 142,448.5 |
| Resampling/outer function plus interpolation helper | 268,017 | 79,346 |
| Preamp/rail/slew/guard symbol | 34,881 | 38,141.5 |
| Coupled clip/Filter/output symbol | 25,153 | 24,961 |
| Stack traffic, read+write bytes | 31,488 | 26,880 |

The generic ARM32 Thumb/VFP ISA emulator executed the actual same-image symbols, including target preparation before warmup. It counts instructions and data accesses. It has no Cortex-M7 timing model, flash/cache waits, interrupts, DWT, DMA or callback wrapper. This shows **56.6% fewer standalone processor instructions** at midpoint. It also localizes the major savings to the FIR; the extra guard and diagnostic bookkeeping increase the preamp-region count. The original 193 circular interpolation products include dependent index/branch work. The grouped linked loop at 0x0800258a uses twelve instructions for four hardware single-precision FMAs, one shared sample load, and four coefficient loads. The decimator removes 96 product/conversion/add sequences in the equal-pair path. The remaining binary64 preamp, coupled clip arithmetic and paired downsampling are concrete subjects for the board profile. [Trace](arm-trace.csv)

On the x86 host, same-process seven-run medians for the six-second DI were 1.60–1.86× faster across three presets. Host throughput does not map to board utilization. The 20% preferred, 10% ideal and exceptional 33% whole-chain-dependent goals remain unverified. [Host timing](host-timing.csv)

The official BOOT_NONE image rebuilt to **124,252 B** (6,820 B margin), SHA-256 `bb2ea1a64520846771b57bbba1f9c78745b7db014a541b1990aae87a519620f9`. Flash starts at 0x08000000. AXI statics 66,624 B, backup 12 B, D2 DMA 16,384 B, no DTCM statics and 128 KiB DTCM address span. Three prepared instances occupy 38,352 B total. Direct compiler static frames include 64 B for the normal callback and 11,112 B for stopped startup null, excluding callees and interrupt nesting. Newlib issues the same bare-metal stub and RWX segment warnings as prior kits. Six software runner checks passed. Hardware boot, measured deadline/timing, physical stack high-water, live sound, and whole-chain budget remain pending.

The package runs the expensive reference **only in stopped foreground startup**, comparing 18,432 synthetic samples. Captures include 9×3000 uninstrumented cases plus 9×3000 attribution cases, with one in 32 callbacks clocked for the four sections. The bench reports empty DWT pairs, instrumented residual and actual uninstrumented totals separately. In case of a failed startup comparison the RAT stays held and bypass is available. Any audio overrun or numerical fault latches mute. The exact PR106 application, flash backup before write, byte readback, native nonce identity and clock guard are inherited from the verified transport. A physical run with the user playing and the new log is the next measurement.

## Reproduce

From a clean checkout of this PR. Set `LIBDAISY` and `ARM_BIN` to the pinned SDK/archive and xPack GCC 14.2.1-1.1 in `build.json`, `B` to a new build path, `DI` to the 20 s Guitar-TECHS take03 (SHA-256 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`). Obtain the exact PR98 transport `live.cpp` from `6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a:parable-starter/tools/soundforge/sf-rec004/live.cpp` as `TRANSPORT` and the original PR106 ZIP as `PR106_ZIP`. Both are verified by hash.

```sh
S=parable-starter
L=$S/tools/soundforge/sf-rec009
python3 "$L/build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" --source "$S" \
  --transport "$TRANSPORT" --out "$B" --pair
F="-DRAT_FIXTURES=\"$PWD/$S/tests/fixtures/rat\""
c++ -std=c++17 -O3 -DNDEBUG -I "$S/include" -I "$S/src" -I "$S/tools" "$F" \
  "$S/tests/test_rat.cpp" "$S/src/parable_rat.cpp" -o "$B/reference-test"
"$B/reference-test"
for fp in '' -mfma; do
  c++ -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Werror $fp -DRAT_RECOVERY_PAIR \
    -I "$B" -I "$S/tools" "$F" "$L/screen.cpp" "$B/parable_rat.cpp" -o "$B/screen"
  "$B/screen" "$DI"
done
for test in audition timing; do
  c++ -std=c++17 -O3 -DNDEBUG -DRAT_RECOVERY_PAIR -I "$B" -I "$S/tools" \
    "$L/$test.cpp" "$B/parable_rat.cpp" -o "$B/$test"
done
"$B/audition" "$DI" "$B/audio" > "$B/renders.csv"
"$B/timing" "$DI"
python3 "$L/audio_package.py" --audio "$B/audio" --source "$S" \
  --receipt "$B/renders.csv" --zip "$B/listening.zip"
python3 "$L/package.py" --build "$B" --prior "$PR106_ZIP" --source "$S" --zip "$B/bench.zip"
unzip -q "$B/bench.zip" -d "$B/kit"
PYTHONPATH="$B/kit/RAT-Seed3-Recovery-v1" python3 "$L/test_runner.py"
"$ARM_BIN/arm-none-eabi-objdump" -Cd "$B/build/rat_recovery.elf" > "$B/rat.arm.txt"
"$ARM_BIN/arm-none-eabi-size" -Ax "$B/build/rat_recovery.elf"
cat "$B"/build/*.su
```

For the optional ARM ISA audit, install unicorn 2.1.4 and pyelftools 0.33 off the target. Compile `arm_circuit.cpp` with both host and pinned ARM headers (the source asserts the ABI size and object layout), run the host binary to write its default configuration bytes, and supply those bytes with `"$B/build/rat_recovery.elf"` to `arm_trace.py`. The historical FP32 comparison uses `probe_fp32.py` with PR81's pinned source/header at `11404fd192921d4e3a93c944856eacc888bb4b09` and main's `rat_circuit_math.h`. Compile `fp32.cpp`, the isolated historical CPP, and `$B/parable_rat.cpp` with the screen's include paths plus the historical output path and `-DPARABLE_RAT_BENCH_FLOATCLIP`. The main build links neither the historical variant nor the optional emulator.

`recovered.h/.inc` contain the native model, `stage.py` preserves archived source, `bench.py/build.py/package.py` handle the isolated firmware, and CSVs record measured outputs. No production DSP, patch system, correspondence, other effects, or prior PR files changed.
