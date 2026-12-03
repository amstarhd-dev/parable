# IBM patent amplifier physical-credibility study

This report compares a circuit reference the founder already finds musically
compelling with a more constrained model. The source is Figure 4 of IBM's
US3417202A, in voice recording mode. This is evidence about a candidate
mechanism and its parameter sensitivity. The historical production unit,
physical device survivability, and a definitive sonic reference are open.

## How it compares with a stock 211 hypothesis

The patent T1 and T2 stages are followed by one T3 transistor on a single-ended
transformer primary. T1 also accepts the playback head in the alternate relay
state. The stock 211/213 diagnostic sheet confirms broad path and mode switching
and labels four stages. It does not show a component-level four-stage board.
The extra potential stage, physical record slide switch, tape bias type and
bias source do not follow from the patent. In the patent, the recording output
feeds the head and the erase circuit has a separate winding and drive. An
erase oscillator is not evidence of the exact bias current or a speaker monitor.
The earlier file comparison is documented in [provenance](PROVENANCE.md).

The simulated voice band is real in this experiment. The 50% control response
peaks at about 1.05 kHz and remains within 3 dB of it over sampled points
289–3,170 Hz. The nominal source sees a 2.21 kΩ small-signal mic input at 438 Hz.
An unbuffered pickup would interact with that finite load and its own
inductance/cable capacitance. The source test varies resistance from 180 to 600
and 6 kΩ. It cannot substantiate passive pickup tonal loss as a function of
frequency. Electrolytic ageing, switch oxidation, line safety and routing a
real speaker output to an interface are parts of bench qualification and have
not been added as sound design.

## What changed

- The frozen circuit and both listening references are protected by content
  hashes and travel together in the nested original ZIP. The new branch only
  adds a separate refinement folder.
- The output device retains an effective C–E breakdown branch anchored to the
  actual published 2N176 shorted-base point. Added C–B and B–E currents connect
  across real device terminals. The C–B branch uses the effective internal
  base through 10.1 Ω, so reverse current can feed bias as well as limit a spike.
  Parameter ranges cover the uncertainty in nominal C–B and E–B knees. Their
  exact curves and how they interact with the effective C–E branch are unknown.
- Driver and output magnetics keep both loads and the T2 feedback path. They
  model primary-referred leakage, winding resistances, DC-coupled flux history,
  and a rising magnetizing-current curve through the knee. A leaky magnetic
  play operator and additional core-loss path are included only as a separate
  sensitivity. They are not required to render the refined reference.
- Output voltage, terminal power and reversible branch conduction are measured
  independently. Saturation recovery refers to the model's BJT charge and actual
  coupling/bypass histories. Electrothermal screening uses temperature sweeps
  and a range of explicit mounting resistances rather than assuming a measured
  heatsink or attaching a destructive shutdown to the audio path. The SPICE
  temperature setting is global and held constant during each run. It leaves
  pulse-by-pulse junction heating outside the model.

No instability is hidden behind a limiter, clipper or output EQ. The acoustic
transducers and Magnabelt are outside the simulated listening path.

The breakdown ablations already answer an architectural question. At 30 mV,
removing every breakdown branch leaves 63.6% 440 Hz THD and lets the modeled
reverse C–E voltage reach 106 V somewhere in the multi-tone probe. The refined
case measures 49.4% THD and 30.1 V peak reverse C–E. Removing core saturation
alone leaves about 49.4% THD in that particular tone, with breakdown still
active. The underlying amplifier can therefore generate severe distortion
without either reverse conduction or saturating iron being the sole cause.
The tested C–E branch is the main control on transient voltage and changes
the clipping signature. The C–B and B–E branches alter the feasible voltage
envelope and base-current route. Their isolated effect on this 440 Hz THD
statistic is small. The matched guitar files let the founder evaluate whether
the distinct signatures matter musically.

## Results

### Native record control sweep

All eight specified RMS input levels were applied at three electrical wiper positions.
The main sweep measures four isolated frequencies plus 400/540 Hz two-tone and
strong-to-weak recovery. Peak stress can occur away from 440 Hz. The table
summarizes the middle gain. See the JSON/CSV for all gains and stress windows.

| RMS input | Tap at 440 Hz | Gain change | THD | Q3 mean | Highest C–E branch current across the multi-tone probe |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.1 mV | 0.173 V RMS | +0.0 dB | 2.3% | 1.58 W | 0.0 mA |
| 0.3 mV | 0.535 V RMS | +0.3 dB | 8.2% | 1.56 W | 0.0 mA |
| 1 mV | 2.138 V RMS | +1.7 dB | 21.9% | 1.33 W | 48.6 mA |
| 3 mV | 3.571 V RMS | -4.2 dB | 51.2% | 0.77 W | 139.2 mA |
| 10 mV | 3.925 V RMS | -14.1 dB | 57.5% | 0.40 W | 345.7 mA |
| 30 mV | 3.666 V RMS | -24.0 dB | 49.4% | 0.35 W | 380.2 mA |
| 100 mV | 3.965 V RMS | -34.2 dB | 59.4% | 0.44 W | 360.5 mA |
| 300 mV | 3.786 V RMS | -44.7 dB | 72.9% | 1.02 W | 348.2 mA |

