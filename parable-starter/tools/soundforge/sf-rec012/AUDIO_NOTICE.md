# Guitar-TECHS source and transformations

Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M. Corey,
and Iran R. Roman. *Guitar-TECHS: An Electric Guitar Dataset Covering Techniques,
Musical Excerpts, Chords and Scales Using a Diverse Array of Hardware*, ICASSP
2025. Player 3, direct-input music performance 03. [Dataset record 14963133](https://doi.org/10.5281/zenodo.14963133) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Prepare the pinned input with `tools/klon_input.py` from the P3 music ZIP. Select
channel 0 of the sample-identical stereo source, trim to the first 20 seconds and
quantize from PCM24 to PCM16. Verified prepared SHA-256
`75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`.
The same 0.2 V peak calibration derived from that complete prepared take drives
each model. The audition renders its first six seconds plus 0.5 seconds of silence,
with the known 48 or 54 sample transport removed. Raw gain is unity and the
matched versions use offline RMS gain only. Outputs are 48 kHz mono PCM16. The
original guitarist's performance and this processing do not imply an endorsement.
