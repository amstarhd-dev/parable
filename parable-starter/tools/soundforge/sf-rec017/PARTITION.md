# Second architecture, selected after the first screen

The 96 kHz AA1 cascade meets the original tone and
envelope limits, but misses the original relative alias screen at
high Sustain and the approved high-frequency H1 gate near 12 kHz.
The switch from instantaneous maps to residual AA1 removes some
folded energy. It does not improve the linear companion response
enough to clear those separate H1 checks.

Keep Q3, Q2, their two diode histories, C13 and loaded Tone at 192 kHz.
Use 96 kHz for Q4 and Q1. Q4 takes the last committed high-rate C5
charge and uses the existing explicit Q3 load estimate at the end
of each pair of ticks before Q3 advances. Reconstruct the previous
midpoint with a causal quadratic through the last three Q4 samples.
This avoids scheduling a long linear FIR in the Q4↔Q3 load loop.
On the output side keep a high-rate linear C3 companion for the
already-identified Q1 load. Move the Q1 nonlinear branch outside
that load return and feed it through the sparse 17-tap halfband.
The bridge adds two base frames. The Q1 local branch retains its
own stopped-prepared C3 and output state. Earlier isolated Q1
evidence supports this rate outside the feedback loop. This is the
one targeted alternate architecture. Its C5 timing and linear C3
return are explicit approximations, tested by unchanged gates.
