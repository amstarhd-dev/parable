# BG 21 electrical results

**Keep THE DICTAATOR in research.** The documented record-mode AVC gives this candidate a plausible way to change attack and recovery. Actual transformer and SH1 measurements, reproduction of service bias points, and founder listening are still required before a drive decision. The files in this study represent the declared electrical scenarios.

## Bias and linear response

Idle DC markers use volts relative to chassis. The modeled service record/playback rows include the drawn 2 MΩ W19. Both set the C23 node to 300 V.

| Scenario | Rö1/1 plate / cathode | Rö1/2 plate / cathode | Rö2/1 plate / cathode |
| --- | ---: | ---: | ---: |
| 1958 circuit, record | 158.41 / 1.55 | 166.21 / 1.61 | 277.96 / 2.64 |
| 1958 circuit, playback | 158.24 / 1.55 | 166.07 / 1.61 | 277.96 / 2.64 |
| Service circuit, record | 158.39 / 1.55 | 174.01 / 1.67 | 277.84 / 2.64 |
| Service circuit, playback | 158.24 / 1.55 | 173.90 / 1.67 | 277.84 / 2.64 |
| Service sheet, record | 140 / 1.1 | 145 / 1.1 | 260 / 1.8 |
| Service sheet, playback | 160 / 1.3 | 160 / 1.45 | 285 / 1.8 |

At idle the modeled output tube draws 8.82 mA and dissipates about 2.43 W in the 1958 case. That is close to RFT's 2.5 W per-section rating. A lower 270 V HT case puts the same model at 1.95 W at idle. The ECC81 equation gives 8.18 mA at the data sheet’s second typical point (200 V, −1.5 V), compared with 8.5 mA published. The circuit model misses the published service cathode bias by about 0.84 V at the output stage, and the service record plate by about 18 V. Unknown winding resistance and device variation remain consequential. These discrepancies are evidence against treating the scenarios as a calibrated production recorder.

Monitor voltage gains in dB at small signal, interpolated between sweep points. Record input is the modeled open-circuit crystal source. Playback input is the modeled open-circuit SH1 head voltage. The two mode gains use different input boundaries.

| Scenario | 100 Hz | 500 Hz | 1 kHz | 3.5 kHz | 6 kHz |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1958 record | 31.0 | 52.2 | 54.5 | 57.6 | 56.8 |
| 1958 playback | 62.5 | 73.6 | 73.9 | 70.1 | 60.4 |
| Service record, 2 MΩ W19 | 25.5 | 45.2 | 48.0 | 50.5 | 50.4 |
| Service playback, 2 MΩ W19 | 58.6 | 68.6 | 69.0 | 66.1 | 57.2 |
| Service record, W7/W19 change note | 26.8 | 47.0 | 49.7 | 52.3 | 52.1 |

The article's 500–3500 Hz ±5 dB specification describes the complete recorder. The audio circuit sweeps include an electrical load and do not measure the tape or speaker response.

![Monitor transfer and burst recovery across the declared scenarios](evidence/response-recovery.png)

## Recovery time constants

With Gr1 inactive and W1/W5 unloaded, the W7/W23/C12/C13 network has 0.146 s and 0.854 s time constants in the 1958 circuit. Using the service change note's 3 MΩ W7 gives 0.209 s and 1.791 s. These are the inverse magnitudes of the two eigenvalues of the linear RC system. In an active circuit the diode, grid currents, source impedance and coupling-capacitor charge also affect recovery.

## Overload, intermodulation and recovery

Tones start at zero phase and run for 1.4 s. Analysis uses the final 200 ms at 48 kHz,
with up to ten coherent harmonic bins below Nyquist. The transient solver uses an
8 µs maximum step. Input levels in the electrical tone sweep are peak volts.
The guitar cases below use RMS volts per excerpt. These are end-window results.
Gain can continue to change as the AVC and coupling capacitors settle.

| 1 kHz record input | Monitor fundamental | Gain | THD | Mean AVC return | Head fundamental |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3 mV peak | 0.640 V peak | 46.58 dB | 0.59% | -3.453 V | 9.07 mA peak |
| 30 mV peak | 0.649 V peak | 26.70 dB | 39.94% | -3.612 V | 9.20 mA peak |
| 300 mV peak | 0.127 V peak | -7.47 dB | 103.18% | -3.767 V | 1.80 mA peak |

From 3 to 300 mV peak, 1 kHz monitor gain falls 54.06 dB.
At 30 mV peak, opening Gr1 changes the monitor fundamental from 0.649
to 4.221 V peak and the mean C12 node from
-3.612 to -0.026 V.
The 300 mV tone reaches 1508 V plate-to-cathode in
the linear transformer model, far beyond the RFT published voltage ratings. Its
harmonics and deep gain collapse are diagnostic of this scenario's overload.
Two equal 1.0 and 1.2 kHz tones at 15 mV peak each produce 14.14% IMD3
by quadrature magnitude of 800 and 1400 Hz relative to the two fundamentals.
The 30 µV playback head-source tone at 270 V HT produces 0.139 V peak at the monitor with 0.44% THD.

