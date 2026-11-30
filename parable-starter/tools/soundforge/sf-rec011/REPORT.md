# SF-REC-011 — LabRAT at 2× and with local nonlinear oversampling

**Decision: retain the frozen PR #110 4× path.** Ordinary 2× failed the alias gate in 76 of 189 cases. Processing only the coupled nonlinear block at 192 kHz dropped the count to 21. Each remaining failure also exceeded the absolute ceiling on PR #110. The second path cleared the relative gate throughout. Both candidates cleared the gain, phase, strong harmonic, intermodulation, transient and real-guitar level screens. The alias limits in [PLAN.md](PLAN.md) stay fixed. Neither experimental rate path qualifies for a blind audition or physical flash package under this assignment. [Issue #111](https://github.com/amstarhd-dev/parable/issues/111)

## Frozen references

- PR #110 head `406d9259cdda4be85b3b12b47f8945bcc5b48c76` is the 192 kHz reference. The official BOOT_NONE build reproduced the 128,084-byte image byte for byte with pinned libDaisy `1289a000bc29dae1bc0ed4129cfa2df40ef71574` and xPack GCC 14.2.1-1.1. The [build receipt](data/reference-build.json) includes the image hash, inputs, compiler, linker and vector values.
- PR #108 `abb4204ef2dfcbf789431631f62d5ba09274e6ce` is the previously auditioned recovery. The original LabRAT is pinned to main `767a3c402b972fc20df8aea0729adf794f4b7a38`. The x86 exact same-rate 120-case screen passed in all four combinations of those two references and ordinary/FMA builds. Worst peak difference was 1.49e−8 and worst relative RMS was −145.37 dB. The unchanged LabRAT SPICE, controls and allocation test passed 5,669,023 checks with zero allocations. The SPICE errors were 8.85e−7 dB and 5.53e−6 degrees for the frequency response and 0.495/0.903 mV RMS/peak for the transient. Candidate signal comparisons use PR #110 and the original LabRAT directly. [REC009 report](../sf-rec009/REPORT.md) · [REC010 report](../sf-rec010/REPORT.md)
- The prior physical receipt reports 223,102 peak cycles for PR #108 and 185,236 for PR #110 in the same image, with midpoint mean decreasing from 222,386 to 184,737 cycles. Startup reported 18,432 comparisons, zero mismatches, 7 ppb peak and 0 ppm rounded RMS. There were zero faults over 108,000 blocks. Live selection remained on PR #108. The 185,236-cycle reference is 38.59% of the 480,000-cycle block at 480 MHz, 48 kHz and 48 frames. Reaching 158,400 or 96,000 would require saving 26,836 or 89,236 cycles respectively. [Physical results recorded in issue #111](https://github.com/amstarhd-dev/parable/issues/111)

## Two research paths

**Ordinary 2×.** The original input RC, two-leg feedback and finite-open-loop-gain transfer are bilinearly prepared at 96 kHz using the existing polynomial and component definitions. The loaded diode table and trapezoidal capacitor companion coefficients are separately prepared at 96 kHz with the original passive loading and pot laws. Each step advances the coupling, tone, gate and output histories in binary64. The LM308 rail remains ±4 V and its 0.3 V/µs slew corresponds to 3.125 V per 96 kHz step, versus 1.5625 V at 192 kHz. There are two sequential circuit ticks per base frame. The 97-tap Blackman reconstruction and decimation filters use the original physical 19.2 kHz cutoff and one millisecond total linear transport, with grouping, mirrored storage and symmetric output pairs. The 48-frame transport and original jack scaling are preserved.

**Local nonlinear reconstruction.** Quiet and hot node probes identify two generators of folded energy. A rail-only treatment would leave the loaded diode folding. The single targeted alternative keeps both linear filters at 96 kHz, reconstructs their output with a 17-tap half-band and runs the complete coupled limiter, loaded diode and four capacitor histories at 192 kHz. The integer phase is a four-96-kHz-tick delay and the other phase uses eight coefficients. The final decimator uses the frozen 193-tap shape. Linear transport is 50 base frames. Measurements remove the known additional two samples only. The matched comparisons use the same input scaling, with no post-hoc level fit.

