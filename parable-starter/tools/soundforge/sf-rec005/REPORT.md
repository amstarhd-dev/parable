# SF-REC-005 — Klon callback attribution and ordered matrix optimization

Issue [#99](https://github.com/amstarhd-dev/parable/issues/99). Stacked on the exact [PR98](https://github.com/amstarhd-dev/parable/pull/98) bench head `6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a`. The founder-approved 2× model remains the baseline. [Bench instructions](README.md) · [Frozen equivalence criteria](PLAN.md)

[Download the comparison ZIP](https://github.com/amstarhd-dev/parable/raw/refs/heads/research/sf-rec-005-klon/parable-starter/tools/soundforge/sf-rec005/klon-seed3-compare-v1-8be071bc.zip). SHA256 `926a85d3628b7fc687639f06415823dc3e0e1de1e817bc12987f66f0249c45f6`. One BOOT_NONE write and verified readback, followed by manual RESET. Prior PR98 image is allowlisted by exact length and digest. Both live kernels and the measurements are in the same image. The previously used pinned flasher, known bench unit serial, app/bootloader guard, native CDC challenge and no-retry write transport are reused.

## What can account for the 380k

Issue #99 supplies nine 3,000-block measurements at 381,218–386,890 peak cycles, means about 380,370–385,408, and live midpoint 382,331 peak / about 380,428 mean. No archived raw CDC identity was available in this workspace. With the PR98 nominal 480 MHz / 48 kHz / 48-frame configuration, the reported worst is 80.60% of 480,000 cycles. Reaching 96,000 requires 4.03× speedup. The new identity records the configured clock/block guards and raw cache/flash/FPU registers on the actual board.

I inspected the ELF used to construct the exact PR98 BIN SHA256 `0cacfefe2671d8a06f051058251ac16463211d8ac49665fc08926fe5af7fb168`. Its two PR96 source hashes match the archive. The GCC command lines include `-O3 -std=gnu++17 -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -fno-fast-math -fno-finite-math-only` with function/data sections and link garbage collection. No LTO or relaxed FP settings are active. `-g` is debug information, not a change to optimization. ELF attributes report FPv5/FP-D16 and VFP register arguments. Single precision is hardware: `vfma.f32`, `vsqrt.f32`, and `vdiv.f32`; float conversion in the diode index is explicit in machine code. No double promotions, libm calls, or soft-float helpers account for the nominal per-sample kernel. Double/libm setup (including the table and FIR preparation) completes before audio.

| PR98 work per 48 outer frames (nonrail case) | Count from source and machine code |
| --- | --- |
| State update | 96 ticks × 16 × 19 = 29,184 ordered float products and accumulations. The linked inner body at `0x080036f4` has two post-indexed float loads, a compare, dependent FMA, and branch for every term. About 145,920 instructions in that inner body alone. |
| Clip / drive / jack | Three more 19-term ordered rows per tick, 5,472 terms, about 27,360 comparable inner instructions. One hardware sqrt and divide per tick, plus conversion and interpolation. An engaged rail adds one Clip row and a second lookup/division for that tick. Bench costs cluster tightly across the nine conditions, suggesting the unconditional work is important. |
| FIR | 65 interpolation terms across both phases and 65 decimation terms per outer frame, 6,240 total. The hot loops at `0x08003902` and `0x08003a74` compile ring remainder by 33/65 into reciprocal multiply/shift/add/subtract, not divide calls. Excluding the first taps handled separately, there are 63×15 and 64×13 loop instructions per frame, about 85,296 instructions per block, including over 6,000 `umull` instructions for indexing. |
| State copies and guards | Normal baseline builds a zeroed 76-byte scratch with `memset`, does sixteen per-row finite/range checks and `memcpy` of 76 B per tick, 7,296 B copied per block plus the zeroing. These are actual calls in the hot `tick`, not assumptions that GCC optimized copies away. |
| Wrapper/telemetry | The measured callback includes ADC selection/scale, finite checks, input/output abs/max/RMS accumulators, two output writes, and DSB. Serial, division/sqrt for reporting, control setup, and libDaisy conversion/dispatch are outside the measured callback. The new bypass case uses the same measurement and mute path with no Klon. It will establish overhead, rather than assuming diagnostic logging explains the flat ~380k. |

The three core inner-loop estimates total ~258.6k executed instructions per block before outer loops, dependency stalls, cache/wait effects, copies and wrapper. As an illustrative 1 cycle per instruction throughput scale that is ~259k cycles, with another ~121–128k cycles to reconcile against the reported board range. An M7 can issue more than one instruction in favorable cases, and a dependent FMA chain, load traffic, branches and flash/cache misses can also cost more. This is neither a measured breakdown nor a latency sum. The callback executes in internal flash (PR98 `audio` 0x08000800, `tick` 0x08003578, `process` 0x0800383c). Coefficients, FIR and histories are in the 23,700 B instance array at AXI SRAM 0x24001120. D2 audio DMA and DTCM stack are separate. The pinned SDK selects boost and configures cache and flash wait states, but actual cache state, misses, memory stalls and subnormal/FZ settings were not logged in the supplied capture. This kit records FPSCR, FLASH ACR, and SCB CCR without changing them. It cannot attribute stall counters directly.

Host inspection of the prepared maps found 33/63, 16/74 and 26/69 exact zeros of 304 at low/mid/high Gain (linear/rail). The ordinary midpoint map is nearly dense. Sparse storage would trade indexed access and control-dependent layout against savings. It was not attempted. No coefficient is dropped.

## Accepted change and failed experiment

The optimized update handles four output rows per group, loading each input once and preserving the order of every multiply-accumulate in every row. It also avoids zeroing the scratch rows it immediately overwrites. The final ARM loop at `0x08004d56` uses five float loads, four interleaved FMAs and six addressing/control instructions for four terms. That cuts 304×5 to 76×15 inner instructions per tick and removes 228 repeated state loads per tick. Across a normal block that is 36,480 fewer matrix-inner instructions and 21,888 fewer state loads, while leaving all 29,184 matrix FMAs. The ordered accumulators also break the single long dependency chain across independent rows. Lookup is out of line in the alternative translation unit, which costs up to two extra calls per tick compared with the inlined baseline. Physical net savings are unmeasured. A one-issue-cycle scale of 36,480 cycles is about 7.6 callback percentage points. The change alone gives no sound basis to predict a drop from 386,890 to 96,000.

The attempted conditional FIR wrap passed the generic host build but failed the predeclared bitwise null under x86 `-mfma`. An A/B isolation showed the same difference with FIR wrap alone, and the matrix change alone passed. The first miss at sample 2 was baseline `-0x1.7b01bep-40` versus wrap `-0x1.7b01cp-40`, although the decimal output looked the same. The alternative changed floating-point code generation despite preserving source-level order. It was rejected rather than relaxing the frozen tolerance. The delivered image keeps the full FIR and its original wrap arithmetic. It retains both rail modes, the table, all 16 states, 2×, 65 taps, gain positions, C11 coupling and scaling.

The baseline source bytes are copied unchanged from PR96. Added nonvirtual method declarations exist only in the staged build header and add no storage. Comparison firmware and profiling variants are generated from pinned, checked anchors. PR98 and the comparison build had identical raw object text sections for baseline `tick` and `process` (SHA256 `32522c57cb58691a24ba387e53d082ea1d46ec45980493b3b2a163b7dcb7a3a9` and `292f3fb7a84ecb8c1354754473fc40c664af350424ada09ffc822b14192373bb`). Placement and wrapper addresses differ.

## Evidence and physical run

Both GCC 14.2 Release builds (plain x86 and `-mfma`) passed bitwise comparison for baseline, group optimization, and instrumented baseline across **5,405,196 samples each**. This includes the original held-out tones/IM/attacks, full take03 at three Gain settings, exact bench stimulus blocks and guarded inputs/controls. Peak absolute/RMS residual is zero and rail/containment/reset/clamp counters agree. Host profile clock is a stub, so this tests the arithmetic independently of DWT. Original SF-011 fidelity targets therefore remain as reported for these tested points. A **target** startup null compares 18,432 samples across the three gains and the same stimulus levels. If it finds a mismatch, optimized cases and live mode are unavailable, while baseline and profiling remain accessible. This gate is included in the build but has not run here.

Four groups contain the nine PR98 conditions: bypass overhead, uninstrumented baseline, uninstrumented optimized and attribution. The profiling callback runs baseline in 31 of 32 blocks and groups DWT readings in the other block for FIR up/down, matrix plus jack/state writeback, diode (incl. Clip row), and drive row used in rail decision. Other cycles are the remaining timed callback body and profile bookkeeping. The rail mode decision itself is partly in Other, and the optional second lookup goes to Diode. A 32-empty-pair calibration is recorded for each sampled block, without claiming perfect overhead subtraction. Each completed profiling case collects 94 sampled callbacks. Section means/peaks are raw instrumented measurements, not per-section timings of uninstrumented firmware, and independently occurring peaks must not be summed. The comparison uses uninstrumented rows for resource estimates. A guard hit stops the run and latches mute; no repeated faulted kernel blocks.

Actual ARM link: **117,296 B** of 128 KiB flash, 52,448 B AXI SRAM, 16,384 B D2, 12 B backup, and 128 KiB of DTCM stack space with 0 B static DTCM. Reset vector `0x08000769`, MSP `0x20020000`. The earlier minimum 64 KiB preparation-space guard remains. No narrower interrupt stack high-water is claimed. Six simulated runner tests covered original allowlist/write behavior and full/inhibited comparison schedules. The kit uses the same High Sierra Python 3.6+ and audited Intel dfu-util. No physical Seed3 run, live comparison, or timing result was produced remotely. The founder's report describes PR98 only.

## Reproduce

From repo root, with the prebuilt pinned SDK/toolchain and the same transport helper files described in the PR98 report:

```sh
S=parable-starter/tools/soundforge
B=/tmp/rec005-build
python3 "$S/sf-rec005/build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" \
  --source "$S/sf-rec003" --prior "$S/sf-rec004" --out "$B"
for flag in '' -mfma; do
  c++ -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror $flag \
    -I "$B" -I parable-starter/tools -I "$S" \
    "$S/sf-rec005/equivalence.cpp" "$B/variants.cpp" "$B/klon_graybox.cpp" -o "$B/null"
  "$B/null" "$DI"
done
"$ARM_BIN/arm-none-eabi-objdump" -dC "$B/build/klon_compare.elf" > "$B/disassembly.txt"
python3 "$S/sf-rec005/package.py" --build "$B" --helpers "$HELPERS" \
  --prior "$S/sf-rec004" --zip /tmp/klon-compare.zip
unzip -q /tmp/klon-compare.zip -d "$B/kit"
PYTHONPATH="$B/kit/Klon-Seed3-Compare-v1" python3 "$S/sf-rec005/test_comparison.py"
```

Use the paired callback and attribution logs to decide what to change next. If the state map still dominates and the drive misses budget, pursue a separately reviewed state-space reduction without changing this reference. If FIR or memory dominates, isolate that cause with one controlled experiment first. The present package cannot decide admission before those board measurements.
