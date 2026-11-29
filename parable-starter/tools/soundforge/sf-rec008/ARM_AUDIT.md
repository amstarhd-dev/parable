# Linked ARM audit

The reproduced PR104 BOOT_NONE baseline SHA-256 is `7f2f93e2ce85c8e6181ff17977302b13d3ac6adc8a144d8c8df126d285bd4467`. The selected kit binary is `8d4c790c31dc0d2ead492a61c5b66b3fff839293709aafca7ba841595402da30`. Both were linked using the officially pinned libDaisy STM32H750 BOOT_NONE layout with xPack GCC 14.2.1-1.1, `-O3 -std=gnu++17 -mfpu=fpv5-d16 -mfloat-abi=hard -fno-fast-math -fno-finite-math-only`. An independent repeat of the candidate build produced identical BIN bytes.

| Linked uninstrumented function | Address | Static instructions | FP load / store instructions | FP32 FMA / divide |
|---|---:|---:|---:|---:|
| PR104 tick | 0x08004c04 | 224 | 34 / 6 | 3 / 1 |
| PR104 open | 0x080068b8 | 91 | 44 / 8 | 17 / 0 |
| PR104 solve | 0x08006a20 | 106 | 45 / 16 | 18 / 0 |
| PR104 advance | 0x08006bc0 | 135 | 66 / 16 | 15 / 0 |
| Final tick | 0x08005494 | 136 | 17 / 6 | 3 / 1 |
| Final openCircuit | 0x08004f4c | 75 | 36 / 6 | 14 / 0 |
| Final stepCircuit | 0x08005074 | 273 | 93 / 18 | 33 / 0 |

Static counts include mutually exclusive branches and exclude literal-pool words. They count individual instruction encodings, with load-multiple counted as one instruction. The PR104 normal Clip dot at 0x08004c4c and Drive dot at 0x08004cb0 each have two post-increment float loads, comparison, `vfma.f32`, branch. They repeat 19 times each. Rail Clip, at 0x08004e7c, adds another set of 19 only on rail. The final tick still emits these ordered loops. The archived `lookup` uses `vsqrt.f32` and the same clamp/index/interpolation. The final linear path uses only FP32 in the hot code. It removes the node-return and advance boundary and the 76 B history copy visible as a `memcpy` call in the PR104 tick. The selected version materializes one feedback node, with the rest mostly in registers or smaller spill sets. The shared-load alternative is documented in [the report](REPORT.md).

Each 48-frame block performs 96 internal circuit ticks. Emulation executed the final linked public processor symbols for 480 warmup samples plus 240 counted samples per path at each of the nine synthesis settings. The trace uses analytic 700/7300 Hz input at the same gains and voltage levels as the bench. It supplies host-prepared coefficient objects because Unicorn's Cortex-M7 model did not support the pinned preparation's binary64 float conversion. Object sizes and trivial-copy properties are checked in both compilers. The measured path is FP32, with real linked instructions and branches. DWT and startup are outside this emulator run. Data-access byte totals count executed read/write sizes including stack spills and function prologues. Stack bytes here are traffic, not peak capacity. This is an instruction trace without a Seed3 timing model.

All executable sections remain in internal flash. The final `.text` is 0x1e310 B from 0x080002a0, with `.data` 0x624 B and `.bss` 0xcea8 B in AXI SRAM. The FIR comparison still uses one 792 B AXI history. D2 DMA is 0x4000 B and backup static occupancy is 0xc B. Vector MSP is 0x20020000 with 128 KiB of DTCM address span and no allocated DTCM statics. The ABI stack-usage records show PR104 tick 224 B uninstrumented, 240 B profiled, with original helpers called beneath it. The final tick uses 88/104 B plus at most 48 B in the fused step. The callback wrappers use 64/96 B, and the startup null frame is 8,792 B. These compiler frames exclude additional call and interrupt nesting, and physical high-water remains pending.

## Reproduce

Use `B`, `P`, `L` from the report. The optional emulator audit uses Python packages unicorn 2.1.4 and pyelftools 0.33. They are audit-only tools, with no link or host runner dependency.

```sh
"$ARM_BIN/arm-none-eabi-objdump" -Cd "$P/build/klon_fir.elf" > "$B/baseline.arm.txt"
"$ARM_BIN/arm-none-eabi-objdump" -Cd "$B/build/klon_circuit.elf" > "$B/candidate.arm.txt"
"$ARM_BIN/arm-none-eabi-nm" -SC --size-sort "$B/build/klon_circuit.elf"
"$ARM_BIN/arm-none-eabi-size" -Ax "$B/build/klon_circuit.elf"
cat "$B"/build/*.su
c++ -O3 -std=c++17 -I "$P" "$L/arm_inputs.cpp" "$P/klon_graybox.cpp" "$P/structure.cpp" -o "$B/arm-inputs"
"$B/arm-inputs" > "$B/arm-inputs.bin"
"$ARM_BIN/arm-none-eabi-g++" -O3 -std=gnu++17 -mcpu=cortex-m7 -mthumb \
  -mfpu=fpv5-d16 -mfloat-abi=hard -I "$P" -c "$L/arm_inputs.cpp" -o "$B/arm-input-abi.o"
python3 "$L/arm_trace.py" "$P/build/klon_fir.elf" "$B/build/klon_circuit.elf" "$B/arm-inputs.bin"
c++ -O3 -DNDEBUG -std=c++17 -mfma -I "$B" "$L/step_probe.cpp" \
  "$B/klon_graybox.cpp" "$B/structured.cpp" "$B/structure.cpp" -o "$B/step-probe"
"$B/step-probe"
```

The same-history feedback probe compares the generated open and history work with the frozen functions using saved PR104 histories for 2,500 snapshots at Gain .5 and Treble/Level 1. To reproduce the initial miss, remove the one feedback-materialization line from a temporary copy of `stage.py`, then rebuild in a new directory. It exposes 632 differing updates to history 6 while the other fifteen histories and the instantaneous jack match. The final candidate yields zero differences for all histories. This diagnostic also isolates the arithmetic difference from the earlier ordered-vs-factored port miss.
