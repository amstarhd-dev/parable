# Mars in Capricorn — Dictaphone Time-Master feasibility

**December 2, 2026. Hold at source recovery.** The Time-Master is a credible
specimen to investigate. The production circuit and its sound under guitar
overload remain undetermined. This experiment does not yet support replacing
the Level-Loc. It produced no model, measurements or audition WAVs.

## Model and signal-path evidence

| Target | Verified evidence | Electrical gaps |
| --- | --- | --- |
| Type P6, Model 117000 | The JFK Library catalog identifies Type P6, Model 117000, serial 612187, with a handheld mic and Dictabelts. The later service index identifies P6 (0600) as a power-indexed dictation unit. A May 1958 Dictaphone ad identifies the new Time-Master line as all-transistor, and *Popular Electronics* shows an opened transistorized Time-Master with the amplifier at the left. Neither period source supplies a readable, model-matched electrical drawing. [JFK Library, MO 63.6129](https://jfk.artifacts.archives.gov/objects/19298/dictaphone-timemaster?ctx=499a452d4cbf12faa3328b2358bedb5ecb004a4b&idx=0) · [Nuance service index, p. 3](https://isupportcontent.nuance.com/healthcare/documents/customer/comprehensive.pdf#page=3) · [May 1958 ad](https://www.cuttersguide.com/pdf/National-Geographic/1958-05.pdf#page=27) · [August 1958 trade photo, p. 48](https://www.worldradiohistory.com/Archive-Poptronics/50s/58/Pop-1958-08.pdf#page=48) | Record and review switch wiring, amplifier topology, component values, input sensitivity, and output loading. |
| TA6 | The service index identifies TA6 (0601) as the manual-index Model 6 dictation unit. The ICAEW photographic index lists *The Accountant* entries for TA650 (March 6, 1965, p. 330) and TA6-50 (October 2, 1965, p. 432). TA6 is a real designation for a dictation variant. Its indexing mechanism establishes no specific amplifier revision. [Nuance service index, p. 3](https://isupportcontent.nuance.com/healthcare/documents/customer/comprehensive.pdf#page=3) · [ICAEW index, p. 11](https://www.icaew.com/-/media/corporate/files/library/subjects/accounting-history/accountancy-ancestors/other-illustrations.ashx#page=11) | Whether a specific TA6 plate uses the spelling TA-6, and whether TA6 and P6 share any audio boards. |
| Time-Master/7 | The manufacturer's reproduced brochure describes a solid-state amplifier, a low-impedance dynamic Power-Mike, thumb start/stop and review, a volume ring and a selector for listening through the handset or built-in speaker. The service index distinguishes P7 (0700, power index), TA7 (0701, manual index), and TB7 (0702, transcriber). The brochure gives 125–5,200 cycles per second as the Dictabelt voice band. That is a system marketing figure with no stated tolerance or electrical measurement conditions. The brochure's original print date was unverified. [Time-Master/7 brochure reproduced by Click Americana](https://clickamericana.com/eras/1950s/the-all-new-dictaphone-time-master-1958) · [Nuance service index, pp. 3–4](https://isupportcontent.nuance.com/healthcare/documents/customer/comprehensive.pdf#page=4) | Numerical mic impedance, source level, nominal recording sensitivity, supply rails, circuit and switching, position of the volume control in the signal path, output levels, and load limits. |
| Secretary's transcriber | The service index identifies TB6 (0602) and TB7 (0702) as dedicated units. The Science Museum Group catalog records a 1958 set from Dictaphone with a dictating machine, transcriber, pedal, microphone and earpiece. An earlier version in the Smithsonian collection includes a detachable speaker and a Twin Ear headset for the transcriber. A 1993 *Radio World* classified gives **116025** and pedal as a transcriber search lead. [Nuance service index, pp. 3–4](https://isupportcontent.nuance.com/healthcare/documents/customer/comprehensive.pdf#page=4) · [Science Museum Group, 1959-188](https://collection.sciencemuseumgroup.org.uk/objects/co117150/dictaphone-time-master-consisting-of-dictating-machine) · [Smithsonian, nmah_708621](https://www.americanhistory.si.edu/collections/object/nmah_708621) · [Radio World classified, p. 99](https://www.worldradiohistory.com/Archive-All-BC-Engineering/Radio-World-Modern/1993/Radio-World-1993-08-25.pdf#page=99) | No TB6/TB7 earphone schematic or proof of pin assignment, impedance, signal voltage, isolation, or access to live recording. The dictation handset's review mode and a transcriber's earpiece are different documented functions. |

The built-in speaker and handset playback selector establish two listening
destinations on the /7. The surviving documentation does not reveal whether
they share an amplifier, have distinct load networks, or accept a live monitor
feed in record mode. A transcriber's playback from a recorded belt includes
the medium and pickup. Treat direct record-amp, dictation review and secretary
playback as different measurement paths. [Time-Master/7 brochure](https://clickamericana.com/eras/1950s/the-all-new-dictaphone-time-master-1958) · [Science Museum Group set](https://collection.sciencemuseumgroup.org.uk/objects/co117150/dictaphone-time-master-consisting-of-dictating-machine)

## The patented gain control

The Taylor/Mitchell Dictaphone patent was filed January 30, 1961, and published
May 5, 1964. Figure 1 places record amplifier **12** and relay amplifier **20**
in parallel at the input. The latter energizes coil **22** independently of
compression in amplifier 12. The record amplifier's output feeds a detector
(**14**) whose voltage normally returns through lead **16**. [US3132213A, original drawing and claim](https://patentimages.storage.googleapis.com/d8/c1/97/c0b4952bbe914e/US3132213.pdf)

| Patent state | Transport contact 24 | Bias contact 26 and amplifier gain |
| --- | --- | --- |
| Idle, coil released | Open. Transport stopped. | Closed. Adjustable reference 28/29 holds the AVC control node at an intermediate gain independent of the detector. |
| Active, coil energized | Closed. Transport runs. | Open. The output-derived detector controls amplifier gain through lead 16. |
| Signal decays | The relay remains energized for a short, unspecified delay after the input drops below the actuation level. | Detector remains in control while the relay holds. When the relay releases, the reference clamps the control node again. |

The stated purpose is to suppress the excessive onset that could occur if a
quiet interval left the record amplifier at maximum gain. The relay controls
transport and AVC bias. The figure provides no audio-path relay gate. It also
leaves thresholds, timings, rails, active-device characteristics and detailed
amplifier circuitry unspecified. Its cited example, Roberts and Curtis's 1948
US2444676A, is a variable-mu **tube** recorder with its own AVC implementation.
It supplies historical context for the control problem. Its circuit cannot
establish the transistorized Time-Master's gain or overload behavior.
[US3132213A](https://patents.google.com/patent/US3132213A/en) · [US2444676A, amplifier and AVC stages](https://patents.google.com/patent/US2444676A/en)

**Production adoption is unresolved for P6, TA6 and /7.** The 1958 launch
advertises hand-operated controls and predates the patent filing. The /7
literature also describes thumb-operated transport. Neither fact excludes a
voice-operated option or a later revision. The ICAEW catalog separately indexes
a 1964 Dictaphone **Telecord** voice-operated relay attachment. That lead merits
a closer look if searching for a production example of the patent. It provides
no evidence that the target Time-Master models use the two contacts this way.
The decisive signature would be a model-matched diagram or continuity trace
showing input-responsive drive to one relay and two corresponding contact
functions, with one controlling transport and one switching the amplifier's
gain-control reference. A conventional AVC or an automatic transport alone
would leave patent adoption unproven. [1958 ad](https://www.cuttersguide.com/pdf/National-Geographic/1958-05.pdf#page=27) · [Time-Master/7 brochure](https://clickamericana.com/eras/1950s/the-all-new-dictaphone-time-master-1958) · [ICAEW index, p. 11](https://www.icaew.com/-/media/corporate/files/library/subjects/accounting-history/accountancy-ancestors/other-illustrations.ashx#page=11) · [US3132213A, figure](https://patents.google.com/patent/US3132213A/en)

## Native overload and the decision to stop

| Question | What the available evidence supports |
| --- | --- |
| Transistor cutoff or saturation | Period sources establish a transistorized amplifier family. They provide no bias, supply headroom, device types or loaded stage voltages from which to locate the first overload or predict clipping asymmetry. |
| Overload before, during or after gain reduction | Patent topology gives an idle bias and an active detector, with a delayed return to idle. A strong attack can test whether any audio stage overloads before gain settles. The design explicitly aims to reduce the onset peak. Its practical efficacy under guitar excitation is unknown. |
| Weak notes behind a strong attack | Retained gain reduction while the detector releases is plausible if the unit has AVC. Transport hold is distinct from AVC release. A matched weak note with and without the preceding strong attack could measure recovery. No suppression depth or duration is known. |
| Polyphonic intermodulation | Hard stage limits or signal-dependent gain could produce intermodulation. Its spectrum and relative contribution remain unknown. A clean recording alone cannot distinguish the mechanisms. |
| Playback overload and transformer saturation | The playback volume and destination selector are documented on the /7. The available evidence cannot locate where playback overload starts or identify an audio transformer in a particular signal path. A mains transformer or an unlabeled component in a photograph is insufficient evidence for signal-path magnetics. |

I stopped before SPICE. No revision-linked drawing, bill of materials or
sufficient reverse trace establishes the transistor signal paths, their loaded
operating points, or any production AVC transition. The patent leaves the
amplifier in a block. A patent-only audio sketch would require choosing the
gain law, reset and detector times, clipping and output loading on our own.
These choices would largely determine its sound. This pass therefore includes
no patent-only audio, fixed-gain audio or RMS-matched audio. Native aggression
and musical suitability remain open. There are no CPU or memory measurements.

## Search scope and provenance

- Searched the manufacturer and compiled SAMS listings, using Dictaphone,
  Dictabelt, Time-Master, Time-Master/7, P6, TA6, TB6, P7, TB7, 117000 and
  116025 as identifiers. Downloaded the official 271-page Volume 1 scan (1946–2001), located the D-brand span, and OCR-checked PDF pages 41–45. The checked pages yielded no Dictaphone or target model entry. The publisher’s interactive search returned a maintenance page during the web check. No matching service sheet was obtained from
  the listed sources. Separate dealer and volunteer lists have limited
  coverage. [SAMS indexes](https://samswebsite.com/en/photofact/resources) · [Volume 1 scan](https://samswebsite.com/downloads/ANNUAL_INDEX_VOL1_2002.pdf) ·
  [BroadcastHistory](https://bh.hallikainen.org/index.php/Sam%27s%20Photofact) ·
  [The Schematic Man, D index](https://theschematicman.com/photofact-d.htm) ·
  [SMC, tape-recorder series](https://www.smcelectronics.com/samsbktr.htm)
- Queried publicly indexed manual and library holdings by model aliases,
  including terms for factory service, schematic, parts and maintenance.
  The Library of Congress vintage service-materials list did not supply a
  target schematic. Johns Hopkins catalogs a folder of print advertising,
  which is a lead for additional period literature. No unindexed archive
  folders or private repair holdings were inspected.
  [Library of Congress vintage manuals](https://www.loc.gov/programs/national-recording-preservation-plan/tools-and-resources/vintage-audio-formats-and-equipment-information/vintage-manuals-brochures-catalogs-and-reports/) ·
  [Johns Hopkins advertising finding aid](https://aspace.library.jhu.edu/repositories/3/archival_objects/321795)
- Inspected the patent, its cited AVC design, period ads, trade coverage and
  surviving-machine catalog entries. The Technisches Museum Wien entry
  107846 illustrates why a specimen plate matters. The catalog heading says
  TB-6M-C, while the transcribed plate says PT-6 4550 PP. Without resolving
  that discrepancy, it supplies no basis for transferring circuitry or
  connector assignments between these variants. No production schematic or
  recordings from a target amplifier were recovered.
  [Technisches Museum Wien, 107846](https://data.tmw.at/object/615115) ·
  [RadioMuseum, 1958 Time-Master](https://www.radiomuseum.org/r/dictaphone_time_master_version_2.html?language_id=2)

## Smallest subsequent experiment

Choose **one** identified unit, preferably the P6/117000 as the exact recorder
target. Recover its dated service schematic and board revision, or collect a
model/serial plate, readable photos of both sides of the audio board, and a
continuity trace of the mic, mode switch, transducers, bias circuit and relay
contacts. A TB6/116025 with the original earpiece is a useful separate specimen
for the secretary path. It cannot answer the P6 recording question by itself.

With one path physically identified, record the configured source impedance,
nominal input in volts at the loaded connector, supply rails, device markings,
pinout, output load and all native switch positions. Follow the AVC node and
first limiting stage on an input-level sweep. A two-tone input distinguishes
steady intermodulation from changes across an attack. A loud burst followed by
a quiet repeat at multiple spacings distinguishes gain recovery from the
transport threshold. Examine signal-path transformer saturation only if the
trace identifies a transformer and the primary voltage/current data constrain
its behavior.

If there is enough evidence to simulate, freeze the documented circuit and
compare nominal response, clipping onset and gain recovery to the specimen.
For each available native path, use at least six calibrated input levels from
nominal speech through severe overload, within the established limits. Render
the same licensed sustained chords, palm mutes, riffs and alternating
strong/weak attacks at each level. Publish raw levels, a fixed-gain series,
and a separate RMS-matched series. The criterion is whether the original
regulation and actual overload produce compelling guitar dynamics at those
settings. If the result is unremarkable, record that outcome and stop.

This report is the sole repository change. No production source, firmware or
Level-Loc file was edited.

## Repository verification

The sole change is this Markdown report. It was checked against main at
`767a3c402b972fc20df8aea0729adf794f4b7a38`. Local baseline checkout stopped
because the workspace was out of disk space. The existing main-branch host
and ARM workflow runs for this commit reported failure. No fresh local host
build or ARM run was completed for this research, and no hardware, audio or
DSP claim depends on those checks.
[Main host workflow](https://github.com/amstarhd-dev/parable/actions/runs/43764501640) ·
[Main ARM workflow](https://github.com/amstarhd-dev/parable/actions/runs/43764500434)
