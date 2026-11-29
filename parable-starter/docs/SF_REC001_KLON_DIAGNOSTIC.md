# SF-REC-001 Klon diagnostic

Issue [#91](https://github.com/amstarhd-dev/parable/issues/91). Review branch based on main `767a3c402b972fc20df8aea0729adf794f4b7a38`. This is a partial diagnostic: no candidate was auditioned in this run, no founder listening or Seed3 admission is claimed, and the deviation's cause is unresolved.

## Reference and recovered evidence

SF-011 source at `07321edbe7b894a323e9155a60bfc8a7fcd4a10a` has Git blob `dc9dc6bd39f32ab08abf5fb0bb67b7ade1744d2d`, identical to main. S698 circuit, 21 nodes and 17 capacitors, loaded current paths, finite op-amp and diode behavior, 12x oversampling with a 577-tap FIR and 48-frame nominal delay. Its 9 V input, +16.2/-8.6 V rails and generic germanium diode assumptions are documented in the [original report](https://github.com/amstarhd-dev/parable/blob/07321edbe7b894a323e9155a60bfc8a7fcd4a10a/parable-starter/docs/SF011_REPORT.md). Independent ngspice fixture manifest SHA256 `1e704f4fb549c22615dfb0a0863d58206d32fbce2a9cd2ebf7e805d9e5014eb8`.

The original Guitar-TECHS take03 20 s mono PCM16 48 kHz input SHA256 is `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`. The original preparation is [klon_input.py](https://github.com/amstarhd-dev/parable/blob/07321edbe7b894a323e9155a60bfc8a7fcd4a10a/parable-starter/tools/klon_input.py). Original full-take render used peak 0.2 V, source scale 0.6461841846, output /8, Treble 0.5 and Gain/Level (0,0.85), (0.5,0.5), (0.95,0.5). Healthy P1A 0 ohms, fault 100 kOhms, P1B healthy. Existing ZIP `sf011-listening-ci-final.zip` was found locally, SHA256 `d0e8fb983912869558bf99b42fccaa54e6196086753e3d60169e41e3d31b0a85`, original [CI artifact](https://github.com/amstarhd-dev/parable/actions/runs/43531318919/artifacts/14087574665) may have expired. It includes raw and independently matched files and receipts. Example midpoint raw healthy RMS/peak 0.0248333/0.0995409, faulty 0.0254411/0.1025395; matched healthy gain 2.85079. These are original rendered output values, not a comparison with the reduced graph. No new matching or audio was produced.

The previous Chow audition harness, INITIAL-SCREEN.md, and reported short commit 585f0ad were not located in accessible workspace or searched reachable refs. The 56% result lacks its metric, stimulus, mapping and candidate identity, so cannot be reproduced or attributed here.

## Architectural diagnosis

At [graph a48020f](https://github.com/amstarhd-dev/parable/commit/a48020f766659ec710245f237fbb0e963a586431), `graph.h` instantiates `fitted::Drive(fitted::klon6)`. `fits.h` computes 14 features from input, differences, low/high-pass, rectified and clamped envelopes, combines six fitted nonlinear branches, then five output poles and a 48-frame delay. The graph applies generic input/output gains. This is a fixed-coefficient input/output approximation, with no independently modeled loaded clean/drive circuit, physical gain gang, treble network, diode or P1A contact. Its nonlinearities and memory are fitted features rather than the reference's explicit circuit. Hence it cannot be assumed to track control positions, path phase or fault response. Their audible contribution is **unmeasured**; fixed graph setting, calibration, level matching and transport alignment have not been established. Architecture, controls and scale are all credible causes, not isolated conclusions. No new common-input A/B was generated.

[Embedded Chow source at 2c0414f](https://github.com/AviateAudio/ChowDSP_ChowCentaur/tree/2c0414f3c81089247f1c295b1b1be922410a1fb2) has separate InputBuffer, PreAmpStage, AmpStage, ClippingStage, FF1Current, FeedForward2, SummingAmp, ToneControl and OutputBuffer stages. Its update sums three paths and scales input by 0.5. WDF and biquad headers, omega and Aviate/CMSIS framework dependencies require a host adapter. BSD-3-Clause license is permissive but outside Parable's current MIT/BSD-2 import allowlist. Audit-only here. The original SF-011 Gate 0 identified separate ideal terminations and loading as a limitation for the contact fault. Its source revision differs from this embedded pin, so that observation is a hypothesis requiring explicit verification on the embedded variant. No verified runnable harness was recovered; forced recreation and claims of identical sound were avoided.

[Yeh, Abel and Smith on nonlinear guitar distortion circuit simulation](https://ccrma.stanford.edu/~dtyeh/papers/yeh07_dafx.pdf) provides physically informed circuit simplification and nonlinear discretization prior art. A structured approximation can preserve separately testable clean and driven paths, their gain dependence, mixing and tone, without implying exact circuit simulation.

## Focused host measurement

Reference source is unchanged. GCC Debian 14.2.0, x86_64, `-O3 -DNDEBUG -pg -std=c++17`. Command from repo root, with DI verified by the hash above:

```sh
c++ -O3 -DNDEBUG -pg -std=c++17 -I parable-starter/include \
  parable-starter/tools/soundforge/sf_rec001_profile.cpp \
  parable-starter/src/parable_klon.cpp -o /tmp/sf_rec001_profile
cd /tmp
./sf_rec001_profile /path/to/take03-20s-mono16.wav
gprof ./sf_rec001_profile gmon.out > sf_rec001_gprof.txt
```

One 48,000-frame segment after 48,000 silent warm-up frames, gain/treble/level 0.5, healthy. The script scales the peak **of this one-second segment** to 0.2 V (PCM peak 3201), rather than the original whole-take calibration. It reads this verified canonical 44-byte PCM header, then calls the actual `process`. Measured timed second 0.592286 s, output RMS 0.0530177, peak 0.103301, zero failures. These results are distinct from the original full-take receipt. Combined warm-up and timed segment: 1,152,000 solves, 2,282,040 evaluations, maximum 3 evaluations per solve. gprof sampled both intervals and reported self-time sample 48.25%, evaluate 25.89%, solve 20.00%, process 5.88%, with 0.01 s resolution. Instrumentation and profiler overhead affect timing; not a target estimate or standalone statistical benchmark.

Source inspection shows matrices, FIR coefficients and bias prepared once. Each oversampled circuit step still reconstructs nodes, updates 17 capacitor histories, computes path diagnostics and recomputes path-filter coefficients that depend on fixed prepared rate. Potential savings are hypotheses until separately benchmarked and accuracy-tested. FIR traversal and double precision are other cost contributors, but this gprof run does not isolate them.

Ledger [PR #82](https://github.com/amstarhd-dev/parable/pull/82) ranks Klon P1 with worst host case median 16.939 µs/frame; conditions differ, and neither host timing predicts Cortex-M7 cycles. Physical RAT callback figures do not measure Klon. [PR #86](https://github.com/amstarhd-dev/parable/pull/86) reports board measurements pending. No actual Klon or whole-chain Seed3 timing is established.

## Next experiment and gates declared before measurement

First test behavior-preserving preparation of the fixed path-filter coefficients and, separately, diagnostic-only computations where callers do not need them. Preserve the reference as oracle, change one operation family per comparison. Require exact deterministic output for operations that can preserve evaluation order; if arithmetic order changes, define and review numerical limits before rendering, retain raw and matched outputs and test all reference/SPICE gates. Measure full processor host and actual Seed3 callback on identical input and settings. If the measured gain is insufficient, evaluate a separate structured gray-box with independent clean and driven contributions and coupled Gain, tone and output controls. Do not infer savings from operation counts.

Before hearing either candidate, require low/mid/high Gain and tone/level endpoints, raw gain/phase and transient measurements, quiet/hard attacks and dyads on two DI sources, matched and raw A/B with transport delay documented, no nonfinite output, bounded reset/control moves, and hot high-frequency alias comparison. Founder should assess body, chime, attack and cleanup blind or level-matched, with an explicit acceptable/not-acceptable decision at each gain. A later fault ticket must demonstrate the 0-to-100 kOhm P1A loading change at low and high Gain and distinguishability from healthy, including phase. Set quantitative tolerance in a reviewed test plan **before** collecting candidate results, rather than choosing a threshold after seeing them. Preserve the original independent SPICE and golden tests. No sample-exact requirement for a deliberately different gray-box.

At 480 MHz, 48 kHz and 48 frames, provisional drive goal 10–20% means 48,000–96,000 cycles; exceptional 33% means 158,400 cycles. Whole-patch provisional 70% means 336,000 cycles, including routing and overhead. These are proposed ceilings, not measured outcomes. A candidate can meet isolated cost and still fail the whole patch. Founder listening, physical board timing, alias analysis, fault implementation and independent engineering review remain pending.

Transferable finding: fixed-control fits can discard the coupled path and control behavior that defines a voice. Preserve and measure those relationships before deciding which nonlinear detail to simplify.