[Operating envelope figure](evidence/envelope.png) · [Full tone, stress and recovery data](evidence/measurements.json) · [Tonal grid CSV](evidence/operating-envelope.csv) · [AC response](evidence/small-signal-ac.csv)

### Mechanisms and robustness at 30 mV

Ablations use the same network and source and vary one named mechanism or family. The
combined-low and combined-high runs then change device, winding and breakdown parameters
together. Samples described as past the core knee report flux, not electrical failure.

| Model | 440 Hz THD | 440 Hz gain | Peak Q3 reverse C–E | C–E event energy |
| --- | ---: | ---: | ---: | ---: |
| sweep-g0.5-30mV | 49.4% | 40.7 dB | 30.1 V | 3.884 mJ |
| core off | 49.4% | 40.7 dB | 29.5 V | 4.982 mJ |
| ce off | 63.0% | 41.0 dB | 42.7 V | 0.000 mJ |
| cb off | 49.4% | 40.7 dB | 30.1 V | 3.889 mJ |
| eb off | 49.4% | 40.7 dB | 30.1 V | 3.888 mJ |
| all breakdown off | 63.6% | 41.0 dB | 106.1 V | 0.000 mJ |
| devices low | 48.4% | 40.7 dB | 30.0 V | 3.469 mJ |
| devices high | 50.5% | 40.7 dB | 30.2 V | 4.124 mJ |
| turns low | 48.8% | 41.8 dB | 30.0 V | 2.871 mJ |
| turns high | 50.4% | 37.8 dB | 30.2 V | 5.192 mJ |
| inductance low | 52.3% | 40.4 dB | 29.7 V | 3.113 mJ |
| inductance high | 46.3% | 40.7 dB | 30.0 V | 4.660 mJ |
| lossy windings | 61.0% | 38.3 dB | 29.3 V | 1.122 mJ |
| saturation early | 46.8% | 40.6 dB | 30.1 V | 3.535 mJ |
| saturation late | 49.4% | 40.7 dB | 29.6 V | 3.875 mJ |
| breakdown low | 46.6% | 40.6 dB | 28.1 V | 4.311 mJ |
| breakdown high | 58.4% | 40.9 dB | 36.0 V | 2.846 mJ |
| combined low | 46.6% | 41.5 dB | 27.6 V | 2.479 mJ |
| combined high | 60.4% | 38.4 dB | 36.1 V | 4.736 mJ |
| storage low | 49.9% | 40.7 dB | 30.2 V | 4.496 mJ |
| storage high | 48.2% | 40.8 dB | 29.9 V | 3.012 mJ |
| hysteresis and loss | 48.4% | 40.6 dB | 30.0 V | 3.121 mJ |

Across the tabulated 30 mV variants the 440 Hz harmonic distortion spans 46.3–63.6%. This establishes a robust nonlinear region, with the specific breakup, peak voltage and loudness dependent on device and magnetic assumptions.
The nominal two-tone 140 Hz difference product is -15.9 dB relative to the larger fundamental. Independent tone measurements do not establish which variant sounds best.
The nominal 30 mV multi-tone run reaches 380 mA in the C–E branch, 2.49 mA in C–B, and 0.09 mA in B–E. The largest nominal C–E event above 1 mA is 3.884 mJ and the longest sampled event above that threshold is 1344 µs. Those maxima need not occur on the same event. The Q3 terminal power calculation sums both collector and base terminal contributions. Event energy uses the branch current times terminal voltage as a proxy. Intrinsic base resistance makes the C–B and B–E proxies approximate.

At 30 mV, the 0–5 ms output RMS is 4.16 V and the 100–150 ms value is 3.67 V in the 440 Hz attack probe. The T2 emitter moves about 0.11 V and the T3 bypass bias about 0.11 V during its steady burst. The immediate following weak probe is louder while the circuit rings and re-biases. By roughly 25–50 ms it returns near the prior level. This fixture does not support sustained weak-note suppression or a generic gated decay. Storage, winding flux and coupling recovery have separate observables. The hypothetical hysteresis plus loss case changed riff waveform RMS by about 28% after level matching but broadband level by only 0.31 dB. It remains a sensitivity case pending measurements of the actual core and musical evaluation.

[Attack and recovery windows](evidence/dynamics.json)

### Junction calibration and electrothermal screen

