# SF-REC-012 — Recovering the TS808 feedback overdrive

The compact 10× circuit clears the host fidelity gates, including the independent
hard-transient SPICE test. It is ready for blind listening and a guarded single-effect
Seed3 measurement. **The resource target is still open.** The linked code executes
too many instructions to reach the preferred 96,000-cycle budget or the 158,400-cycle
exception at the measured settings. The kit is a bench instrument with muted admission
checks, no production integration and no chain approval. [Issue #113](https://github.com/amstarhd-dev/parable/issues/113)

- [Blind real-guitar A/B WAV ZIP](downloads/parable-ts808-rec012-blind-ab-v1.zip?raw=1)
- [Seed3 one-flash Intel Mac diagnostic ZIP](downloads/parable-ts808-seed3-rec012-v1-92eb6af0.zip?raw=1)
- [Listening key, open after listening](downloads/parable-ts808-rec012-ab-key-v1.csv?raw=1) · [SHA-256 checksums](data/artifacts.sha256)

## Existing work and physical receipts

Main `767a3c402b972fc20df8aea0729adf794f4b7a38` has the same TS808 source,
device definitions and SPICE fixtures as merged PR #52 head
`dd81c923127b32027bc5420299adc63a36a5dc2a`. SF-010 is a source-derived reference
for an effect-on TS808 with loaded buffers, finite amplifiers and a physically
open D2 experiment. A particular vintage unit and founder listening approval for
SF-010 remain unverified. The focused device/DC and complex AC reference replay
matched SF-010's existing fixture limits. Peak device error was 52.83 nA, peak
bias error 0.207 µV and worst complex AC error 2.141%. Midpoint jack gain on
100/1k/10k Hz was 1.683/6.655/0.938 V/V. [SF-010 report](../../../docs/SF010_REPORT.md) · [ADR-010](../../../docs/adr/ADR-010-ts808-open-diode.md)

The exact historical TS808 prototypes are on `probe/ts808-reduced-480`. PR #86 is
the adjacent fourteen-kernel timing effort and its changed files do not contain
these TS808 algorithms. The probe sources synthesize four repeated stress
patterns while writing zeros to both output channels. The DWT spans a real
48-frame Seed3 callback in this muted test. It measures fixed-control prototypes
at Drive 1, Tone 0.5, Level 0.5, with idealized amplifier behavior, a loaded
feedback diode lookup, a backward-Euler selective branch and reduced buffers
and tone. AA1/AA2 average the output diode voltage by first-/second-order
antiderivative rules while carrying instantaneous feedback state. The 4× version
uses two half-band stages, and the AA1/AA2 2× builds use one.

| Historical kernel | Founder timing at 480 MHz, 48 kHz, 48 frames | Worst nonharmonic RMS in the 18 held-out cases | Alias gate misses |
|---|---:|---:|---:|
| Initial 2× | 56,878 cycles, 11.85% | −57.37 dBFS | 6 |
| AA1 2× | 12.28% | −75.83 dBFS | 0 |
| AA2 2× | 15.97% | −78.29 dBFS | 0 |
| AA1 4× | 32.67% | −76.58 dBFS | 0 |

All four passed the fixed-control 12-row tone/IM grid and four attack/release
windows. The largest meaningful H1 differences over all four were 1.218 dB and
11.315° after the calculated resampler/ADAA delay. No measured fidelity at
other controls can follow from a kernel with no adjustable controls.
The simplified kernels omit both complete amplifier state equations and
some of the loaded circuit. Their low cost is credible for those kernels and
their alias improvement at that setting is real. Neither proves full SF-010
fidelity or live tone. [Historical raw cases](data/historical-tones.csv) · [Alias cases](data/historical-alias.csv) · [Original 2× source](https://github.com/amstarhd-dev/parable/tree/3442147a3e4aae7c1b1a976c0efd9ec0a4fcdac0/parable-starter/tools/resources/ts808_probe) · [AA comparison source](https://github.com/amstarhd-dev/parable/tree/2d4a94154f5051e479f70bdafc017a427d93a830/parable-starter/tools/resources/ts808_probe) · [PR #86](https://github.com/amstarhd-dev/parable/pull/86)

The original probe rebuilt to 98,280 B and SHA-256
`5865951575dd3342d0ac59e4e207699438087c8439ab609efd0a02eeaaf8c375`.
The comparison rebuilt to 103,392 B and SHA-256
`559941b282c6729eb5f1d3c38748be864923578fa5e2a5473db2cd11ea445948`,
matching the data recorded for that artifact in the pinned PR #110 allowlist.
GitHub lists both historical CI builds, but the artifact storage returned HTTP
403 to this environment. The raw physical CDC logs were unavailable. The table
retains the founder's figures with their original precision and provenance.
[Initial probe CI](https://github.com/amstarhd-dev/parable/actions/runs/44950231071) · [AA probe CI](https://github.com/amstarhd-dev/parable/actions/runs/44951480142)

## Loaded nonlinear port and sparse electrical solve

The pilot keeps the SF-010 topology, all nine capacitor histories, two loaded
emitter followers, Drive's electrical taper and feedback pole, both op-amp
pole/slew/rail states, Level disconnect and active Tone. It linearizes the four
BJT junctions about the original stopped DC operating point. That approximation
retains nominal device loading but cannot reproduce every buffer distortion
product near heavy clipping. Both amplifier stages and the diode current remain
coupled in the instantaneous electrical solve.

At an amplifier region pair, write the two amplifier equations as
`u = A⁻¹(r − c·i)`. Eliminating them from the gap gives
`v + R·I(v) = v_open + R·I(v_bias)`. The Schur resistance `R` is positive
for the prepared regions, so the antiparallel silicon pair has one monotone root.
Stopped bisection builds nine inverse tables for the distinct slope pairs. Signed
lookup returns the gap voltage and reconstructs its port current. Source and
history corrections enter the same feedback solve at every tick. Upper/lower
rail and slew signs are checked against the original amplifier inequalities,
with bounded search across at most 25 region pairs. Running code retains none of
the original five-junction Newton/backtracking work. The preserved SF-010 fault
removes D2 current and Jacobian at source. A future compact fault needs a new
asymmetric inverse of that same branch equation, with separate numerical evidence.

The passive/BJT node stamp is tridiagonal in schematic order. Preparation checks
this from the original source stamps. Runtime solves the chain by forward/backward
substitution and advances each capacitor from its original sparse terminal
voltages. This replaces dense 9-history dot products without changing physics.
The final sparse/dense implementation test on 648,000 samples and 27 controls
gave peak difference **1.49e−8**, relative RMS **−177.24 dB** and identical guard
counters. The audit borrows the Klon's loaded-port and matrix factorization
methods, RAT's preparation-time invariants and callback profiling boundaries,
and REC011's distinction between rate/alias and same-response criteria.
[Prior recovery college notes](https://github.com/amstarhd-dev/parable/blob/b7abf10c2c59a0ed3b19fd6477fc04dab0b42be9/parable-starter/docs/soundforge-college/DRIVE_RECOVERY.md)

## Clock decision and measured fidelity

The same physical component values were prepared at each integration clock.
Ordinary unchanged-equation 2× missed nine relative alias limits out of 54 at
mid Tone. The reduced 4× port missed five relative alias limits with bright
Tone. Mid Tone 8× passed that alias screen and still failed the SPICE hard
transient. Near 0.8 V at 10 kHz, the peak internal/jack errors of 4× were
248.1/4.565 mV and of 8× were 207.1/2.487 mV with the compact solve. Its 10×
path gave **66.73/0.719 mV**, below the frozen 100/1 mV ceilings. The compact
12× and 16× results also pass. The 10× choice keeps the first passing tested
clock and avoids two to six extra inner evaluations. The original sparse
8 kHz observation grid alone understates the 10× peak. Fresh ngspice 44.2 at
0.125 µs maximum step confirms the gate when every native tick over the first
12 ms is checked. The new comparison retains the original netlist and observes
healthy only. The unchanged SF-010 open-D2 replay separately still passes
(69.99 mV internal, 0.467 mV jack, actual rail and slew engagement).
[Original grid](data/spice-fixture.csv) · [Dense SPICE](data/spice-dense.csv) · [Rate study](data/rate-comparison-mid-alias.csv)

The 10× interpolation runs a 97-tap 2× outer section with 19.2 kHz cutoff and
a 61-tap 5× inner section with a 48 kHz transition center. Decimation reverses
those stages. Both histories are mirrored and the output uses symmetric pairs.
The two-pass latency is 54 samples. Phase comparisons and WAVs remove only the
known 48 (reference) or 54 (candidate) sample transport. Linear FIR response
difference stays below 0.0044 dB at measured points through 20 kHz. Measured
phase differences include the actual circuit. [Linear FIR](data/fir.csv)

| Final 10× gate | Release plain and FMA results |
|---|---:|
| Meaningful H1 magnitude and phase | 126 / 126 rows passed in each, worst 0.0241 dB and 0.043° |
| Strong harmonics and IM | 126 / 126 rows passed in each, worst 0.296 dB |
| Alias ceiling and relative limit | 162 / 162 passed in each, highest candidate residual −93.09 dBFS |
| Synthetic attack and release | 36 / 36 windows passed in each, worst 0.0125 dB |
| Guitar raw level | Four 1.5-second windows across five settings, worst 0.00993 dB |

The relative alias gate uses a −75 dBFS floor, which prevents numerical
differences deep below that floor from blocking a candidate. There were zero
absolute-ceiling misses in the frozen reference. On the separate midpoint Tone
grid the worst residual was −112.04 dBFS at both 16× and 32×. That independent
rate replay supports the alias comparison in this grid. It does not measure
inter-bin effects or product behavior for all signals.

Twenty-seven control combinations exercise Level 0, quiet recovery, stopped
playback, deterministic reset and nonfinite and overloaded inputs. The compact
healthy paths returned zero unexpected resets or output clamps. Across that
guard grid and the hard healthy SPICE trace, no healthy limiter engagement
was observed. Validity of the uncommon region transitions is therefore based
on the compared branch equations and bounded guards, with original D2
behavior independently checked in SF-010. AddressSanitizer and
UndefinedBehaviorSanitizer passed on the compact guard grid and dense
SPICE replay. The full multi-million SF-010 suite was not re-run. [Frozen gates](PLAN.md) · [Guard records](data/guards.csv)

An additional overload probe held +V for 100 ms and switched to −V for
100 ms. The complete 10× path ran without resets through the tested ±1.0 V
reversal. It reset at ±1.25 to ±2.0 V, while SF-010 remained finite and had
zero resets. Bypassing resampling for a separate inner-clock probe engaged
the 10× slew branches without fault at ±0.8 and ±1.0 V. The probe reached up
to 21 region candidates during those transitions. Higher forced steps reached
the bounded 25-region search and could reset. This records a real overload
difference. The live bench calibration is ±0.2 V at unit input and the muted
stress peaks are up to 0.4 V. The task evidence does not qualify the compact
port for extreme arbitrary DC transients or for the full numerical clamp domain.
[Overload replay](data/overload.csv)

## Resource and bench boundary

The original dense 10× compact experiment executed about 731,857 peak ARM
instructions per 48-frame probe. Tridiagonal factorization and the final
2×/5× cascade reduce the count. The **linked Seed3 ELF** runs 451,049 peak
instructions for 48 selected samples in an ISA model, split roughly 105,101
resampler and 345,848 linear/port instructions per frame group on the hot
case. The ISA statistic excludes SDK/callback overhead. Even an ideal
two instructions per Cortex-M7 cycle would give a lower bound above 225,500
cycles for this path, over both the preferred 96,000 and conditional 158,400.
The instruction count is a cost discriminator, with actual callback cycles and
chain headroom still pending. [Linked ISA receipt](data/arm-linked-isa.csv) · [Cortex-M7 manual](https://developer.arm.com/documentation/ddi0489/latest/)

The timing sweep on x86 gave roughly 12.6–15.4× full-kernel speedup at the
three Drive settings versus 16× SF-010. Absolute host times varied with
shared-machine contention. These measurements establish host savings and
offer no Cortex-M7 utilization conversion. [Host timing](data/host-timing.csv)

The pinned xPack GCC 14.2.1-1.1 and libDaisy linked the official
`BOOT_NONE` layout at `0x08000000`. Flash use is **130,720 B** (352 B to
the limit), AXI SRAM 155,872 B, including three 42,536-byte instances, DMA
16,384 B in D2 RAM, backup SRAM 12 B and no DTCM statics. Linker stack space is
131,072 B. GCC reports a 64 B callback frame and 8,424 B for the original
stopped `Ts808::prepare` frame. These are individual static frames. The first
links overflowed by 8,380 B and 2,636 B. Keeping callback code at O3, optimizing
cold preparation/reporting for size and compacting the fixture to 224 points
per Drive brought the image within the original region. The original linker region was retained. A cold rebuild at a separate path produced
identical firmware bytes. The separate ARM ISA startup rehearsal executes actual ARM prepare
and processing. Its 672 points matched the x86 host fixture within **1.87e−9**
peak and at most **−145.85 dB** relative RMS with zero faults.
[Build and pins](data/arm-build.json) · [Sections](data/arm-sections.txt) · [ARM startup](data/arm-startup.csv)

The installer uses the pinned PR #110 archive and verifies the exact previous
128,084-byte binary. It uses the known selected ROM serial and full flash
backup before a single explicitly confirmed write, then bytes read back and
the native nonce-bound Seed3 checks. It refuses erased, unfamiliar and
bootloader contents. Chip/UID/flash registers are verified in the native
response. The ROM preflight is serial/descriptor and image verification.
Eight simulated transport/protocol tests pass. The flashed app checks the
host fixture in stopped preparation and runs 9×3,000 muted blocks. It starts
live in bypass after successful diagnostics, with b/o and l/m/h selection and
q/Q Stop. The soft 380,000-cycle per-frame abort mutes on callback overrun
risk and blocks further tests, and partial reports remain archived. The sampled
kernel call is bounded by DWT loads at 0x08000a1e and 0x08000a32 with the call
at 0x08000c42. The 2,906 unprofiled blocks per case supply plain peak/mean.
No timing includes the full SDK ISR. No Seed3 or Intel Mac was available here,
and no founder listening verdict has been made. [Bench instructions](bench/BENCH.md)

## Reproduce

Use a clean main-derived checkout of this PR, authenticated `gh`, x86 GCC
with FMA, Python 3 and NumPy. Verify and prepare take03 as in [audio provenance](AUDIO_NOTICE.md).
Set `SDK` and `ARM` to the pinned libDaisy tree/archive and xPack compiler
directory of the build receipt. The source hashes in staging are mandatory.

```bash
S="$PWD/parable-starter"
L="$S/tools/soundforge/sf-rec012"
OUT=$(mktemp -d)/lab
bash "$L/reproduce.sh" "$S" "$DI" "$OUT"

base="$OUT/staged"
gh api 'repos/amstarhd-dev/parable/contents/parable-starter/tools/soundforge/sf-rec004/live.cpp?ref=6d7d8aa249cc2bd317a98eb1e068f51ab3fc1c4a' \
  -H 'Accept: application/vnd.github.raw+json' >"$OUT/transport.cpp"
gh api 'repos/amstarhd-dev/parable/contents/parable-starter/tools/soundforge/sf-rec010/rat-seed3-compare-v1-e0cf078f.zip?ref=406d9259cdda4be85b3b12b47f8945bcc5b48c76' \
  --jq .content | base64 -d >"$OUT/pr110.zip"
c++ -O3 -DNDEBUG -std=c++17 -DTS_PORT_CASCADE -I "$L" -I "$base" -I "$S/src" \
  "$L/bench/fixture.cpp" "$L/port.cpp" "$base/port_anchor.cpp" -o "$OUT/fixture"
"$OUT/fixture" >"$OUT/expected.inc"
python3 "$L/bench/build.py" --sdk "$SDK" --arm "$ARM" --source "$S" --scratch "$base" \
  --transport "$OUT/transport.cpp" --fixture "$OUT/expected.inc" --out "$OUT/board"
python3 "$L/bench/package.py" "$OUT/board" "$OUT/pr110.zip" \
  "$S/third_party/ts808/ACME-LICENSE.md" "$OUT/kit.zip"
unzip -q "$OUT/kit.zip" -d "$OUT/kit"
unzip -q "$OUT/pr110.zip" -d "$OUT/pr110"
PYTHONPATH="$OUT/kit/Parable-TS808-Seed3-REC012-v1" python3 "$L/bench/test_runner.py" \
  "$OUT/pr110/RAT-Seed3-Compare-v1/rat_comp.bin"
```

The independent dense replay uses the frozen `transient-0-slew-5e-07.cir`
with transient statement `tran .125u .012 0 .125u` and the `wrdata` output
renamed to `full.txt`. Run `ngspice -b healthy.cir` in an isolated folder,
then `python3 "$L/dense.py" full.txt aligned.csv` and
`"$OUT/diagnostic" dense aligned.csv`. For the relative-equivalence
audit compile `equiv.cpp` against `port.cpp` and `port_anchor.cpp` twice
at Release with and without `-DTS_PORT_DENSE_REFERENCE`, no cascade switch,
and compare its little-endian float output and guard CSV. The sanitizer
diagnostic uses the same sources with `-O1 -g -fsanitize=address,undefined
-fno-omit-frame-pointer -no-pie` and the cascade switch.

The PR adds only standalone research tools, a staged bench closure, the evidence
above and a SoundForge college note. The next economical step is to measure
where this 10× probe stops on the real target and assess a partition that runs
only the feedback-critical network at the high rate. Lowering the whole circuit
again is unsupported by the hard SPICE result.
