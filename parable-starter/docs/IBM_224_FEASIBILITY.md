# Mars in Capricorn — IBM Executary 224 feasibility

**December 2, 2026. Hold at source recovery.** The 224 is a stronger candidate
for a physical investigation than the previously surveyed Time-Master. IBM
service material identifies board traces, head and speaker connections, and
a companion schematic manual. The available pages and specimen photos cannot
establish a complete, revision-specific circuit or its overload behavior.
The proposed replacement remains undecided. [Time-Master investigation](https://github.com/amstarhd-dev/parable/pull/130)

## Specimens and original documentation

| Evidence | What it establishes | What it leaves open |
| --- | --- | --- |
| IBM Office Products history | The 224 portable launched in July 1965. IBM identifies backspace, playback, and listen interlock as original features. [IBM history, p. 5](https://ibmhursleymuseum.info/hursley/IBM%20Hardware/Office%20-%20Typewriters/Office%20Miscellaneous/OP%20History.pdf#page=5) | Circuit revision, amplifier stages, part values. |
| Two photographed production machines | The collector reports a board with nine transistors and single-sided copper in the unit with 1965 date codes, and a seven-transistor, double-sided board in the unit with 1968 date codes. Both component and copper faces are pictured, with some parts and wires obscured. The early board remains the first target because a single copper layer makes continuity reconstruction more practical. The date codes are from the collector's units. [Comparison and board photographs](https://vintage-technics.ru/Eng-IBM_224.htm) · [1965 copper-face photo](https://vintage-technics.ru/IBM_224/3/P1010394-IBM_224.JPG) | Exact engineering change, all device types and passive values, unambiguous solder pad to component pin map, and the internal harness. The 1967 trade table's seven-transistor count is evidence of a different population from the nine-transistor specimen. It cannot date or identify the specific later board. |
| Papers in the battery bay | The published original photo shows a preventive-maintenance log, with inspection dates and service remarks. An independent teardown also found a rolled service log in its battery bay. These photographed papers confirm servicing history. [Vintage Technics battery-bay photo](https://vintage-technics.ru/IBM_224/1/P6110011IBM.JPG) · [Independent teardown and playback](https://threadreaderapp.com/thread/1668769287023235072) | No design drawings appear in the photographed battery-bay paperwork. |
| IBM service drawings hosted by Radiomuseum | Reviewed all eleven public previews for model 199297. Two are copper land layouts headed 224 10 Minute and 224 20 Minute. They label head and speaker leads, battery ground, motor checks and numbered connections. Other previews show service procedures, functional checks, mechanical adjustments or a 224/274 assembly index. [Document listing](https://www.radiomuseum.org/r/ibm_magnabelt_224.html) · [10-minute land layout, p. 27](https://www.radiomuseum.org/images/schematic-medium/ibm_armonk_n_y/magnabelt_224_1130601.png) · [20-minute land layout](https://www.radiomuseum.org/images/schematic-medium/ibm_armonk_n_y/magnabelt_224_1130604.png) · [Service procedures](https://www.radiomuseum.org/images/schematic-medium/ibm_armonk_n_y/magnabelt_224_1130609.png) | The layouts do not identify each component or give its value. Page 27 points to a separate **Schematics/Component Placement Manual** for levels 1 through 4. The reproduced form number reads approximately `241-5?21`. The middle digit needs a clearer copy. The previews do not assign either land layout to the photographed 1965 or 1968 unit. The full-document guest form returned HTTP 403 in this workspace. |
| Period specifications and observations | July 1967 *Electronics Illustrated* lists 300–3,000 Hz, 2.12 in/s, a 10.7 V mercury battery, seven transistors and DC erase for its 224 entry. August *Electronics World* describes the 10-minute version, a manual record-level adjustment beside the rear of the speaker, separate user playback volume, and a belt revolution every six seconds. IBM's figures and the period sources refer to a thin, magnetic-coated belt with helical tracks. [July comparison table](https://manuals.plus/m/94be7fd292553f76a92ff01a156f9a13cf733a4afd3c918cb8ca3c318f015d9a.pdf#page=68) · [August operating account](https://www.worldradiohistory.com/Archive-Electronics-World/60s/1967/Electronics-World-1967-08.pdf#page=60) · [Powerhouse belt specimen](https://collection.powerhouse.com.au/object/482455) | The frequency range is a listed product figure with no test levels or response tolerance. It cannot assign response to a circuit stage. Battery rating gives no individual rail, bias current or swing. The erase entry does not characterize recording bias or tape saturation. |

The 10-minute sheet identifies red and white soundhead leads and black with
shield. The 20-minute sheet also identifies a blue soundhead lead. Both mark
the speaker separately. Those are confirmed labels. Winding assignments,
input and output impedances, transistor pin assignments and switches cannot
be filled in from the lead colors. The different layouts and head leads also
rule out treating the two pages as interchangeable views of one assembly.
[10-minute layout](https://www.radiomuseum.org/images/schematic-medium/ibm_armonk_n_y/magnabelt_224_1130601.png) · [20-minute layout](https://www.radiomuseum.org/images/schematic-medium/ibm_armonk_n_y/magnabelt_224_1130604.png)

## Native signal paths

| Path | Documented operation | What remains to recover |
| --- | --- | --- |
| External microphone or telephone pickup → record circuit | The specimen teardown identifies an external-microphone connector. Period coverage describes the telephone pickup and the manual record level. The record position and dictate bar engage recording. [Specimen teardown](https://vintage-technics.ru/Eng-IBM_224.htm) · [1967 operating account](https://www.worldradiohistory.com/Archive-Electronics-World/60s/1967/Electronics-World-1967-08.pdf#page=60) | Connector wiring, load, sensitivity, preamp topology, and the recording-level control's taper and location within the amplifier. |
| Record driver → magnetic head → Magnabelt | The board drawings locate soundhead leads. The head records a helical track on the moving belt. Its recording signal is an internal measurement point once the driven winding and its normal load are identified. [10-minute layout](https://www.radiomuseum.org/images/schematic-medium/ibm_armonk_n_y/magnabelt_224_1130601.png) · [1967 operating account](https://www.worldradiohistory.com/Archive-Electronics-World/60s/1967/Electronics-World-1967-08.pdf#page=60) | Record-driver topology, head impedance, signal and bias currents, approach to saturation, and any feedback. No documented record-monitor or general-purpose line output was recovered. |
| Magnabelt → playback head → built-in speaker | Listen mode plays the recorded track. The playback volume is on the case. The land layouts identify the speaker's internal connection. Physical tracking adjusts playback head alignment. [1967 operating account](https://www.worldradiohistory.com/Archive-Electronics-World/60s/1967/Electronics-World-1967-08.pdf#page=60) · [10-minute layout](https://www.radiomuseum.org/images/schematic-medium/ibm_armonk_n_y/magnabelt_224_1130601.png) | Playback gain, filtering, speaker load, output-stage limits, and any independent output network. A recording of the speaker combines electronics, belt and acoustics. |
| Magnabelt → playback head → secretary's earphone | The August 1967 account explicitly identifies an earphone and foot control that plug into the **224 itself** for transcription. This is a native electrical playback destination in ordinary operation, with playback from an existing belt. [1967 operating account](https://www.worldradiohistory.com/Archive-Electronics-World/60s/1967/Electronics-World-1967-08.pdf#page=60) | Exact socket contacts, headset model and load, whether inserting the accessory disconnects the speaker, whether the same amplifier drives both, and maximum level. An earphone on the separate IBM 272 transcriber would characterize a different amplifier. [Portable and 272 use in WHCA operating instructions](https://whcacannonball.blogspot.com/p/whca-trip-officers-manual-1972.html) |

## What the source search rules in and out

- **IBM service and collector sources.** Searched for the companion manual
  using the readable title, apparent form-number variants, the IBM model and
  the 224/274 service family. Bitsavers has IBM's June 16, 1967 installation
  newsletter listing operator manual **545-0045-3**, a separate document.
  An original operating booklet is pictured in a collector sale. Neither
  source supplies the amplifier schematic. The repair video and two
  independent teardown records offer physical and playback references. No
  reproducible calibrated tape or direct electrical capture was recovered.
  [IBM newsletter, p. 190](https://bitsavers.org/pdf/ibm/installation_newsletter/IBM_Installation_Newsletter_1968-1970.pdf#page=190) ·
  [Operator booklet listing](https://www.icollector.com/Vintage-IBM-Executary-224-Dictating-Unit-with-Manual_i57446861) ·
  [Repair video](https://www.youtube.com/watch?v=hOugUoCg0_Q)
- **Photofact.** Searched publicly indexed SAMS materials and the SMC
  Tape Recorder series and BroadcastHistory transcriptions by IBM and model
  aliases. No matching folder was obtained from the checked listings. These
  results establish the coverage of this search only.
  [Publisher's index resources](https://samswebsite.com/en/photofact/resources) ·
  [SMC TR series](https://www.smcelectronics.com/samsbktr.htm) ·
  [BroadcastHistory](https://bh.hallikainen.org/index.php/Sam%27s%20Photofact)
- **Patents.** IBM's US3463888A gives detailed electroluminescent/photocell
  gain control for a related dictation system. It describes a separate
  control handset with a shared mic/listen transducer, and points to the
  separate station-selector design US3222460A. There is no verified 224
  connection for its AVC schematic. IBM's US3237952A concerns a portable
  belt mechanism and leaves the amplifier as a block. Later US3610634A
  mentions compatibility with 224 belts while describing another machine.
  US3729201A explicitly points to the November 1969 *IBM Technical
  Disclosure Bulletin*, vol. 12, no. 6, pp. 786–787, for the 224. The cited
  two pages were identified but their contents could not be inspected.
  [Optical AVC](https://patents.google.com/patent/US3463888A/en) ·
  [Station selector](https://patents.google.com/patent/US3222460A/en) ·
  [Portable belt mechanism](https://patents.google.com/patent/US3237952A/en) ·
  [Belt compatibility](https://patents.google.com/patent/US3610634A/en) ·
  [IBM bulletin citation](https://patentimages.storage.googleapis.com/c2/36/ce/8efe81aae3733f/US3729201.pdf#page=8)

No component material, transformer role or automatic gain control can be
inferred from the appearance of the transistor cans or the period. For both
boards, original transistor IDs and bias, passive values, feedback, gain and
frequency-selective stage connections remain incomplete. Head electrical
data and a measured Magnabelt transfer curve are missing. Those quantities
determine overload, intermodulation, bias displacement and recovery. Matching
the 300–3,000 Hz figure could constrain a linear bandwidth approximation.
It would leave those dynamics undetermined.

## Next evidence and audition gate

1. Recover the schematic and placement pages referenced on page 27, or
   continuity-trace a working 1965 PCB with the serial plate and PCB marking
   recorded. Match the copper and wiring, verify individual parts and
   in-circuit bias, and record head, speaker and original earphone loading.
   Prefer this one revision to combining data across both units. The
   nominal 10.7 V supply and visible copper alone are insufficient for a
   faithful nonlinear netlist.
2. With a verified unit, measure record head drive at the original load
   across native record gain settings, then play the same belt at several
   playback volume settings. Capture the speaker electrically, its acoustic
   output and the factory earphone connection with its verified load.
   Separate distortions that are present before the head, encoded on the
   belt, and added by playback. Derive headroom from loaded waveforms and
   measured rails. A strong burst followed by an identical weak probe at
   different spacings tests post-attack suppression. A two-tone test and
   internal DC captures test intermodulation and capacitor-driven bias
   shifts. Verify which junctions enter cutoff or saturation. Include
   transformer or supply behavior only where a trace and measurements
   support it.
3. Once the circuit is sufficiently substantiated, simulate the documented
   topology with its native loads and controls. Compare nominal response,
   clipping onset and recovery against physical measurements. Isolate
   magnetic-medium behavior as far as the evidence permits. Sweep levels
   from nominal up through measured overload for palm mutes, sustained
   power and dissonant chords, strong/weak attacks and single notes.
   Publish a dry reference, fixed-gain and RMS-matched WAVs per verified
   path, along with the gain/level settings, render command and a ZIP on
   the branch. Keep **secretary's earphone** as the destination label.
   Stop at founder listening if the stock machine shows a compelling effect.

**Stop condition reached in this increment.** There is no SPICE model, no
guitar recording or WAV/ZIP, and no demonstrated native overload character.
No physical 224 or Daisy measurements were made. This PR adds only this
research report, based on main commit
`767a3c402b972fc20df8aea0729adf794f4b7a38`. The local build was blocked by
the full workspace disk. The existing base CI runs reported failure.
[Base host CI](https://github.com/amstarhd-dev/parable/actions/runs/43764501640) ·
[Base ARM CI](https://github.com/amstarhd-dev/parable/actions/runs/43764500434)
