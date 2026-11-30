# SF-REC-013 preregistration

Use the immutable SF-010 source and fixture files from main 767a3c402b972fc20df8aea0729adf794f4b7a38, byte-equal to their PR #52 versions. The previous 10× port is a historical experiment. The new model targets audible output, mapped controls and consequential memory. Compare internal traces to identify cause and explain residuals. Internal-node agreement is diagnostic. Keep the original ngspice and circuit-exact acceptance results visible.

## Identification and independent checks

Train only on the 768 kHz SF-010 circuit driven by low-amplitude log-spaced tones (31–13,733 Hz), amplitude sequences at 137/719/2,713 Hz, quasi-static feedback-port samples at 137 Hz, a 463/1,273 Hz intermodulation pair and synthetic 331/1,651 Hz bursts. The fit uses the held input node, clip, Tone and jack ratios plus diode gap/current. Tone and Level anchors and all held-out conditions are defined in code. Fit the measurements without selecting coefficients from the held-out output.

Validation uses the unmodified SF-010 48 kHz 16× output and the conventional REC012 grid (200/1k/7.3k with 0.005/0.05/0.4 V, 700/1,100 Hz two-tone, separate per-control FFT alias probes and attack envelope). Add independent interior knob combinations and the licensed take03, which is excluded from fitting. Maintain:
- H1 ≤2 dB and ≤20 degrees for reference peaks above −70 dBFS after known transport.
- H2–H9 and named IM products ≤6 dB when they exceed −40 dBc and −75 dBFS peak in either path. Attack, conditioning/recovery and raw DI RMS windows ≤2 dB above −80 dBFS.
- Absolute summed nonharmonic RMS ≤−60 dBFS through 4.4 kHz and ≤−45 dBFS above that. Relative cap max(reference, −75 dBFS)+6 dB. Use coherent odd-bin tests, retain per-case outcomes and distinguish reference-inherent failures.
- Hard 0.8 V/10 kHz start/stop at Drive 1, Tone .5, Level .5. Compare normalized jack output after only transport, with the same H1/phase and 2 dB envelope limits. Also require a peak waveform residual ≤max(0.0025 FS, 20% of the reference peak) over the entire trace. Report comparison to the independent original ngspice trace separately. This replaces the circuit-exact absolute 1 mV terminal gate with an output waveform gate applicable to a different rate path, with no gain or phase fitting.
- No false nonfinite output or uncontrolled output, no ordinary spontaneous reset or clamp, exact Level 0, stopped silence and deterministic reset, and explicit containment of invalid and overload input. Report raw gain, clipping and overload divergences separately. No fast math.

Begin with the measured input shape, one selective feedback state feeding a fitted loaded monotone inverse, AA1 at 2×, and fitted active Tone and Level transfers. A second architecture is allowed only if the first leaves a measured gap and characterization identifies an economical remedy. There is no mandatory device-state, integration or oversampling parity. Prior probes give cost context and a fixed-control comparison only. The open-D2 oracle stays frozen. Do not fit a different tone/input/output path to the fault.

Cost and sound are independent. The ideal dual-issue lower bound of linked Cortex-M7 instructions can rule a candidate out but cannot predict physical cycles. The preferred budget is 96,000 peak cycles, with 158,400 exceptional and contingent on whole-chain evidence. An independent listening pass is mandatory for approval. A blind host comparison may be published with failed gates clearly marked. Flash kit only when both fidelity and plausible cost qualify.

## Second candidate after the first held-out screen

A cleared the hard-output criterion but missed quiet high-Drive phase at 7.3 kHz and passed energy above the frozen reference passband. The fitted reference port has a measurable dynamic admittance. B retains one backward-Euler feedback-voltage history (reusing the saved AA1 endpoint) and implements the reference's physical 19.2 kHz reconstruction bandwidth with a 97-tap-at-96 kHz scaled Blackman FIR, 48.25 base frames including AA1. All fitting stays on the frozen training inputs and all output thresholds stay fixed. No additional candidates.
