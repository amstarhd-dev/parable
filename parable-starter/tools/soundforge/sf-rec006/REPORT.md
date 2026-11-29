# SF-REC-006 — Exact circuit partition for the healthy Klon

Issue [#101](https://github.com/amstarhd-dev/parable/issues/101). Stacked on [PR100](https://github.com/amstarhd-dev/parable/pull/100) at `24ded7c776c4bcc0caca2178107e126b70991269`. The comparison is against PR100's ordered four-row kernel. The PR96 source and controls stay frozen at `180100096222521a3777e2f3bec85889c6c7d889`.

[Download the Seed3 comparison ZIP](https://github.com/amstarhd-dev/parable/raw/refs/heads/research/sf-rec-006-klon/parable-starter/tools/soundforge/sf-rec006/klon-seed3-structure-v1-ebb920d3.zip) · [Bench instructions](README.md) · [Frozen criteria](PLAN.md)

ZIP SHA256 `f0a9dc66450a7c7198c28c5b73b175baf6ec65c516aa437da5c168c35762c1be`.

The founder's report gives 390,209 peak cycles for the original dense update, 276,977 for the ordered update, 2,194 bypass, and zero faults across 108,000 diagnostic blocks at 480 MHz / 48 kHz / 48 frames. That puts the ordered update at 57.70% peak. Reaching 96,000 still needs 2.89×. The previously reported midpoint state-map 274,341, FIR 59,309, diode 22,474, rail 11,717 and residual 15,965 cycles sum to 383,806. Those are **original baseline** attribution figures. No archived raw logs were found here and no ordered section shares were inferred from them. The new firmware measures both ordered and structured sections.

## Why the dense map has an exact circuit factorization

For each trapezoid companion, terminal voltage is a sparse difference or weighted pair, `u = Vp - Vn` in the common capacitor convention. An input capacitor also subtracts guitar source voltage. Its branch current is `k(u-z)`, where `k=1/(Rs+1/(2FsC))`, and the recurrence is

```text
z_next = 2*(1-Rs*k)*u + (2*Rs*k-1)*z
```

The dense implementation substitutes every terminal voltage into every history row ahead of time. Repeated factors are hidden in that substitution. There are still sixteen histories in the new implementation. Their coordinates, units, reset values, and representation are the same in normal and rail modes. The basis transform is identity with condition number one. There is no interpolation or modal change at a rail boundary.

The fixed topology allows the following elimination.

1. **Input, FF1 and DrivePlus.** The ideal buffer clamps the downstream source voltage. Input solves as `Vbuf = k0/(k0+1/Rin)*(z0+input)`. FF1 is an affine divider from Pre and its history. DrivePlus is a divider from Pre and C5 history including its Gain shunt, which works at Gain 0 using the resistance form.
2. **Pre, CleanUpper and C11.** Let `w=1-g`, `r=100k*g*(1-g)`, `K=k10+k11+1/27k` and `W=k10*Post-k10*z10-k11*z11` using zero-based histories. Then `Wiper=(w*Upper+r*W)/(1+r*K)`. The upper-node current from the pot is `w*(K*w*Upper-W)/(1+r*K)`. This leaves an explicit 2×2 system for Pre and Upper with Post as a shared input. Its solution gives `Pre=p0+p1*Post`, `Upper=u0+u1*Post`, `Wiper=w0+w1*Post`. C11 loading from Post into this block is still present. The equations handle the exact 0 Ω wiper endpoints with no epsilon.
3. **Clip and drive.** Post KCL becomes `Post=p0c+p1c*Clip`. The normal op amp uses `DriveMinus=DrivePlus`, so `DriveOut=d0+d1*Post` after the feedback divider. With rail engaged, `DriveOut=±3` and the feedback divider solves DriveMinus using that fixed value. Substituting into Clip gives `Clip=e-Rport*Idiode` with `1/Rport = k8+k9-(k9+k8*d1)*p1c` in normal mode and `d1=0` on rail. The driving-point resistance matched the reference binary32 value at all control audit points in both modes. The deployed candidate keeps the original accumulation for the diode's open-Clip and DriveOut decision rows and copies the same table and test `abs(drive)>3`. `lookup(e)` is the resulting Clip voltage from the same scalar relation. It drives the factored state update. This preserves the signed current forcing and its influence on all C11-coupled histories.
4. **Sum, Tone and output.** SumMinus/ToneMinus are virtual ground, so the loaded FF1, Post and wiper currents drive the same sum and tone filters. The original level-wiper constraint and bypass bleed reduce to a second 2×2 solve. The intermediate bypass resistor node has no history. Solve terminal voltages once and update all sixteen trapezoid companions. Level 0 keeps electrical histories active and returns zero as before.

At 175 control tuples the unit-basis audit (all 16 histories, input, signed 1 mA diode and rail forcing, both modes) found a worst discrepancy of **2.325e-5** in raw voltage/history outputs from evaluating the binary32 factors, with zero relative error in rounded Rport. Because this is a prepared-basis sensitivity in volts, it has separate units from the normalized audio acceptance gate. Max infinity condition numbers of the native 2×2 blocks were **6.79** and **477.1**. The latter includes the different branch scales at the bypass and level nodes. Smallest checked positive determinant/denominator was 4.712e-5 in the stamped units. Both blocks and Clip reduction are checked before use. Long-run reset and small-signal tests below address finite precision in execution.

## Why simpler rank reduction or sparsity was rejected

The offline audit counts 16–87 exact zero coefficients per normal 16×19 map and 60–182 on rail. There are 16 at the dense midpoint. The normal and rail matrices share at most one exact full history row, so a row cache would accomplish little. All sampled 16×16 state matrices are full rank at 1e-6, and the smallest singular value seen was 0.03194. The mode difference is near rank one (largest second/first singular-value ratio 1.04e-7), consistent with the single ideal constraint-row replacement before rounding. Updating one constraint cheaply does not remove the dense common map. The modes do not commute (Frobenius commutator 0.115–39.28), so an independent eigendecomposition per mode does not provide a common diagonal basis. A shared general real decomposition with similar dense multiplies would need separate cost and numerical justification. None of these observations permits approximate order reduction.

In the PR100 nonrail path the history matrix has 304 terms followed by 57 at Clip, DriveOut and jack, for 361 products per internal tick. The grouped implementation reads the 304 matrix coefficients, 76 shared state inputs, and 114 float operands in the three other ordered rows. The new linked single-precision `open`, `solve`, and `advance` have **94 multiply/FMA/FMS instructions statically** (including mutually exclusive instructions in solve), plus the 38 products in the two retained rows. This is a loose upper count for the straight-line functions, not a cycle total. It estimates a reduction from 361 to at most 132 linear products per nonrail tick, excluding the diode interpolation itself. The three routines have 155 float loads across their static code; the two retained rows add 76 loads. Actual stack traffic and cache waits remain. The kernel and FIR instructions execute from internal flash. The prepared factors, dynamic histories, and FIR buffers are in AXI SRAM. The linked analysis found hardware single-precision FMA and no per-tick dense solve. The rail path adds the extra ordered Clip row and lookup. [ARM excerpts and symbol/operation counts](ARM_AUDIT.txt)

The physical bottleneck justifies a board comparison. Static counts do not justify a promise of 96,000 cycles, or even the exceptional 158,400 allowance. The original FIR and its remainder arithmetic are unchanged. This kit can test whether that fixed cost dominates after factoring.

## Numerical decision

The first fully factored implementation missed one frozen test. A 1 kHz, 25 mV tone at Gain 0 reached −75.60 dB relative RMS (−75.44 dB with hardware FMA). Its normalized peak delta remained below 1.75e-6, but the relative limit is −80 dB. A focused replay localized most of the null to one transient region without rail events. Keeping the ordered nonlinear-port and rail control rows resolved the miss at the same gates. No tolerance, fixture, or control was changed. The exact linear factorization is still exercised independently by the basis audit. The final output is numerically close, with rounding differences.

| Final screen, GCC 14.2 Release plain and hardware FMA | Worst across both |
| --- | ---: |
| All 122 cases, 10,109,196 samples per build | 0 failures; max abs normalized error 5.760e-6; worst relative RMS −84.26 dB |
| Full raw take03 at Gain 0/.5/.95, common 0.2 V full-take calibration | Max abs 2.809e-6, worst relative RMS −99.74 dB |
| Nine fixed bench conditions including rail operation | Max abs 1.364e-6, worst relative RMS −102.36 dB; 55,188 rail ticks in each |
| Quiet/tail including nine seconds of silence then a 1e-11 V tone | Max abs 2.541e-6 over the entire 20 s window, worst relative RMS −106.08 dB; finite |
| Safety counters | Zero differences in reset, output clamp and containment counts |
| Slow rail-boundary sweeps at intermediate Gain | Ten outer frames (eight with FMA) differed in internal rail-tick count; max audio error 3.092e-6; worst RMS −105.36 dB |

The rail comparison uses exactly the ±3 V decision rule and original histories. Tiny accumulated rounding can push values across a threshold on adjacent ticks, even while the audio null passes. No rail-count differences occurred in the nine bench cases or DI. This does not assert identical branch decisions for every input. Both host profiling methods reproduce their own uninstrumented output bit for bit. See [plain receipt](screen-default.csv) and [FMA receipt](screen-fma.csv). No new listening approval.

## On-board gate and build

One image contains the ordered and structured paths and separate profile groups (9 × 3000 blocks each, same signal as PR100) that time one in 32 callbacks. It records stage means/peaks, overhead from empty read pairs, counters and live DWT. Instrumented peaks are separate from uninstrumented comparisons and may include interrupts. A setup gate compares 18,432 normalized samples across the exact three Gain/stimulus levels. The absolute and relative RMS limits are identical to the host screen. A safety-counter difference also locks out structured modes. Rail-count differences are reported separately. A failed gate still permits ordered diagnostics and ordered live. Target results remain pending.

The verified official BOOT_NONE link occupies **124,416 B** at 0x08000000 (6,656 B margin), 53,688 B AXI RAM, 16,384 B D2 DMA, 12 B backup and 0 B DTCM statics. The established 128 KiB DTCM stack span and running clock guard are retained. Per-instance factor storage is 408 B in AXI beside the original state. Direct compiler stack frames are 7,976 B for prepare, 19,056 B for prepareMode, 64 B for each uninstrumented callback and 224 B for structured tick, excluding callees. The replayed PR100 firmware BIN matches the published SHA256, and its ordered tick/process object text sections also match the staged comparison baseline byte for byte. `-O3 -mfpu=fpv5-d16 -mfloat-abi=hard`, exact SDK/compiler pins, and math/finite policy remain as PR100. The one-flash ZIP retains verification and rejects bootloader/unknown images. Six simulated runner checks passed, and the ZIP manifest/shasums and executable launcher were verified. Physical performance, target equivalence, actual headroom and admission are pending the bench run.

## Reproduce

From repo root. Use the exact cached libDaisy and xPack ARM GCC from PR100. Use the same verified Guitar-TECHS take03 input (SHA256 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`) and the pinned PR86 host helpers described in PR98.

```sh
S=parable-starter/tools/soundforge
LAB=$S/sf-rec006
B=/tmp/rec006-build
python3 "$LAB/build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" --source "$S/sf-rec003" \
  --prior "$S/sf-rec004" --prior005 "$S/sf-rec005" --out "$B"
python3 "$LAB/matrix_audit.py" "$S/sf-rec003"  # offline NumPy audit
for flags in '' -mfma; do
  c++ -O3 -DNDEBUG -std=c++17 -Wall -Wextra -Werror $flags -I "$B" -I "$S" -I parable-starter/tools \
    "$LAB/screen.cpp" "$B"/klon_graybox.cpp "$B"/variants.cpp "$B"/structured.cpp "$B"/structure.cpp -o "$B/screen"
  "$B/screen" "$DI"
done
python3 "$LAB/package.py" --build "$B" --helpers "$HELPERS" --prior "$S/sf-rec004" \
  --prior005 "$S/sf-rec005" --zip /tmp/klon-structure.zip
unzip -q /tmp/klon-structure.zip -d "$B/kit"
PYTHONPATH="$B/kit/Klon-Seed3-Structure-v1" python3 "$LAB/test_comparison.py"
```

Transferable finding. A dense prepared voltage-to-history matrix can hide exact, inexpensive physical dependencies even at full rank. Separate the nonlinear port and keep common state coordinates before considering order reduction. If the new board peak still misses budget, use the new section data to justify a separate change. An approximate order reduction must have renewed validation and listening review.
