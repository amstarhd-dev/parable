# SF-REC-016 · Big Muff voicing and cost

The pair 4 difference is predominantly a waveform discrepancy at the
Q3→Q2 connection. Substituting the original C13 coupling charge alone
reduced the output residual by 8.85 dB. Restoring the original C13 value
in the practical model recovered 6.09 dB of that difference, before
any cost changes. The revised model passed the inherited and new host
gates. Founder confirmation of the extra weight and revised physical
timing remain open.

[Blind WAVs](downloads/parable-big-muff-rec016-blind-v1.zip?raw=1) ·
[Separate side key](downloads/parable-big-muff-rec016-key-v1.csv?raw=1) ·
[Guarded Seed3 kit](downloads/parable-big-muff-seed3-rec016-v1-5582bfe6.zip?raw=1) ·
[Checksums](data/artifacts.sha256) · [Exact commands](REPRODUCE.md)

## What differed in the blind comparison

PR120's committed key identifies original **A** and REC015 **B** for the
diagnostic pair. Settings are Sustain .82, Tone .86, Volume .72.
The source is take11 at frame 528,000 and the input gain was
.4764175713. Pair 2 has the same phrase and calibration at .49/.50/.56.
The paired WAV ZIP and key hashes were verified. The exact pair 4
RMS differs by just −.005 dB, while the relative waveform residual
is −15.27 dB. Pair 2's residual is −21.41 dB.

The whole-phrase differences across 80–400, 400–1,200 and 1,200–3,600 Hz
are −.135, +.137 and +.121 dB for B versus original in pair 4. Fifteen
dry-detected pick onsets put the median attack residual at −14.99 dB
versus −21.30 dB for pair 2. Pair 4 median crest difference is −.08 dB
on attack and +.13 dB in the following body window. Measured band levels
and crest alone do not explain the listener's impression. The coherent
probe receipts retain amplitude, phase and IM separately from the guitar
short-time spectral bands.
[Exact-WAV measurements](data/pair-metrics.csv) ·
[Fresh coherent products](data/fresh-coherent.csv)

## Which stage carries the error

A 192 kHz diagnostic replays the original interpolated input and the
four-stage B model, followed by the original FIR and exact 48-frame
transport. It matches the published pair 4 residual within .00001 dB.
Native stage observations and then isolated interventions give the
following result. The rows use one reference-node or charge substitution
at a time. Only the corresponding state/branch is exchanged. An output
substitution also removes errors upstream of that boundary.

| Pair 4 intervention | Relative residual at the jack |
| --- | ---: |
| B baseline | −15.27 dB |
| Original Q4 Sustain wiper | −14.19 dB |
| Original Q3 collector | −19.93 dB |
| Original C13 coupling charge only | −24.12 dB |
| Original Q3 and Q2 diode blocking charges | −15.27 dB |
| Original same-tick B3 voltage in the Q4 predictor | −14.63 dB |
| Original Q2 collector imposed into the loaded Tone solve | −94.01 dB |
| Original loaded Tone into Q1 | −101.72 dB |
| Remove Q1's safety floor | −15.27 dB |

The C13 intervention isolates a consequential history before Q2. The
virtually unchanged residual with the original diode blocking charges
isolates these two histories as minor contributors for this excerpt.
The Q2 collector substitution preserves Tone loading and local memory
while imposing the observed collector voltage. The Tone and Q1 checks
demonstrate that they transmit the error in this case. Q4's raw collector
is already within −53.76 dB relative RMS. Adding original wiper or base
data by itself can worsen the downstream residual because other phases
still differ. These are causal signal-chain results. Which component of
the residual the founder hears as extra weight still needs listening
confirmation.
[Pair 2 and 4 exchanges](data/di-exchange.csv) ·
[27 nearby coherent diagnostic conditions](data/probe-exchange.csv)

REC015 used 91.90 nF as part of a fit to combined Q3 load. Reconstructing
local C13 admittance from the already-frozen training measurements uses
`I = (C3 − B2 − V_C13) / 10 kΩ` and `C = I / (s V_C13)`.
The median over 170 complex observations is 100.000018 nF. The revised
model uses 100 nF in both projections of the single shared C13 state.
The original 10 kΩ series element and existing load estimate stay fixed.
This is the only voicing correction. It does not add an EQ, gain fit,
new transistor state or fault behavior.
[Local capacitance calculation](c13.py) · [Numeric result](data/c13-admittance.json)

