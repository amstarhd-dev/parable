# SF-REC-018 frozen qualification plan

Main is `767a3c402b972fc20df8aea0729adf794f4b7a38`. Freeze PR87 head
`787bedd4ab190f8ffa9d5ecfd15ca7743742d600`, healthy and leaky.
Use the exact `capricorn_loc.h` with SHA-256
`d90a0d004b6a991f53e3f7a0eebabc19f65205a58bd19489222ea3ab41783374`.
The specimen is a behavioral limiter. Its detector switch is an effective
release-coefficient fault. No physical Shure component measurements
are available in this evidence. Main's SF018 Capricorn distortion
branch and the PR87 Level-Loc closure are distinct designs.

## Measures and independent holdouts

- Mono 48 kHz and normalized full-scale input, frozen unity calibration.
  Measure bypass and output raw gain in dBFS. Keep input jack mapping
  unity in the isolated bench with one declared, fixed monitor attenuation.
- Characterize Register 0, .42 and 1, plus .23, .63 and .81. Use both
  detector settings at .003, .025, .2 and .8 peak across coherent tones
  from 23.4375 Hz through 18.75 kHz. Use separate two-tone IM and burst
  trajectories. Record H1 amplitude/phase, H2–H9, defined IM products,
  detector drive and charging, preclip, gain reduction and second clip.
- Independently hold out Register .17, .68 and .93, amplitudes .011,
  .11 and .55, additional frequencies, fresh DI and weak probes after
  loud conditioning. Onsets and selected normalized charge/release
  levels are reported in time. Compare onset/body/decay windows and
  raw versus matched WAVs. Freeze the guitar selection before rendering.
- Any targeted change on finite supported input must preserve the
  complete original in both detector states. Require bit-identical
  finite float results for an input/control safety repair. For a
  signal-path change, use REC014's 2 dB/20° meaningful-H1 threshold,
  6 dB strong product threshold at −75 dBFS and −40 dBc, and 2 dB
  raw/attack/sustain/recovery window threshold at or above −80 dBFS.
  No fitted level, EQ or latency. Isolated founder listening is separate.
- Test finite bounded output with maximum/overload, nonfinite samples
  and control requests, zero and DC, stopped reset, repeated renders
  and finite live Register motion. Check that independent instances
  and the detector switch leave separate histories. Note-after-hit
  at 20 and 80 ms must recover at least 3 dB more in the leaky mode
  at Register 1 to support a detectable fault hypothesis.

## Alias and resource gates

Reuse the REC014 seven coherent bins and three amplitude levels at
three Register anchors, separately per detector state (63 each, one
control axis). Nonharmonic RMS ceilings are −60 dBFS through 4.4 kHz
and −45 dBFS above. Compare relative alias against the frozen voice
with 6 dB above max(reference, −75 dBFS) and zero new absolute misses
for any selected change. Report total absolute misses, even when
inherited. Relative to a separate higher-rate diagnostic, use the
same +6 dB screen and report rate-dependent limitations explicitly.
The diagnostic keeps detector time constants, the base-rate input
coupling, and comparable 17-tap baseband gain at input/output, while
using ideal interpolation/decimation. Check convergence before
interpreting differences. It is an alias diagnostic, not a listening
or circuit oracle. A retained pre-existing alias limitation limits
the result to restricted isolated audition. It does not qualify the
voice for unrestricted production use.

Check focused plain and contracted host arithmetic and ASan/UBSan.
Use one targeted correction if evidence requires it, with the original
still reviewable. No improvement is required merely for a new voice.
The 480 MHz, 48 kHz, 48-frame physical deadline is 480,000 cycles.
Aim for 96,000 and lock wet above 158,400. Link and replay genuine
ARM with the existing pinned SDK, stock 128 KiB internal flash, and
a separate own-model host/native fixture. Prior reported ~52,000
cycles count as unverified unless a matching raw receipt is recovered.
The guarded kit qualifies separately from musical or production adoption.

## Listening set

Use licensed prepared Guitar-TECHS P3 takes 11 and 03. Normalize each
full DI to .22 or .35 peak respectively, then select 3.5 s at take 11
frames 57600 and 528000 and take 03 frame 379200. Take 11's flagged-style
hard phrase also supplies a note-after-hit diagnostic: a .15 s guitar
hit followed by 35 ms gap and a quieter excerpt starting at frame
528000. Include asymmetrical blind order, raw and RMS matched playback,
and a separate key. Reports and the fixture use normalized full scale.