The diagnostic-only generalized 4× path is used for internal-node and stress comparisons. On the 48 kHz two-tone anchor it matched the exact PR #110 output to within 7.45e−9 peak and −147.53 dB relative RMS. The direct PR #110 method is the oracle for the full output comparisons. The experiments keep their own types under this tool directory and leave production sources, firmware, fault configurations and patch contracts untouched.

## Frequency, dynamics and guards

The REC009 grid supplies 200, 1,000 and 7,300 Hz at 0.01, 0.15 and 0.4 V peak and the same low, mid and high Distortion settings with Filter endpoints and midpoint. The additional 700/1,100 Hz two-tone screen compares strong IM products as well as the fundamentals. The dry guitar source is Guitar-TECHS Player 3 directinput_03, first 20 seconds, 48 kHz mono PCM16 prepared by `tools/klon_input.py`. Its verified SHA-256 is `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`. Every DI replay uses the same input scaling to 0.2 V peak. Level measurements use the raw outputs over the complete take and three windows. An independent two-frequency pluck envelope exercises attack, decay and release. [Guitar-TECHS dataset](https://doi.org/10.5281/zenodo.14963133) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

| Screen | Ordinary 2× | Local nonlinear 192 kHz |
| --- | ---: | ---: |
| Tone and IM comparison rows passed, both references | 216 / 216 | 216 / 216 |
| Worst meaningful fundamental magnitude difference | 0.152 dB | 0.028 dB |
| Worst meaningful fundamental phase difference | 3.057° | 0.552° |
| Worst strong harmonic or IM difference | 0.400 dB | 0.040 dB |
| Attack, tail and real-DI rows passed, both references | 144 / 144 | 144 / 144 |
| Worst attack, tail or DI window deviation | 0.083 dB | 0.038 dB |
| Maximum op-amp level and slew measured in stress runs | 4 V, 300,000 V/s | 4 V, 300,000 V/s |

The largest raw full-take RMS difference was 0.00064 dB for ordinary 2× and 0.00046 dB for the local path across both references. All 189 additional coherent alias-grid checks also pass the fundamental gate on both candidates. That gate only evaluates phase and gain when the reference fundamental reaches −70 dBFS peak.

The guard screen tests 24 control combinations per path, including zero and maximum Volume and Distortion, loud 19.3 kHz input, nonfinite values, ±11 V overload and reset silence. Every stream stayed finite and within the output bound. It contained 2,402 invalid or over-range inputs per run with zero spontaneous resets and zero final output clamps. Every reset yielded 256 exact silent output frames. Rail and slew engagement durations and event counts are recorded in `guards.csv`. The hardest measured continuous slew run was 41.67 µs at ordinary 2× and 1,010.42 µs with the local nonlinear path, versus 1,036.46 µs for the diagnostic 4× comparison. This is the duration of successive slew-limited ticks under the extreme input, with the 300,000 V/s cap maintained on both sides. Different internal sample grids change the sequence of limiting decisions as well as raw tick counts.

The linear transport covers the actual FIR phase ordering with peak indices 48, 48 and 50 for PR #110, 2× and local nonlinear respectively. Outer-filter response stays within about 0.002 dB of unity through the measured 16 kHz point. The linear 2× cascade is approximately −1.78 dB at 18 kHz, −12.04 dB at 19.2 kHz and −28.21 dB at 20 kHz, essentially coincident with the frozen linear path. The local reconstruction adds about 0.006 dB of attenuation at 16 kHz and 0.018 dB at 19.2 kHz. Its interpolation image suppression is 39.15 dB at 72 kHz and 53.64 dB at 76.8 kHz relative to DC. The linear responses show why shortening the filter to match the sample rate keeps the audible bandwidth but cannot remove aliases already folded into it. [Linear transport data](data/linear-transport.csv)

## Alias attribution

The seven coherent tones span 311 Hz to 23.033 kHz, with three levels, three Distortion settings and three Filter positions. The 8,192-sample FFT follows eight complete settling periods. Each natural in-band harmonic and DC is excluded from the nonharmonic RMS. That residual is a conservative observable for alias energy and does not count alias components that coincide with a natural harmonic bin. The gate is the stricter of the absolute ceiling (−60 dBFS through 4.4 kHz, −45 dBFS above) and 6 dB above the greater of PR #110 and −75 dBFS. Both host arithmetic builds give the following counts.

| 189 held-out cases | Ordinary 2× | Local nonlinear 192 kHz |
| --- | ---: | ---: |
| Absolute ceiling misses | 40 | 21 |
| Relative degradation misses | 72 | 0 |
| Misses on either gate | 76 | 21 |
| Misses where PR #110 meets its absolute ceiling | 55 | 0 |

- At 12.029 kHz, 0.4 V, Distortion 0.02 and Filter 0, ordinary 2× rises from the PR #110 residual of −71.32 to −44.50 dBFS against a −65.32 dBFS limit. Its largest spur is at 11.795 kHz, the fold of the seventh harmonic at 96 kHz.
- At 744.14 Hz, 0.4 V and Distortion 0.35 with Filter centered, ordinary 2× measures −65.66 dBFS, PR #110 −100.50 dBFS and local reconstruction −100.49 dBFS. This loss is present in the guitar range despite the good conventional harmonic and transient results.
- At 7.295 kHz and Distortion 0.35 with Filter centered, the quiet 0.025 V probe gives −147.50 dBFS at the ordinary LM308 output versus −149.64 dBFS at diagnostic 4×. The quiet diode node measures −47.53 versus −65.36 dBFS. At 0.4 V the LM308 output itself contains −19.06 versus −24.93 dBFS, with 2× energy near the 1.166 kHz fold of the thirteenth harmonic. Node levels are normalized by 4 V and passed through the measurement decimator.
- All 21 remaining failures use stress settings that also exceed the absolute ceilings on the frozen 4× reference. The most severe is 4.342 kHz at 0.4 V, Distortion 0.90 and Filter 0. PR #110 gives −47.36 dBFS, and the local nonlinear path gives −47.37 dBFS against a −60 dBFS ceiling. This is close retention of existing behavior and still a failure under the frozen limit.

The separate 16×, 32× and 64× histories use the same circuit prepared at each actual rate and a matched physical cutoff. They feed the same base-rate FFT through higher-order filters with wider inner-rate sample support. The offline reference is a convergence experiment independent of both candidate signal paths. At 744.14 Hz and midpoint Distortion the residual drops from approximately −123.4 dBFS at 16× to below −150 dBFS at 32× and 64×. At 7.295 kHz it falls from roughly −62.9 to −69.7 to −73.7 dBFS, while the 32× to 64× whole-waveform difference is roughly −69.4 dBFS. The hard probe is still converging. Its sample-to-sample difference includes discretization changes and cannot be attributed entirely to aliasing. The original main data and each gate outcome are also preserved per input. [Ordinary grid](data/ordinary/alias-grid.csv) · [Local grid](data/alternative/alias-grid.csv)

## Cost and admission

At 48 kHz on an AMD EPYC 9V74 with GCC 14.2.0 Release, seven alternating runs per control on the first six seconds of the calibrated DI gave the following median kernel times. Candidate telemetry stays enabled. The timer excludes allocation, construction and preparation. These are host frame costs.

| Distortion | Frozen / ordinary, ns/frame | Frozen / local, ns/frame |
| --- | ---: | ---: |
| 0.02 | 280.6 / 157.1 | 248.2 / 185.4 |
| 0.35 | 274.0 / 161.0 | 264.3 / 201.7 |
| 0.90 | 277.8 / 157.2 | 282.0 / 197.6 |

Ordinary 2× removes half the circuit evaluations, 96 interpolation products and 48 decimator pair products per frame. Local reconstruction removes half the linear preamp evaluations and 96 outer interpolator products, adds 16 half-band products per frame and keeps all four nonlinear evaluations and the full decimator. The measured host ratios are approximately 1.70–1.79× and 1.31–1.43× respectively. Host timing cannot establish either target in Seed3 callback cycles. In particular, the local path retains all per-tick nonlinear work and the entire frozen decimator. Its savings cannot be budgeted as though the whole rate had been halved.

Both diagnostic kernels compiled under the pinned Cortex-M7 hard-float toolchain. ARM instance sizes are 12,824 bytes frozen, 10,496 ordinary and 12,144 local, including the diode tables and, for the experiments, node telemetry. GCC reports 104 and 136 bytes for the two candidate `process` stack frames and 96 bytes for each candidate `tick` frame. These are individual functions' static frames. The candidate `process` symbols are 1,412 and 1,820 text bytes, with 1,256-byte `tick` symbols in the diagnostic object. Those measurements include guards and counters. They are object evidence; no new candidate firmware was linked, flashed or measured. The production, hardware admission, 96,000-cycle target and musical verdict remain open. Guitar was used for numerical comparison. The candidate audio was not auditioned.

If the rate partition is reconsidered, the smallest justified measurement is a review of the 21 shared stress cases against the converging offline comparator and calibrated guitar/analog levels to decide whether a separately authorized experiment should preserve or improve PR #110's existing alias floor. This study stops with PR #110 as the reference. No second antialias algorithm was attempted.

## Reproduce

Use a clean checkout of this stacked PR on x86 with GCC supporting `-mfma`, Python 3 and NumPy. Set `LIBDAISY` and `ARM_BIN` to the pinned inputs in the build receipt, and `DI` to the licensed take. The existing `tools/klon_input.py` prepares the exact DI from the pinned archive. The paths below keep builds out of the repository.

```bash
S="$PWD/parable-starter"
P="$S/tools/soundforge/sf-rec009"
Q="$S/tools/soundforge/sf-rec010"
L="$S/tools/soundforge/sf-rec011"
SCRATCH=$(mktemp -d)
B="$SCRATCH/base"
O="$SCRATCH/out"
gh api 'repos/amstarhd-dev/parable/contents/parable-starter/tools/soundforge/sf-rec004/live.cpp?ref=6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a' \
  -H 'Accept: application/vnd.github.raw+json' >"$SCRATCH/live.cpp"
python3 "$Q/build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" --source "$S" \
  --transport "$SCRATCH/live.cpp" --prior "$P" --out "$B" --ordered --mixed
bash "$L/reproduce.sh" "$S" "$B" "$P" "$DI" "$O"

flags=(-O3 -std=gnu++17 -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard
       -fno-fast-math -fstack-usage -ffunction-sections -DRAT_RECOVERY_PAIR
       -DRAT_REC010_ORDERED -DRAT_REC010_MIXED -DRAT_RATE_ARM -DRAT_LOCAL_4X
       -I "$O/ordinary")
"$ARM_BIN/arm-none-eabi-g++" "${flags[@]}" -c "$O/ordinary/parable_rat_rate.cpp" -o "$O/rates.o"
"$ARM_BIN/arm-none-eabi-g++" "${flags[@]}" -c "$L/arm_sizes.cpp" -o "$O/arm-sizes.o"
"$ARM_BIN/arm-none-eabi-nm" --radix=d -SC --size-sort "$O/rates.o"
"$ARM_BIN/arm-none-eabi-nm" --radix=d -S "$O/arm-sizes.o"
```

`stage.py` checks the exact PR #110 binary before copying its sources and appending only the research variants. `rate.h/.inc` hold the models. `screen.cpp`, `alias.cpp`, `timing.cpp`, `transport.py` and `arm_sizes.cpp` generate the evidence. The per-case tables record numerical failures without stopping at the first one. The unchanged regression screens fail the command on any unexpected result. `data/` holds the focused receipts, and the SoundForge college note captures the reusable lesson. The full repository regression suite was outside the rate experiment's focused validation.
