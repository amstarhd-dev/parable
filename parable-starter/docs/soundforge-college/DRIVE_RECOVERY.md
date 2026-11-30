# SoundForge drive recovery

## Klonification after SF-REC-013

Klonification uses a trustworthy, expensive reference as a **virtual
measurement specimen**. The goal is an economical behavioral model that
retains the audible relationships, controls and dynamic memory. A candidate
can use different native states, discretization, oversampling and nonlinear
arithmetic from its specimen.

This supersedes the default exact-topology, capacitor-state-retention, solver
and sample-rate requirements used in REC-009 through REC-012. Their models,
measurements and founder decisions remain historical evidence. Where an
algebraic reduction achieves the same fidelity at a competitive cost, it is
still a valid candidate. Optimization of a faithful solver is a separate
experiment and needs its own evidence of a feasible cost reduction.

1. **Freeze the specimen and gates.** Record exact source/fixtures, controls,
   evidentiary limits, the processing budget and the independent holdout.
   Freeze audible comparison thresholds and known transport before fitting.
2. **Interrogate the specimen.** Probe low-level complex responses at
   internal and output nodes. Vary drive, amplitude and frequency to measure
   compression, harmonic magnitude and phase, and intermodulation. Use loaded
   branch measurements to locate the nonlinearity. Use bursts, steps and
   conditioning/recovery tests to determine which memory affects the output.
3. **Begin with the cheapest causal model supported by those measurements.**
   Use stable, low-order linear sections around topology-informed nonlinear
   maps where the evidence supports that structure. Model a physical fault
   at the affected relation. Add memory, poles or antialiasing only to
   address a specific deficiency. Preserve the original reference and
   archive failed candidates and the reason they failed.
4. **Validate independently of identification.** Use held-out controls,
   calibrated tones and transients, meaningful harmonic and alias limits,
   safety checks, and raw and level-matched blind guitar. Report the
   reference's own limits. Internal traces help explain errors. Use
   independent circuit evidence where available, with units and bandwidth
   explicit. The founder's listening judgment is required for approval.
5. **Gate cost independently.** A linked kernel can rule out a candidate, and
   host or emulated timing can help prioritize. Actual native callback
   measurements are required for hardware cost. A single-effect measurement
   supports an isolated audition. Whole chains need separate admission.

A reviewer should challenge any decision to preserve a reference
implementation detail in a shipping model. Identify the measured behavior
it buys, the cheapest credible way to reproduce that behavior, and the
physical cost evidence still needed. Escalate material quality/cost
tradeoffs to the founder.

## Recorded examples

- SF-REC-015 used loaded phase, current and capacitor observations to
  model the V3's four-stage cascade. Source exchange isolated a
  high-frequency level error to the first interstage load. A single
  same-tick base prediction improved that load and cleared the
  independent host screens while retaining the frozen fault result.
  [Report](../../tools/soundforge/sf-rec015/REPORT.md)

- SF-REC-014 identifies loaded LabRAT behavior through complex stage
  sweeps and controlled state interventions. The cheaper 2× realization
  missed the alias gate. A 4× realization of the same fitted model kept
  the frozen reference alias floor and advanced to an isolated bench trial.
  [PR #118 report](https://github.com/amstarhd-dev/parable/blob/cbca296b0d3d0f7c1c0b49dd13d89d4b7d4092b5/parable-starter/tools/soundforge/sf-rec014/REPORT.md)
- SF-REC-013 identifies a loaded TS808 feedback-port law, then adds one
  effective feedback memory term and a narrower reconstruction filter after
  the first model misses held-out phase and spectral checks.
  [PR #116 report](https://github.com/amstarhd-dev/parable/blob/1c5c4429d4c341a04370901db082ae14b9deadb1/parable-starter/tools/soundforge/sf-rec013/REPORT.md)
- The original Klon and RAT recovery procedures, including exact algebra
  and execution profiling, remain in the historical college record.
  [REC-011 record](https://github.com/amstarhd-dev/parable/blob/b7abf10c2c59a0ed3b19fd6477fc04dab0b42be9/parable-starter/docs/soundforge-college/DRIVE_RECOVERY.md)
- REC-012 documents the earlier TS808 history, including AA1/AA2 probes
  and the 10× model's host fidelity and ARM cost.
  [REC-012 measurements](https://github.com/amstarhd-dev/parable/blob/16ab294977063619613e2706324e21b8ddea5d02/parable-starter/tools/soundforge/sf-rec012/REPORT.md)