| Guitar condition | B | C13 only | Cost only | Revised |
| --- | ---: | ---: | ---: | ---: |
| Pair 4 diagnostic | −15.27 dB | −21.35 dB | −15.27 dB | −21.35 dB |
| Same phrase at pair 2 settings | −21.41 dB | −28.95 dB | −21.41 dB | −28.95 dB |
| Fresh take11, high Sustain/bright Tone | −16.48 dB | −22.77 dB | −16.48 dB | −22.77 dB |
| Fresh take03, hotter calibration | −15.08 dB | −19.60 dB | −15.08 dB | −19.60 dB |

Entries are waveform RMS error relative to original, after known
transport only. Pair 4 peak error fell from .02305 to .01308 FS, and
its worst qualifying raw window moved from .406 to .111 dB from
reference. The two fresh revised clips are within .156 dB of reference on
that raw measure. At the fresh coherent settings, worst meaningful H1
differences are .607 dB and 3.01°. Worst strong-bin magnitude is
2.484 dB and phase difference is 29.26°. B's strong-bin phase difference
reaches 31.84°. The blind ZIP contains original/B, original/revised
and B/revised for the flagged phrase, plus original/revised for each
fresh phrase. Both raw and RMS-matched versions are included.
[Raw level, bypass and residual rows](data/guitar.csv)

## What accounts for the cost

The issue records 184,299 physical peak callback cycles at 480 MHz,
48 kHz, 48 frames, with zero aborts and wet held by the 158,400-cycle
ceiling. That observation includes no physical stage breakdown. The
table below uses the **exact linked PR120 callback**, interpreted along
its ordinary unprofiled synthetic path at Sustain .50/.20 V after ten
warmup blocks. DWT memory is inert in the interpreter. It accounts for
logical ARM reads/writes and instructions, with no cache, bus,
interrupt or issue timing model. Stage labels use the compiler's inline
line records, which can attribute fused and hoisted instructions to
adjacent operations. The separate region/operation CSVs retain the
unclassified residual.

| Region | B instructions | Revised instructions | B read/write bytes |
| --- | ---: | ---: | ---: |
| Input FIR | 24,864 | 11,268 | 28,416 / 0 |
| Output FIR | 24,192 | 12,624 | 45,312 / 192 |
| Q4 and same-tick Q3 load estimate | 36,735 | 36,727 | 40,704 / 2,304 |
| Q3 committed stage | 12,735 | 11,575 | 6,144 / 2,304 |
| Q2 and loaded Tone | 27,393 | 27,401 | 37,632 / 5,376 |
| Q1 | 13,632 | 13,632 | 14,592 / 1,536 |
| Kernel guards, rings and stage boundary | 7,344 | 9,830 | 19,248 / 20,160 |
| Callback outside labeled kernel | 3,909 | 3,909 | 3,736 / 1,616 |
| **Total** | **150,804** | **126,966** | **195,784 / 33,488** |

Across the full replay grid the kernel peak falls from **146,976 to
123,143 instructions per block**, a **16.2% reduction**. The old
lookup work accounts for 36,927 instructions in the representative
block, and source-tagged state/observation arithmetic accounts for
17,280. The cost change attacks FIR transport first. It splits the old
48↔192 kHz pair into one 97-tap Blackman-sinc 48↔96 kHz pair and one
sparse 17-tap 96↔192 kHz halfband in each direction. Symmetric polyphase
pairs use contiguous histories and skip mathematically zero taps. The
bridge rejects 74.4 kHz by about 80.55 dB. At measured frequencies through
the 19.2 kHz edge, the linear transport magnitude differs by at most
about .0017 dB. Four extra base-rate frames from the halfbands move the
known delay from 48 to 52. It also shares the same Q3 linear projections
between the prediction and committed stage. Only the drive term changes
between them. The nonlinear map still runs on both loaded evaluations.
The extra history writes are visible in the profiling rows.
[Exact linked attribution, B](data/profile-B.csv) ·
[Exact linked attribution, revised](data/profile-revised.csv) ·
[Linear response](data/transport.csv)

