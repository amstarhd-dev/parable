# Guitar-TECHS source and transformations

Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey
and Iran R. Roman. *Guitar-TECHS: An Electric Guitar Dataset Covering
Techniques, Musical Excerpts, Chords and Scales Using a Diverse Array of
Hardware*, ICASSP 2025. Player 3, direct-input music performance 03.
[Dataset record 14963133](https://doi.org/10.5281/zenodo.14963133) ·
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Use `tools/klon_input.py` to select channel 0 of the verified stereo
performance, trim to the first 20 seconds and convert PCM24 to PCM16.
Prepared SHA-256 is
`75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`.
Five seconds of that guitar, followed by 0.5 seconds of tail, are processed
through each model. Pairs 1–4 use the earlier phrase (.2 V whole-take
peak calibration) and 5–6 a later phrase (.3 V calibration). All models have
48 frames of known transport removed. Raw versions retain the native jack
level. Matched versions use a single RMS gain per track. The WAVs are
48 kHz mono PCM16. No additional EQ, dynamics, cabinet, or amp.