The 1 kHz burst changes from 3 to 300 mV peak at 0.2 s and returns to 3 mV at 0.8 s.
The coupled measurements are means over 20 ms windows. Full grids and C4/C5/C8
voltages are in the JSON.

| Window start | Monitor RMS, GR1 connected | AVC return | Monitor RMS, GR1 open |
| --- | ---: | ---: | ---: |
| 0.17 s | 0.8313 V | -2.2579 V | 1.1008 V |
| 0.77 s | 0.0000 V | -7.2133 V | 5.3718 V |
| 0.83 s | 0.0000 V | -6.7827 V | 1.0562 V |
| 1.10 s | 0.0000 V | -5.0125 V | 1.0731 V |
| 1.80 s | 0.4521 V | -3.4549 V | 1.0922 V |
| 2.80 s | 0.4526 V | -3.4534 V | 1.0997 V |

### Sensitivity at 1 kHz and 30 mV peak

| Varied input | Gain, endpoint range | Mean AVC return, endpoint range |
| --- | ---: | ---: |
| HT, 270–330 V | 25.99 to 27.35 dB | -3.911 to -3.313 V |
| Head R/L | 22.01 to 26.76 dB | -3.623 to -3.613 V |
| Tr3 L/DCR/record ratio | 24.15 to 30.05 dB | -3.614 to -3.608 V |
| W20 wiper, 10–55% | 26.27 to 27.00 dB | -3.623 to -3.597 V |
| Ge saturation current | 26.60 to 26.87 dB | -3.612 to -3.612 V |
| Microphone capacitance | 26.48 to 26.63 dB | -3.614 to -3.609 V |
| Grid-current series resistance | 25.24 to 26.70 dB | -3.624 to -3.612 V |
| Service W19 and later W7/W19 option | 23.82 to 24.34 dB | -3.588 to -3.572 V |

## Single-phrase comparison

The sustained-chord phrase with its lead-in and decay, cut at 3.61 s before the next excerpt. These excerpts preserve the samples and gains of the corresponding RMS-matched WAVs.

- [Dry sustained chords](listening/sustained-chords-dry.wav)
- [BG 21 sustained chords at 0.3 mV and 270 V HT](listening/sustained-chords-bg21-0p3mV.wav)

### Higher-input comparison

The same 3.61-second excerpt from the 3, 30, and 300 mV renders. A constant gain per file matches RMS to -30.54 dBFS over the 0.16–3.11 s phrase. The simulated breakup and dropouts are retained.

- [3 mV RMS matched](listening/sustained-chords-bg21-3mV-matched.wav)
- [30 mV RMS matched](listening/sustained-chords-bg21-30mV-matched.wav)
- [300 mV RMS matched](listening/sustained-chords-bg21-300mV-matched.wav)

### Keeping the 300 mV phrase continuous

These ngspice runs use the same sustained-chord source at 300 mV RMS and the same 300 V HT scenario. W20 percentages are electrical wiper fractions. The AVC bypass opens Gr1 in the simulation. The original circuit has no documented AVC bypass switch.

| Model setting | Near-mute windows | Longest run | WAV |
| --- | ---: | ---: | --- |
| 1958 reference, W20 at 25%, AVC connected | 112 | 620 ms | [Reference](listening/sustained-chords-bg21-300mV-matched.wav) |
| 1958, W20 at 10%, AVC connected | 116 | 1,100 ms | |
| 1958, W20 at 1%, AVC connected | 47 | 940 ms | |
| 1958, W20 at 0.3%, AVC connected | 24 | 480 ms | |
| 1958, W20 at 0.1%, AVC connected | 2 | 20 ms | [0.1% W20](listening/sustained-chords-bg21-300mV-stock-0001-matched.wav) |
| Service change, W7/W19 at 3 MΩ, W20 at 25%, AVC connected | 110 | 1,800 ms | |
| 1958, W20 at 25%, AVC bypassed | 0 | 0 ms | [25% W20, bypassed](listening/sustained-chords-bg21-300mV-bypass-025-matched.wav) |
| 1958, W20 at 10%, AVC bypassed | 0 | 0 ms | [10% W20, bypassed](listening/sustained-chords-bg21-300mV-bypass-010-matched.wav) |

The screen used nonoverlapping 20 ms windows starting at 0.16 s in the phrase. It counted a window when the dry guitar was within 30 dB of its loudest window and the output was more than 40 dB below its own 90th-percentile RMS among the dry-active windows. There were 141 dry-active windows. Each WAV uses one constant gain to match the original 300 mV file's phrase RMS, approximately −30.55 dBFS. The 10% bypass trace still puts the output tube below 1 µA plate current in roughly 49% of samples in the phrase. Both bypass cases predict excessive plate excursions. These runs establish continuity in the simulation. Physical behavior and musical preference remain open.

