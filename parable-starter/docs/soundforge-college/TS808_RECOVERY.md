# SoundForge college — TS808 recovery

SF-REC-012 starts afresh from main and builds on the experiment methods in
the [RAT/Klon recovery note](https://github.com/amstarhd-dev/parable/blob/b7abf10c2c59a0ed3b19fd6477fc04dab0b42be9/parable-starter/docs/soundforge-college/DRIVE_RECOVERY.md).
The complete decisions and raw data are in the [TS808 report](../../tools/soundforge/sf-rec012/REPORT.md).

1. **Look for the cheap model you already have.** The three antialiased bench
   variants passed the fixed-control alias test, including the 12.28% historical
   2×. Timing scope and sound scope differ. Check exact source, supported controls,
   and the ADC/synthetic stimulus before treating a timing result as a baseline
   for the instrument.
2. **Isolate the loaded port.** The two amplifier laws are affine for each
   region pair. Eliminate them to solve the monotone diode residual, then feed the
   device current back into both amplifier voltages and all original capacitor
   companions. Work from the topology, so a Klon circuit or a RAT static diode
   table does not get substituted for TS808 feedback.
3. **Inspect topology before accepting dense arithmetic.** The buffered TS808
   contains a tridiagonal passive chain, including Tone and Level. The equivalent
   prepared LU pass preserves the dense compact sound within 15 parts per billion
   peak. Port and circuit rates are separate choices. Observe the hard SPICE
   trajectory at every native tick as well as comparing the audio-band spectrum.
   4× and 8× missed the hard case despite often passing alias, tone and attack.
4. **Keep admission measurable.** 10× with the 2×/5× cascade clears the declared
   fidelity gates. Its linked Cortex-M7 instruction count rules out the
   20% callback target for this build. Bench timing can still inform where
   to partition the model. The earlier bright-Tone 4× alias miss, the failed
   hard transient, and the two flash overflows should stay in the record.
   Each ruled out an otherwise plausible shortcut.

The engineering session took about 33 minutes through the first verified
report and package preparation, with source audit, measurement and builds
overlapping. This excludes publication transfer and any founder bench time.