Selective 2× recovery was investigated separately. An isolated Q1
experiment supplies the original loaded Tone as an ideal source, keeps
the C3 reaction outside the experiment, reprepares Q1 at 96 kHz, and uses
the same high-rate bridge. Nine probes have H1 changes below .0017 dB
and .008°. The worst absolute nonharmonic result stays below −90 dBFS.
The ideal half-rate ceiling is about 6,816 old Q1 instructions per block
saved before bridging and before solving the shared C3 state problem.
An actual split would also have to return Q1's charge at the correct
phase to the 192 kHz Tone cell. The savings ceiling and missing load
closure kept that split out of the revised model. Q4, Q3, Q2 and Q1
all still run at 192 kHz. [Q1 isolated rate probe](data/q1-rate-probe.csv)

## Validation and hardware status

- Frozen SF009 circuit/safety regression passed 7,689,437 checks.
  Original source, SPICE fixtures, R15 fault evidence and production
  code stay unchanged.
- The revised plain and FMA builds each passed 135 tone/IM,
  180 envelope and 189 alias cases. The alias grid has zero inherited
  absolute misses, zero new absolute misses and zero relative misses.
  Worst meaningful H1 error is .583 dB/4.12°, strongest peak error
  2.287 dB, and worst meaningful envelope window 1.298 dB.
  All 45 guards pass in both builds and under ASan/UBSan. The two fresh
  guitar excerpts and 180 new coherent products passed the same gates.
  [Per-case receipts and qualification](data/qualification.json)
- The healthy continuous SPICE comparison remains separate. Revised
  jack error is 5.80/21.70 mV RMS for the two histories versus B's
  14.66/24.11 mV, while worst point error on the conditioned run rises
  from 235.48 to 257.74 mV. SPICE uses the supplied continuous-time
  fixture samples and digital uses band-limited playback at known
  delay. The revised model does not establish device or internal
  microvolt fidelity. [SPICE output rows](data/plain-spice.csv)
- The real Cortex-M7 BOOT_NONE image rebuilt byte-for-byte at
  120,480 bytes, with 31,488 B of DTCM presets, 99,584 B DTCM stack
  address range, 28,272 B AXI RAM and 16 KiB DMA SRAM. Linked model
  instance is 10,496 B. Native emulation matches all 672 host startup
  samples within 1.12e−7 FS. Ten mocked flash/transport tests passed.
  [ARM link](data/arm-build.json) · [Startup](data/revised-startup.csv)
- Ideal dual issue would require at least 61,572 cycles for the
  measured peak kernel instruction sequence. That bound and the
  reproducible instruction savings warrant a guarded bench run.
  The physical 96,000-cycle target requires roughly 48% less than the
  prior hardware reading. The physical 158,400-cycle ceiling requires
  roughly 14% less. The instruction reduction cannot predict either.
  Production use and ensemble headroom remain separate decisions.
- The kit uses the verified exact PR120 application allowlist plus
  its earlier exact apps. Backup, readback, nonce/native identity,
  ROM recovery and one-write behavior stay pinned. Nine muted
  timing cases must clear the 33% ceiling before live opens in bypass.
  Press **o** to engage wet, and **l/m/h** for Sustain. Tone and Volume
  are fixed at .5/.61 for the bench. Listen to the ZIP for the precise
  pair 4 setting. [Bench instructions](BENCH.md)

The smallest next experiment is the new blind comparison plus one
guarded physical callback capture. The listener should judge whether
the measured improvement recovers the original attack/body quality.
If physical timing exceeds the gate, the saved receipt still closes
the resource experiment safely.

## Work record

The freeze, exact published WAV analysis and first-stage diagnosis
took roughly six active minutes. The C13 and transport experiments,
qualification and link/profile work took roughly seven more. Packaging,
independent checks and reporting brought the active work to roughly
17 minutes through verification, inside the 45–60 minute cap.
An early diagnostic compile required including the frozen template
definitions, and an initial callback replay needed the normal deadline
global initialized. Their unsuccessful outputs were discarded. The
delivered profiles use the warmed, ordinary unprofiled callback path.
