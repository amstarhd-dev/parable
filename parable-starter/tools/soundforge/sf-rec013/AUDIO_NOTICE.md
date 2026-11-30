# Guitar-TECHS source and transformations

Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey,
and Iran R. Roman. *Guitar-TECHS: An Electric Guitar Dataset Covering Techniques,
Musical Excerpts, Chords and Scales Using a Diverse Array of Hardware*, ICASSP
2025. Player 3, direct-input music performance 03. [Dataset record 14963133](https://doi.org/10.5281/zenodo.14963133) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Prepare the pinned input with `tools/klon_input.py` from the P3 music ZIP. Select
channel 0 of the sample-identical stereo source, trim to the first 20 seconds and
quantize from PCM24 to PCM16. Verified prepared SHA-256
`75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`.
The whole take sets the 0.2 V peak calibration for pairs 1–5. Pair 6 uses
0.3 V peak calibration and begins 11 seconds into the take to challenge a
different phrase and level. Each render contains six seconds of guitar plus
0.5 seconds of tail. The frozen 48-sample linear resampling delay and the
candidate's calculated 48.25-sample delay are removed with offline alignment.
Raw gain is unity. Matched versions use offline RMS gain only. Outputs are
48 kHz mono PCM16. No cab or amp is part of the comparison.
