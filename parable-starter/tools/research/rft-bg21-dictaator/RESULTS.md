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

At idle the modeled output tube draws 8.82 mA and dissipates about 2.43 W in the 1958 case. That is close to RFT's 2.5 W per-section rating. A lower 270 V HT case puts the same model at 1.95 W at idle. The model misses the published service cathode bias by about 0.84 V at the output stage, and the service record plate by about 18 V. Unknown winding resistance and device variation remain consequential. These discrepancies are evidence against treating the scenarios as a calibrated production recorder.

Monitor voltage gains in dB at small signal, interpolated between sweep points. Record input is the modeled open-circuit crystal source. Playback input is the modeled open-circuit SH1 head voltage. The two mode gains use different input boundaries.

| Scenario | 100 Hz | 500 Hz | 1 kHz | 3.5 kHz | 6 kHz |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1958 record | 31.0 | 52.2 | 54.5 | 57.6 | 56.8 |
| 1958 playback | 62.5 | 73.6 | 73.9 | 70.1 | 60.4 |
| Service record, 2 MΩ W19 | 25.5 | 45.2 | 48.0 | 50.5 | 50.4 |
| Service playback, 2 MΩ W19 | 58.6 | 68.6 | 69.0 | 66.1 | 57.2 |
| Service record, W7/W19 change note | 26.8 | 47.0 | 49.7 | 52.3 | 52.1 |

The article's 500–3500 Hz ±5 dB specification describes the complete recorder. The audio circuit sweeps include an electrical load and do not measure the tape or speaker response.

## Recovery time constants

With Gr1 inactive and W1/W5 unloaded, the W7/W23/C12/C13 network has 0.146 s and 0.854 s time constants in the 1958 circuit. Using the service change note's 3 MΩ W7 gives 0.209 s and 1.791 s. These are the inverse magnitudes of the two eigenvalues of the linear RC system. In an active circuit the diode, grid currents, source impedance and coupling-capacitor charge also affect recovery.
