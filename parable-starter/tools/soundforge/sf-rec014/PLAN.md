# SF-REC-014 frozen plan

Base main 767a3c402b972fc20df8aea0729adf794f4b7a38. Immutable original:
LabRAT PR13 0a8e5a598fb34682771a0e645fdc7b225a7b8c90. Independent
listening anchor: PR110 406d9259cdda4be85b3b12b47f8945bcc5b48c76 4x,
checked against the original. Apply the REC013 measurement-first method.

## Identification split

Probe the original 384/768 kHz internal equations and compare selected
points at 192/384/768 kHz. Frozen playback is the complete 4× processor
at 48 kHz. Calibrate in centered model volts, and divide jack volts by
four for playback. The fitted complex traces are low-level swept tones
with 31 points from 30 Hz to 18 kHz plus electrical knees, and separate
Distortion and Filter anchors 0,.125,.25,.5,.75,.875,1. Multilevel tones
are 0.009, 0.085 and 0.58 V peak across .10/.45/.95 Drive; use Filter .42
for this series. Independent filter sweeps at low level and at a measured
clipping point. Characterize amplitude and time at 173, 967 and 2713 Hz
and at 251/1733 Hz conditioning/step. Train the nonlinear relation on
loaded current and voltage, and use limiter and coupling traces to
decide which memory is necessary. Document reference-relative and DC
conventions explicitly. Fault captures inform future topology only.

Hold out REC011 exact alias grid and its original 233/997/7,777-family
validation signals (see independent screen code), interior controls,
new attack/step sequences, hostile input and licensed take03. Never fit
or select coefficients from guitar. Compare both playback references.
Keep thresholds fixed even if the result fails. Known transport only,
no level/phase fitting in raw outputs.

## Prospective output gates

- H1 within 2 dB and 20 degrees for reference peaks >=-70 dBFS. H2–H9
  and defined intermod products within 6 dB when above -40 dBc and
  -75 dBFS peak in either path. Measure only unique in-band bins.
- Attack, conditioning/recovery and raw DI window RMS within 2 dB at
  reference windows >=-80 dBFS. Check stopped silence, Volume zero,
  repeatability, bounded overload, invalid-input isolation and ordinary
  no-clamp/no-reset for the candidate.
- REC011 coherent alias grid is the 189 exact cases: three Distortions,
  three Filter settings, three amplitudes and seven frequencies (311 Hz
  to 23.033 kHz). The nonharmonic RMS absolute ceilings are -60 dBFS
  through 4.4 kHz and -45 dBFS above. No new absolute misses on either
  reference and no relative misses (+6 dB over max(reference,-75)).
  Report inherited and remaining shared misses explicitly.
- Report rail / slew engagement, installed filter load and coupling
  changes as node diagnostics. Keep the independent original ngspice
  circuit validation.
- Established cost preference <=96,000 physical callback cycles
  (48–72k ideal), exceptional <=158,400 with chain evidence pending.
  Linked M7 instructions provide only a lower bound under ideal
  2-issue. Hardware kit only when the host gates and cost case qualify.
  Founder listening remains a distinct gate.

Start with one low-order topology-informed amplify/limit/load model
running at 2×, with the measured 19.2 kHz transport bandwidth.
A second candidate is allowed only to remedy an observed limitation.
