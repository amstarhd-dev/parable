# Linked ARM audit

Binary and source pins are in [build.json](build.json). Compiler is xPack GCC 14.2.1-1.1, Cortex-M7 Thumb, `-O3 -std=gnu++17 -mfpu=fpv5-d16 -mfloat-abi=hard -fno-fast-math -fno-finite-math-only`. The official libDaisy BOOT_NONE link at `0x08000000` is used. Linked CPU functions remain in internal flash. Both prepared kernels, presets and FIR histories are in AXI SRAM. The mirrored history is one 792 B allocation at `0x24000bbc`. Vector MSP is `0x20020000`, reset PC `0x08000769` (Thumb), and the vector table starts at `0x08000000`.

| Hot loop in actual ELF | Address | Instructions per iteration | FP32 FMAs | UMULL |
|---|---:|---:|---:|---:|
| PR #102 interpolation, after first term in each phase | `0x08005afc` | 15 | 1 | 1 |
| PR #102 decimation, after first term | `0x08005c70` | 13 | 1 | 1 |
| Mirror single term, even | `0x08005272` | 7 | 1 | 0 |
| Mirror single term, decimator | `0x080052c6` | 5 | 1 | 0 |
| Mirror single term, odd | `0x080052f0` | 7 | 1 | 0 |
| Final mirror, even | `0x0800527c` | 18 | 4 | 0 |
| Final mirror, decimator | `0x0800533a` | 18 | 4 | 0 |
| Final mirror, odd | `0x08005394` | 18 | 4 | 0 |

Each original hot loop uses a reciprocal integer multiply and shifts/masks for the remainder, as well as two sample/coefficient loads and one FMA. Excluding terms peeled out of the loops, the 48-frame original does `48 × (63 × 15 + 64 × 13) = 85,296` hot-loop instructions including 6,096 UMULLs. A single-term mirror emits `48 × (65 × 7 + 65 × 5) = 37,440`. Four-term mirror emits `48 × (8 + 16 + 8) × 18 = 27,648`, plus the two peeled terms and loop entry/setup. The remaining hot-loop work is eight float operand loads, four ordered FMAs and six integer/address/control instructions per four terms. Some setup instructions differ since index wrap moved to writes and each write updates two slots. These are dynamic counts of the named loops on a normal finite 2× block. They exclude circuit work, DWT, setup, recovery and actual load latency, issue throughput, dependencies, and interrupts. They cannot be read as DWT cycles.

| Link item | Size / location |
|---|---|
| Final BIN | 123,248 B / `0x08000000` |
| Mirrored single-term BIN (discarded variant) | 122,832 B |
| Original PR #102 BIN (exact rebuilt hash) | 124,416 B |
| Final `.text` | `0x1d878` at `0x080002a0` |
| Final initialized data and BSS | `0x624` at `0x24000000`, `0xcea8` at `0x24000628` |
| Final D2 DMA / backup statics | 16,384 B / 12 B |
| DTCM static occupancy / stack address span | 0 B / 128 KiB |
| Final candidate mirrored symbols | 788 B uninstrumented, 864 B instrumented (plus 10/8 B public shims) |
| Linked structural baseline symbols | 684 B uninstrumented, 756 B instrumented (plus 8 B profile shim) |

The smaller overall image compared with PR #102 reflects replacing the ordered circuit kernel with a second FIR path that shares the structured circuit. Compiler stack-usage reports give 64 B for either uninstrumented audio wrapper, 96 B for either instrumented wrapper, 32/40 B for the candidate FIR method, and 224/240 B for the structured tick, uninstrumented/instrumented respectively. Startup null uses a direct frame of 8,000 B. These compiler frames exclude callees and exception/DMA nesting. Link span and known frames provide static evidence only.

## Inspect

Use the baseline and final build commands in [REPORT.md](REPORT.md). The optional single-term audit is reproducible by staging a temporary copy of the SF-REC-007 source files and removing the lone GCC unroll pragma before running the same build recipe. The addresses above are from the release artifacts generated under the pinned toolchain.

```sh
"$ARM_BIN/arm-none-eabi-objdump" -Cd "$B-base/build/klon_structure.elf" > baseline.arm.txt
"$ARM_BIN/arm-none-eabi-objdump" -Cd "$B/build/klon_fir.elf" > candidate.arm.txt
"$ARM_BIN/arm-none-eabi-nm" -SC --size-sort "$B/build/klon_fir.elf"
"$ARM_BIN/arm-none-eabi-size" -Ax "$B/build/klon_fir.elf"
cat "$B"/build/*.su
```

For the earlier branch-wrap check, reproduce using PR #100's `variant.py` and `equivalence.cpp`. In the generated `variants.cpp`, change only `processFast` read-head advancement from modulo to preincrement plus a conditional zero on reaching the ring size. Then build with the PR #100 reproduction commands with and without `-fno-tree-vectorize` alongside `-mfma`. The exact same first divergence is seen at sample 2 for both. On the latter build, the normal original loop shows `vmulss` then `vaddss` (e.g. application offsets 0x9c0e and 0x9c24), whereas the conditional path uses `vfmadd231ss` (e.g. 0xc56f and 0xc77e). This earlier bitwise rejection is consistent with changed compiler contraction. The current candidate passes the issue's numerical gates under normal `-mfma` and reaches a zero PR #102 null under the additional `-fno-tree-vectorize` diagnostic.
