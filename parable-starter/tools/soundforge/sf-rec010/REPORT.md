# SF-REC-010 — Consolidated RAT reduction

[Issue #109](https://github.com/amstarhd-dev/parable/issues/109) · [Frozen gates](PLAN.md) · [Bench instructions](BENCH.md)

[Single-flash Intel High Sierra kit](rat-seed3-compare-v1-e0cf078f.zip?raw=1) · ZIP SHA-256 `1f083e755fcf602d2826ea8bff09af5e2b57cea15b4d5b6a9754b6c1b8801cfb`.

Exact optimization oracle: [PR #108](https://github.com/amstarhd-dev/parable/pull/108) at `abb4204ef2dfcbf789431631f62d5ba09274e6ce`. The archived image rebuilt to `bb2ea1a64520846771b57bbba1f9c78745b7db014a541b1990aae87a519620f9`. Original LabRAT at `767a3c402b972fc20df8aea0729adf794f4b7a38` remains the second oracle. The founder reported the PR108 listening pairs indistinguishable. The observed Seed3 numbers and acceptance apply to PR108. The new variant awaits its own physical capture and live A/B. [Founder receipt](https://github.com/amstarhd-dev/parable/issues/109)

## The old residual

At 480 MHz, 48 kHz and 48 frames, PR108 measured 222,827 peak cycles in the nine uninstrumented diagnostic cases, 222,376 midpoint mean, and 223,116 live peak. The startup null was 7 ppb peak with RMS rounded to 0 ppm and zero mismatches out of 18,432. The reported 54,000 diagnostic and 23,000 live blocks had zero deadline hits, nonfinite samples, resets or clamps. Index 13 recorded 94 sampled callbacks with 45,120 pairs (480 pairs per sampled callback) and section means up 48, preamp 49,054, clip 66,515, down 39,254, other 73,924. These rounded fields add to 228,795. The separately reported mean of an empty 32-pair probe was 32 cycles. The raw ZIP was unavailable here, so the original timing values are cited from #109. [Original physical values](https://github.com/amstarhd-dev/parable/issues/109)

The compiler moved a pure DSP call outside the intended timing window. The archived profiled path calls `interpolate` at **0x0800571a**, then reads DWT at **0x0800571e** and **0x08005722**. Its volatile reads preserve their order relative to each other, and the optimizer hoists the pure calculation ahead of both. One measured read gap per frame gives the observed 48. The expensive interpolation executes inside the full callback and is charged to the residual. The residual also includes history writes, phase sequencing, output guards, block statistics, instrumentation overhead and the empty-pair calibration. Timer floors and overhead make it inappropriate to infer interpolation cycles by subtracting a constant or to equate the entire residual with removable work.

The new profiler places a compiler memory barrier after the first read and makes the calculated value a required operand before the second. The corrected PR108 ELF reads DWT at **0x08005e1c**, then calls `interpolate` at **0x08005e38**, stores its result, and only then reads the clock. The optimized profile does the same. No barriers enter the uninstrumented processing path. The host checks the sampled block total against the four measured sections and residual, allowing up to four cycles of integer flooring. An over-accounted block is flagged. No empty-pair overhead gets subtracted.

The optional linked clock test feeds instruction counts to the DWT register in an ISA emulator and checks each profile's output bit for bit against its own uninstrumented path. It proves the corrected windows actually enclose the work. Its values are **instruction-clock ticks**, with no physical time interpretation. [Clock audit](profile-audit.csv)

| Same 48-frame linked probe | Up | Preamp | Clip | Down | Residual | Total |
|---|---:|---:|---:|---:|---:|---:|
| Published PR108 profiling | 48 | 23,424 | 25,550 | 42,000 | 57,020 | 148,042 |
| Corrected PR108 profiling | 29,184 | 24,192 | 26,126 | 42,144 | 28,172 | 149,818 |
| Corrected optimized profiling | 29,184 | 15,168 | 22,656 | 30,960 | 27,884 | 125,852 |

A physical run now supplies the missing attribution and tests whether the new uninstrumented peak falls by the required 64,716 cycles to reach 158,400. The preferred 96,000 still needs 127,116 cycles from the earlier live peak. Whole-chain admission remains a separate measurement.

## Selected arithmetic

1. **Loaded clipping network.** Precompute the input and load factors for the same reduced diode-port voltage, the two factors in the tone history, and the passive jack factor. Keep diode table interpolation in binary64. The signed coordinate `clamp(x,-16,16)*64+1024` indexes the same knots and endpoints with simpler addressing. The three series capacitor updates use `z += terminal*(u-z)`, which follows from `terminal+history=1`. The voltage differences are already needed by the port, the gate and the jack. Tone retains its fourth recurrence. This removes repeated arithmetic without changing the coupled port, 2,049 table samples, slow histories or raw volts/4 law. The prepared ratio operations and the timing-critical callback call graph carry no divide or nonlinear solve.
2. **Ordered direct form.** Preserve all prepared binary64 coefficients, the same direct-form feedback law, and accumulation order. For the nominal two- and four-order sections update only delays read by the next tick as they are loaded. The lower-order gain corner falls back to the existing filter. The rejected REC009 fixed-order trial contracted scalar FP64 operations where the frozen x86 FMA build had vectorized multiply products followed by separate additions. Here the x86 FMA specialization keeps that rounding boundary using a local contraction setting, while the M7 retains its hardware FMA in the ordered recurrence. The raw internal node screen remains active.
3. **Output resampling.** The grouped/mirrored 49/193 architecture, the four interpolation dot products and their phase ordering remain unchanged. The existing symmetry check and 193-term asymmetry fallback remain. In the symmetric path the 96 ordered pair products are distributed over four independent FP32 accumulators and reduced in FP64 with the original center term. This avoids almost all per-product FP64 conversions on the safe side of the circuit, after feedback. It preserves all stored FIR coefficients and the 48-frame transport. The FFT and null results measure the rounding change.

The prior PR81 all-FP32 clip at 4×193 failed four REC009 probes. Repeating that state precision change would reduce the guard margin, so it was not shipped. Binary64 preamp also remains warranted. The 32 prepared gain/rate combinations have a largest pole modulus of 0.999409. Binary32 coefficient rounding kept poles inside the unit circle for these samples, but the denominator is sensitive near DC (cancellation ratio up to 1.75e7, rounded DC denominator error up to 16.7%). Stability alone would miss that transfer error. Factored sections could change those conditioning properties but would require a separate gain, phase and edge replay. [Preamp audit](preamp-audit.csv)

The isolated clip candidate and the clip-plus-ordered version cleared the FMA screen (max delta 1.819e−12). The output-only precision addition was also screened separately. The combined baseline-vs-candidate data below justify carrying all three changes. 4× and the FIR response remain in the comparison. The three named LabRAT fault configurations remain in the frozen host model. The healthy optimized path keeps their physical ingredients and has no additional fault support in this increment.

## Equivalence and cost

Each Release replay ran all 120 cases (5,824,800 samples), including full raw take03 at three gains, coherent harmonic/phase and alias probes, hot, invalid, quiet, other rates, controls and stopped reset replay. Release PR108 and original LabRAT tests passed; the original test counted 5,669,023 checks with zero allocation and the same SPICE residuals (0.495 mV RMS and 0.903 mV peak). The modes in the emulated clock check match their respective uninstrumented output. All four host replays passed all criteria.

| Largest discrepancy across plain and FMA | Approved PR108 | Original LabRAT |
|---|---:|---:|
| Normalized peak | 1.491e−8 | 1.491e−8 |
| Worst relative RMS | −148.22 dB | −145.37 dB |
| Worst full take03 relative RMS | −150.56 dB | −147.24 dB |
| Largest FFT bin delta | −100.39 dBc | −97.82 dBc |
| Raw preamp and bounded op-amp float nodes | Zero | Zero |

There were zero safety, rail-count, and slew-count discrepancies across the PR108 replays. Rail/slew counts are per outer frame and include all four internal phases. The frozen main model exposes only last-phase node observables. The maximum-other-node residual across the two references was 2.981e−8 V. These differences are far below a PCM16 step. The kit provides live A/B and the raw null receipts.

Midpoint comparison at .35 Distortion/0.2 V in the same linked ARM ELF:

| Standalone instructions or bytes per 48 frames | PR108 | Optimized |
|---|---:|---:|
| Entire processor instructions | 142,448.5 | 118,447.5 |
| Resampler/outer path instructions | 79,346 | 68,210 |
| Preamp, guard and rail/slew region instructions | 38,141.5 | 28,733.5 |
| Coupled Clip/Filter/output instructions | 24,961 | 21,504 |
| AXI reads and writes (bytes) | 246,816 | 212,256 |
| Stack reads and writes (bytes) | 26,880 | 29,952 |

The probe executes **16.8% fewer instructions** and captures about 14% less AXI traffic. Physical cycle savings remain open. The stack traffic increase is real in the trace and a reason to measure physical speed. M7 single/double lanes, load dependency stalls, cached execution, timing guards, DMA and interrupts cannot be derived from the ISA model. Both ARM prepare paths, nine same-image cases and an output null executed with the linked Thumb code. Maximum trace peak delta 7.451e−9 and worst RMS −147.81 dB. The recorded physical reference peak remains 223,116. [Instruction trace](arm-trace.csv)

The final BOOT_NONE BIN is **128,084 B** with **2,988 B** flash margin. It reproduced exactly, SHA-256 `c1c6cd42601dc29c96b95167ffd9c30a1f980c4537e640876b7ec4a93af72112`. Internal flash base is 0x08000000. AXI statics are 66,760 B, D2 DMA 16,384 B, backup statics 12 B. The MSP begins at 0x20020000, with 128 KiB DTCM address span and zero statics. Static direct stack frames are 64 B for either uninstrumented callback, 104 B for either profiled callback and 12,912 B for the stopped null. These frames exclude callees and interrupt nesting; physical stack high-water is pending. The standard SDK syscall stub/RWX warnings are inherited. [Build receipt](build.json)

The exact PR108 flash backup and byte-readback path, known device guard, native nonce and 480 MHz setup are preserved from the earlier Intel Mac runner. Four package/schedule tests and two reused transport mocks passed. The package compares 9×3000 cases per path, plus separate same-signal profile groups. The expensive original main circuit is host-only in this increment. Startup runs a stopped 18,432-sample comparison of PR108 and candidate before allowing the second. If it fails, PR108 and its corrected attribution still run. Live selection is b/o with the same fixed Distortion choices, and q/Q exits the monitor. Actual Seed3 boot, target null, callback peak, clock-section values and live A/B remain pending.

## Reproduce

From the branch, set `LIBDAISY`, `ARM_BIN`, and a fresh path `B`. Use the pinned PR98 `live.cpp` and verified PR108 kit as in the [PR108 reproduction instructions](../sf-rec009/REPORT.md). `DI` is the pinned licensed take03 of PR108, SHA-256 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`.

```sh
S=parable-starter
P=$S/tools/soundforge/sf-rec009
L=$S/tools/soundforge/sf-rec010
python3 "$L/build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" --source "$S" \
  --transport "$TRANSPORT" --prior "$P" --out "$B" --ordered --mixed
python3 "$L/screen.py" "$P/screen.cpp" "$B/screen.cpp"
for fp in '' -mfma; do
  for oracle in '' -DRAT_REC010_APPROVED; do
    c++ -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Werror $fp $oracle \
      -DRAT_RECOVERY_PAIR -DRAT_REC010_ORDERED -DRAT_REC010_MIXED \
      -I "$B" -I "$S/tools" "-DRAT_FIXTURES=\"$PWD/$S/tests/fixtures/rat\"" \
      "$B/screen.cpp" "$B/parable_rat.cpp" -o "$B/screen"
    "$B/screen" "$DI"
  done
done
c++ -O3 -std=c++17 -I "$S/include" -I "$S/src" \
  "$L/preamp_audit.cpp" "$S/src/parable_rat.cpp" -o "$B/preamp-audit"
"$B/preamp-audit" | python3 "$L/preamp_audit.py"  # NumPy 2.3.5
python3 "$L/trace.py" "$P/arm_trace.py" "$B/build/rat_comp.elf"
python3 "$L/profile_audit.py" "$P/arm_trace.py" "$B-pr108/build/rat_recovery.elf" \
  "$B/build/rat_comp.elf"
"$ARM_BIN/arm-none-eabi-objdump" -Cd "$B/build/rat_comp.elf"
"$ARM_BIN/arm-none-eabi-size" -Ax "$B/build/rat_comp.elf"
cat "$B"/build/*.su
python3 "$L/package.py" --build "$B" --prior "$PR108_ZIP" --zip "$B/kit.zip"
unzip -q "$B/kit.zip" -d "$B/kit"
PYTHONPATH="$B/kit/RAT-Seed3-Compare-v1" python3 "$L/test_runner.py"
```

The optional ISA commands use Unicorn 2.1.4 and pyelftools 0.33 as audit tools only. The two earlier flash transport tests are PR98's `test_allowlist` and `test_write_then_readback_and_wrong_board_stops`, with the import and BIN name adapted to this package. Source and compiler pins are those of the PR108 build. The Release pre-existing SPICE/controls command remains as recorded in that report. Optional flags expose the isolated arithmetic trials for review. They are distinct builds and the archived kit uses both flags.

`stage.py`, `tuned.inc`, and `screen.py` hold the isolated recovery changes and reference replay. `bench.py`, `build.py`, `package.py` and `test_runner.py` provide the bench closure. The two older documents get the new physical receipt and transferable lesson. Production DSP, patches and other effects stay within their existing scope. The next measurement is one Seed3 flash and its four captured groups.
