# SF-REC-007 — Klon FIR resampling

One comparative bench image, stacked on [PR #102](https://github.com/amstarhd-dev/parable/pull/102) at `482587b405bb4c2048af4c8b05f65d62327c7240`. The approved original is [PR #96](https://github.com/amstarhd-dev/parable/pull/96) at `180100096222521a3777e2f3bec85889c6c7d889`. The change is confined to the Soundforge bench for [issue #103](https://github.com/amstarhd-dev/parable/issues/103).

[Download the Intel High Sierra bench ZIP](klon-seed3-fir-v1-5e3fec1f.zip?raw=1) · [Bench instructions](README.md)

ZIP SHA-256 `ea44b22cd56070b15d2c6a2110929a7349a516c14bcf80ab56ae446083c5315d`.

## Physical starting point

The issue records PR #102 at 480 MHz, 48 kHz, 48 frames: 277,289 cycles ordered peak, 181,756 structured peak (37.87%), 871 ppb startup peak null, 4 ppm relative RMS, matched startup rail counts and zero faults over 108,000 callbacks. At Gain .5 / 0.2 V, structured attribution row 31 averaged 33,984 up + 28,324 down = **62,308 FIR cycles** over 94 sampled blocks. Map, diode, rail and residual were 71,551, 20,284, 12,480 and 19,704. The ordered row 22 used 33,867 up, 25,395 down, 168,944 map, 22,379 diode, 13,250 rail and 16,388 residual. The two rows have different total pair counts (58,656 and 40,608), and the mean empty 32-pair check was 32 cycles. Those instrumented section means include profiling overhead and cannot be subtracted from uninstrumented peaks to predict a result. Even the illustrative subtraction of all 62,308 cycles from the previous 181,756 leaves 119,448, above the preferred 96,000. This increment gathers the data needed to judge the 15–20k FIR section target and the 158,400 callback threshold.

## Chosen implementation

The reference writes one history copy and uses modulo on every read. The candidate duplicates each write in a 2N array. All N ages, from the newest input to the oldest, are then available in one ascending span even when the head wraps. Three head updates per output frame use one conditional wrap each. The same tap array prepared by PR #96 is read through three fixed ordered dots, using 33 even coefficients, 32 odd, and all 65 for decimation. The first circuit tick follows even interpolation, then the output is read, then the odd tick runs and is retained for the next frame. This preserves the original decimation phase and 32-frame transport. The same sixteen histories, structured tick and both amplifier modes serve both paths. The candidate clears paired history storage on the existing nonfinite-output recovery path. Bench mode and Gain switches clear FIR and circuit history with audio stopped.

The linked Cortex-M7 binary uses one FP32 accumulator per dot. GCC's ordered four-term loop reduces addressing and branch work while retaining the 130 products per frame. It adds 416 B to the linked image relative to the single-term mirror. The repeated hot dot loops have two coefficient/sample loads per term and no remainder multiply. Direct loop counts and disassembly commands are in [ARM audit](ARM_AUDIT.md).

Split ring traversal also preserves order. The isolated host experiment timed it at 79–80 ns/frame, the mirror at 102–103 ns/frame and the modulo version at 250–261 ns/frame (median of seven same-process runs, x86 Release plain and FMA). The split result is faster on this host. The mirror was selected for the board experiment because it presents a constant-size single span at each phase, including a wrap, and the actual target compiler emits short, fixed-trip loops. Split traversal has a start-dependent partition and two termination paths. It is an alternative if physical results justify trading that predictability for less memory. None of these host figures gives a Seed3 utilization estimate.

All 32 stored tap pairs compared equal in both host builds. Symmetry pairing could reduce multiplies for this coefficient set, but would add one sample pair before multiplication, changing FP rounding and the historical sum. The current change removes the measured bookkeeping first and leaves numerical order intact. Audit only: libDaisy's pinned CMSIS-DSP `3a04f817a4380c00ff51f9bcdc6c4e4bb7a18b80` is Apache-2.0, outside the project's model-import allowlist. Its stock interpolation initializer also requires a tap count divisible by the factor and equal phase lengths. Stock 2× interpolation would require padding/phase adaptation and reversed coefficient layout. The small repository-owned kernel fits this exact 33/32 schedule, and the build imports no CMSIS-DSP filter or other dependency. [Pinned initializer](https://github.com/ARM-software/CMSIS-DSP/blob/3a04f817a4380c00ff51f9bcdc6c4e4bb7a18b80/Source/FilteringFunctions/arm_fir_interpolate_init_f32.c)

## Fidelity and coverage

Limits frozen before testing: peak absolute error ≤1e−5 normalized and relative RMS ≤−80 dB per case for reference RMS ≥1e−7. The same absolute limit applies to quiet signals. Containment, numerical-reset and output-clamp counts must agree. Rail-tick differences are reported with the original decision threshold. Four full Release replays use the same PR #102 corpus and source, adding tests against the exact unmodified PR #96 `process`. There are 122 conditions and 10,109,196 samples **each**. The corpus covers raw level-calibrated take03 at all three gains, held-out tones and compression, intermodulation, attacks, nine bench cases, intermediate controls, quiet/tail, rail sweeps, clipped, NaN and infinite inputs. Every case includes stopped reset/replay. The profiled candidate and its uninstrumented candidate output agreed bit for bit on host.

| Reference and compiler | Worst peak error | Worst relative RMS | Outer frames with differing rail tick count |
|---|---:|---:|---:|
| PR #102, plain | 0 | Zero residual | 0 |
| PR #102, FMA | 2.146e−6 | −100.53 dB | 7 |
| PR #96, plain | 5.760e−6 | −84.26 dB | 10 |
| PR #96, FMA | 5.164e−6 | −84.85 dB | 5 |

All four had zero failing cases and safety-counter differences. Rail differences were confined to slow boundary sweeps. Across the four comparisons, raw take03 was within 2.809e−6 peak and −99.74 dB relative RMS, with equal rail counts. The isolated linear resampler matched modulo exactly for both interpolation phases and the decimated output across 3.15 million observations per build (impulse/reset, DC, swept sine, coherent 509/1024-rate tone, and long deterministic random stream). The linear impulse peak landed at frame 32 and DC gain was unity. The isolated test also passed ASan/UBSan. The hot 7.3 kHz alias screen matched PR #102 at the six coherent bins in both builds. Largest complex spectral delta from PR #96 was below −126 dBc relative to the PR #96 fundamental.

The PR #100 branch-wrap experiment reproduced the previously reported one-ULP residual at sample 2. Disabling x86 vectorization leaves that earlier residual. Its linked source-order dots differ at the machine level: the original compiled with separate multiply/add instructions in the inspected loops, while the branch-wrap version contracted multiply-add. In this PR's mirror experiment under normal `-mfma`, the contiguous path also allows vectorized products and scalar additions where the wrapped reference uses a different contraction schedule. The supplementary `-mfma -fno-tree-vectorize` run resolved the whole PR #102 null to zero in all 122 cases. The primary FMA results above keep the normal compiler optimizations. ARM retains ordered `vfma.f32` in both paths; the target startup check remains the authority for the shipped binary.

## Firmware, files and bench decision

`fir_history.h` and `mirrored.inc` contain the new bounded FIR path. `fir_stage.py` adds it to the pinned PR #102 bench and its startup guard. `fir_build.py` verifies source and toolchain pins and links the original BOOT_NONE layout. `screen_source.py`, `screen_comparison.inc`, `fir_screen.cpp` and `alias_screen.cpp` replay the tests. `fir_package.py`, `test_comparison.py` and `README.md` preserve the verified Mac transport with the exact PR #102 app added to the allowlist and document the new cases. The build receipt and test data accompany the ZIP.

The official internal-flash link is **123,248 B** (7,824 B margin), with 54,480 B AXI SRAM, 16,384 B D2 DMA, and 12 B backup SRAM. Mirrored histories use 792 B of additional AXI SRAM for this two-engine bench. The stopped comparison shares one mirrored history across all three Gain presets. Both DWT variants are retained. The 18,432-sample startup gate compares structured versus optimized with the same absolute, relative and safety limits. A failure locks out the optimized live and diagnostic modes and allows the structured groups. The host checks passed five comparison/package and two reused simulated flash tests. Baseline PR #102 replayed to its archived binary hash and passed its complete FMA host screen. Two candidate links produced identical BIN bytes. The compiler emitted the SDK's existing bare-metal syscall stubs and RWX segment warnings. No change to the SDK linker, FPU mode or fast-math policy.

Pending physical confirmation: ROM DFU and CDC for this specific image, target startup null, uninstrumented timing and section means, physical stack high-water, and live listening. The next step is a single flash on the known bench board and one 108-second capture, followed by live b/o at the same gain and input level. Compare the uninstrumented peaks across all nine paired cases before considering further optimization. Compare FIR section means alongside pair counts and residuals. No new listening approval or whole-chain admission is established.

## Reproduce

From the stacked branch, use the xPack ARM GCC 14.2.1-1.1 `bin` directory, the clean libDaisy checkout and built archive pinned in `build.json`, and the two host helper files from `4c42af33139337501696bad13c19e588624da2b3:parable-starter/tools/resources/`. Verify the licensed Guitar-TECHS take03 PCM16 input at SHA-256 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`. Use a fresh build directory `B`.

```sh
S=parable-starter/tools/soundforge
L=$S/sf-rec007
python3 "$S/sf-rec006/build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" \
  --source "$S/sf-rec003" --prior "$S/sf-rec004" --prior005 "$S/sf-rec005" --out "$B-base"
python3 "$L/fir_build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" --source "$S/sf-rec003" \
  --prior "$S/sf-rec004" --prior005 "$S/sf-rec005" --prior006 "$S/sf-rec006" --out "$B"
python3 "$L/screen_source.py" "$S/sf-rec006/screen.cpp" "$B/screen.cpp"
for flags in '' -mfma; do
  for test in "$B/screen.cpp" "$L/alias_screen.cpp"; do
    c++ -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror $flags \
      -I "$B" -I "$S" -I parable-starter/tools "$test" "$B/klon_graybox.cpp" \
      "$B/variants.cpp" "$B/structured.cpp" "$B/structure.cpp" -o "$B/test"
    case "$test" in
      */screen.cpp) "$B/test" "$DI" structured && "$B/test" "$DI" approved ;;
      *) "$B/test" ;;
    esac
  done
  c++ -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror $flags -I "$B" -I parable-starter/tools \
    "$L/fir_screen.cpp" "$B/klon_graybox.cpp" -o "$B/fir-screen"
  "$B/fir-screen"