To replay a setting, use the pinned input ZIP and ngspice setup in the [README](README.md). From this directory, `run.input_audio(zip_path)` supplies the calibrated input. Multiply its first 86,640 source samples by 0.3 and pass them to `run.tran` with `run.FILE_SOURCE`, a duration of `(86640-1)/run.INPUT_RATE`, the default 8 µs maximum step, and the listed `wiper` fraction. For bypass, pass `detector=False`. The WAV readout is `mon_tap`.

## Full listening set

[Download the ZIP](bg21-scenario-listening.zip) for all WAVs, exact input excerpts,
checksums, SPICE decks and measurement data. The four byte-identical IBM comparator WAVs
are under `reference-ibm-211/`.

Each mono 48 kHz PCM16 WAV contains sustained chords (0.16 s), palm-muted notes
(3.61 s), low-register riff (7.26 s) and dynamic picking (10.98 s).
Common conversion is 0.035402 PCM full scale per modeled volt.
Matched files target 0.01328 full-scale RMS over the same active windows.
Fixed files preserve level differences. Matching applies a single gain to each whole file.
The IBM 211 matched reference is 0.085 RMS. For a comparison without changing any
reference files, set IBM's playback trim to -16.13 dB relative to the BG 21 matched files.

| Case | Input RMS | Fixed | RMS matched |
| --- | ---: | --- | --- |
| Dry | 30 mV | [WAV](listening/dry-30mV-fixed.wav) | [WAV](listening/dry-30mV-matched.wav) |
| 1958 record, 270 V HT | 0.3 mV | [WAV](listening/record-low-rail-fixed.wav) | [WAV](listening/record-low-rail-matched.wav) |
| 1958 record | 3 mV | [WAV](listening/record-low-fixed.wav) | [WAV](listening/record-low-matched.wav) |
| 1958 record | 30 mV | [WAV](listening/record-30mV-fixed.wav) | [WAV](listening/record-30mV-matched.wav) |
| 1958 record, driven | 300 mV | [WAV](listening/record-driven-fixed.wav) | [WAV](listening/record-driven-matched.wav) |
| Service circuit, 2 MΩ W19 | 30 mV | [WAV](listening/record-service-30mV-fixed.wav) | [WAV](listening/record-service-30mV-matched.wav) |
| Playback, imposed SH1 signal and 270 V HT | 0.03 mV | [WAV](listening/playback-head-emf-fixed.wav) | [WAV](listening/playback-head-emf-matched.wav) |

### Output-stage stress screen

| Guitar scenario | Mean plate W | Peak plate W | Peak plate-to-cathode V | Peak cathode mA |
| --- | ---: | ---: | ---: | ---: |
| Playback, imposed SH1 signal and 270 V HT (0.03 mV) | 1.951 | 2.577 | 323.5 | 14.98 |
| 1958 record (30 mV) | 2.397 | 6.551 | 832.5 | 26.56 |
| 1958 record, driven (300 mV) | 2.409 | 9.744 | 1588.2 | 24.53 |
| 1958 record (3 mV) | 2.414 | 4.997 | 584.3 | 18.16 |
| 1958 record, 270 V HT (0.3 mV) | 1.955 | 3.058 | 327.4 | 12.54 |
| Service circuit, 2 MΩ W19 (30 mV) | 2.403 | 5.959 | 784.1 | 22.98 |

Start with the record 0.3 mV / 270 V pair for the lower-stress comparison. This scenario
gives 1.95 W mean plate power and a 12.54 mA peak cathode current. The plate voltage
still swings above 300 V. Compare mean plate power to the 2.5 W rating.
The sampled instantaneous columns flag stresses worth
checking with transformer and tube measurements. They do not establish pulse limits or durability.
The dry, record and playback electrical taps are separate signals. The playback example does
not play back the tape of the record run.

Both studies use the same performances. The BG 21 research isolates output-derived
negative grid bias and the tube stages' recovery. The IBM 211 work screens its
transistor stages, junction breakdown and magnetics. Retain the frozen IBM 211
comparison during any later BG 21 qualification.

## Verification and decision limits

- ngspice-44.2 completed five operating-point checks, five AC sweeps, 38 electrical transients and 6 guitar transients.
- Halving the maximum timestep from 8 to 4 µs changes the 1 kHz waveform by 0.1497% RMS at 30 mV peak and 0.1111% at 300 mV peak, over the last 200 ms. This bounds numerical differences at those operating conditions.
- The 300 mV AVC-bypass guitar run hit two wall-time caps. The measured tone and burst controls cover the AVC comparison. The 3 mV playback attempt also hit its cap, and a 30 mV playback tone was stopped. The published playback routing checks use 30 µV and 270 V HT.
- PCM peaks, RMS, crest factor, DC, gain settings and checksums are in the [measurements](evidence/measurements.json). The simulations and archive include no physical CPU, memory or recorder measurements. Founder listening and physical qualification are open.
