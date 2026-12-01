# Guitar source and rendering

Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan M.
Corey and Iran R. Roman. *Guitar-TECHS: An Electric Guitar Dataset
Covering Techniques, Musical Excerpts, Chords and Scales Using a Diverse
Array of Hardware*, ICASSP 2025. Player 3 direct-input performances 11
and 03, CC BY 4.0. [Dataset record](https://doi.org/10.5281/zenodo.14963133) · [License](https://creativecommons.org/licenses/by/4.0/)

Take11 uses the existing `tools/muff_input.py` preparation. Take03 uses
`tools/klon_input.py` from the same P3 music archive. Both keep channel 0
of dual-mono PCM24 and quantize to PCM16. Take03 keeps its first 20 seconds.

- Take11 `f0299640eaebf29328716567fbf60e0a5639e916ed5d2f81bf37b8ef032ab2bc`
- Take03 `75ae5e73c72e6774fb75e6318dc91ba66347fb65290949e947144033eb648f52`

All output is direct mono at 48 kHz. Each side uses the same input.
Raw WAVs retain the actual level. Matched WAVs use one RMS matching
gain per full excerpt and share a 0.9 full-scale peak ceiling. There
is no cabinet, post-EQ, post-compression or per-note matching. See
`data/guitar.csv` for exact gains, offsets and RMS.