done
c++ -O1 -g -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined \
  -fno-omit-frame-pointer -I "$B" -I parable-starter/tools "$L/fir_screen.cpp" \
  "$B/klon_graybox.cpp" -o "$B/fir-san"
"$B/fir-san"
python3 "$L/fir_package.py" --build "$B" --helpers "$HELPERS" --prior "$S/sf-rec004" \
  --prior005 "$S/sf-rec005" --prior006 "$S/sf-rec006" --zip "$B/kit.zip"
unzip -q "$B/kit.zip" -d "$B/kit"
KIT="$B/kit/Klon-Seed3-FIR-v1"
PYTHONPATH="$KIT" python3 "$L/test_comparison.py"
sed 's/klon_live.bin/klon_fir.bin/g' "$S/sf-rec004/test_runner.py" >"$B/transport_test.py"
(cd "$B" && PYTHONPATH="$KIT" python3 -m unittest \
  transport_test.RunnerTest.test_allowlist \
  transport_test.RunnerTest.test_write_then_readback_and_wrong_board_stops)
```

The baseline host replay uses the same screen compile line with `$B-base` and the unmodified `$S/sf-rec006/screen.cpp`, run with just `"$DI"`. The no-vectorization diagnostic uses `-mfma -fno-tree-vectorize` and the structured oracle with the new screen. Host compiler was GCC 14.2.0. The numeric receipts apply to those builds. The ZIP and the firmware binary are independently hash-pinned.
