# SF-REC-016 frozen plan

Base main 767a3c402b972fc20df8aea0729adf794f4b7a38. Original playback is
SF-009 bdecc9db45806db6befcb34fbc064671e5146788. Behavioral B and its
bench binary are pinned to PR120 95e532a05c9111b8398523fd9b1099a72a682bbd.

Pair 4 (take11 from frame 528000, Sustain .82, Tone .86, Volume .72,
input gain .4764175713) is the diagnostic signal. Pair 2 is a control
with the same phrase and different controls. Diagnose at the 4× native
rate using frozen original stage outputs and charge states. Exchange one
boundary or one charge history at a time. Measure known-transport raw
jack residuals. Source exchange can bypass upstream errors, so compare
adjacent boundaries and individual charge interventions before assigning
cause. Replacing a missing physical state is allowed only with causal
evidence. No EQ or gain matching during measurements.

Freeze fresh guitar holdouts before tuning. Use take11 frames
316800–460800 at .77/.81/.65 and take03 frames 379200–523200 at
.88/.91/.68 (Sustain/Tone/Volume), with .2 and .3 V whole-take peak
calibration respectively. Keep pair 4 out of qualification. Measure
coherent 431/1637/6103 Hz, .0027/.036/.18 V and 613+1493 Hz at
same control settings. Record phase and short-time residuals as
diagnostics. Keep the REC015 135 tone/IM, 180 envelope, 189 alias and
45 guard gates verbatim. Keep raw level within 2 dB on fresh guitar
windows above −80 dBFS and preserve the existing independent SPICE
comparison with explicit bandwidth. Compare original, B and revised.

Attribute the exact shipping ELF in ISA emulation, including byte
traffic and unattributed code. Physical 184,299 cycles is whole
callback only. Attempt one causal voicing correction and one cost
realization with separate ablations. Keep loaded Q4/Q3/Q2 coupled
through 4× unless a measured rate partition proves worthwhile.
Evaluate a lower rate at the Q1 boundary only if it does not erase
material saturation or require expensive new transport. Record the
measured cost and the 96k/158.4k physical gates separately. An ideal
dual-issue lower bound is neither a cycle prediction nor admission.
