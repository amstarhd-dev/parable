# SF-REC-003 — Coupled local-port Klon

Issue [#95](https://github.com/amstarhd-dev/parable/issues/95). One standalone healthy candidate models the three loaded paths around one scalar germanium diode port. It passed the frozen host screens below and ran about 15–20× faster than SF-011 on the measured x86 segment. Seed3 callback cost and musical acceptance await separate tests.

[Download the WAV audition ZIP](https://github.com/amstarhd-dev/parable/raw/refs/heads/research/sf-rec-003-klon/parable-starter/docs/sf-rec003/sf-rec003-klon-audition-v1.zip) · [Frozen evaluation plan](sf-rec003/PLAN.md) · [Numerical receipts](sf-rec003/)

Start with `mid-SF011-matched.wav` and `mid-candidate-matched.wav`, then high and low. The archive includes the dry 9–12 s excerpt, matched and raw pairs at Gain 0/.5/.95, and midpoint quiet/hot 11–12 s pairs in their own folders. Treble and Level are both .5. All 23 WAVs are 48 kHz mono PCM16. Both models were advanced from the start of the same take before extraction. The only time correction was removing the documented 48 reference and 32 candidate FIR frames. Raw files share the same jack volts / 8 scale. The matching target is −23 dBFS RMS subject to a 0.89 peak and 16× offline gain cap. The low pair reaches −26.47 dBFS RMS because of the gain cap. RMS matching is for listening. The exact gains and raw/matched peaks are in `levels.csv` in each folder.

The 20 s Guitar-TECHS take03 source was verified against SHA256 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`. Both models use 0.2 V full-take peak calibration (0.6461841846 model V per normalized source unit), with 0.04 and 0.4 V for quiet and hot. The ZIP includes the original CC BY 4.0 credit to Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey, and Iran R. Roman, the source receipt and a per-file checksum list. These excerpts add model processing and, for matched versions, an explicit level adjustment. Archive SHA256 `4224a09bfbfe235eec34e94211dd32ca031c0e1a359ae1edf8ed2401c301ff46`. [Source and attribution](../third_party/klon/AUDIO_NOTICE.md)

## What was retained

Verified main `767a3c402b972fc20df8aea0729adf794f4b7a38` has the same SF-011 source, device header, public header and Klon fixtures as pin `07321edbe7b894a323e9155a60bfc8a7fcd4a10a`. Governance PR #90 and the measurement PR #94 remain separate. The SF-REC-002 sine grid motivated the coupled topology and the 1 kHz compression readout. Its two-tone and attack stimuli were reserved for validation, as was the original DI. No coefficients were fit to any capture or changed after held-out evaluation. The candidate's own code stamps resistor and capacitor relationships from the S698 circuit and original independent SF-011 netlist. Chow is prior art only. [SF-011 source and fixtures](https://github.com/amstarhd-dev/parable/tree/07321edbe7b894a323e9155a60bfc8a7fcd4a10a/parable-starter) · [SF-REC-002](https://github.com/amstarhd-dev/parable/blob/bd0066e09cf39f9cf45fe351ddb407a2aa3bd72f/parable-starter/docs/SF_REC002_KLON_CHARACTERIZATION.md) · [SF-REC-001](https://github.com/amstarhd-dev/parable/blob/7a9bc5d641608fc6310e7213a18e170fd3c9212d/parable-starter/docs/SF_REC001_KLON_DIAGNOSTIC.md)

The key coupling is C11 in series with 22 kΩ from PostClip to CleanWiper. C10 connects Clip to PostClip, and C11 therefore passes some clipping-dependent voltage to the wiper. The wiper shares a load with the 27 kΩ arm and the 27 nF/12 kΩ arm into the summing amplifier. The clean1 feedforward, C10 path and wiper currents meet at the same virtual sum node before Tone and Level. The two gain gangs use a common normalized electrical position `g`. P1A uses the exact ideal pot equivalent `Vth=(1−g)*VcleanUpper`, `Rth=100k*g*(1−g)`. This retains wiring and loading, including ideal wire endpoints. A possible fault extension is series contact resistance at that port, but this candidate does not test or implement it.

With all capacitor histories fixed for the current internal tick, the prepared linear network maps state, guitar voltage and diode current to Clip, jack and each next history. The Clip row is `v = e − Rport*i`, where `e` includes the input and histories and positive `i` leaves Clip. The diode relation is `i = 2*600nA*sinh(v / (1.5*VT))` at 300 K. This folds the reference's linearized conductance plus excess current into one total relation. The residual `v + Rport*i − e` is monotone for positive Rport. The inverse is prepared off the audio thread and sampled by a 513-point odd-symmetric table for each amplifier mode. A square-root index concentrates samples around the knee. The same current updates all rows, including the C11 path. There is no per-sample 21-node solve. At high drive, an alternate prepared network imposes the original drive amplifier's approximate ±3 V excursion when the virtual-short solution exceeds it. Both modes use the same capacitor histories. This is an instantaneous drive limit; SF-011's finite op-amp pole, supply dynamics, slew behavior, and other amplifier rails are outside the candidate.

Each capacitor uses the trapezoid companion `i=(u−z)/(Rs+1/(2FsC))`, `z_next=2*(u−Rs*i)−z`. The state update is 16 first-order linear histories in a combined matrix. It retains the input and clean1 filter states, gain feedback, coupling and sum/Tone/Level histories, and the buffer-to-jack bleed. It drops Vref dynamics and finite-amplifier states. This is a compact nonlinear reduction in solve cost. A further reduction in linear state order would require another experiment. Gain/Treble/Level have continuous 0–1 electrical ranges, with exact zero at Level 0, and are prepared with the audio owner stopped. Preparing new controls resets history. Click-free live updates and behaviour between the measured controls are separate gates.

## Measurements

**Gate 0.** The prepared ideal-op-amp network was checked against independent SF-011 ngspice AC fixtures at 100 Hz and 1 kHz, with midpoint Treble/Level and three Gain positions. Normal-mode Clip driving-point resistance was positive, 946–954 Ω at 2× integration. Jack magnitude and phase deviations were at most 0.65 dB and 4.83°. The wiper was within 1.15 dB and 5.12°. At Gain .5 and .95, Clip was within 0.59 dB and 5.45°. At Gain 0 the reference Clip magnitude is below 1 mV/V at both checkpoints. Relative Clip errors there were large (up to 24.39 dB and 95.83°) while the absolute phasor difference stayed below 1.1 mV/V. This is a weak residual from omitting finite amplifier behavior. Signs, checked phase and loaded responses support a local port, with no claim of independently measuring the full injection transfer matrix. The Shockley table residual over ±6 V open voltage across four Gain settings was 0.1281 mV. See [linear receipt](sf-rec003/linear.csv).

| Frozen host screen | Result |
| --- | --- |
| 45 held-out tone fundamentals, 1 mV reference floor, ±2 dB and ±20° | 45/45. Maximum absolute deviations 0.1671 dB and 1.019°. |
| Harmonics H2–H5 below Nyquist and above −40 dBc in the reference, ±6 dB | 24/24, maximum error 0.409 dB. No unexpected products above −40 dBc in the measured harmonic bins. |
| Midpoint 700/1100 Hz held-out two-tone products at 300/1500 Hz, ±6 dB | Four measurements, all eligible. Maximum error 0.262 dB. Hot 300 Hz product 142.98 mV SF-011 vs 143.27 mV candidate. |
| Held-out transient RMS after transport alignment, 1 mV reference floor, ±2 dB | 27/27 eligible 5 ms windows, maximum error 0.327 dB at 100 ms. Quiet tails below the floor are retained in the CSV. |
| High-Gain rail region | Four held-out tones engaged SF-011 rails. All passed the H1 screen, but rail activity differs. At 4,185 Hz and 310 mV the candidate used its drive-rail mode on 3 substeps while SF-011 counted 23,297 rail encounters. The counters cover different amplifier structures and internal rates. |
| Cab-off alias screen, midpoint Gain, 0.4 V, 7.3 and 7.9 kHz | Strongest observed folded bins were −34.6/−31.1 dBc at 1×, −108.6/−112.1 dBc at 2×, and −153.0/−135.5 dBc in SF-011. This checks selected coherent bins, with 7.3 kHz used to choose 2×. It does not establish an alias floor across the whole spectrum. |

The 2× candidate uses a 65-tap Blackman-windowed low-pass in both directions with cutoff at 19.2 kHz and one common up/down path around the entire loaded circuit. Compared with the reference's longer filter, it rolls into the transition band earlier. At the 7.3 kHz probe, the 21.9 kHz third harmonic was −61.8 dBc versus −97.8 dBc in SF-011. The near-Nyquist difference remains even though the screened folded products are low.

| Gain | 1 kHz SF-011 gain at 5 / 25 / 200 / 400 mV (dB V/V) | Candidate (dB V/V) |
| --- | --- | --- |
| 0 | −2.68 / −2.68 / −2.68 / −2.68 | −2.57 / −2.56 / −2.56 / −2.56 |
| .5 | 16.89 / 16.79 / 11.42 / 7.26 | 17.00 / 16.86 / 11.48 / 7.33 |
| .95 | 31.28 / 27.11 / 13.01 / 7.40 | 31.42 / 27.20 / 13.13 / 7.52 |

The held-out tests and audition reported zero solver failures, numerical resets or clamps. The stress check drove 27 Gain/Treble/Level endpoint-plus-midpoint combinations with 2 V peak at 7.3 kHz for 50 ms, repeated after reset. Outputs were finite, bounded, bit-identical, and silent with Level 0. Gain 0/Treble 1 used the software jack clamp on 424/2,400 frames at Level .5 and 1,627/2,400 at Level 1, with zero numerical resets. This is a real extreme-level limitation, consistent with omitting non-drive amplifier rails. Normal audio should be judged separately. The first bring-up caught a sign error in the diode current update under this stress. The correction was made before the frozen held-out comparisons. The valid-port equation and direct lookup residual check make the sign explicit.

## Cost and reproduction

Median of five uninstrumented runs, GCC 14.2.0 on Linux x86-64, 48,000 frames of identical DI per run at 48 kHz, previous 100 ms used for pre-roll, alternating measurement order. Full processor includes resampling and host checksum accumulation. Preparation and file I/O are outside the timing.

| Gain | SF-011 median | Candidate median | Speedup |
| --- | ---: | ---: | ---: |
| 0 | 462.06 ms | 31.43 ms | 14.70× |
| .5 | 575.81 ms | 28.33 ms | 20.33× |
| .95 | 632.84 ms | 33.86 ms | 18.69× |

Host instance sizes are 11,808 B and 7,900 B. The candidate performs two fixed 16×19 state-map evaluations plus FIR and diode lookups per output frame, with at most one extra port lookup per internal rail tick. It has no allocation, locks, or I/O in `process`. xPack ARM GCC 14.2.1 cross-compiled the standalone object at 14,796 bytes of text, 0 data/BSS. Direct compiler stack reports were 56 B for `process`, 112 B for `tick`, 8,008 B for `prepare` and 19,064 B for `prepareMode`, excluding call-chain overhead. Preparation stack use is a porting concern. The object includes host diagnostics and preparation dependencies. No firmware was linked, flashed or measured. Provisional target remains 48,000–96,000 drive cycles and 336,000 whole-patch cycles at 480 MHz/48 kHz/48 frames. Host timing cannot establish those limits.

```sh
# From repository root, with the verified take03 prepared via tools/klon_input.py.
S=parable-starter
LAB=$S/tools/soundforge/sf-rec003
OUT=/tmp/sf-rec003-run
mkdir -p "$OUT/quiet" "$OUT/hot"
c++ -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Werror \
  -I "$S/include" -I "$S/tools" -I "$S/tools/soundforge" \
  "$LAB/klon_graybox.cpp" "$LAB/klon_graybox_lab.cpp" \
  "$S/src/parable_klon.cpp" -o "$OUT/lab"
"$OUT/lab" check "$OUT"
"$OUT/lab" alias "$OUT"
"$OUT/lab" measure "$OUT"
"$OUT/lab" audio "$OUT" "$DI"
"$OUT/lab" audio-quiet "$OUT/quiet" "$DI"
"$OUT/lab" audio-hot "$OUT/hot" "$DI"
"$ARM_GXX" -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Werror \
  -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard \
  -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -fstack-usage \
  -c "$LAB/klon_graybox.cpp" -o "$OUT/klon_graybox-arm.o"
```

The main audio was rendered twice with byte-identical WAVs. The 20 s source is reused via the checked transfer and original rights receipt. Broad regressions, full control sweeps, transient control moves, circuit fault, new SPICE simulation, and physical hardware tests were outside this run.

**Next decision:** Compare the matched pairs by ear and use the raw pairs for level. If the founder recognizes SF-011's body and pick response, qualify this exact healthy version with target callback and preparation-memory measurements before developing the clean-wiper fault. The first follow-up measurements should include a wider off-harmonic sweep and real controls. No host threshold confers listening approval.

Transferable finding: preserve the part of a circuit where a nonlinear element loads more than one audible path. One local nonlinear port can retain that relationship while preparing the surrounding linear work ahead of time.
