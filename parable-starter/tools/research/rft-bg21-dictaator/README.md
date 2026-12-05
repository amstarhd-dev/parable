# THE DICTAATOR — BG 21 electrical research

**Provisional electrical scenarios.** Factory topology and service test points are traced. Model fidelity and the drive decision remain open.

## Primary sources
- Karl-Heinz Geisthardt and Heinz Kosmehl, *Das Banddiktiergerät BG 21 „diktina“*, radio und fernsehen 3/1959 pp. 69–72, VEB Meßgerätewerk Zwönitz / Entwicklungsstelle Berlin. https://www.radiomuseum.org/dsp_multipage_pdf.cfm?pdf=rfe_3_59_web.pdf#page=1 (fig. 1; amplifier and supply discussion on printed pp. 71–72).
- VEB Messgerätewerk Zwönitz, *Banddiktiergerät Diktina BG21 Bedienungsanweisung*, 1958. https://archive.org/details/vebmessgeraetewerkzwoenitzbanddiktiergeraetdiktinabg21bedienungsanweisung1958 . Original PDF retrieved and visually inspected: 21 PDF pages, archive metadata 600 ppi, SHA256 5a89b3c6984dd8b77c03eceb0c517ab234de9df8869ab56f0bb00e5417ae20e5. PDF p20 is the full foldout, PDF p14–16 are printed parts-table pages 14–16. Download directly from https://archive.org/download/vebmessgeraetewerkzwoenitzbanddiktiergeraetdiktinabg21bedienungsanweisung1958/VEB_Messgeraetewerk_Zwoenitz_Banddiktiergeraet_diktina_BG21_Bedienungsanweisung_1958.pdf . Redistribution rights not established; use source URL rather than publicly rehosting.
- The [service-marked manual foldout](https://www.manualslib.de/manual/1579568/Zw%C3%B6nitz-Diktina-Bg-21.html?page=19) supplies mode-specific operating points and a W7/W19 revision note.
- Harald Schindler, *Tonbandgeräteproduktion im VEB Messgerätewerk Zwönitz*, Funkgeschichte 172 and 173 (2007), https://www.radiomuseum.org/lf/dwl/7939/fg_172_rm.pdf#page=12 and https://www.radiomuseum.org/lf/dwl/7939/fg_173_rm.pdf#page=22.

## Native topology

The same three stages serve record and playback. Rö1/1 and Rö1/2 are the ECC83 voltage-gain stages. W20 adjusts coupling between them. Rö2/1 is the transformer-coupled ECC81 output stage. RS1 selects either the SH1/Tr2 playback input or the crystal microphone/telephone pickup. Tr3 tap 11 feeds the speaker/headphone route and tap 12 feeds the detector and the record head network. The record return from tap 12 passes W12∥C15 emphasis and the series C16∥Sp1 RF trap before reaching SH1.

Gr1 rectifies negative excursions from tap 12 into C13/W23. W7/C12 filter that voltage before it reaches the input and second-stage grid returns through W1 and W5. In playback Tr2 supplies the first-grid DC return. The detector and audio branch remain connected. The 1959 and service drawings add W19 between the second and third plates. The 1958 foldout lacks W19. [Contact, diode and revision details](SOURCES.md)

Rö2/2 supplies approximately 40 kHz HF record bias through C17, with the record relay bypassing its large cathode-return resistor. Erase uses DC via LK1 in series with the RS1 coil. The transport contacts mute Rö2/1 when disengaged and use C11 for the head-demagnetizing pulse. HT is a half-wave selenium supply with C21 across Gr3 and a W17/C22/W18/C23 filter. The factory describes 6.3 V heater and 22 V magnet supplies. The companion service drawing supplies the 300 V filtered HT checkpoint.

## Transcription — 1958 manual pp14–16 and foldout
Nominal W values, ohms unless noted:
W1 200k; W2 3k; W3 250k; W4 25k; W5 1M; W6 3k; W7 1M; W8 2k; W9 250k; W10 1M; W11 300; W12 800; W13 20k; W14 250; W15 100k; W16 50; W17 500; W18 4k; W20 500k pot with Sch2; W21 100 wirewound balance pot; W22 700k; W23 500k (foldout). W19 absent from this revision. Fixed resistors generally ±10% per table. W3/4/9/16/17/22/23 0.25 W apparent; W18 1 W; W13 0.05 W; others generally 0.1 W.
Capacitances:
C1 100p; C2 25u/6V; C3 8u/500V; C4 2500p (foldout 500V; parts list conflicting part-code/rating); C5 1000p (parts list part-code conflict); C6 25u/6V; C7 100p/500V; C8 2500p/500V; C10 25u/6V; C11 0.25u/125V; C12 C13 each 0.5u/160V; C14 0.025u; C15 0.25u/125V; C16 0.01u; C17 5000p; C18 C19 2500p; C20 0.5u/1000V per list (motor); C21 0.01u/700V; C22 16u/500V; C23 32u/500V; C24 100u/30V; C25 250u/30V; C26 5000p/700V; C27 100u/30V; C28 5000p/700V. C9 absent.
Gr1 OA642/II germanium; Gr2 B20-15/0.3 selenium bridge; Gr3 E300-112/0.04 selenium half-wave. Tr1 0460.999-10159 Bv(4); Tr2 0450.999-10015 Bv(4); Tr3 0452.999-10043 Bv(4); Sp1 0444.999-10052 Bv(4); Sp2 0444.999-70066 Bv(4); Dr1 compensation coil 0458.999-90032 Bv(4); SH1 8441.012-00001 K(5); LK1 8441.014-00001 K(5); Lt1 P65 1W; RS1 8433.011-01052(4).

## Offline experiments

[Source and relay audit](SOURCES.md) · [Listening inputs and attribution](AUDIO_NOTICE.md) · [Results and listening](RESULTS.md)

The netlist models the three shared amplifier stages in active record and playback. Recording uses a capacitive microphone source and the SH1 impedance scenario. Playback uses an imposed SH1 electromotive force and the Tr2 and speaker-load scenarios. Playback is a separate routing test, with no simulated record-to-tape-to-playback transfer. The record output is the high-impedance electrical listen point at Tr3 pin 11. The modeled record current is measured separately at SH1. Record AVC and its disconnected-diode control use the same audio load and input.

| Model area | Source or assumption |
| --- | --- |
| R, C and relay routing | Based on the 1958 foldout. Fixed active mode. See the source audit for the later changes and exact relay mapping. The service audio fixtures add W19 and optionally substitute the change-note values for W7/W19. |
| HT | An ideal source at C23, centered on the 300 V later service annotation and swept to 270/330 V. No rectifier law, ripple, sag or measured 1958 rail. |
| Tubes | The plate-current law uses RFT's typical Ia, gm and mu at 250 V and approximately −2 V. It tapers at small plate voltages with an assumed 5 V knee and includes RFT interelectrode-capacitance anchors. The grid-current model uses the published onset point with an assumed large-signal law. |
| Tr3 | Linear coupled sections with a nominal 24 H primary, 2.5 kΩ primary DCR, 0.995 coupling and 50:1/8:1 primary-to-tap ratios. The values and winding polarity are scenario inputs. Core saturation, frequency-dependent losses and DC-bias effects are open. |
| SH1 and Tr2 | Nominal series head 100 Ω / 40 mH. Tr2 0.2 H nominal primary, 1:18 winding ratio and 30 Ω / 1 kΩ series resistances. Playback speaker represented by 4 Ω. No measured impedances. |
| W20 and transducers | Nominal electrical wiper fraction 0.25, with no calibrated dial taper. The mic uses 1 nF series capacitance. Both are varied in the runner. |
| AVC and RF isolation | The OA642/II substitution is a germanium diode scenario, with a decade variation of saturation current in both directions. The Sp1 LC branch is tuned to the documented approximate oscillator frequency. RF generation, core demagnetization and erase are outside the simulation. |

The primary qualification gate is one revision-matched bench trace with loaded HT/idle electrode readings, measured Tr2 and Tr3 winding resistance/ratio and biased inductance, SH1 complex impedance, and a short burst captured at Tr3 taps 11/12, AVC and the three plates with known source and load. The source audit documents the mismatch between some service voltage annotations. Keep the circuit in research until these gaps are resolved.

## Reproduce

Run from this directory with Python 3, NumPy, SciPy and ngspice with the XSPICE `filesource` analog code model. Use an unused output directory. The runner checks the original input manifest and WAV hashes.

```bash
curl -fL -o ibm-211-reference.zip \
  https://raw.githubusercontent.com/amstarhd-dev/parable/f40200e553d65cd17f416c8cfa6a1db6cf7862e2/parable-starter/tools/research/ibm-211-patent-amplifier/refinement/ibm-211-refinement-auditions.zip
python3 run.py /tmp/bg21-results --input-zip ibm-211-reference.zip --jobs 2
```

The BG 21 listening ZIP also works as `--input-zip` for offline replay. Use `--measure-only` to run the electrical cases without the reference archive. For an extracted ngspice package, set `NGSPICE_ANALOG_MODEL` to the absolute path of its `analog.cm`. The runner saves exact generated decks and logs, reports source and PCM hashes, and rejects clipped PCM, incomplete samples or a failed convergence gate.

## IBM 211 comparison

The input timing and RMS calibration track the four original excerpts in the pinned IBM pack. The BG 21 ZIP includes the published fixed and matched IBM 211 recordings for the 30 mV and lower-stress 0.3 mV cases, byte-for-byte. BG 21 and IBM use different circuit input impedances, readout nodes and PCM conversion gains. Electrical RMS matching within each set preserves its internal volume comparison. For comparison by ear across sets, use the matched files and account for their separately published RMS targets. [Original IBM WAVs](https://github.com/amstarhd-dev/parable/blob/f40200e553d65cd17f416c8cfa6a1db6cf7862e2/parable-starter/tools/research/ibm-211-patent-amplifier/refinement/AUDITIONS.md) · [Original IBM ZIP](https://raw.githubusercontent.com/amstarhd-dev/parable/f40200e553d65cd17f416c8cfa6a1db6cf7862e2/parable-starter/tools/research/ibm-211-patent-amplifier/refinement/ibm-211-refinement-auditions.zip)

## BG 25 and BG 25-1

GFGF indexes a BG 25-1 service folder, while Schindler traces the separate BG 25 prototype to its 1957 completion report. The archival route and source boundaries are in the [source audit](SOURCES.md).
