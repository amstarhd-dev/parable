# Parameter register

Keys refer to SOURCE_AUDIT.md. Class A entries are manufacturer ratings or nominal characteristics. No specimen measurements were obtained. Confidence is high in transcription for A and in arithmetic for B; neither supplies production tolerances. Ambient, payload, field and fixture conditions not specified in a table remain unspecified.

| Class | Quantity | Value | Source, conditions and applicability |
|---|---|---|---|
| A | Force | 2,200 N sine peak; 1,540 N random RMS; 3,100 N half-sine shock | S1 p. 1 HPA-K column. Random/shock assume roughly twice moving mass in payload per S1; 2 ms shock pulse. |
| A | Motion limits | 25.4 mm peak to peak; 1.5 m/s peak; 100 g sine peak; 70 g random RMS | S1 p. 1; S3 p. 2 qualifies stroke by payload/orientation. Do not interchange sine, shock and random. |
| A | Moving assembly, body, table | 2.24 kg, 189 kg, 156 mm diameter | S1 p. 1. Whole moving element, whole body and nominal table geometry respectively. |
| A | Axial suspension stiffness; flexible resonance | 15.8 kN/m; 3.8 kHz | S1 p. 1 Characteristics and Performance Parameters. Linear nominal stiffness and internal armature resonance location. |
| A | System usable range | 5 Hz–4 kHz | S1 p. 1 and S4; broader lower endpoint in S3. No flatness band stated. |
| A | HPA-K voltage, current and VA | 100 V RMS sine, 50 A RMS continuous, 5 kVA; 150 A for 100 ms transient | S1 p. 2 and S2 p. 5. Transient waveform, repetition and peak/RMS convention unspecified for the 150 A row. |
| A | HPA-K input and switching | 1 V RMS differential input for 100 V RMS output; 10 kΩ nominal input; 150 kHz switching | S2 p. 5. Output impedance is separate. |
| A | HPA-K band and THD | 20 Hz–5 kHz full power; DC–10 kHz modulation; typically 0.15% THD into resistive load | S2 p. 5. One THD value has no phase, harmonic distribution or reactive-load clipping information. |
| A | HPA-K thermal context | 0–30 °C operating ambient; amplifier efficiency >90%; 2.30 kW body dissipation in S3 HPA-K column | S1 pp. 1–2 and S3 p. 2. S1 lists 2.1 kW max heat dissipation without the same breakdown. These figures do not identify winding temperature. |
| A | PA1000L alternative | 1.62 kN sine peak, 1.09 kN random RMS, 1.4 m/s peak, 73.7 g sine peak; 1000 W rated, 18 A RMS rated VA, 80 V RMS max, 86 V RMS no-load, 19 A RMS trip, 20 Hz–14 kHz at rated power, typical 0.2% THD at rated output | S1 pp. 1–2 PA1000L column. External FPS needed. S3 separately lists the LPA1000; do not merge those amplifier rows. |
| B | Peak excursion | 12.7 mm | S1 stroke divided by two for a centered sinusoid. |
| B | Undamped suspension frequency | 13.37 Hz | sqrt(k/m)/(2π), fixed body, free rigid armature. |
| B | Stroke/velocity and velocity/acceleration intersections | 18.80 Hz and 104.05 Hz | v/(2πx), a/(2πv), using standard gravity 9.80665 m/s². Pure rigid-body sinusoidal kinematics. |
| B | Nominal voltage gain; resistive rating point | 100 V/V (40 dB); 2 Ω | S2 input sensitivity; V/I at equal 100 V RMS and 50 A RMS. |
| C | Device-specific bounded estimates | None admitted | The sources support neither a useful interval for Bl nor a measured damping or tolerance interval. |
| D | Open parameters | See UNCERTAINTY_REGISTER.md | Physical constraints, output consequences, identification measurements and gate implications are listed there. |

The synthetic example coefficients in the plot and regression script apply solely to that numerical specimen.
