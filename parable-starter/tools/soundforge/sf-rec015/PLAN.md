# SF-REC-015 frozen identification split and gates

Main 767a3c402b972fc20df8aea0729adf794f4b7a38. Frozen original SF-009
bdecc9db45806db6befcb34fbc064671e5146788, normal healthy full 48 kHz
4× playback. The 192/384 kHz native 1× diagnostic paths expose internal
samples before the two 193-tap FIRs. Input is volts with ±1 V containment;
jack playback is V/9. References to physical voltages are the virtual
circuit's model units. Independent SF-009 SPICE evidence stays pinned.

Identification uses coherent 31-point log sweeps from 30 Hz to 18 kHz
plus poles and scoop spots, controls varied independently at 0, .25,
.5, .75, 1, and multilevel sweeps at drive .18/.55/.92 and commanded
.0013/.047/.41 V peak. Drive is named Sustain in all receipts. Separate
saturation series at 173/967/2,713/13,931 Hz, two-tone 563 + 1,583 Hz,
loaded port samples, 251 Hz conditioning, 1,733 Hz probe, step and
slow decays. Characterize healthy and the 2.2 MΩ fault with the frozen
SF009 stimulus. No candidate fault implementation.

Independent output screen uses 200/1,000/7,300 Hz and additional
233/997/7,777 Hz interior points, 700/1,100 Hz IM, low/mid/high Sustain,
Tone endpoints and interior, assorted Volume settings, step and
soft/hard gated bursts, alias grid and real DI. No guitar is used for
fitting. Known FIR transport only. No gain or delay fit. Each gate is
evaluated per case; no averaging of failures.

- H1 within 2 dB and 20° if reference peak >=−70 dBFS. H2–H9 and unique
  in-band IM products within 6 dB if above −75 dBFS and −40 dBc in either
  output. Attack, recovery, sustain, decay and raw DI RMS stay within 2 dB
  for reference windows >=−80 dBFS.
- Coherent high-frequency multilevel alias grid uses 8,192 frames, seven
  odd fundamental bins (53, 127, 379, 741, 1245, 2053, 3931), three
  Sustain, three Tone and three calibrated peak amplitudes. Exclude DC
  and all natural in-band harmonic bins. No new absolute misses (−60
  dBFS through 4.4 kHz, −45 above), and no relative misses (6 dB above
  max(reference, −75 dBFS)). Report the inherited count.
- Stable finite output with contained nonfinite/overload, deterministic
  reset and stopped silence, exact Volume 0, no normal resets or
  output clamps. Report raw quiet/probe and bypass RMS separately, and
  independently compare the candidate with the existing SPICE jack
  evidence, stating bandwidth and rate differences.
- Cost is a separate gate, preferred <=96k physical cycles, 48–72k
  ideal, <=158.4k experimental only with chain evidence pending. A linked
  ISA ideal lower bound is not physical timing. Flash kit requires both
  fidelity and plausible cost. Blind auditions may be provided for a
  failed candidate with that status prominent. Founder listening is
  mandatory before sound approval.

Cheapest plausible first: local loaded transistor/clipping maps and
stable memory in the measured causal order. One targeted correction at
most, selected after reading the residuals. Retain raw original checks
and prior negative fault result. No changes to production, sample/patch
contract or founder voicing approval.
