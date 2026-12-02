# M62V solver-free reduction plan

Freeze PR #127 at `e9dd731480a16b9776d5acb89b45b48296bf0d4d`.
Keep its Figure 6 netlist, 384 kHz BDF2 specimen and corrected DI.
Use the one frozen HI/18-inch/input-10 configuration.

Retain the Q9 shunt inside the feedback loop. Use transfer laws
of individual loaded BJT ports derived from the nominal parts and
resistors, and retain coupling charge at each stage. Measure
departures from the full circuit before adding states. Use the
Q5 phase splitter's two coupled outputs, two rectifier branches,
and the shared 2 µF / 1 MΩ detector state. Retain the MIC tap.
The virtual lab may solve nonlinear DC circuits for table generation.
Runtime uses precomputed maps, capacitor updates and bounded arithmetic.

Start from the 90 public cases, the matched-window convergence
receipt and the public 1 kHz step. Add frozen detector-voltage
probes and runs across startup and at later windows for 40–220 Hz
before interpreting apparent low-frequency steady states. Keep a
shared continuous reference timeline. At 40 Hz / 2 mV, show both
pre- and post-settling gates if the circuits take different paths.

Reserve 173 Hz / 5.3 mV, 1373 Hz / 43 mV, and 5693 Hz / 270 mV;
two-tone 353+1901 Hz and 661+2083 Hz; 233/877 Hz transient carriers
and a weak note after a short or sustained hit; and Guitar-TECHS
P3 take 11 for holdouts. The corrected take 03 is for the repeatable
listening comparison. Use both DI takes in validation.

Use the parent thresholds of 2 dB/20° on H1, 6 dB on harmonics
within 40 dB of reference H1, and 10 ms or 10% on recovery,
whichever is larger. Check raw waveform RMS/error, held-out
IM content, detector/MIC trajectories, and spectral folds
separately. Compare 1×, 2× and 4× with explicit conversion and
report differences relative to the offline native. No fitted output
gain or EQ. Keep nominal/intermediate/overload (4/100/1000 mV peak)
fixed-gain and RMS-matched audios separate. Prospective results
may fail without changing these gates.

Target 96k peak cycles preferred, 120k secondary, 144k limit
at 480 MHz / 48 kHz / 48. Count actual linked Thumb/VFP processing
with all conversion and signal outputs enabled. Physical DWT is a
separate gate. Preserve the reference and existing Capricorn PRs.
