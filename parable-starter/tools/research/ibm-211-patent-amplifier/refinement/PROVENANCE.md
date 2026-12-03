# Physical and audio provenance

## Wiring under study

[US3417202A, Figure 4](https://patentimages.storage.googleapis.com/6c/df/d8/ce10123dd201cf/US3417202.pdf#page=2) depicts
the voice circuits of a recorder with digital control adjuncts. The voice record
signal route used here is the assumed 180 Ω source, T1 coupled common-emitter
stage, selected 10 kΩ pot, T2 common-emitter driver, interstage transformer, T3
single-ended power stage and the loaded green tap of the output transformer.
Both winding resistances and leakage are inside the loop, including the original
T2 collector-to-base capacitor/51 kΩ feedback and the T3 emitter/bias-reference
bypass. The tap drives the 27 Ω recording load and the presumed head impedance
through the existing pre-emphasis RC. The estimations of that head impedance
and the 5 nF T2 capacitor reading are inherited from the frozen model.

[IBM service excerpts, printed pp. 10–11](https://www.docdroid.net/XGHSMHz/ibm-executary-211-schematics-pdf)
show the broad 211/213 shared routing with a block labeled stages two to four.
The patent has three named transistors and includes C-14. The service conversion
page identifies C-14 as 213-only reverse/mute wiring. The four-stage production
claim cannot be verified from the patent. The record relay, clutch, pre-emphasis,
erase winding and playback output appear in the documents. They do not establish
live monitoring at the speaker during record, an independent head bias current,
an interlock workaround, switch contact prevalence, or which parts have aged.

The model is the specified electrical record tap. The speaker, playback equalizer,
magnabelt medium, erase drive, actual mic sensitivity, mains supply and contacts
have not been modeled. The 180 Ω source and 600 Ω/6 kΩ sensitivity are resistive.
A passive pickup differs because its inductance and cable capacitance matter.

## Semiconductors

- [RCA Transistor Manual 1964, printed pp. 127–128](https://www.worldradiohistory.com/BOOKSHELF-ARH/Technology/RCA-Books/RCA-Transistor-Manual-1964.pdf#page=129)
  gives the 2N104 low-power audio characteristics. The 30 V collector-base
  breakdown test uses 20 µA with emitter open. The model holds the old equivalent
  T1 forward parameters and explicitly adds that reverse branch.
- [RCA Transistor Manual, printed pp. 137–138](https://www.worldradiohistory.com/BOOKSHELF-ARH/Technology/RCA-Books/RCA-Transistor-Manual-1964.pdf#page=139)
  gives the 2N270 large-signal audio driver, its -0.19 V base-emitter operating
  point at 19 mA, the 25 V collector-base maximum rating, and a 12 V emitter-base
  maximum. The T2 25 V branch is a threshold assumption informed by the rating.
- [RCA Transistor Manual, printed pp. 135–136](https://www.worldradiohistory.com/BOOKSHELF-ARH/Technology/RCA-Books/RCA-Transistor-Manual-1964.pdf#page=137)
  gives the 2N176 class-A point -0.24 V base-emitter, -13.7 V collector-emitter
  and 0.5 A collector current, plus 63 DC gain at -2 V and 0.5 A. It publishes
  a 30 V minimum collector-emitter breakdown point at 0.33 A with base and
  emitter shorted. The 40 V C-B figure is a maximum rating with emitter open.
  The 30 V C-B cutoff measurement is at most 3 mA with emitter open. The 10 V
  E-B cutoff measurement allows at most 2 mA with collector open. Ten watts
  is rated with a mounting flange at or below 80 °C, with derating above.
  This is a case-temperature rating rather than a repetitive avalanche SOA.
- RCA's data for the **different** 2N277 (printed p. 140, same manual) includes
  separate open-base and shorted-base breakdown conditions. It supports checking
  connection-dependent behavior. It provides no numerical anchors for this
  2N176. RCA's [1957 single-ended transistor output design notes](https://www.worldradiohistory.com/ARCHIVE-RCA/RCA-Engineer/1957-04-05.pdf#page=24)
  show the period practice of transformer coupling and treating thermal
  mounting explicitly.

IBM's [parts bulletin](https://bitsavers.trailing-edge.com/pdf/ibm/typewriter/ET_News_Letter_1961.pdf#page=65)
lists positions TR1/1132724 and TR2/1133725. We have no cross-reference to any
RCA type here. The transistor parameters are surrogate values. SPICE's native
BJT charge storage and temperature dependence are used with assumed card terms.
Neither a calibrated reverse-recovery curve nor dynamic secondary-breakdown data
is available for the part. The effective C-E term is retained to match the
published shorted-base test. Added intrinsic C-B current returns from the base
to the collector and can shift bias with the base return impedance. The B-E
term returns to the emitter. Their nonlinear slopes, guard width and the
relative partition into the three branches are uncertain. Branch powers are
not counted twice in the terminal power total.

A model with an output clamp from collector to ground was rejected because it
would bypass the emitter circuit and obscure device stress. A full avalanche
transport or electrothermal model would need terminal I–V families, charge
recovery, transient thermal impedance and repetitive pulse SOA beyond the
available manual. The present calibrated-point model makes fewer claims.

## Magnetics

[Stancor 1961–62 catalog S-106, pp. 11–13](https://bunkerofdoom.com/xfm/STANCOR_1961/Stancor_1961.pdf#page=12)
documents class-A interstage and output transformer families. TA-19 and TA-48
give 3.08:1 and 5:1 driver ratios, primary DCR 19 and 136 Ω, and secondary DCR
1.27 and 2.8 Ω respectively. TA-39, TA-40 and TA-41 give 2.5:1, 3.27:1 and
5:1 output examples with primary DCR 10.9, 18.7 and 34 Ω. These are application
comparators. Their taps and impedances vary. They do not identify the IBM
parts or imply an exact 27 Ω matching transformer.

The experiment independently spans 0.4–1.4 H interstage and 0.085–0.30 H output,
ratios 3.08–5 and 2.5–4.5 respectively, and a higher-leakage/resistance corner
with coupling lowered from 0.994 to 0.98. The primary-referred linear inductance
matrix agrees by construction with the previously linked winding pair. Primary
leakage is `(1-k²)Lp`. A shunt-loop integration gives flux linkage `λ = NΦ` from
the loaded winding voltage. DC primary current biases this curve without an
external waveshaper. The soft knee then raises magnetizing current as a function
of λ while maintaining positive differential inductance.

Core interpretation is a gapped laminated-steel small audio transformer.
Explicit scenario estimates `N=150–300, A=15–30 mm²` for the driver and
`N=250–600, A=40–100 mm²` for the output put the swept target linkages
3.7–8 and 18–39 mV·s within reachable flux-density orders of magnitude
(`λ = NAB`). Those geometries are engineering hypotheses, not catalogue
specifications. Rim overlap and material, witness B–H curves, remanence,
winding capacitance, low-frequency bias derating and hardware leakage remain
unmeasured. The legacy soft-knee values are kept at the reference point to
preserve continuity. The separate spring/play state and positive core-loss
shunt are sensitivity scenarios only.

## Audio and simulator

- DI performances from [Guitar-TECHS, Zenodo record 14963133](https://zenodo.org/records/14963133)
  by Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey
  and Iran R. Roman, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  The embedded input manifest records source files, timecodes and hashes.
- Alternate palm-muted articulation is an arrangement of genuine Guitar-TECHS
  P1 DI hits, decoded from the [pinned RiffSmith redistribution by Matt Hartman](https://github.com/hartmamt/riffsmith/tree/228b801ccc8b518d0a1fb53a8e63355a2fbd153f/public/samples/gtechs).
  That redistribution cut, RMS-normalized and MP3-encoded the palm-mute hits.
  The palm excerpt isn't a continuous performance. The restored sustained low-E
  files from that mirror and the mirror's sampler/DSP are outside the input set.
- This work uses [ngspice 44.2](https://ngspice.sourceforge.io/) as a host tool and
  inherits existing project circuits. Data sheets and catalogues were inspected
  for facts. No third-party circuit engine or proprietary effect implementation
  is included.
