# SoundForge college — A recovery method for circuit-derived drives

This is the first drive-recovery note in the main-derived repository. The [RAT pilot](../../tools/soundforge/sf-rec009/REPORT.md) demonstrates the workflow on an existing model. It inherits the decision gates learned on the Klon and leaves that research stack open.

## Freeze and measure

1. Select the actual model to preserve. Pin the source and config identities, verify whether anything approved supersedes them, and run independent fixtures before optimization. Record raw calibration and look at internal signals as well as the output. Reserve a real guitar take and difficult probes for comparison after decisions.
2. Characterize enough inputs to identify the cause of the signature behavior. For LabRAT, compare weak versus hard excitation at fixed Distortion, filter extremes, phase and harmonics, then look at the pre-limiter demand, LM308 rail/slew, and loaded diode/Filter voltages. Klon C11 and its close interaction with its dual-gang clean path are a different problem. Keeping RAT's two feedback legs and its asymmetrical fault model does not call for importing that topology.
3. Inspect the code that actually runs. Separate stopped preparation, callbacks, instrumented averages, and foreground/ISA counts. An emulator can test actual instructions and branches with prepared states. Use a board's uninstrumented DWT peak for the budget. Compare load placement and stack across the real linked paths. An old reduced FIR or cost-only 1× run can prioritize investigation with its configuration labeled.

## Candidate and proof

4. Remove avoidable work before changing the model. Share a loaded history among independent ordered accumulators, use mirrored storage for contiguous reads, and check actual stored coefficient symmetry before pairing. For each physical companion, invariant branch ratios can move to preparation while preserving its named state. Check reset paths and float contraction in the actual compiler. Keep packed or unrolled code bounded by the link map.
5. Keep exact implementation recovery and approximation as separate decisions. In the first, test both ordinary and FMA builds against the frozen model with the preregistered numerical limits, guards and reset behavior. For approximation, use separate held-out phase, harmonic, transient and alias criteria and a founder audition. Raw nulls answer implementation equivalence. Matched WAVs answer a listening question. A change to rounding can excite an otherwise weak path or change a branch decision on an edge.
6. Flash only a hash-identified bounded build after backup, readback and native board/clock checks. Run expensive references in foreground diagnostics if needed and keep them out of the callback. Measure an uninstrumented matched set plus a sampled attribution set. Preserve dry bypass, fault stop and reports. Do a live A/B, then judge a whole-chain budget from whole-chain data.

## Stop rules and the two examples

The Klon required a new local nonlinear port and exact sixteen-state factorization to get useful sound within the earlier budget. Its final PR106 physical result was 133,865 peak versus 159,687 for that image's FIR baseline, with zero startup null and no faults in the reported muted capture. Live A/B of the final variant and whole-chain admission remain open. For LabRAT, the loaded diode port was already economical. The major work was the 4×193 resampler. We retained all four phases and used its own 49/193 histories instead of the Klon's 33/65. [Klon physical receipt in issue #107](https://github.com/amstarhd-dev/parable/issues/107)

LabRAT's x86 FMA-sensitive interpolation and preamp experiments, historical FP32 clip failures, and the BOOT_NONE overflow from hot-function inlining are recorded with the rationale for the retained path. Compare those failed measurements before repeating a redesign. The selected ARM code executes fewer instructions, and board timing and listening are pending. If direct measurement misses the budget, rank the dominant remaining sections and weigh acceptance against an explicitly approved approximation. A kit with verified evidence is a useful stopping point for the first iteration.

### Recorded work for the first RAT iteration

Elapsed session intervals from the first reference audit through report preparation, rounded to the second. Build and test orchestration overlap the engineering activities. This is elapsed engineering-session time, with automated publishing and the founder's later bench time excluded.

| Stage | Minutes:seconds |
|---|---:|
| Freeze sources, earlier receipts and reference gates | 2:07 |
| Candidate staging, characterization harness and first host replays | 3:56 |
| Trace FMA discrepancy, screen precision boundaries, build diagnostics | 5:19 |
| Group phases, fix link footprint, repeat numerical and audio evidence | 4:03 |
| Measure linked code and replay historical FP32 | 2:01 |
| Verify archives, write research report and prepare publication | 3:04 |
| Total through report and publication preparation | 20:30 |

## REC010 — Trace the clock before optimizing the residual

PR108's founder audition passed. Its physical live peak was 223,116 cycles and its diagnostic peak was 222,827. The seemingly cheap 48-cycle interpolation section was a compiler placement defect. A volatile timer read alone did not hold a pure call inside the interval. Inspect both endpoints in final machine code, and materialize a compiler-visible result dependency when needed. Report sampled whole totals and residuals beside section means. Check the additions and use uninstrumented peaks for decisions. [Physical receipt](https://github.com/amstarhd-dev/parable/issues/109)

The controlled RAT A/B kept the binary64 nonlinear histories, used branch invariants and voltage differences, specialized the unchanged direct form with a verified rounding schedule, and used mixed precision only in the output FIR. Keeping a high-order denominator stable under coefficient rounding still leaves a potentially material DC transfer error. Reuse the held-out probes, internal nodes and per-phase counters to distinguish numerical arithmetic from a different circuit trajectory. Physical timing and new live listening are pending. [REC010 report](../../tools/soundforge/sf-rec010/REPORT.md)

The resumed engineering session took 8:08 through report preparation. Rebuilding the exact PR108 closure, coding and isolated/final screens took 5:29. Final evidence, bench package testing and reporting took 2:39. Roughly three earlier minutes covered the initial source and DWT audit. The environment restart gap and publication wait are excluded.

## REC011 — Locate the source of aliasing before changing a rate

Prepare every electrical companion and amplifier transfer at its actual internal clock. Match the reconstruction filter's physical cutoff and account for its transport before comparing phase, attacks or guitar. A coherent single-tone probe can separate expected harmonic bins from folded energy. At a low input level the RAT's diode port already generated aliases while the LM308 output was clean. At a high input level the rail and slew path generated its own spur families. The output filter cannot remove an alias that has already folded into its passband. High-rate replay helps establish which residuals shrink as the discretization improves. Include several rates and report where convergence is still incomplete.

Take03 level, harmonics, intermodulation and transient windows all passed at ordinary 2×, yet 76 of 189 alias cases failed. Keeping the nonlinear circuit at 192 kHz and running the linear preamp at 96 kHz cleared every relative alias limit. The local path retained 21 absolute misses shared by PR #110. Freeze that decision rule before running the test and review both absolute and relative outcomes. Keep the known implementation when the candidate fails admission. Host speedups are useful for prioritizing bench work, while only matched Seed3 callback measurements can establish the available budget. [REC011 report](../../tools/soundforge/sf-rec011/REPORT.md)

The engineering session took about 16 minutes through report preparation, including automated builds and checks. No physical bench time is included.