The 2N176 surrogate delivers 0.485 A at the published 0.5 A class-A voltage point. Its DC beta at the separate 2 V/0.5 A condition is 49.3, compared with RCA's 63. That mismatch is retained as a model limitation. The published points bound the surrogate; they do not fit the whole BJT curve.
Base and emitter shorted, the modeled collector current is 334.3 mA at 30 V against a 330 mA test point. At the same voltage, 30 Ω, 300 Ω and effectively floating base returns give 341.8, 417.9 and 449.1 mA in this model. The direction follows base feedback; those three values have no device-specific calibration.
Emitter open at 30 V C–B the total current is 1.19 mA against a 3 mA maximum. The C–B current above the rated region is a sensitivity envelope, including the soft knee near the 40 V rating. These tests are not repetitive-avalanche ratings.

The 25 °C idle model dissipates 1.58 W in Q3, rising to 1.97 W at 45 °C. A fixed 25 °C ambient and 15 °C/W flange-to-ambient case, with a 1 °C/W junction-to-flange hypothesis, brackets a junction near 55 °C and a flange near 53 °C. Weakly mounted scenarios rely on a modeled collapse of collector headroom between 65 and 75 °C to find an equilibrium. That change is not a verified protective mechanism. The 65 and 75 °C full transients failed to converge in the initial precision sweep. A degraded heat path at 45 °C ambient can put the device above the flange rating if the cold power persists. Treat operation in that scenario as potentially destructive. Instantaneous dissipation and event energy still require repetitive-pulse SOA data, which were not recovered. The model has no second breakdown, latent degradation or irreversible device state.

[Device fixtures](evidence/junction-fixtures.json) · [Base impedance sweeps](evidence/junction-sweeps.csv) · [Thermal scenarios](evidence/thermal-idle.json)

### Audio choices

- **03-refined-30mV**. Peak C–E and C–B branch currents across guitar excerpts 411.0 and 5.7 mA. Highest sampled Q3 power 14.48 W. Maximum 25 °C/15 °C/W fixed-power flange proxy 39.6 °C.
- **04-lower-stress-0p3mV**. Peak C–E and C–B branch currents across guitar excerpts 0.0 and 0.0 mA. Highest sampled Q3 power 3.27 W. Maximum 25 °C/15 °C/W fixed-power flange proxy 48.6 °C.
- **05-extreme-300mV-stress**. Peak C–E and C–B branch currents across guitar excerpts 409.6 and 11.6 mA. Highest sampled Q3 power 13.69 W. Maximum 25 °C/15 °C/W fixed-power flange proxy 37.7 °C.
- **08-lower-stress-1mV**. Peak C–E and C–B branch currents across guitar excerpts 57.7 and 0.0 mA. Highest sampled Q3 power 5.17 W. Maximum 25 °C/15 °C/W fixed-power flange proxy 47.1 °C.

The refined 30 mV guitar render has 3.128 V RMS at the tap, compared with 3.138 V for v2. The waveform RMS difference after equalizing level is 91.4% of the normalized reference. Similarity in output level gives no basis for declaring sonic equivalence. The frozen counterpart remains available for the founder's choice. Raising the input to 300 mV at 80% control raises tap RMS only slightly and retains repetitive current pulses.


The lower-stress 0.3 mV version is the first candidate for listening with a credible thermal path. The 1 mV version lets the founder trade extra breakup against more electrical stress. No render has demonstrated physical survival. The 300 mV file deliberately preserves the severe case as an experimental sound.

[Individual fixed- and matched-gain WAVs](AUDITIONS.md)

### Numerical evidence and remaining gate

- refined halfstep relative waveform RMS against the 96 kHz nominal trace: 0.083%.
- refined highrate relative waveform RMS against the 96 kHz nominal trace: 0.674%.
- 52 completed runs reported. 2 unsuccessful cases recorded.
  - temperature 65C
  - temperature 75C
- Frozen audio byte equality, WAV format, individual link and archive consistency are checked by the publication procedure.
- Five focused baseline Debug CTest checks passed on commit 767a3c402b972fc20df8aea0729adf794f4b7a38, the production-tree parent of the frozen experiment. Those covered core validation, the lab utilities and registry, negative manifest tests, and preservation of LabRAT output. The refinement only adds offline research files.

The smallest physical discriminator is a correctly isolated, flange-instrumented equivalent stage with a known transistor, winding impedance and original load. Measure DC bias and low-level gain first, then capture simultaneous emitter, base and collector waveforms and current on short stepped bursts. Start inside the device's operating ratings. The quantities to qualify are repeatable reverse pulses, peak and case temperature, and recovery. A known production board plus DC-biased winding and semiconductor measurements would be needed to promote a later model to a production-unit reproduction.

No physical IBM unit, target hardware, callback performance or founder audition of the refined takes was measured in this increment.
