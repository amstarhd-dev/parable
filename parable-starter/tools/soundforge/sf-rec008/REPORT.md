# SF-REC-008 — Klon state update and nonlinear port audit

[Issue #105](https://github.com/amstarhd-dev/parable/issues/105) · [Bench instructions](README.md) · [Frozen gates](PLAN.md) · [ARM audit](ARM_AUDIT.md)

Stacked on exact [PR #104](https://github.com/amstarhd-dev/parable/pull/104) `b188236104a7ca8a836bbe82de59e6a09bcaae3c`. The inherited structured circuit is [PR #102](https://github.com/amstarhd-dev/parable/pull/102) `482587b405bb4c2048af4c8b05f65d62327c7240`. The approved gray-box reference is [PR #96](https://github.com/amstarhd-dev/parable/pull/96) `180100096222521a3777e2f3bec85889c6c7d889`.

[Single-flash Intel High Sierra ZIP](klon-seed3-circuit-v1-3d828d0f.zip?raw=1). SHA-256 `4b8e76de366822889171a4a068dda71a41e04d4c5f45f921dd1fd5d156c7737d`.

## Physical baseline

The founder's #105 receipt reports 182,364 peak structured cycles and 158,452 peak with the FIR optimization (33.0108% at 480 MHz, 48 kHz, 48 frames). Midpoint mean fell from 175,286 to 150,922. The PR104 startup null was zero over 18,432 samples, with matched rail counts. All 108,000 diagnostic blocks had zero deadline hits, nonfinite values, resets or clamps. The archived live selection was the structured path, so the FIR live A/B remains outstanding. The enhanced FIR peak was 52 cycles above the exceptional 158,400 threshold and 62,452 above the preferred 96,000. See the reported receipt in [issue #105](https://github.com/amstarhd-dev/parable/issues/105).

The midpoint attribution means reported there were:

| Path | State | Interpolate | Decimate | Diode | Rail | Other |
|---|---:|---:|---:|---:|---:|---:|
| Structured | 72,730 | 33,747 | 28,467 | 20,134 | 12,101 | 19,724 |
| Optimized FIR | 73,594 | 14,169 | 14,785 | 20,378 | 12,104 | 18,616 |

Those values describe instrumented sections. The raw attribution archive was unavailable in the accessible issue and PR comments, so this report attributes them to #105. Pair reads, instrumentation, section-dependent overhead and residual work prevent using their sum as a prediction of uninstrumented peaks. The state update was the largest measured section and the natural next target.

## Port findings

The exact baseline rebuild reproduced the PR104 BIN SHA-256. In its linked M7 code, the normal Clip and Drive each sum 19 ordered terms with one float coefficient and one state load per loop iteration. The Drive starts with the same 17 history/input operands, then includes the diode current computed from the Clip lookup. The normal Clip ends with two zero source slots, and the Drive ends with the zero rail slot. A rail event reevaluates the rail-mode Clip row with the signed rail voltage and a zero diode slot; this row and its lookup execute only on rail. The actual lookup uses `vsqrt.f32`; the current uses one `vdiv.f32`, once per internal tick. The denominator is prepared and invariant until a control is re-prepared. Multiplication by a prepared reciprocal changes how that quotient rounds and would remove only one division per tick. The experiment retained that divide, the prepared table, interpolation, and comparisons.

Across 175 control tuples, exact-zero coefficient counts were 1–4 in normal Clip, 1–4 in normal Drive, and 2–14 in rail Clip. Zeroes at a sampled control tuple do not establish structural zeros for all tuples. Normal Clip and Drive share zero identical nonzero products across those tuples, although they read the same input/history operands. Normal and rail Clip share between zero and 11 identical nonzero terms, found only at the Gain endpoints in the sampled grid. Reusing them between modes requires retaining products across lookup and threshold evaluation or interleaving a seldom-used rail row, and a subtotal would change the accumulation order. No per-coefficient pruning, reciprocal approximation or precomputed nonlinear decision was used. [Port terms](port-terms.csv)

The earlier fully factored port was replayed with each substitution isolated. On the 25 mV, 1 kHz, Gain 0 fixture, factoring Clip alone produced the same output residual as factoring both the port and rail decision. Factoring only the Drive decision produced a zero residual. No rail branch fired, and the largest ordered Drive voltage was about 1.2e−18 V. The same histories yielded open-Clip differences of up to 3.40e−8 V and consequent lookup differences up to 2.64e−8 V. The continuous nonlinear path and feedback accumulate those differences, even with the rail inactive. The audio residual reached 1.17e−6 peak and **−79.01 dB** relative RMS on the FMA replay, and −79.58 dB on the plain replay. This reproduces a miss with the PR104 FIR and the current isolated probe. The historical PR102 experiment reported −75.60/−75.44 dB against its then-reference. The frozen −80 dB gate holds the factorized port out. [Plain replay](factored-plain.csv) · [FMA replay](factored-fma.csv)

## Selected implementation

The accepted change keeps every ordered Clip/Drive dot and the conditional rail lookup. The linear pre-solve skips the two approximate open-Clip values that the ordered path discards. The back half directly computes each history from the same node values and the same trapezoid recurrence, eliminating materialized terminal and next-state arrays and the final history copy. Each new value is checked against the original finite state guard before writing. All old node values are computed before the first write, and then each recurrence reads only its own old history. The callback exclusively owns these states. If any guard fails, the existing recovery clears all histories, including any earlier writes from that step. Sixteen histories remain in the same coordinates and both amplifier modes use them.

An initial fused prototype missed the FMA peak gate at Gain .5, Treble/Level 1 in the 2 V stress case (1.020e−5). A same-history comparison isolated the difference to history 6, the feedback capacitor. All six retained open nodes, the other fifteen history updates and the immediate jack matched at the 2,500 snapshots. The fused x86 code rounded the `feedbackDm*dm` term first and fused `feedbackZ*z6`. The frozen solve rounded `feedbackZ*z6` first and fused `feedbackDm*dm`. The following `feedback - dm` and recurrence therefore received a different rounded value. An explicit binary32 materialization at exactly the original feedback node restored the original instruction arithmetic on the tested builds. It costs one materialized scalar and avoids an otherwise changed state trajectory. The same-history replay then matched all sixteen states. No test case or tolerance changed.

A second prototype also interleaved the two normal dots over the common 17 state inputs and added the final diode/rail terms in their original per-row order. After the feedback fix it cleared the tolerances, but x86 FMA generated a nonzero residual (7.831e−6 peak; −90.60 dB relative RMS against PR104) and three rail-boundary tick differences. In the sampled M7 trace it used 5,760 fewer instructions than the selected candidate at midpoint, but incurred 26,112 more stack bytes of reads plus writes and saved only 8,832 bytes in AXI reads plus writes. The extra register pressure and loss of a zero host residual made this a weaker final bench choice. Both the full factorization and shared-load variant are excluded from the shipped image. The source records the frozen stage transformation and the diagnostic replay.

## Verification

| Comparison, 122 cases and 10,109,196 samples each | Maximum normalized error | Worst relative RMS | Rail-count differences by outer frame |
|---|---:|---:|---:|
| PR104 plain | 0 | Zero residual | 0 |
| PR104 hardware FMA | 0 | Zero residual | 0 |
| PR96 plain | 5.760e−6 | −84.26 dB | 10 |
| PR96 hardware FMA | 5.164e−6 | −84.85 dB | 5 |

An ASan/UBSan replay against PR104 also passed all 122 cases. All four Release host replays passed with equal containment, clamp and reset counts, including raw take03 at the three Gains, quiet tails, rail boundary sweeps, hot and invalid-input cases, intermediate controls, and stopped reset/replay. The profiled and unprofiled candidate were bitwise identical in this lab. On the full DI the worst approved-reference residual was 2.809e−6 peak and −99.74 dB relative RMS, with identical rail counts. The hot 7.3 kHz alias probe matched the PR104 oracle at all six tested bins and was within −126 dBc complex error from PR96. The resampler source is inherited, and its isolated screen repeated 3.15 million exact observations with the impulse peak at frame 32. The target configuration stays at 2× with the same 65 floats, phase order, latency, ADC scale and output scaling. [Plain host receipt](plain-approved.csv) · [FMA host receipt](fma-approved.csv) · [Alias receipt](alias-fma.csv)

At the midpoint, actual linked M7 instructions executed in the two standalone processor paths fell from **130,125 to 93,357 per 48-frame block** in the emulator (−28.3%). Stack read/write traffic fell from **55,008 to 26,880 bytes** (−51.1%); AXI read/write traffic fell from 141,600 to 135,456 bytes. All nine emulated cases had zero output residual. These figures count execution and data accesses under representative excitation. They carry no physical cache, dual issue, pipeline, wait-state, interrupts, DMA or callback-wrapper timing. The measured Seed3 comparison is still needed to judge the 120,000 and 96,000 goals. [Instruction and memory receipt](arm-trace.csv)

The reproduced BOOT_NONE image is **125,960 B** at 0x08000000 (5,112 B margin), with 54,480 B AXI, 16 KiB D2, 12 B backup and no DTCM statics. Both uninstrumented and profiled A/B paths fit. The runtime preserves the startup numeric guard, original clock/DWT methodology and matched nine × 3,000 muted cases per group. The Mac ZIP reuses the exact hash-verified PR104 transport and helper modules, with its installed application now on the exact digest/length allowlist. Five package/protocol checks and two reused simulated transport tests passed. The ARM link emitted the same SDK syscall stubs and RWX segment warnings as the baseline. Target startup, actual cycles, physical stack high-water and live A/B remain pending.

The next smallest measurement is the single-flash bench comparison. If the actual uninstrumented cases miss the intended budget, accept the measured headroom as the end of this exact-optimization pass and bring the physical numbers to the planned musical/engineering reassessment. Whole-chain admission still requires a chain test.

## Reproduce

`stage.py` and `tick.inc` define the candidate using the frozen electrical formulas. `build.py` reconstructs the pinned PR104 build first and checks its BIN before staging the A/B. `screen.py`, `port_probe.py`, `port_screen.cpp` and `step_probe.cpp` generate the comparison and numerical attribution. `arm_trace.py` and `arm_inputs.cpp` replay the linked-ARM audit. `package.py`, `test_comparison.py` and the bench README cover the launcher and package. All files are under the SF-REC-008 lab.

From the stacked checkout, set `LIBDAISY`, `ARM_BIN`, a fresh `B`, and `DI` to the pinned licensed take03 file (SHA-256 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`). Use xPack ARM GCC 14.2.1-1.1 and the SDK in `build.json`. Host receipts are GCC 14.2.0.

```sh
S=parable-starter/tools/soundforge
T=parable-starter/tools
L=$S/sf-rec008
python3 "$L/build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" --lab "$S" --out "$B"
P="$B-pr104"
python3 "$S/sf-rec007/screen_source.py" "$S/sf-rec006/screen.cpp" "$P/screen.cpp"
python3 "$L/screen.py" "$P/screen.cpp" "$B/screen.cpp"
sed -e 's/structured.processStructured(x,network)/structured.processFir(x,network,baseFir)/' \
    -e 's/KlonFir fir;/KlonFir fir, baseFir;/' -e 's/candidate.processFir(/candidate.processCircuit(/' \
    "$S/sf-rec007/alias_screen.cpp" > "$B/alias.cpp"
python3 "$L/port_probe.py" "$P" "$B/port"
for flags in '' -mfma; do
  for test in screen alias; do
    c++ -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror $flags -I "$B" -I "$S" -I "$T" \
      "$B/$test.cpp" "$B/klon_graybox.cpp" "$B/variants.cpp" "$B/structured.cpp" \
      "$B/structure.cpp" -o "$B/$test"
  done
  "$B/screen" "$DI" structured
  "$B/screen" "$DI" approved
  "$B/alias"
  c++ -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror $flags -I "$B/port" -I "$T" \
    "$L/port_screen.cpp" "$B/port/klon_graybox.cpp" "$B/port/structured.cpp" "$B/port/structure.cpp" \
    -o "$B/port-test"
  "$B/port-test"
done
c++ -O1 -g -DNDEBUG -std=c++17 -fsanitize=address,undefined -fno-omit-frame-pointer \
  -I "$B" -I "$S" -I "$T" "$B/screen.cpp" "$B/klon_graybox.cpp" "$B/variants.cpp" \
  "$B/structured.cpp" "$B/structure.cpp" -o "$B/screen-san"
"$B/screen-san" "$DI" structured
c++ -O3 -std=c++17 -Wall -Wextra -Werror -I "$B" -I "$T" "$S/sf-rec007/fir_screen.cpp" \
  "$B/klon_graybox.cpp" -o "$B/fir-screen"
"$B/fir-screen"
python3 "$L/package.py" --build "$B" --pr104 "$S/sf-rec007/klon-seed3-fir-v1-5e3fec1f.zip" --zip "$B/kit.zip"
unzip -q "$B/kit.zip" -d "$B/kit"
KIT="$B/kit/Klon-Seed3-Circuit-v1"
PYTHONPATH="$KIT" python3 "$L/test_comparison.py"
sed 's/klon_live.bin/klon_circuit.bin/g' "$S/sf-rec004/test_runner.py" > "$B/transport_test.py"
(cd "$B" && PYTHONPATH="$KIT" python3 -m unittest \
  transport_test.RunnerTest.test_allowlist \
  transport_test.RunnerTest.test_write_then_readback_and_wrong_board_stops)
```

The baseline host verification replayed `$P/screen.cpp` with the matching PR104 translation units, `-mfma`, and `"$DI" approved`. For the isolated feedback diagnostic use the four-source `step_probe.cpp` command in the ARM audit. A clean repeat ARM build reproduced the packaged BIN byte for byte.
