# Circuit sources and revision audit

The [1958 operator manual](https://archive.org/details/vebmessgeraetewerkzwoenitzbanddiktiergeraetdiktinabg21bedienungsanweisung1958) supplies the 21-page scan. The PDF checksum is `5a89b3c6984dd8b77c03eceb0c517ab234de9df8869ab56f0bb00e5417ae20e5`. Pages 14–16 are the parts table and PDF page 20 is the foldout. The [1959 factory article](https://www.radiomuseum.org/dsp_multipage_pdf.cfm?pdf=rfe_3_59_web.pdf) supplies an independent publication of the circuit (p. 69, fig. 1), operating prose (pp. 71–72) and system specifications (p. 70). SHA-256 `2ee675c5521e63903bca9e037c60513afa2a904bc1dce55b48300bab59d3ca63`.

The [service-marked foldout](https://www.manualslib.de/manual/1579568/Zw%C3%B6nitz-Diktina-Bg-21.html?page=19) was inspected as an image, SHA-256 `535edaa418dbc4b946660d77657efab9a6466a93c559ebbf298f73ab79db5835`. Its table orders record above playback. Values are chassis-referenced and the drawing notes meter loading. Its date and unit history are unknown. The original PDFs and page images are linked for review.

## Relay and signal trace

The foldout depicts playback. The service drawing makes the contact positions explicit, and the factory article explains what each mode does. Sch1 is mechanically actuated by KM3 and is separate from the record relay.

| Device or connection | Playback | Record |
| --- | --- | --- |
| RS1 I/2, SH1 signal common | I/1 sends the head to Tr2 pin 1. | I/3 sends the head to the C16/Sp1 and C17 junction. |
| RS1 I/5 (also marked III/5), first grid input | I/4 connects to Tr2 secondary pin 4, with pin 3 grounded. | III/4 connects to Kl1, whose insertion contact selects the pickup in place of the hand mic. |
| RS1 III/2, Tr2 secondary clamp | III/3 open. The Tr2 secondary supplies the first-grid DC return. | III/3 closes and grounds Tr2 pin 4 after the first grid selects Kl1. W1 and W5 return to the AVC node. |
| RS1 III/2, speaker | III/1 closed, grounding the speaker return. A plug in Kl2 disconnects the speaker and takes the monitor signal. | III/1 open. Optional Kl2 monitoring remains available. |
| RS1 II/2, audio/bias isolation | II/1 closed and grounds the junction of W12/C15 and C16/Sp1. | II/1 open so tap 12 drives SH1 through the emphasis and trap. |
| RS1 II/2, oscillator enable | II/3 open. Rö2/2 cathode current must pass W15. | II/3 closes and bypasses W15. |
| Sch1/1 and Sch1/2 | In active transport, Sch1/1 opens the Rö2/1 grid mute and Sch1/2 charges C11. On transport release Sch1/1 mutes and C11 discharges through the head. | Same. |

Tr3 primary pins 7–8 connect to Rö2/1 plate and HT respectively. The common secondary return is pin 10. Tap 11 drives Kl2/Lt1. Tap 12 drives both W8/C14 and W12/C15. The tap-12 networks remain connected in playback. Gr1 has its **anode** at C13/W23 and **cathode** at C14/W8. Negative tap-12 excursions pull the detector negative. W7/C12 then feed W1 and W5. In playback the detector circuit stays wired and the first grid has the low-DC-resistance Tr2 return. The drawing does not show a separate hard clamp on the C12/W5 junction. Some residual bias movement under playback drive is possible in this topology. [1958 foldout and factory fig. 1](https://archive.org/details/vebmessgeraetewerkzwoenitzbanddiktiergeraetdiktinabg21bedienungsanweisung1958)

C21 is across Gr3. C22 and C23 are the first and second reservoir capacitors after W17 and W18, respectively. W4/C3 make another decoupling stage downstream of C23. [1958 foldout and service foldout](https://www.manualslib.de/manual/1579568/Zw%C3%B6nitz-Diktina-Bg-21.html?page=19)

## Keep the drawings distinct

| Designator | 1958 foldout | 1959 article fig. 1 | Service-marked foldout |
| --- | --- | --- | --- |
| W7 | 1 MΩ | 1 MΩ | 1 MΩ drawn, 3 MΩ in change note |
| W19 | absent | 2 MΩ | 2 MΩ drawn, 3 MΩ in change note |
| W15 | 100 kΩ | 5 kΩ | 5 kΩ |
| W17 | 500 Ω | 250 Ω | 250 Ω |
| C17 | 5 nF | 2.5 nF | 2.5 nF |
| C20 | 0.5 µF per table | 1 µF | 1 µF |

W19 joins the second and third plates and must be included when evaluating the article/service circuit's audio feedback. The serial break printed in the change note is too soft in the available raster to assign an individual unit confidently. Both numbered service W7/W19 options are supplied independently.

## Loaded voltage references

| Service drawing test point | Record | Playback |
| --- | ---: | ---: |
| Gr3 cathode, prior to W17 | 315 V | 315 V |
| C22 after W17 | 310 V | 310 V |
| C23 after W18, main HT bus | 300 V | 300 V |
| Rö1/1 plate / cathode | 140 / 1.1 V | 160 / 1.3 V |
| Rö1/2 plate / cathode | 145 / 1.1 V | 160 / 1.45 V |
| Rö2/1 plate / cathode | 260 / 1.8 V | 285 / 1.8 V |
| Rö2/2 plate / cathode | 265 / 1.2 V | 290 V / blank |
| Magnet bridge filtered DC | 22.5 V | 22.5 V |

Treat the annotations as service checkpoints. For example, the displayed 10 V drop over 4 kΩ is 2.5 mA, less than the approximately 6 mA implied by 1.8 V across W11 alone. The reproduction gives no measurement uncertainty, regulator setting, mains setting under load, or explanation for the mismatch. The experiment sets C23 to 300 V and sweeps that boundary rather than fitting the rectifier or copying these values to a 1958 unit as measurements. [Service-marked foldout](https://www.manualslib.de/manual/1579568/Zw%C3%B6nitz-Diktina-Bg-21.html?page=19)

## Device data and unknowns

- RFT Funkwerk Erfurt published the [ECC83](https://frank.pocnet.net/sheets/082/e/ECC83.pdf) and [ECC81](https://frank.pocnet.net/sheets/082/e/ECC81.pdf) data in February 1956. ECC83 typical 250 V, approximately −2 V grid, 1.2 mA, 1.6 mA/V, amplification factor 100. ECC81 typical 250 V, −2 V grid, 10 mA, 5.5 mA/V, factor 60, with a second check at 200 V, −1.5 V, 8.5 mA. Both list grid-current onset at about −1.3 V at 0.3 µA, 300 V operating anode voltage and a separate 550 V cold-anode rating. Plate dissipation per section is 1 W and 2.5 W respectively. ECC81 also lists 15 mA maximum cathode current. These are the model anchors and stress-screening limits.
- A contemporary WBN OA642 application in an audio rectifier corroborates the device class. It gives no II-grade I–V curve. [Funkamateur, July 1959](https://www.worldradiohistory.com/INTERNATIONAL/FunkAmateur/FunkAmateur-1959-07.pdf#page=15)
- The source drawings identify the iron and heads by type or part number. They supply no winding ratios, DC resistances, inductance or saturation curves, SH1 impedance, or OA642/II characteristic. The selection of scenario values is open in the runner. Sp1's 1.58 mH is calculated from 10 nF and the nominal 40 kHz trap frequency under ideal parallel resonance. Only the capacitance and oscillator frequency are published.
- Head current and monitor terminal voltage are electrical probes. A bias oscillator, physically loaded HT supply, speaker acoustics, head flux, tape hysteresis, playback of recorded tape, and demagnetizing pulse require additional evidence. These experiments omit them.

## Archival follow-through

The GFGF [service archive catalog](https://www.gfgf.org/files/digenio-theme/content/archiv/downloads/Serviceunterlagen.pdf#page=469) has distinct BG 21, BG 25-1 and BG 25-2 entries. The entries are on PDF pages 469–470. Each marks the schematic, alignment, workshop-book and further-data columns. These are holdings entries. The listed documents themselves were not downloaded. Send the BG 21 parts numbers from the checkpoint with any request for test sheets, transformer winding cards or matching donor surveys. Ask for the BG 25-1 service folder and the 1957 BG 25 completion report as different records. [GFGF archive](https://www.gfgf.org/de/das-gfgf-archiv.html)

Schindler's *Funkgeschichte* 173, printed p. 86, distinguishes the BG 25 prototype and its 31 December 1957 completion report from the later BG 25-1. The contemporary fair report identifies the BG 25-1 as transistorized with printed wiring. Its technical table on printed p. 122 specifies one OC812, two OC811 and one OC821, with direct-current erase and bias, 4.75 cm/s tape speed and a 500–4000 Hz system range. The captured fair-report PDF has SHA-256 `9def9a42039a78b845345acf803e7c4f805adcf7a0bc5521821c33cdc714c7a7`. The same report describes a dynamic hand microphone or telephone pickup for recording and a miniature magnetic receiver for playback. These details distinguish the BG 25-1 from the BG 21. The available report gives no schematic, transistor stage assignments or overload measurements. [Schindler](https://www.radiomuseum.org/lf/dwl/7939/fg_173_rm.pdf#page=22) · [1960 fair report](https://www.tiffe.de/Robotron/Zeitungen/NTB/NTB%201960-05.pdf#page=4)

The Sächsisches Staatsarchiv also indexes the manufacturer's research and product-development records at Staatsarchiv Chemnitz, fonds 30981. The Leipzig fair archive holds a separate photograph accession for the BG 25-1 exhibit, fonds 21000, F 24143 (autumn 1961). These references establish where to look for documentation and a dated specimen image. The catalog entries supply no circuits. [Manufacturer fonds](https://www.archiv.sachsen.de/archiv/bestand.jsp?bestandid=30981&oid=09.07&syg_id=126107) · [1961 fair exhibit record](https://www.archiv.sachsen.de/archiv/bestand.jsp?guid=4e6cec20-3a45-4753-96cc-b8fa1ce331cd)
