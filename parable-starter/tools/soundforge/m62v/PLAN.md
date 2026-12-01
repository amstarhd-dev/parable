# M62V nominal circuit experiment

Use the Shure M62V Figure 6 circuit in the engaged position, 9 V battery,
18-inch Distance, input level 10, HI winding port boundaries, 150 Ω source,
and 47 kΩ loads. The active-stage wiring and passives come from Figure 6.
The transformer winding parasitics, individual semiconductors, and the
interrupted prototype's calibration are unavailable. The nominal
semiconductor parameters are declared in the netlist. Do not tune to the
reported 29% THD or 164 ms from the interrupted run.

Use ngspice as the independent integration and device-model comparison.
Compare MIC and AUX independently in voltage units. The AUX overload target
is clear repeatable departure from clean gain at strong drive, with at least
10% THD at a stated condition and substantially lower MIC distortion.
Use raw low-level, limiting and overload sweeps. Measure 20 dB step recovery
with the first 1 ms window to stay within 2 dB of the long-window level.
Measure convergence at the overload spot with max time step halved.

The native baseline retains the complete electronic branch topology with a
preordered sparse Newton solve and tabulated or range-reduced junction laws.
Compare at 48, 96 and 192 kHz. Use the SPICE sweep as validation, including a
997 Hz overload spot, and independent interleaved frequencies and levels if a
runtime approximation is selected. Favor 2 dB and 20 degrees on H1,
6 dB on individual harmonics within 40 dB of H1, and 10% or 10 ms
whichever is greater on recovery. Archive failures as well as passes.
Report alias against a higher-rate digital diagnostic independently of
same-order harmonic fidelity. Any input/output resampler adds its actual
transport, and there is no fitted post-EQ or level matching for metrics.

Treat 120,000–144,000 cycles as 25–30% of a Seed3 peak 480,000-cycle
callback at 480 MHz, 48 kHz and 48 frames. Use linked Thumb/VFP instruction
replay to screen feasibility. Even an ideal two-instruction-per-cycle bound
excludes candidates above 288,000 instructions. Only a physical timing
receipt can establish the target. Avoid a board build if the measured
instruction floor already exceeds it. Keep the lab separate from the
existing behavioral Capricorn voice and any production paths.
